"""Execution-scoped Python SkillHost implementation for C++ Behavior."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
import inspect
import json
import logging
from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from rosa import Failure, Issue, Result, Snapshot, StateView, TransportError
from rosa.behavior.internal.skill_execution_gateway import SkillExecutionGateway
from rosa.behavior.internal.skill_host import (
    ControlSkillExecutionError,
    RestoreSkillExecutionError,
    SkillHostSessionError,
    StartSkillExecutionError,
)
from rosa.behavior.runtime.skill_package import SkillDefinition, SkillPackage
from rosa.behavior.skill_context import (
    ChildSkillObservationError,
    SkillContext,
    SkillReportingError,
)
from rosa.behavior.skill_lifecycle import EStopAction, SkillState
from rosa.behavior.skill_types import JsonDocument, SkillExecution
from rosa.runtime.core import RuntimeFailure

LOGGER = logging.getLogger(__name__)
_TERMINAL_STATES = {SkillState.succeeded, SkillState.failed, SkillState.stopped}


@dataclass
class _ExecutionRecord:
    """Local ownership of one execution's Python objects and asynchronous work."""

    execution: SkillExecution
    definition: SkillDefinition
    context: PythonSkillContext
    instance: Any | None = None
    state: SkillState = SkillState.pending
    task: asyncio.Task[None] | None = None
    lock: asyncio.Lock | None = None
    terminal_claimed: bool = False
    claimed_from_state: SkillState = SkillState.pending
    control_claimed: bool = False
    e_stop_state: SkillState | None = None
    terminal_state: SkillState | None = None
    cleanup_requested: bool = False
    cleanup_completed: bool = False
    cleanup_error: str | None = None
    cleanup_task: asyncio.Task[None] | None = None


def _failed(reason: Any, message: str) -> Result[Any, Any]:
    """Build a generated ROSA Failure value for a SkillHost response."""
    return Result(error=Failure(reason=reason, code=int(reason), message=message))


class PythonSkillContext(SkillContext):
    """Binds generated SkillContext calls to one Behavior session/execution."""

    def __init__(
        self,
        execution: SkillExecution,
        session_id: str,
        gateway: SkillExecutionGateway,
        owner: SkillHostService,
        service_resolver: Callable[[type[Any]], Awaitable[Any]] | None,
        entity_resolver: Callable[[type[Any], str], Awaitable[Any]] | None,
    ) -> None:
        self._execution = execution
        self._session_id = session_id
        self._gateway = gateway
        self._owner = owner
        self._service_resolver = service_resolver
        self._entity_resolver = entity_resolver

    def observe_child_status(
        self, child_execution_id: str
    ) -> StateView[Any, ChildSkillObservationError | TransportError]:
        """Observes one direct child through the current gateway RPC."""

        async def snapshots() -> AsyncIterator[Snapshot[Any, Any]]:
            handle = self._gateway.observe_child_status(
                self._session_id, self._execution.id, child_execution_id
            )
            if inspect.isawaitable(handle):
                handle = await handle
            if isinstance(handle, Result):
                if handle.error is not None:
                    yield Snapshot(
                        "unavailable",
                        issue=Issue(
                            TransportError.UNAVAILABLE,
                            int(handle.error.code or 0),
                            handle.error.message,
                        ),
                    )
                    return
                handle = handle.value
            if handle is None:
                return
            async with handle.subscribe() as subscription:
                async for frame in subscription:
                    if frame.issue is not None and isinstance(
                        frame.issue.reason, SkillHostSessionError
                    ):
                        yield Snapshot(
                            frame.kind,
                            value=frame.value,
                            issue=Issue(
                                TransportError.UNAVAILABLE,
                                frame.issue.code,
                                frame.issue.message,
                            ),
                        )
                        continue
                    yield frame

        return StateView(snapshots, remote=True)

    @property
    def execution(self) -> SkillExecution:
        """Returns the immutable execution request received from Behavior."""
        return self._execution

    async def report_progress(self, progress: JsonDocument) -> Result[None, Any]:
        """Report progress through the C++ Behavior SkillExecutionGateway."""
        inactive = self._owner._inactive_error(self._execution.id)
        if inactive is not None:
            return inactive
        return await self._gateway.report_progress(self._session_id, self._execution.id, progress)

    async def get_system_service(self, interface: type[Any]) -> Result[Any, RuntimeFailure]:
        """Discovers a typed C++ or Python service through the ROSA Resolver."""
        if self._service_resolver is None:
            return Result(
                error=Failure(
                    RuntimeFailure.UNAVAILABLE,
                    int(RuntimeFailure.UNAVAILABLE),
                    "SkillHost has no ROSA service resolver",
                )
            )
        return await self._service_resolver(interface)

    async def get_system_entity(
        self, entity: type[Any], entity_id: str
    ) -> Result[Any, RuntimeFailure]:
        """Create an entity facade through the owning ROSA Runtime."""
        if self._entity_resolver is None:
            return Result(
                error=Failure(
                    RuntimeFailure.UNAVAILABLE,
                    int(RuntimeFailure.UNAVAILABLE),
                    "SkillHost has no ROSA entity resolver",
                )
            )
        return await self._entity_resolver(entity, entity_id)

    async def report_paused(self) -> Result[None, Any]:
        """Report pause completion and update this Host's local record."""
        inactive = self._owner._inactive_error(self._execution.id)
        if inactive is not None:
            return inactive
        result = await self._gateway.report_paused(self._session_id, self._execution.id)
        if result.error is None:
            await self._owner._set_state(self._execution.id, SkillState.paused)
        return result

    async def report_resume_intervention(self) -> Result[None, Any]:
        """Report a resume intervention through Behavior."""
        inactive = self._owner._inactive_error(self._execution.id)
        if inactive is not None:
            return inactive
        return await self._gateway.report_resume_intervention(self._session_id, self._execution.id)

    async def clear_resume_intervention(self) -> Result[None, Any]:
        """Clear a resume intervention through Behavior."""
        inactive = self._owner._inactive_error(self._execution.id)
        if inactive is not None:
            return inactive
        return await self._gateway.clear_resume_intervention(self._session_id, self._execution.id)

    async def report_checkpoint(self, checkpoint: JsonDocument) -> Result[None, Any]:
        """Report a checkpoint through the current Behavior gateway."""
        inactive = self._owner._inactive_error(self._execution.id)
        if inactive is not None:
            return inactive
        return await self._gateway.report_checkpoint(
            self._session_id, self._execution.id, checkpoint
        )

    async def report_succeeded(self, result: str | None) -> Result[None, Any]:
        """Report successful completion through the C++ Behavior Gateway."""
        claimed = await self._owner._claim_terminal(self._execution.id, wait_for_control=True)
        if isinstance(claimed, Result):
            return claimed
        response = await self._gateway.report_succeeded(
            self._session_id, self._execution.id, result
        )
        if response.error is None:
            await self._owner._finish(
                self._execution.id,
                SkillState.succeeded,
                wait_for_control=False,
            )
        else:
            await self._owner._release_terminal(claimed)
        return response

    async def report_failed(self, failure: JsonDocument) -> Result[None, Any]:
        """Report a Skill-declared failure through the C++ Behavior Gateway."""
        claimed = await self._owner._claim_terminal(
            self._execution.id,
            wait_for_control=True,
            allow_failure_during_control=True,
        )
        if isinstance(claimed, Result):
            return claimed
        response = await self._gateway.report_failed(self._session_id, self._execution.id, failure)
        if response.error is None:
            await self._owner._finish(
                self._execution.id,
                SkillState.failed,
                wait_for_control=False,
            )
        else:
            await self._owner._release_terminal(claimed)
        return response

    async def report_stopped(self) -> Result[None, Any]:
        """Report stop completion and release this execution's local resources."""
        claimed = await self._owner._claim_terminal(self._execution.id, wait_for_control=False)
        if isinstance(claimed, Result):
            return claimed
        response = await self._gateway.report_stopped(self._session_id, self._execution.id)
        if response.error is None:
            await self._owner._finish(
                self._execution.id,
                SkillState.stopped,
                wait_for_control=False,
            )
        else:
            await self._owner._release_terminal(claimed)
        return response

    async def start_child(self, skill_ref: Any, instruction: str | None) -> Any:
        """Request a direct child execution from the C++ scheduler."""
        inactive = self._owner._inactive_error(self._execution.id)
        if inactive is not None:
            return inactive
        return await self._gateway.start_child(
            self._session_id,
            self._execution.id,
            skill_ref,
            instruction,
        )

    async def pause_child(self, child_execution_id: str) -> Any:
        """Request a direct child to pause through the Behavior Gateway."""
        inactive = self._owner._inactive_error(self._execution.id)
        if inactive is not None:
            return inactive
        return await self._gateway.pause_child(
            self._session_id, self._execution.id, child_execution_id
        )

    async def resume_child(self, child_execution_id: str) -> Any:
        """Request a direct child to resume through the Behavior Gateway."""
        inactive = self._owner._inactive_error(self._execution.id)
        if inactive is not None:
            return inactive
        return await self._gateway.resume_child(
            self._session_id, self._execution.id, child_execution_id
        )

    async def stop_child(self, child_execution_id: str) -> Any:
        """Request a direct child and its descendants to stop."""
        inactive = self._owner._inactive_error(self._execution.id)
        if inactive is not None:
            return inactive
        return await self._gateway.stop_child(
            self._session_id, self._execution.id, child_execution_id
        )


class SkillHostService:
    """Hosts a package of Python Skills for the existing C++ Behavior runtime.

    This class is a local Factory/execution adapter. Global execution state and
    scheduling remain in the C++ Behavior process.
    """

    def __init__(
        self,
        package: SkillPackage,
        gateway: SkillExecutionGateway,
        *,
        session_id: str | None = None,
        service_resolver: Callable[[type[Any]], Awaitable[Any]] | None = None,
        entity_resolver: Callable[[type[Any], str], Awaitable[Any]] | None = None,
    ) -> None:
        self.package = package
        self._gateway = gateway
        self._service_resolver = service_resolver
        self._entity_resolver = entity_resolver
        self._session_id = session_id
        self._records: dict[str, _ExecutionRecord] = {}
        self._active: dict[str, int] = {}
        self._lock = asyncio.Lock()
        self._cleanup_tasks: set[asyncio.Task[None]] = set()
        self._accepting = True

    @property
    def active_execution_count(self) -> int:
        """Returns the number of currently owned local Skill instances."""
        return len(self._records)

    def set_session(self, session_id: str) -> Result[None, RuntimeFailure]:
        """Binds the Behavior SkillRegistry session before publishing this Host."""
        if not session_id:
            return Result(
                error=Failure(
                    RuntimeFailure.INVALID_ARGUMENT,
                    int(RuntimeFailure.INVALID_ARGUMENT),
                    "Behavior session ID must not be empty",
                )
            )
        if self._session_id is not None and self._session_id != session_id:
            return Result(
                error=Failure(
                    RuntimeFailure.ALREADY_OPEN,
                    int(RuntimeFailure.ALREADY_OPEN),
                    "SkillHost session is already bound",
                )
            )
        self._session_id = session_id
        return Result()

    def begin_drain(self) -> None:
        """Rejects new Starts while allowing existing executions to finish."""
        self._accepting = False

    async def start_execution(
        self, session_id: str, execution: SkillExecution
    ) -> Result[None, Any]:
        """Create a new local instance and invoke its start hook once."""
        session_error = self._validate_session(session_id)
        if session_error is not None:
            return session_error
        if not self._accepting:
            return _failed(TransportError.UNAVAILABLE, "SkillHost is draining")
        if execution.checkpoint is not None:
            return _failed(
                StartSkillExecutionError.skill_execution_start_failed,
                "execution has a checkpoint and must use RestoreExecution",
            )
        definition = self.package.definition_for(execution.skill_ref)
        if definition is None:
            return _failed(
                StartSkillExecutionError.skill_not_hosted,
                f"Skill is not in package: {execution.skill_ref!r}",
            )
        identity = definition.metadata.skill_id
        async with self._lock:
            if execution.id in self._records:
                return _failed(
                    StartSkillExecutionError.skill_execution_already_exists,
                    f"execution already started: {execution.id}",
                )
            if not self._can_reserve(definition):
                return _failed(
                    StartSkillExecutionError.skill_execution_start_failed,
                    f"maximum_instances reached for {identity!r}",
                )
            self._active[identity] = self._active.get(identity, 0) + 1
            context = PythonSkillContext(
                execution,
                self._session_id or "",
                self._gateway,
                self,
                self._service_resolver,
                self._entity_resolver,
            )
            record = _ExecutionRecord(
                execution=execution,
                definition=definition,
                context=context,
                state=SkillState.pending,
                lock=asyncio.Lock(),
            )
            self._records[execution.id] = record
        try:
            record.instance = await self._invoke(definition.factory, context)
            if not isinstance(record.instance, definition.skill_type):
                await self._finish(execution.id, SkillState.failed)
                return _failed(
                    StartSkillExecutionError.skill_execution_start_failed,
                    f"factory for {definition.skill_type!r} returned {type(record.instance)!r}",
                )
            await self._invoke(record.instance.on_start, execution.instruction)
            async with self._lock:
                if execution.id in self._records:
                    record.state = SkillState.running
                    run = getattr(record.instance, "run", None)
                    if run is not None:
                        record.task = asyncio.create_task(
                            self._run_skill(record),
                            name=f"rosa-skill-{execution.id}",
                        )
            return Result(value=None)
        except asyncio.CancelledError:
            await self._finish(execution.id, SkillState.failed)
            raise
        except Exception as error:
            LOGGER.exception("Python Skill start failed: %s", execution.id)
            await self._finish(execution.id, SkillState.failed)
            return _failed(
                StartSkillExecutionError.skill_execution_start_failed,
                str(error),
            )

    async def restore_execution(
        self, session_id: str, execution: SkillExecution
    ) -> Result[None, Any]:
        """Restores a checkpointed execution into the paused state."""
        session_error = self._validate_session(session_id)
        if session_error is not None:
            return session_error
        if not self._accepting:
            return _failed(
                RestoreSkillExecutionError.skill_execution_restore_failed,
                "SkillHost is draining",
            )
        definition = self.package.definition_for(execution.skill_ref)
        if definition is None:
            return _failed(
                RestoreSkillExecutionError.skill_not_hosted,
                f"Skill is not in package: {execution.skill_ref!r}",
            )
        if not definition.metadata.supports_restore or execution.checkpoint is None:
            return _failed(
                RestoreSkillExecutionError.skill_execution_restore_failed,
                "skill does not support restore or execution has no checkpoint",
            )
        identity = definition.metadata.skill_id
        async with self._lock:
            if execution.id in self._records:
                return _failed(
                    RestoreSkillExecutionError.skill_execution_already_exists,
                    f"execution already exists: {execution.id}",
                )
            if not self._can_reserve(definition):
                return _failed(
                    RestoreSkillExecutionError.skill_execution_restore_failed,
                    f"maximum_instances reached for {identity!r}",
                )
            self._active[identity] = self._active.get(identity, 0) + 1
            context = PythonSkillContext(
                execution,
                self._session_id or "",
                self._gateway,
                self,
                self._service_resolver,
                self._entity_resolver,
            )
            record = _ExecutionRecord(
                execution=execution,
                definition=definition,
                context=context,
                state=SkillState.restoring,
                lock=asyncio.Lock(),
            )
            self._records[execution.id] = record
        try:
            record.instance = await self._invoke(definition.factory, context)
            if not isinstance(record.instance, definition.skill_type):
                raise TypeError(
                    f"factory for {definition.skill_type!r} returned {type(record.instance)!r}"
                )
            await self._invoke(
                record.instance.on_restore,
                execution.instruction,
                execution.checkpoint,
            )
            await self._set_state(execution.id, SkillState.paused)
            return Result(value=None)
        except asyncio.CancelledError:
            await self._finish(execution.id, SkillState.failed)
            raise
        except Exception as error:
            LOGGER.exception("Python Skill restore failed: %s", execution.id)
            await self._finish(execution.id, SkillState.failed)
            return _failed(
                RestoreSkillExecutionError.skill_execution_restore_failed,
                str(error),
            )

    async def pause_execution(self, session_id: str, execution_id: str) -> Result[int, Any]:
        """Invoke the local pause hook and return its nanosecond allowance."""
        invalid = self._validate_session(session_id)
        if invalid is not None:
            return invalid
        record = await self._begin_control(execution_id, SkillState.running)
        if isinstance(record, Result):
            return record
        instance = record.instance
        assert instance is not None
        try:
            await self._set_state(execution_id, SkillState.pausing)
            duration = await self._invoke(instance.on_pause)
            return self._validate_duration(duration, "on_pause")
        except asyncio.CancelledError:
            await self._finish(execution_id, SkillState.failed, lock_held=True)
            raise
        except Exception as error:
            LOGGER.exception("Python Skill pause failed: %s", execution_id)
            await self._finish(execution_id, SkillState.failed, lock_held=True)
            return _failed(
                ControlSkillExecutionError.skill_execution_control_failed,
                str(error),
            )
        finally:
            await self._end_control(record)

    async def resume_execution(self, session_id: str, execution_id: str) -> Result[None, Any]:
        """Invoke the local resume hook for a paused execution."""
        invalid = self._validate_session(session_id)
        if invalid is not None:
            return invalid
        record = await self._begin_control(execution_id, SkillState.paused)
        if isinstance(record, Result):
            return record
        instance = record.instance
        assert instance is not None
        try:
            async with self._lock:
                record.e_stop_state = None
            await self._set_state(execution_id, SkillState.resuming)
            await self._invoke(instance.on_resume)
            await self._set_state(execution_id, SkillState.running)
            if record.task is None and callable(getattr(instance, "run", None)):
                record.task = asyncio.create_task(
                    self._run_skill(record),
                    name=f"rosa-skill-{execution_id}",
                )
            return Result(value=None)
        except asyncio.CancelledError:
            await self._finish(execution_id, SkillState.failed, lock_held=True)
            raise
        except Exception as error:
            LOGGER.exception("Python Skill resume failed: %s", execution_id)
            await self._finish(execution_id, SkillState.failed, lock_held=True)
            return _failed(
                ControlSkillExecutionError.skill_execution_control_failed,
                str(error),
            )
        finally:
            await self._end_control(record)

    async def stop_execution(self, session_id: str, execution_id: str) -> Result[int, Any]:
        """Invoke the local stop hook and return its nanosecond allowance."""
        invalid = self._validate_session(session_id)
        if invalid is not None:
            return invalid
        record = await self._begin_control(
            execution_id,
            SkillState.running,
            SkillState.paused,
            SkillState.failed,
        )
        if isinstance(record, Result):
            return record
        instance = record.instance
        assert instance is not None
        try:
            if (
                record.terminal_state is SkillState.failed
                and record.cleanup_requested
                and not record.cleanup_completed
            ):
                duration = self._validate_duration(await self._invoke(instance.on_stop), "on_stop")
                if duration.error is not None:
                    return duration
                cleaned = await self._finish(
                    execution_id,
                    SkillState.failed,
                    lock_held=True,
                )
                if not cleaned:
                    return _failed(
                        ControlSkillExecutionError.skill_execution_control_failed,
                        record.cleanup_error or "Skill cleanup failed; retry is available",
                    )
                return duration
            await self._set_state(execution_id, SkillState.stopping)
            duration = await self._invoke(instance.on_stop)
            return self._validate_duration(duration, "on_stop")
        except asyncio.CancelledError:
            await self._finish(execution_id, SkillState.failed, lock_held=True)
            raise
        except Exception as error:
            LOGGER.exception("Python Skill stop failed: %s", execution_id)
            await self._finish(execution_id, SkillState.failed, lock_held=True)
            return _failed(
                ControlSkillExecutionError.skill_execution_control_failed,
                str(error),
            )
        finally:
            await self._end_control(record)

    async def notify_e_stop(
        self, session_id: str, execution_id: str, action: EStopAction
    ) -> Result[None, Any]:
        """Invoke the emergency-stop hook after the scheduler transition."""
        invalid = self._validate_session(session_id)
        if invalid is not None:
            return invalid
        if not isinstance(action, EStopAction):
            return _failed(TransportError.INVALID_ARGUMENT, "invalid E-Stop action")
        record = await self._begin_control(
            execution_id,
            SkillState.pending,
            SkillState.restoring,
            SkillState.running,
            SkillState.pausing,
            SkillState.paused,
            SkillState.resuming,
            SkillState.stopping,
        )
        if isinstance(record, Result):
            return record
        instance = record.instance
        assert instance is not None
        target_state = SkillState.paused if action is EStopAction.paused else SkillState.stopped
        async with self._lock:
            record.e_stop_state = target_state
            record.state = target_state
        hook_error: Exception | None = None
        try:
            await self._invoke(instance.on_e_stop, action)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            hook_error = error
            LOGGER.exception("Python Skill E-Stop hook failed: %s", execution_id)
        finally:
            # E-Stop changes execution state but must retain this process-local
            # instance and its blackboard/context for the same execution.
            await self._set_state(execution_id, target_state)
            await self._end_control(record)
        if hook_error is not None:
            return _failed(
                ControlSkillExecutionError.skill_execution_control_failed,
                str(hook_error),
            )
        return Result(value=None)

    async def close(self, *, cancel_running: bool = False) -> Result[None, RuntimeFailure]:
        """Stop accepting work and release local Skill resources."""
        return await self._close(cancel_running=cancel_running)

    async def _close(self, *, cancel_running: bool = False) -> Result[None, RuntimeFailure]:
        """Stop accepting work and optionally cancel local tasks during shutdown."""
        self.begin_drain()
        if cancel_running:
            records = tuple(self._records.values())
            tasks = [record.task for record in records if record.task]
            for record in records:
                if (
                    record.task is not None
                    and not record.terminal_claimed
                    and not record.task.done()
                ):
                    record.task.cancel()
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
            for record in records:
                if self._records.get(record.execution.id) is not record:
                    continue
                try:
                    result = await self._report_task_cancellation(
                        record,
                        failure_message="Python SkillHost is shutting down",
                    )
                    if result is not None and result.error is not None:
                        LOGGER.error(
                            "Behavior rejected shutdown terminal report for %s: %r",
                            record.execution.id,
                            result.error,
                        )
                except Exception:
                    LOGGER.exception(
                        "failed to report canceled execution %s",
                        record.execution.id,
                    )
        if self._cleanup_tasks:
            await asyncio.gather(*tuple(self._cleanup_tasks), return_exceptions=True)
        for record in tuple(self._records.values()):
            if record.terminal_state is None and record.e_stop_state is None:
                continue
            await self._finish(
                record.execution.id,
                record.terminal_state or record.e_stop_state or record.state,
                wait_for_control=True,
            )
        if self._records:
            return Result(
                error=Failure(
                    RuntimeFailure.INTERNAL,
                    int(RuntimeFailure.INTERNAL),
                    f"cannot close SkillHost with {len(self._records)} active executions",
                )
            )
        return Result()

    def _validate_session(self, session_id: str) -> Result[Any, Any] | None:
        if self._session_id is None or session_id != self._session_id:
            return _failed(
                SkillHostSessionError.skill_host_session_not_found,
                "invalid Behavior SkillHost session",
            )
        return None

    def _can_reserve(self, definition: SkillDefinition) -> bool:
        """Apply the current cross-version maximum_instances rule locally."""
        skill_id = definition.metadata.skill_id
        active_records = tuple(
            record
            for record in self._records.values()
            if record.definition.metadata.skill_id == skill_id
        )
        resulting_count = len(active_records) + 1
        limits = [definition.metadata.maximum_instances or 1]
        limits.extend(
            record.definition.metadata.maximum_instances or 1 for record in active_records
        )
        return all(resulting_count <= limit for limit in limits)

    async def _begin_control(
        self, execution_id: str, *allowed: SkillState
    ) -> _ExecutionRecord | Result[Any, Any]:
        async with self._lock:
            record = self._records.get(execution_id)
            if record is None:
                return _failed(
                    ControlSkillExecutionError.skill_execution_not_found,
                    f"execution not found: {execution_id}",
                )
        if record.lock is None:
            return _failed(
                ControlSkillExecutionError.skill_execution_control_failed,
                f"execution has no control lock: {execution_id}",
            )
        await record.lock.acquire()
        try:
            async with self._lock:
                if self._records.get(execution_id) is not record:
                    record.lock.release()
                    return _failed(
                        ControlSkillExecutionError.skill_execution_not_found,
                        f"execution not found: {execution_id}",
                    )
                if record.terminal_claimed or record.control_claimed or record.state not in allowed:
                    record.lock.release()
                    return _failed(
                        ControlSkillExecutionError.invalid_skill_execution_state,
                        f"execution {execution_id} is in {record.state.name}",
                    )
                record.control_claimed = True
        except asyncio.CancelledError:
            if record.lock.locked():
                record.lock.release()
            raise
        return record

    def _inactive_error(self, execution_id: str) -> Result[Any, Any] | None:
        record = self._records.get(execution_id)
        if (
            record is None
            or record.e_stop_state is not None
            or record.terminal_claimed
            or record.terminal_state is not None
        ):
            return _failed(
                SkillReportingError.skill_execution_already_terminated,
                f"execution is terminal: {execution_id}",
            )
        return None

    async def _claim_terminal(
        self,
        execution_id: str,
        *,
        wait_for_control: bool,
        allow_failure_during_control: bool = False,
    ) -> _ExecutionRecord | Result[Any, Any]:
        """Claims the one terminal report slot before contacting Behavior."""
        async with self._lock:
            record = self._records.get(execution_id)
            if record is None or record.terminal_claimed or record.terminal_state is not None:
                return _failed(
                    SkillReportingError.skill_execution_already_terminated,
                    f"execution is terminal: {execution_id}",
                )
            failure_state_during_control = record.state in {
                SkillState.running,
                SkillState.pausing,
                SkillState.paused,
                SkillState.resuming,
                SkillState.stopping,
            }
            if (
                wait_for_control
                and record.control_claimed
                and not (allow_failure_during_control and failure_state_during_control)
            ):
                return _failed(
                    SkillReportingError.skill_execution_already_terminated,
                    f"execution has an in-flight control: {execution_id}",
                )
            record.claimed_from_state = record.state
            record.terminal_claimed = True
            return record

    async def _end_control(self, record: _ExecutionRecord) -> None:
        """Releases the control slot and the per-execution hook lock."""
        async with self._lock:
            if self._records.get(record.execution.id) is record:
                record.control_claimed = False
        if record.lock is not None and record.lock.locked():
            record.lock.release()

    async def _release_terminal(self, record: _ExecutionRecord) -> None:
        """Releases a failed terminal report so the caller may retry it."""
        async with self._lock:
            if self._records.get(record.execution.id) is not record:
                return
            if not record.terminal_claimed:
                return
            record.terminal_claimed = False
            record.state = record.claimed_from_state

    async def _set_state(self, execution_id: str, state: SkillState) -> None:
        async with self._lock:
            record = self._records.get(execution_id)
            if record is not None:
                record.state = state

    async def _finish(
        self,
        execution_id: str,
        state: SkillState,
        *,
        lock_held: bool = False,
        wait_for_control: bool = True,
    ) -> bool:
        """Mark an execution terminal and retain it until local cleanup succeeds."""
        async with self._lock:
            record = self._records.get(execution_id)
            if record is None:
                return True
            record.terminal_state = state
            record.state = state
            record.cleanup_requested = True
        if record.lock is None:
            return False
        if not lock_held and not wait_for_control and record.lock.locked():
            if record.cleanup_task is None or record.cleanup_task.done():
                cleanup = asyncio.create_task(
                    self._close_after_control(record),
                    name=f"rosa-skill-cleanup-{execution_id}",
                )
                record.cleanup_task = cleanup
                self._cleanup_tasks.add(cleanup)

                def clear_cleanup_task(task: asyncio.Task[None]) -> None:
                    self._cleanup_tasks.discard(task)
                    if record.cleanup_task is task:
                        record.cleanup_task = None

                cleanup.add_done_callback(clear_cleanup_task)
            return False
        acquired = False
        if not lock_held:
            await record.lock.acquire()
            acquired = True
        try:
            if record.cleanup_completed:
                return True
            current = asyncio.current_task()
            if record.task is not None and record.task is not current and not record.task.done():
                record.task.cancel()
                await asyncio.gather(record.task, return_exceptions=True)
            try:
                await self._close_instance(record.instance)
            except Exception as error:
                record.cleanup_error = str(error)
                LOGGER.exception("failed to close Skill instance %s", execution_id)
                return False
            async with self._lock:
                if self._records.get(execution_id) is record:
                    self._records.pop(execution_id)
                    identity = record.definition.metadata.skill_id
                    count = self._active.get(identity, 0) - 1
                    if count > 0:
                        self._active[identity] = count
                    else:
                        self._active.pop(identity, None)
                record.cleanup_completed = True
                record.cleanup_error = None
            return True
        finally:
            if acquired:
                record.lock.release()

    async def _close_after_control(self, record: _ExecutionRecord) -> None:
        """Close an instance after an in-flight lifecycle hook releases it."""
        if record.lock is not None:
            await record.lock.acquire()
            try:
                await self._finish(
                    record.execution.id,
                    record.terminal_state or record.state,
                    lock_held=True,
                )
            finally:
                record.lock.release()

    async def _report_task_cancellation(
        self,
        record: _ExecutionRecord,
        *,
        failure_message: str = "Python Skill run task was cancelled",
    ) -> Result[None, Any] | None:
        """Report cancellation as Stopped during stop, otherwise as Failed."""
        async with self._lock:
            if (
                self._records.get(record.execution.id) is not record
                or record.terminal_claimed
                or record.terminal_state is not None
            ):
                return None
            if record.e_stop_state is not None:
                return None
            stopping = record.state is SkillState.stopping
        if stopping:
            return await record.context.report_stopped()
        return await record.context.report_failed(
            json.dumps({"code": 1, "message": failure_message})
        )

    async def _run_skill(self, record: _ExecutionRecord) -> None:
        run = getattr(record.instance, "run")
        try:
            await self._invoke(run)
            if record.e_stop_state is not None:
                record.task = None
                return
            if record.state is SkillState.stopping:
                result = await record.context.report_stopped()
                if result.error is not None:
                    LOGGER.error(
                        "Behavior rejected stop report for %s: %r",
                        record.execution.id,
                        result.error,
                    )
        except asyncio.CancelledError:
            if record.e_stop_state is not None:
                record.task = None
            if self._records.get(record.execution.id) is record:
                try:
                    result = await self._report_task_cancellation(record)
                    if result is not None and result.error is not None:
                        LOGGER.error(
                            "Behavior rejected cancellation report for %s: %r",
                            record.execution.id,
                            result.error,
                        )
                except Exception:
                    LOGGER.exception(
                        "could not report canceled Python Skill task %s",
                        record.execution.id,
                    )
            raise
        except Exception as error:
            if record.e_stop_state is not None:
                record.task = None
                return
            LOGGER.exception("Python Skill task failed: %s", record.execution.id)
            failure_factory = record.definition.failure_factory
            try:
                if failure_factory is not None:
                    failure = await self._invoke(failure_factory, error)
                    if not isinstance(failure, str):
                        LOGGER.error(
                            "failure_factory for %s returned %r; using the "
                            "default failure document",
                            record.execution.id,
                            type(failure),
                        )
                        failure = json.dumps({"code": 1, "message": str(error)})
                else:
                    failure = json.dumps({"code": 1, "message": str(error)})
                result = await record.context.report_failed(failure)
                if result.error is not None:
                    LOGGER.error(
                        "Behavior rejected failure report for %s: %r",
                        record.execution.id,
                        result.error,
                    )
            except Exception:
                LOGGER.exception(
                    "could not report failed Python Skill task %s",
                    record.execution.id,
                )

    async def _invoke(self, callback: Any, *args: Any) -> Any:
        if inspect.iscoroutinefunction(callback):
            return await callback(*args)
        value = callback(*args)
        if inspect.isawaitable(value):
            return await value
        return value

    @staticmethod
    def _validate_duration(value: Any, hook: str) -> Result[int, Any]:
        if type(value) is not int or value < 0:
            return _failed(
                ControlSkillExecutionError.skill_execution_control_failed,
                f"{hook} must return a non-negative nanosecond integer",
            )
        return Result(value=value)

    async def _close_instance(self, instance: Any | None) -> None:
        if instance is None:
            return
        close = getattr(instance, "aclose", None)
        if close is not None:
            await self._invoke(close)
            return
        close = getattr(instance, "close", None)
        if close is not None:
            await self._invoke(close)
