"""Python composition Skill that delegates motion to the C++ Lift Skill."""

from __future__ import annotations

import asyncio
import json
import logging
import math

from rosa import Result
from rosa.behavior.builtin._async_skill import AsyncSkillLifecycle
from rosa.behavior.runtime.skill_package import (
    SkillDefinition,
    SkillPackage,
    SkillPackageFailure,
)
from rosa.behavior.skill_context import SkillContext
from rosa.behavior.skill_lifecycle import EStopAction, SkillState
from rosa.behavior.skill_types import (
    JsonDocument,
    QualifiedSkillMetadata,
    SkillMetadata,
    SkillRef,
)

LOGGER = logging.getLogger(__name__)
DEFAULT_PACKAGE_ID = "com.ubtrobot.behavior.python"
SKILL_ID = "python-lift-wrapper"
SKILL_VERSION = 1
CPP_LIFT_REF = SkillRef(package_id="com.ubtrobot.behavior", skill_id="Lift", version=1)
FAILURE_CODE = 5001
STOP_TIMEOUT_NS = 10_000_000_000

INSTRUCTION_SCHEMA = (
    '{"$schema":"http://json-schema.org/draft-07/schema#",'
    '"type":"object","required":["targetHeight"],'
    '"properties":{"targetHeight":{"type":"number"}},'
    '"additionalProperties":false}'
)
PROGRESS_SCHEMA = (
    '{"$schema":"http://json-schema.org/draft-07/schema#",'
    '"type":"object","required":["state"],'
    '"properties":{"state":{"type":"string"},"message":{"type":"string"}},'
    '"additionalProperties":false}'
)


def lift_child_skill_metadata(
    package_id: str = DEFAULT_PACKAGE_ID,
) -> QualifiedSkillMetadata:
    """Return metadata for a Python Skill that delegates to C++ Lift v1."""
    return QualifiedSkillMetadata(
        package_id=package_id,
        metadata=SkillMetadata(
            skill_id=SKILL_ID,
            version=SKILL_VERSION,
            tags={"lift", "composition", "python"},
            supports_pause=False,
            supports_restore=False,
            maximum_instances=1,
            instruction_schema=INSTRUCTION_SCHEMA,
            progress_schema=PROGRESS_SCHEMA,
            success_result_schema=None,
            failure_result_schema=None,
            view_route=None,
        ),
    )


class LiftChildSkill(AsyncSkillLifecycle):
    """Delegates a target height to C++ Lift and awaits its terminal status."""

    def __init__(self, context: SkillContext) -> None:
        super().__init__()
        self._context = context
        self._child_execution_id: str | None = None
        self._stop_requested = asyncio.Event()
        self._task: asyncio.Task[None] | None = None

    def on_start(self, instruction: JsonDocument | None) -> None:
        """Start the child lift execution."""
        if instruction is None:
            raise ValueError("targetHeight instruction is required")
        self._task = self._spawn(lambda: self._run(instruction))

    def on_pause(self) -> int:
        """Reject pause requests for this skill."""
        raise RuntimeError("python-lift-wrapper does not support pause")

    def on_resume(self) -> None:
        """Reject resume requests for this skill."""
        raise RuntimeError("python-lift-wrapper does not support resume")

    def on_stop(self) -> int:
        """Request the child execution to stop."""
        self._stop_requested.set()
        self._submit(self._stop_child)
        return STOP_TIMEOUT_NS

    def on_e_stop(self, action: EStopAction) -> None:
        """Handle an emergency stop request."""
        del action
        self._stop_requested.set()
        if self._task is not None:
            self._task.cancel()

    async def _run(self, instruction: JsonDocument) -> None:
        try:
            parsed = json.loads(instruction)
            target_height = parsed.get("targetHeight") if isinstance(parsed, dict) else None
            if (
                isinstance(target_height, bool)
                or not isinstance(target_height, (int, float))
                or not math.isfinite(target_height)
            ):
                await self._fail("targetHeight must be a finite number")
                return

            started = await self._context.start_child(CPP_LIFT_REF, instruction)
            if started.error is not None:
                await self._fail(f"could not start C++ Lift: {started.error.message}")
                return
            child = started.value
            if child is None:
                await self._fail("C++ Lift start returned no execution")
                return
            self._child_execution_id = child.id
            if not await self._report(
                self._context.report_progress('{"state":"running","message":"C++ Lift started"}'),
                "lift child started",
            ):
                await self._stop_child()
                return
            if self._stop_requested.is_set():
                await self._stop_child()

            observation = self._context.observe_child_status(self._child_execution_id)
            async with observation.subscribe() as updates:
                async for update in updates:
                    status = update.value
                    if status is None:
                        if update.kind in ("unavailable", "completed"):
                            await self._fail("child execution status is unavailable")
                            return
                        continue
                    if status.progress is not None:
                        if not await self._report(
                            self._context.report_progress(status.progress),
                            "forward child progress",
                        ):
                            await self._stop_child()
                            return
                    if status.state not in (
                        SkillState.succeeded,
                        SkillState.failed,
                        SkillState.stopped,
                    ):
                        continue
                    if status.state is SkillState.succeeded:
                        if self._stop_requested.is_set():
                            await self._report(self._context.report_stopped(), "report stopped")
                        else:
                            await self._report(
                                self._context.report_succeeded(None), "report success"
                            )
                    elif status.state is SkillState.stopped and self._stop_requested.is_set():
                        await self._report(self._context.report_stopped(), "report stopped")
                    else:
                        detail = f"child state={status.state.name}"
                        if status.failure is not None:
                            detail = status.failure.skill_failure or getattr(
                                status.failure.system_reason, "name", detail
                            )
                        await self._fail(f"C++ Lift did not succeed: {detail}")
                    return
        except asyncio.CancelledError:
            raise
        except Exception as error:
            LOGGER.exception("Python Lift wrapper failed")
            if self._child_execution_id is not None:
                await self._stop_child()
            if not self._stop_requested.is_set():
                await self._fail(str(error))

    async def _stop_child(self) -> None:
        execution_id = self._child_execution_id
        if execution_id is None:
            return
        result = await self._context.stop_child(execution_id)
        if result.error is not None:
            LOGGER.warning(
                "could not stop C++ Lift execution %s: %s",
                execution_id,
                result.error.message,
            )

    async def _fail(self, message: str) -> None:
        failure = json.dumps(
            {"code": FAILURE_CODE, "message": message},
            ensure_ascii=False,
            separators=(",", ":"),
        )
        await self._report(self._context.report_failed(failure), "report failure")


def lift_child_skill_package(
    package_id: str = DEFAULT_PACKAGE_ID,
) -> Result[SkillPackage, SkillPackageFailure]:
    """Build the wrapper package for registration through BehaviorContext."""
    qualified = lift_child_skill_metadata(package_id)
    definition = SkillDefinition(
        metadata=qualified.metadata,
        skill_type=LiftChildSkill,
        factory=LiftChildSkill,
    )
    return SkillPackage.create(package_id, [definition])
