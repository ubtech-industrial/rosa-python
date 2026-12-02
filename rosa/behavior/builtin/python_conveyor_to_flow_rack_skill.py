"""Python root Skill for moving a box from a conveyor to a flow rack."""

from __future__ import annotations

import asyncio
import json
import logging
import math
from collections.abc import Awaitable, Callable
from typing import Any

import grpc

from rosa import Result
from rosa.behavior.builtin._async_skill import AsyncSkillLifecycle
from rosa.behavior.runtime.skill_package import (
    SkillDefinition,
    SkillPackage,
    SkillPackageFailure,
)
from rosa.behavior.skill_registration import skill
from rosa.behavior.skill_context import SkillContext
from rosa.behavior.skill_lifecycle import EStopAction, SkillState, SkillStatus
from rosa.behavior.skill_types import (
    JsonDocument,
    QualifiedSkillMetadata,
    SkillMetadata,
    SkillRef,
)
from rosa.behavior.builtin._direct_navigation import (
    MapRepositoryClient,
    RobotMap,
)
# The previous direct chassis navigation implementation is retained below as
# comments for reference. Navigation now runs through the atomic Navigation Skill.
# from rosa.behavior.builtin._direct_navigation import DirectChassisNavigator
# from rosa.hardware.chassis import Chassis

_LOGGER = logging.getLogger(__name__)

DEFAULT_PACKAGE_ID = "com.ubtrobot.behavior.python"
SKILL_ID = "PythonConveyorToFlowRackSkill"
SKILL_VERSION = 1
SKILL_REF = SkillRef(
    package_id=DEFAULT_PACKAGE_ID,
    skill_id=SKILL_ID,
    version=SKILL_VERSION,
)

_ATOMIC_PACKAGE_ID = "com.ubtrobot.atomic"
_PALLETIZING_PACKAGE_ID = "com.ubtrobot.palletizing"
_STOP_TIMEOUT_NS = 10_000_000_000
_PAUSE_TIMEOUT_NS = 10_000_000_000
_INPUT_SCHEMA = r"""{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "mapUuid",
    "safePointName",
    "pickPointName",
    "placePointName",
    "liftHeight",
    "graspSide",
    "boxSizeMm"
  ],
  "properties": {
    "mapUuid": {
      "type": "string",
      "minLength": 1,
      "title": "Map UUID",
      "description": "UUID of the map used for this palletizing task.",
      "default": ""
    },
    "safePointName": {
      "type": "string",
      "minLength": 1,
      "title": "Safe Point",
      "description": "Map marker where the robot is placed before starting the task.",
      "default": "safe"
    },
    "pickPointName": {
      "type": "string",
      "minLength": 1,
      "title": "Pick Point",
      "description": "Map marker where the robot picks up the box.",
      "default": "pick"
    },
    "placePointName": {
      "type": "string",
      "minLength": 1,
      "title": "Place Point",
      "description": "Map marker where the robot places the box.",
      "default": "place"
    },
    "liftHeight": {
      "type": "number",
      "title": "Lift Height",
      "description": "Target lift height in meters before navigation and box handling.",
      "default": -0.43
    },
    "graspSide": {
      "type": "string",
      "enum": ["short", "long"],
      "title": "Grasp Side",
      "description": "Side used to grasp the box: 'short' for the short side or 'long' for the long side.",
      "default": "short"
    },
    "boxSizeMm": {
      "type": "object",
      "additionalProperties": false,
      "required": ["length", "width", "height"],
      "properties": {
        "length": {
          "type": "number",
          "exclusiveMinimum": 0,
          "title": "Length",
          "description": "Box length in millimeters.",
          "default": 400.0
        },
        "width": {
          "type": "number",
          "exclusiveMinimum": 0,
          "title": "Width",
          "description": "Box width in millimeters.",
          "default": 300.0
        },
        "height": {
          "type": "number",
          "exclusiveMinimum": 0,
          "title": "Height",
          "description": "Box height in millimeters.",
          "default": 165.0
        }
      },
      "title": "Box Size",
      "description": "Box dimensions in millimeters.",
      "default": {"length": 400.0, "width": 300.0, "height": 165.0}
    },
    "completionTimeoutMs": {
      "type": "integer",
      "minimum": 1,
      "default": 30000,
      "title": "Completion Timeout",
      "description": "Maximum time allowed for one motion action to complete, in milliseconds."
    }
  },
  "title": "Conveyor to Flow Rack Input",
  "description": "Parameters for moving a box from the conveyor to the flow rack."
}"""

_PROGRESS_SCHEMA = r"""{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["mapUuid", "status", "desc"],
  "properties": {
    "mapUuid": {
      "type": "string",
      "minLength": 1,
      "title": "Map UUID",
      "description": "UUID of the map used by the conveyor-to-flow-rack task."
    },
    "status": {
      "type": "string",
      "title": "Status",
      "description": "Current execution status of the conveyor-to-flow-rack task."
    },
    "desc": {
      "type": "string",
      "minLength": 1,
      "title": "Progress",
      "description": "Current operation being performed by the task."
    }
  },
  "additionalProperties": false,
  "title": "Conveyor to Flow Rack Progress",
  "description": "Progress reported while the conveyor-to-flow-rack task is running."
}"""

_SUCCESS_SCHEMA = r"""{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "additionalProperties": false,
  "title": "Conveyor to Flow Rack Success",
  "description": "Result reported when the conveyor-to-flow-rack task completes successfully."
}"""

_FAILURE_SCHEMA = r"""{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "additionalProperties": false,
  "title": "Conveyor to Flow Rack Failure",
  "description": "Result reported when the conveyor-to-flow-rack task fails."
}"""

_SKILL_TAGS = {"workflow", "palletizing", "conveyor", "flow-rack", "python"}


def python_conveyor_to_flow_rack_failure(error: BaseException) -> str:
    """Return the empty failure result allowed by the matching C++ schema."""
    del error
    return "{}"


def python_conveyor_to_flow_rack_skill_metadata(
    package_id: str = DEFAULT_PACKAGE_ID,
) -> QualifiedSkillMetadata:
    """Return metadata for the Python conveyor-to-flow-rack root Skill."""
    return QualifiedSkillMetadata(
        package_id=package_id,
        metadata=SkillMetadata(
            skill_id=SKILL_ID,
            version=SKILL_VERSION,
            tags=set(_SKILL_TAGS),
            supports_pause=True,
            supports_restore=False,
            maximum_instances=1,
            instruction_schema=_INPUT_SCHEMA,
            progress_schema=_PROGRESS_SCHEMA,
            success_result_schema=_SUCCESS_SCHEMA,
            failure_result_schema=_FAILURE_SCHEMA,
            view_route="ui://com.ubtrobot.tasksandskills/progress",
        ),
    )


@skill(
    SKILL_ID,
    version=SKILL_VERSION,
    tags=_SKILL_TAGS,
    supports_pause=True,
    maximum_instances=1,
    instruction_schema=_INPUT_SCHEMA,
    progress_schema=_PROGRESS_SCHEMA,
    success_result_schema=_SUCCESS_SCHEMA,
    failure_result_schema=_FAILURE_SCHEMA,
    view_route="ui://com.ubtrobot.tasksandskills/progress",
    failure_factory=python_conveyor_to_flow_rack_failure,
)
class PythonConveyorToFlowRackSkill(AsyncSkillLifecycle):
    """Resolve map markers and orchestrate navigation and handling child Skills."""

    def __init__(self, context: SkillContext) -> None:
        super().__init__()
        self._context = context
        self._task: asyncio.Task[None] | None = None
        self._active_child_id: str | None = None
        # Previous direct-navigation state (now unused):
        # self._navigator: DirectChassisNavigator | None = None
        # self._map_origin_set = False
        self._stop_requested = asyncio.Event()
        self._continue_event = asyncio.Event()
        self._continue_event.set()
        self._terminal_lock = asyncio.Lock()
        self._terminal_reported = False
        self._e_stop_paused = False
        self._e_stop_stopped = False
        self._map_uuid: str | None = None

    def on_start(self, instruction: JsonDocument | None) -> None:
        """Start the conveyor-to-flow-rack task."""
        if instruction is None:
            raise ValueError("PythonConveyorToFlowRackSkill instruction is required")
        self._task = self._spawn(lambda: self._run(instruction))

    def on_pause(self) -> int:
        """Pause child execution and return the pause timeout."""
        self._continue_event.clear()
        self._submit(self._pause)
        return _PAUSE_TIMEOUT_NS

    def on_resume(self) -> None:
        """Resume the task after a scheduler pause."""
        self._e_stop_paused = False
        self._continue_event.set()
        self._submit(self._resume_active_child)

    def on_stop(self) -> int:
        """Stop the active child and return the stop timeout."""
        self._stop_requested.set()
        self._continue_event.set()
        self._submit(self._stop_active_child)
        return _STOP_TIMEOUT_NS

    def on_e_stop(self, action: EStopAction) -> None:
        """Apply the scheduler's emergency-stop action to local task state."""
        # The scheduler has already applied this transition, so do not report it again.
        if action is EStopAction.paused:
            self._e_stop_paused = True
            self._continue_event.clear()
        else:
            self._e_stop_stopped = True
            self._stop_requested.set()
            self._continue_event.set()

    async def _run(self, instruction: JsonDocument) -> None:
        try:
            parsed = self._parse_instruction(instruction)
            self._map_uuid = parsed["mapUuid"]
            if not await self._report_progress("正在解析地图并准备任务"):
                await self._fail("could not report task progress")
                return
            prepared = await self._prepare_steps(parsed)

            for step_index, (skill_ref, child_instruction) in enumerate(prepared, start=1):
                description = self._step_description(skill_ref.skill_id)
                if not await self._report_progress(
                    f"{description}（{step_index}/{len(prepared)}）"
                ):
                    await self._fail("could not report task progress")
                    return
                completed = await self._run_child(skill_ref, child_instruction)
                if completed == "stopped":
                    await self._report_stopped()
                    return
                if completed != "succeeded":
                    return

            if self._stop_requested.is_set():
                await self._report_stopped()
            else:
                await self._report_success()
        except asyncio.CancelledError:
            raise
        except Exception as error:
            _LOGGER.exception("Python conveyor-to-flow-rack Skill failed")
            if self._stop_requested.is_set() and self._active_child_id is not None:
                await self._stop_and_wait_active_child()
            if self._stop_requested.is_set():
                if self._active_child_id is None:
                    await self._report_stopped()
            elif not self._e_stop_stopped:
                await self._fail(str(error))

    @staticmethod
    def _parse_instruction(instruction: JsonDocument) -> dict[str, Any]:
        try:
            value = json.loads(instruction)
        except json.JSONDecodeError as error:
            raise ValueError(f"instruction is not valid JSON: {error}") from error
        if not isinstance(value, dict):
            raise ValueError("instruction must be a JSON object")
        allowed = {
            "mapUuid",
            "safePointName",
            "pickPointName",
            "placePointName",
            "liftHeight",
            "graspSide",
            "boxSizeMm",
            "completionTimeoutMs",
        }
        unexpected = value.keys() - allowed
        if unexpected:
            raise ValueError(f"unexpected instruction fields: {sorted(unexpected)}")

        for key in ("mapUuid", "safePointName", "pickPointName", "placePointName"):
            if not isinstance(value.get(key), str) or not value[key]:
                raise ValueError(f"{key} must be a non-empty string")

        lift_height = value.get("liftHeight")
        if not PythonConveyorToFlowRackSkill._is_finite_number(lift_height):
            raise ValueError("liftHeight must be a finite number")

        grasp_side = value.get("graspSide")
        if grasp_side not in ("short", "long"):
            raise ValueError("graspSide must be short or long")

        box_size = value.get("boxSizeMm")
        if not isinstance(box_size, dict):
            raise ValueError("boxSizeMm must be an object")
        unexpected_size = box_size.keys() - {"length", "width", "height"}
        if unexpected_size:
            raise ValueError(f"unexpected boxSizeMm fields: {sorted(unexpected_size)}")
        for key in ("length", "width", "height"):
            if (
                not PythonConveyorToFlowRackSkill._is_finite_number(box_size.get(key))
                or box_size[key] <= 0
            ):
                raise ValueError(f"boxSizeMm.{key} must be a positive finite number")

        timeout = value.get("completionTimeoutMs", 30000)
        if type(timeout) is not int or timeout < 1:
            raise ValueError("completionTimeoutMs must be a positive integer")

        value["completionTimeoutMs"] = timeout
        return value

    @staticmethod
    def _is_finite_number(value: Any) -> bool:
        return (
            not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)
        )

    async def _prepare_steps(self, instruction: dict[str, Any]) -> list[tuple[SkillRef, Any]]:
        # The robot's SLAM MapRepository is exposed on this local gRPC endpoint,
        # but is not currently registered in ROSA Registry. Bypass system-service
        # discovery here and call the same gRPC API directly.
        # service = await self._context.get_system_service(MapRepository)
        channel = grpc.aio.insecure_channel("127.0.0.1:3005")
        try:
            service = MapRepositoryClient(channel, unary_timeout=10.0).proxy
            map_result = await service.find_map_by_uuid(instruction["mapUuid"])
        finally:
            await channel.close(None)
        if map_result.error is not None:
            raise RuntimeError(f"MapRepository request failed: {map_result.error.message}")
        robot_map = map_result.value
        if robot_map is None:
            raise ValueError(f"map not found: {instruction['mapUuid']}")

        safe_pose = self._marker_pose(robot_map, instruction["safePointName"])
        pick_pose = self._marker_pose(robot_map, instruction["pickPointName"])
        place_pose = self._marker_pose(robot_map, instruction["placePointName"])
        _LOGGER.info(
            "resolved route points: safe=%s pick=%s place=%s",
            safe_pose,
            pick_pose,
            place_pose,
        )

        grasp_side = instruction["graspSide"]
        long_side = grasp_side == "long"
        size = instruction["boxSizeMm"]
        length_m = size["length"] / 1000.0
        width_m = size["width"] / 1000.0
        height_m = size["height"] / 1000.0
        motion_size = [width_m, length_m, height_m] if long_side else [length_m, width_m, height_m]
        timeout = instruction["completionTimeoutMs"]

        lift = self._json({"targetHeight": instruction["liftHeight"]})
        prepare = self._json(
            {
                "actionId": (
                    "avatar/clamp_avatar_ready_long_side"
                    if long_side
                    else "avatar/clamp_avatar_ready_short_side"
                ),
                "completionTimeoutMs": timeout,
                "args": {"boxInfo": {"size": motion_size}},
            }
        )
        handling = self._json(
            {
                "handlingMode": ("longSideBilateral" if long_side else "shortSideBilateral"),
                "boxSizeMm": size,
                "completionTimeoutMs": timeout,
            }
        )

        def navigation(pose: dict[str, Any]) -> str:
            return self._json(
                {
                    "operation": "navigateTo",
                    "mapUuid": instruction["mapUuid"],
                    "destination": pose,
                }
            )

        steps: list[tuple[SkillRef, Any]] = [
            (self._atomic_skill("Navigation"), navigation(safe_pose)),
            (self._atomic_skill("Motion"), prepare),
            (self._atomic_skill("Lift"), lift),
            (self._atomic_skill("Navigation"), navigation(pick_pose)),
            (self._palletizing_skill("PickBox"), handling),
            (self._atomic_skill("Navigation"), navigation(place_pose)),
            (self._palletizing_skill("PlaceBox"), handling),
            (self._atomic_skill("Navigation"), navigation(safe_pose)),
        ]
        return steps

    # Previous direct chassis navigation implementation. Kept commented at the
    # user's request; the active flow uses the atomic Navigation Skill instead.
    # async def _navigate_to(self, pose: dict[str, Any]) -> str:
    #     await self._continue_event.wait()
    #     if self._stop_requested.is_set():
    #         return "stopped"
    #     if self._navigator is None:
    #         service = await self._context.get_system_service(Chassis)
    #         if service.error is not None:
    #             raise RuntimeError(
    #                 f"could not get chassis service: {service.error.message}"
    #             )
    #         self._navigator = DirectChassisNavigator(service.value)
    #     position = pose["position"]
    #     yaw = pose["rotation"]
    #     if not self._map_origin_set:
    #         # The task starts with the robot physically placed at its safe marker.
    #         await self._navigator.set_map_origin(position["x"], position["y"], yaw)
    #         self._map_origin_set = True
    #     reached = await self._navigator.go_to(
    #         position["x"],
    #         position["y"],
    #         yaw,
    #         continue_event=self._continue_event,
    #         stop_event=self._stop_requested,
    #     )
    #     return "succeeded" if reached else "stopped"

    async def _pause(self) -> None:
        # The scheduler pauses pausable descendants and stops non-pausable ones
        # before invoking this lifecycle callback.
        await self._report_paused()

    async def _resume_active_child(self) -> None:
        child_id = self._active_child_id
        if child_id is None:
            return
        observation = self._context.observe_child_status(child_id)
        try:
            async with observation.subscribe() as updates:
                update = await anext(updates)
        except Exception:
            _LOGGER.exception("could not inspect child execution %s before resume", child_id)
            return
        status = update.value
        if status is None or status.state != SkillState.paused:
            return
        result = await self._context.resume_child(child_id)
        if result.error is not None:
            _LOGGER.error(
                "could not resume child execution %s: %s",
                child_id,
                result.error.message,
            )

    @staticmethod
    def _marker_pose(robot_map: RobotMap, name: str) -> dict[str, Any]:
        for marker in robot_map.markers:
            if marker.id == name or marker.name == name:
                return {
                    "position": {"x": marker.position.x, "y": marker.position.y},
                    "rotation": marker.rotation,
                }
        raise ValueError(f"map marker not found: {name}")

    async def _run_child(self, skill_ref: SkillRef, instruction: JsonDocument) -> str:
        while True:
            await self._continue_event.wait()
            if self._stop_requested.is_set():
                return "stopped"

            started = await self._context.start_child(skill_ref, instruction)
            if started.error is not None:
                await self._fail(
                    f"could not start child Skill {skill_ref.skill_id}: {started.error.message}"
                )
                return "failed"
            if started.value is None:
                await self._fail(
                    f"could not start child Skill {skill_ref.skill_id}: no execution returned"
                )
                return "failed"
            child_id = started.value.id
            self._active_child_id = child_id
            if self._stop_requested.is_set():
                await self._stop_active_child()

            terminal = await self._wait_for_child(child_id)
            if terminal is None:
                if self._stop_requested.is_set():
                    return "stopped"
                await self._fail(
                    f"child Skill {skill_ref.skill_id} ended without a terminal update"
                )
                return "failed"

            self._active_child_id = None
            if terminal.state == SkillState.succeeded:
                if self._stop_requested.is_set():
                    return "stopped"
                return "succeeded"

            if terminal.state == SkillState.stopped:
                if self._stop_requested.is_set() or self._e_stop_stopped:
                    return "stopped"
                if not self._continue_event.is_set():
                    # A descendant that cannot pause is stopped by the scheduler;
                    # repeat that step after the root resumes.
                    await self._continue_event.wait()
                    if self._stop_requested.is_set():
                        return "stopped"
                    continue
                await self._fail(f"child Skill {skill_ref.skill_id} stopped unexpectedly")
                return "failed"

            detail = self._terminal_detail(terminal)
            await self._fail(f"child Skill {skill_ref.skill_id} failed: {detail}")
            return "failed"

    async def _wait_for_child(self, child_id: str) -> SkillStatus | None:
        observation = self._context.observe_child_status(child_id)
        try:
            async with observation.subscribe() as updates:
                async for update in updates:
                    status = update.value
                    if status is None:
                        if update.kind in ("unavailable", "completed"):
                            return None
                        continue
                    if status.state in (
                        SkillState.succeeded,
                        SkillState.failed,
                        SkillState.stopped,
                    ):
                        return status
        except Exception:
            _LOGGER.exception("could not observe child execution %s", child_id)
        return None

    @staticmethod
    def _terminal_detail(status: SkillStatus) -> str:
        failure = status.failure
        if failure is not None:
            if failure.skill_failure:
                return failure.skill_failure
            if failure.system_reason is not None:
                return failure.system_reason.name
        return f"child state={status.state.name}"

    async def _report_paused(self) -> None:
        await self._report(self._context.report_paused(), "report paused")

    async def _stop_active_child(self) -> None:
        child_id = self._active_child_id
        if child_id is not None:
            result = await self._context.stop_child(child_id)
            if result.error is not None:
                _LOGGER.warning(
                    "could not stop child execution %s: %s",
                    child_id,
                    result.error.message,
                )
        # Navigation is a child Skill; stop_child above owns its stop request.

    async def _stop_and_wait_active_child(self) -> None:
        child_id = self._active_child_id
        if child_id is None:
            return
        await self._stop_active_child()
        try:
            terminal = await asyncio.wait_for(
                self._wait_for_child(child_id), timeout=_STOP_TIMEOUT_NS / 1e9
            )
        except TimeoutError:
            _LOGGER.error("child execution %s did not stop before timeout", child_id)
            return
        if terminal is not None:
            self._active_child_id = None
        else:
            _LOGGER.error("child execution %s has no terminal update", child_id)

    async def _fail(self, message: str) -> None:
        _LOGGER.error("Python conveyor-to-flow-rack Skill failed: %s", message)
        if self._active_child_id is not None:
            await self._stop_and_wait_active_child()
            if self._active_child_id is not None:
                _LOGGER.error("cannot report failure while child remains active")
                return
        await self._report_terminal(
            lambda: self._context.report_failed("{}"), "report declared failure"
        )

    async def _report_success(self) -> None:
        await self._report_terminal(lambda: self._context.report_succeeded("{}"), "report success")

    async def _report_stopped(self) -> None:
        if self._e_stop_stopped:
            return
        await self._report_terminal(self._context.report_stopped, "report stopped")

    async def _report_terminal(self, operation: Callable[[], Awaitable[Any]], label: str) -> None:
        async with self._terminal_lock:
            if self._terminal_reported:
                return
            if await self._report(operation(), label):
                self._terminal_reported = True

    async def _report_progress(self, description: str) -> bool:
        if self._map_uuid is None:
            return False
        return await self._report(
            self._context.report_progress(
                self._json(
                    {
                        "mapUuid": self._map_uuid,
                        "status": "running",
                        "desc": description,
                    }
                )
            ),
            "report progress",
        )

    @staticmethod
    def _step_description(skill_id: str) -> str:
        descriptions = {
            "Navigation": "正在导航",
            "Motion": "正在准备机械臂动作",
            "Lift": "正在调整升降高度",
            "PickBox": "正在取箱",
            "PlaceBox": "正在放箱",
        }
        return descriptions.get(skill_id, f"正在执行 {skill_id}")

    @staticmethod
    def _atomic_skill(skill_id: str) -> SkillRef:
        return SkillRef(
            package_id=_ATOMIC_PACKAGE_ID,
            skill_id=skill_id,
            version=1,
        )

    @staticmethod
    def _palletizing_skill(skill_id: str) -> SkillRef:
        return SkillRef(
            package_id=_PALLETIZING_PACKAGE_ID,
            skill_id=skill_id,
            version=1,
        )

    @staticmethod
    def _json(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def python_conveyor_to_flow_rack_skill_package(
    package_id: str = DEFAULT_PACKAGE_ID,
) -> Result[SkillPackage, SkillPackageFailure]:
    """Build a SkillPackage that can be registered through ``AppContext``."""
    metadata = python_conveyor_to_flow_rack_skill_metadata(package_id).metadata
    definition = SkillDefinition(
        metadata=metadata,
        skill_type=PythonConveyorToFlowRackSkill,
        factory=PythonConveyorToFlowRackSkill,
        failure_factory=python_conveyor_to_flow_rack_failure,
    )
    return SkillPackage.create(package_id, [definition])
