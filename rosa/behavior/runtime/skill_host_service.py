"""Execution-scoped Python SkillHost implementation for C++ Behavior."""

from __future__ import annotations

import asyncio
import inspect
import json
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from rosa import (
    CallError,
    ErrorInfo,
    Faulted,
    Stale,
    StateSink,
    StateView,
)
from rosa.behavior._internal.skill_host_gateway import (
    HostedChildExecutionKey,
    HostedExecutionKey,
    SkillHostCommand,
    SkillHostCommandKind,
    SkillHostGateway,
    SkillHostSessionError,
)
from rosa.behavior.runtime.skill_package import SkillDefinition, SkillPackage
from rosa.behavior.skill_context import SkillContext, SkillReportingError
from rosa.behavior.skill_lifecycle import (
    SkillEStopOutcome,
    SkillExecutionError,
    SkillExecutionState,
    SkillExecutionStatus,
    SkillPauseBoundary,
    SkillResumeReadiness,
    SkillStopMode,
    SkillStopOutcome,
)
from rosa.behavior.skill_types import JsonDocument, SkillExecution, SkillRef
from rosa.remote import TransportError
from rosa.runtime.core import RuntimeFailure
from rosa.runtime.result import Failure, Result

LOGGER = logging.getLogger(__name__)
_TERMINAL_STATES = {
    SkillExecutionState.succeeded,
    SkillExecutionState.failed,
    SkillExecutionState.stopped,
}
_NON_TERMINAL_STATES = (
    SkillExecutionState.starting,
    SkillExecutionState.restoring,
    SkillExecutionState.running,
    SkillExecutionState.pausing,
    SkillExecutionState.paused,
    SkillExecutionState.resuming,
    SkillExecutionState.stopping,
)


@dataclass
class _ExecutionRecord:
    """Local ownership of one execution's Python objects and asynchronous work."""

    execution: SkillExecution
    definition: SkillDefinition
    context: PythonSkillContext
    instance: Any | None = None
    state: SkillExecutionState = SkillExecutionState.starting
    pause_boundary: SkillPauseBoundary | None = None
    stop_mode: SkillStopMode | None = None
    task: asyncio.Task[None] | None = None
    lock: asyncio.Lock | None = None
    terminal_claimed: bool = False
    terminal_inflight: asyncio.Event | None = None
    claimed_from_state: SkillExecutionState = SkillExecutionState.starting
    control_claimed: bool = False
    pause_epoch: int = 0
    pause_report_count: int = 0
    pause_report_inflight: asyncio.Event | None = None
    e_stop_state: SkillExecutionState | None = None
    terminal_state: SkillExecutionState | None = None
    cleanup_requested: bool = False
    cleanup_completed: bool = False
    cleanup_error: str | None = None
    cleanup_task: asyncio.Task[None] | None = None


def _call_error(reason: Any, message: str) -> CallError:
    """Build a declared CallError for a SkillHost or SkillContext response."""
    code = int(reason) if isinstance(reason, int) else int(getattr(reason, "value", 0) or 0)
    return CallError(ErrorInfo(reason=reason, code=code, message=message))


class PythonSkillContext(SkillContext):
    """Binds generated SkillContext calls to one Behavior session/execution."""

    def __init__(
        self,
        execution: SkillExecution,
        session_id: str,
        gateway: SkillHostGateway,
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

    def _execution_key(self) -> HostedExecutionKey:
        return HostedExecutionKey(
            session_id=self._session_id,
            execution_id=self._execution.execution_id,
        )

    def _child_key(self, child_execution_id: str) -> HostedChildExecutionKey:
        return HostedChildExecutionKey(
            session_id=self._session_id,
            parent_execution_id=self._execution.execution_id,
            child_execution_id=child_execution_id,
        )

    def observe_child_status(
        self, child_execution_id: str
    ) -> StateView[SkillExecutionStatus, SkillExecutionError | TransportError]:
        """Observe one direct child through the SkillHostGateway."""

        async def activate(
            sink: StateSink[SkillExecutionStatus, SkillExecutionError | TransportError],
        ) -> None:
            try:
                handle: Any = self._gateway.observe_child_status(
                    self._child_key(child_execution_id)
                )
                if inspect.isawaitable(handle):
                    handle = await handle
            except CallError as error:
                reason: SkillExecutionError | TransportError = (
                    error.reason
                    if isinstance(error.reason, (SkillExecutionError, TransportError))
                    else TransportError.DISCONNECTED
                )
                sink.invalidate(ErrorInfo(reason, error.code, error.message))
                sink.complete()
                return
            if handle is None:
                sink.complete()
                return
            async with handle.subscribe() as subscription:
                async for frame in subscription:
                    if isinstance(frame, Faulted) and isinstance(
                        frame.fault.reason, SkillHostSessionError
                    ):
                        sink.invalidate(
                            ErrorInfo(
                                TransportError.DISCONNECTED,
                                frame.fault.code,
                                frame.fault.message,
                            )
                        )
                        continue
                    if isinstance(frame, Stale) and isinstance(
                        frame.fault.reason, SkillHostSessionError
                    ):
                        sink.publish(
                            Stale(
                                frame.last_value,
                                ErrorInfo(
                                    TransportError.DISCONNECTED,
                                    frame.fault.code,
                                    frame.fault.message,
                                ),
                            )
                        )
                        continue
                    sink.publish(frame)
            sink.complete()

        return StateView.from_source(activate)

    @property
    def execution(self) -> SkillExecution:
        """Return the immutable execution request received from Behavior."""
        return self._execution

    async def report_progress(self, progress: JsonDocument) -> None:
        """Report progress through the C++ Behavior SkillHostGateway."""
        self._owner._ensure_reporting_state(self._execution.execution_id, "report_progress")
        await self._gateway.report_progress(self._execution_key(), progress)

    async def get_system_service(self, interface: type[Any]) -> Result[Any, RuntimeFailure]:
        """Discover a typed C++ or Python service through the ROSA Resolver."""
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

    async def report_paused(self, readiness: SkillResumeReadiness) -> None:
        """Report pause completion with resume readiness and update local state."""
        record, epoch = await self._owner._begin_report_paused(self._execution.execution_id)
        try:
            await self._gateway.report_paused(self._execution_key(), readiness)
            await self._owner._complete_report_paused(
                self._execution.execution_id,
                record,
                epoch,
            )
        finally:
            await self._owner._end_report_paused(record)

    async def require_resume_intervention(self) -> None:
        """Mark this execution as requiring operator intervention before resume."""
        self._owner._ensure_reporting_state(
            self._execution.execution_id,
            "require_resume_intervention",
        )
        await self._gateway.require_resume_intervention(self._execution_key())

    async def clear_resume_intervention(self) -> None:
        """Clear a resume intervention requirement through Behavior."""
        self._owner._ensure_reporting_state(
            self._execution.execution_id,
            "clear_resume_intervention",
        )
        await self._gateway.clear_resume_intervention(self._execution_key())

    async def report_checkpoint(self, checkpoint: JsonDocument) -> None:
        """Report a checkpoint through the current Behavior gateway."""
        self._owner._ensure_reporting_state(self._execution.execution_id, "report_checkpoint")
        await self._gateway.report_checkpoint(self._execution_key(), checkpoint)

    async def report_succeeded(self, result: JsonDocument | None) -> None:
        """Report successful completion through the C++ Behavior Gateway."""
        claimed = await self._owner._claim_terminal(
            self._execution.execution_id,
            report_kind="succeeded",
        )
        try:
            try:
                await self._gateway.report_succeeded(self._execution_key(), result)
            except BaseException:
                await self._owner._release_terminal(claimed)
                raise
            await self._owner._finish(
                self._execution.execution_id,
                SkillExecutionState.succeeded,
                wait_for_control=False,
            )
        finally:
            if claimed.terminal_inflight is not None:
                claimed.terminal_inflight.set()

    async def report_failed(self, failure: JsonDocument) -> None:
        """Report a Skill-declared failure through the C++ Behavior Gateway."""
        claimed = await self._owner._claim_terminal(
            self._execution.execution_id,
            report_kind="failed",
        )
        try:
            try:
                await self._gateway.report_failed(self._execution_key(), failure)
            except BaseException:
                await self._owner._release_terminal(claimed)
                raise
            await self._owner._finish(
                self._execution.execution_id,
                SkillExecutionState.failed,
                wait_for_control=False,
            )
        finally:
            if claimed.terminal_inflight is not None:
                claimed.terminal_inflight.set()

    async def report_stopped(self) -> None:
        """Report stop completion and release this execution's local resources."""
        claimed = await self._owner._claim_terminal(
            self._execution.execution_id,
            report_kind="stopped",
        )
        try:
            try:
                await self._gateway.report_stopped(self._execution_key())
            except BaseException:
                await self._owner._release_terminal(claimed)
                raise
            await self._owner._finish(
                self._execution.execution_id,
                SkillExecutionState.stopped,
                wait_for_control=False,
            )
        finally:
            if claimed.terminal_inflight is not None:
                claimed.terminal_inflight.set()

    async def start_child(
        self, skill_ref: SkillRef, instruction: JsonDocument | None
    ) -> SkillExecution:
        """Request a direct child execution from the C++ scheduler."""
        self._owner._ensure_child_control_state(self._execution.execution_id, "start_child")
        return await self._gateway.start_child(
            self._execution_key(),
            skill_ref,
            instruction,
        )

    async def pause_child(self, child_execution_id: str, boundary: SkillPauseBoundary) -> None:
        """Request a direct child to pause through the Behavior Gateway."""
        self._owner._ensure_child_control_state(self._execution.execution_id, "pause_child")
        await self._gateway.pause_child(self._child_key(child_execution_id), boundary)

    async def resume_child(self, child_execution_id: str) -> None:
        """Request a direct child to resume through the Behavior Gateway."""
        self._owner._ensure_child_control_state(self._execution.execution_id, "resume_child")
        await self._gateway.resume_child(self._child_key(child_execution_id))

    async def stop_child(self, child_execution_id: str, mode: SkillStopMode) -> SkillStopOutcome:
        """Request a direct child and its descendants to stop."""
        self._owner._ensure_child_control_state(self._execution.execution_id, "stop_child")
        return await self._gateway.stop_child(self._child_key(child_execution_id), mode)


class SkillHostService:
    """Hosts a package of Python Skills driven by SkillHostGateway commands.

    This class is a local Factory/execution adapter. Global execution state and
    scheduling remain in the C++ Behavior process.
    """

    def __init__(
        self,
        package: SkillPackage,
        gateway: SkillHostGateway,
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
        self._command_tasks: set[asyncio.Task[None]] = set()
        self._execution_tails: dict[str, asyncio.Task[None]] = {}
        self._accepting = True

    @property
    def active_execution_count(self) -> int:
        """Return the number of currently owned local Skill instances."""
        return len(self._records)

    def set_session(self, session_id: str) -> Result[None, RuntimeFailure]:
        """Bind the Behavior SkillHostGateway session before accepting commands."""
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
        """Reject new Starts while allowing existing executions to finish."""
        self._accepting = False

    def _execution_key(self, execution_id: str) -> HostedExecutionKey:
        return HostedExecutionKey(
            session_id=self._session_id or "",
            execution_id=execution_id,
        )

    def dispatch_command(self, command: SkillHostCommand) -> asyncio.Task[None]:
        """Schedule a downward gateway command serialized per execution ID."""
        execution_id = command.execution_id
        previous = self._execution_tails.get(execution_id)

        async def run_chained() -> None:
            if previous is not None and not previous.done():
                await asyncio.gather(previous, return_exceptions=True)
            await self.handle_command(command)

        task = asyncio.create_task(
            run_chained(),
            name=f"rosa-skill-cmd-{execution_id}-{command.sequence}",
        )
        self._command_tasks.add(task)
        self._execution_tails[execution_id] = task

        def cleanup_task(done_task: asyncio.Task[None]) -> None:
            self._command_tasks.discard(done_task)
            if self._execution_tails.get(execution_id) is done_task:
                self._execution_tails.pop(execution_id, None)
            if not done_task.cancelled():
                error = done_task.exception()
                if error is not None:
                    LOGGER.error(
                        "Unhandled error processing command %s for %s: %r",
                        command.kind.name,
                        execution_id,
                        error,
                    )

        task.add_done_callback(cleanup_task)
        return task

    async def handle_command(self, command: SkillHostCommand) -> None:
        """Execute one downward SkillHostCommand and report ack/hook failure."""
        kind = command.kind
        execution_id = command.execution_id
        if kind is SkillHostCommandKind.start:
            if command.execution is None:
                await self._report_hook_failed(execution_id, "Start command missing execution")
                return
            await self.start_execution(command.execution)
            return
        if kind is SkillHostCommandKind.restore:
            if command.execution is None:
                await self._report_hook_failed(execution_id, "Restore command missing execution")
                return
            await self.restore_execution(command.execution)
            return
        if kind is SkillHostCommandKind.pause:
            if command.pause_boundary is None:
                await self._report_hook_failed(execution_id, "Pause command missing pause_boundary")
                return
            await self.pause_execution(execution_id, command.pause_boundary)
            return
        if kind is SkillHostCommandKind.resume:
            await self.resume_execution(execution_id)
            return
        if kind is SkillHostCommandKind.stop:
            if command.stop_mode is None:
                await self._report_hook_failed(execution_id, "Stop command missing stop_mode")
                return
            await self.stop_execution(execution_id, command.stop_mode)
            return
        if kind is SkillHostCommandKind.e_stop:
            if command.e_stop_outcome is None:
                await self._report_hook_failed(execution_id, "EStop command missing e_stop_outcome")
                return
            await self.notify_e_stop(execution_id, command.e_stop_outcome)
            return
        if kind is SkillHostCommandKind.abort:
            await self.abort_execution(execution_id)
            return
        LOGGER.warning("Ignoring unknown SkillHostCommandKind: %r", kind)

    async def start_execution(self, execution: SkillExecution) -> None:
        """Create a new local instance, invoke on_start, and call ack_start."""
        execution_id = execution.execution_id
        if not self._accepting:
            await self._report_hook_failed(execution_id, "SkillHost is draining")
            return
        if execution.checkpoint is not None:
            await self._report_hook_failed(
                execution_id,
                "execution has a checkpoint and must use Restore",
            )
            return
        definition = self.package.definition_for(execution.skill_ref)
        if definition is None:
            await self._report_hook_failed(
                execution_id,
                f"Skill is not in package: {execution.skill_ref!r}",
            )
            return
        identity = definition.metadata.skill_ref.skill_id
        record_lock = asyncio.Lock()
        await record_lock.acquire()
        record: _ExecutionRecord | None = None
        try:
            async with self._lock:
                if execution_id in self._records:
                    LOGGER.warning("Ignoring duplicate Start command for %s", execution_id)
                    return
                if not self._can_reserve(definition):
                    record_lock.release()
                    await self._report_hook_failed(
                        execution_id,
                        f"max_concurrent_executions reached for {identity!r}",
                    )
                    return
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
                    state=SkillExecutionState.starting,
                    lock=record_lock,
                    control_claimed=True,
                )
                self._records[execution_id] = record
        finally:
            if record is None and record_lock.locked():
                record_lock.release()

        assert record is not None
        try:
            record.instance = await self._invoke(definition.factory, record.context)
            if not isinstance(record.instance, definition.skill_type):
                raise TypeError(
                    f"factory for {definition.skill_type!r} returned {type(record.instance)!r}"
                )
            await self._invoke(record.instance.on_start, execution.instruction)
            if record.terminal_claimed or record.terminal_state is not None:
                if record.cleanup_requested and not record.cleanup_completed:
                    await self._finish(
                        execution_id,
                        record.terminal_state or record.state,
                        lock_held=True,
                    )
                return
            try:
                await self._gateway.ack_start(self._execution_key(execution_id))
            except CallError as error:
                LOGGER.error("SkillHostGateway.ack_start failed for %s: %r", execution_id, error)
                await self._finish(execution_id, SkillExecutionState.failed, lock_held=True)
                return
            async with self._lock:
                if (
                    self._records.get(execution_id) is record
                    and not record.terminal_claimed
                    and record.terminal_state is None
                    and record.e_stop_state is None
                ):
                    record.state = SkillExecutionState.running
                    if callable(getattr(record.instance, "run", None)):
                        record.task = asyncio.create_task(
                            self._run_skill(record),
                            name=f"rosa-skill-{execution_id}",
                        )
        except asyncio.CancelledError:
            await self._finish(execution_id, SkillExecutionState.failed, lock_held=True)
            raise
        except Exception as error:
            LOGGER.exception("Python Skill start failed: %s", execution_id)
            await self._report_hook_failed(execution_id, str(error))
            await self._finish(execution_id, SkillExecutionState.failed, lock_held=True)
        finally:
            await self._end_control(record)

    async def restore_execution(self, execution: SkillExecution) -> None:
        """Restore a checkpointed execution into Paused and call ack_restore."""
        execution_id = execution.execution_id
        if not self._accepting:
            await self._report_hook_failed(execution_id, "SkillHost is draining")
            return
        definition = self.package.definition_for(execution.skill_ref)
        if definition is None:
            await self._report_hook_failed(
                execution_id,
                f"Skill is not in package: {execution.skill_ref!r}",
            )
            return
        if not definition.metadata.supports_restore or execution.checkpoint is None:
            await self._report_hook_failed(
                execution_id,
                "skill does not support restore or execution has no checkpoint",
            )
            return
        identity = definition.metadata.skill_ref.skill_id
        record_lock = asyncio.Lock()
        await record_lock.acquire()
        record: _ExecutionRecord | None = None
        try:
            async with self._lock:
                if execution_id in self._records:
                    LOGGER.warning("Ignoring duplicate Restore command for %s", execution_id)
                    return
                if not self._can_reserve(definition):
                    record_lock.release()
                    await self._report_hook_failed(
                        execution_id,
                        f"max_concurrent_executions reached for {identity!r}",
                    )
                    return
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
                    state=SkillExecutionState.restoring,
                    lock=record_lock,
                    control_claimed=True,
                )
                self._records[execution_id] = record
        finally:
            if record is None and record_lock.locked():
                record_lock.release()

        assert record is not None
        try:
            record.instance = await self._invoke(definition.factory, record.context)
            if not isinstance(record.instance, definition.skill_type):
                raise TypeError(
                    f"factory for {definition.skill_type!r} returned {type(record.instance)!r}"
                )
            readiness = await self._invoke(
                record.instance.on_restore,
                execution.instruction,
                execution.checkpoint,
            )
            if record.terminal_claimed or record.terminal_state is not None:
                if record.cleanup_requested and not record.cleanup_completed:
                    await self._finish(
                        execution_id,
                        record.terminal_state or record.state,
                        lock_held=True,
                    )
                return
            if not isinstance(readiness, SkillResumeReadiness):
                raise TypeError("on_restore must return a SkillResumeReadiness")
            try:
                await self._gateway.ack_restore(self._execution_key(execution_id), readiness)
            except CallError as error:
                LOGGER.error("SkillHostGateway.ack_restore failed for %s: %r", execution_id, error)
                await self._finish(execution_id, SkillExecutionState.failed, lock_held=True)
                return
            async with self._lock:
                if self._records.get(execution_id) is record:
                    record.state = SkillExecutionState.paused
                    record.pause_boundary = None
        except asyncio.CancelledError:
            await self._finish(execution_id, SkillExecutionState.failed, lock_held=True)
            raise
        except Exception as error:
            LOGGER.exception("Python Skill restore failed: %s", execution_id)
            await self._report_hook_failed(execution_id, str(error))
            await self._finish(execution_id, SkillExecutionState.failed, lock_held=True)
        finally:
            await self._end_control(record)

    async def pause_execution(self, execution_id: str, boundary: SkillPauseBoundary) -> None:
        """Invoke on_pause with urgency escalation and WorkUnit advancement."""
        if not isinstance(boundary, SkillPauseBoundary):
            await self._report_hook_failed(execution_id, "invalid pause boundary")
            return
        record = await self._try_begin_control(
            execution_id,
            SkillExecutionState.running,
            SkillExecutionState.pausing,
            SkillExecutionState.paused,
            wait_for_pause_report=(boundary is SkillPauseBoundary.work_unit),
        )
        if record is None:
            return
        instance = record.instance
        assert instance is not None
        try:
            async with self._lock:
                if record.state is SkillExecutionState.pausing:
                    if (
                        record.pause_boundary is not None
                        and boundary.value >= record.pause_boundary.value
                    ):
                        LOGGER.warning(
                            "Ignoring non-escalating Pause(%s) while already Pausing(%s) for %s",
                            boundary.name,
                            record.pause_boundary.name,
                            execution_id,
                        )
                        return
                elif record.state is SkillExecutionState.paused:
                    if (
                        boundary is not SkillPauseBoundary.work_unit
                        or record.e_stop_state is not None
                        or record.pause_boundary is None
                        or record.pause_boundary is SkillPauseBoundary.work_unit
                    ):
                        LOGGER.warning(
                            "Ignoring invalid Pause(%s) while Paused(%s) for %s",
                            boundary.name,
                            record.pause_boundary.name
                            if record.pause_boundary is not None
                            else "none",
                            execution_id,
                        )
                        return
                record.state = SkillExecutionState.pausing
                record.pause_boundary = boundary
                record.pause_epoch += 1
            await self._invoke(instance.on_pause, boundary)
            if record.cleanup_requested and not record.cleanup_completed:
                await self._finish(
                    execution_id,
                    record.terminal_state or record.state,
                    lock_held=True,
                )
        except asyncio.CancelledError:
            await self._finish(execution_id, SkillExecutionState.failed, lock_held=True)
            raise
        except Exception as error:
            LOGGER.exception("Python Skill pause failed: %s", execution_id)
            await self._report_hook_failed(execution_id, str(error))
            await self._finish(execution_id, SkillExecutionState.failed, lock_held=True)
        finally:
            await self._end_control(record)

    async def resume_execution(self, execution_id: str) -> None:
        """Invoke on_resume for a paused execution and call ack_resume."""
        record = await self._try_begin_control(
            execution_id,
            SkillExecutionState.paused,
            wait_for_pause_report=True,
        )
        if record is None:
            return
        instance = record.instance
        assert instance is not None
        try:
            async with self._lock:
                record.e_stop_state = None
                record.pause_boundary = None
                record.state = SkillExecutionState.resuming
                record.pause_epoch += 1
            await self._invoke(instance.on_resume)
            if record.terminal_claimed or record.terminal_state is not None:
                if record.cleanup_requested and not record.cleanup_completed:
                    await self._finish(
                        execution_id,
                        record.terminal_state or record.state,
                        lock_held=True,
                    )
                return
            try:
                await self._gateway.ack_resume(self._execution_key(execution_id))
            except CallError as error:
                LOGGER.error("SkillHostGateway.ack_resume failed for %s: %r", execution_id, error)
                await self._finish(execution_id, SkillExecutionState.failed, lock_held=True)
                return
            async with self._lock:
                if (
                    self._records.get(execution_id) is record
                    and not record.terminal_claimed
                    and record.terminal_state is None
                    and record.e_stop_state is None
                ):
                    record.state = SkillExecutionState.running
                    if record.task is None and callable(getattr(instance, "run", None)):
                        record.task = asyncio.create_task(
                            self._run_skill(record),
                            name=f"rosa-skill-{execution_id}",
                        )
        except asyncio.CancelledError:
            await self._finish(execution_id, SkillExecutionState.failed, lock_held=True)
            raise
        except Exception as error:
            LOGGER.exception("Python Skill resume failed: %s", execution_id)
            await self._report_hook_failed(execution_id, str(error))
            await self._finish(execution_id, SkillExecutionState.failed, lock_held=True)
        finally:
            await self._end_control(record)

    async def stop_execution(self, execution_id: str, mode: SkillStopMode) -> None:
        """Invoke on_stop with mode escalation from Graceful to Immediate."""
        if not isinstance(mode, SkillStopMode):
            await self._report_hook_failed(execution_id, "invalid stop mode")
            return
        record = await self._try_begin_control(
            execution_id,
            *_NON_TERMINAL_STATES,
            SkillExecutionState.failed,
        )
        if record is None:
            return
        instance = record.instance
        assert instance is not None
        try:
            if (
                record.terminal_state is SkillExecutionState.failed
                and record.cleanup_requested
                and not record.cleanup_completed
            ):
                await self._invoke(instance.on_stop, mode)
                await self._finish(
                    execution_id,
                    SkillExecutionState.failed,
                    lock_held=True,
                )
                return
            async with self._lock:
                if (
                    record.state is SkillExecutionState.stopping
                    and record.stop_mode is not None
                    and mode.value >= record.stop_mode.value
                ):
                    LOGGER.warning(
                        "Ignoring non-escalating Stop(%s) while already Stopping(%s) for %s",
                        mode.name,
                        record.stop_mode.name,
                        execution_id,
                    )
                    return
                record.state = SkillExecutionState.stopping
                record.stop_mode = mode
                record.pause_boundary = None
                record.e_stop_state = None
                record.pause_epoch += 1
            await self._invoke(instance.on_stop, mode)
            if record.cleanup_requested and not record.cleanup_completed:
                await self._finish(
                    execution_id,
                    record.terminal_state or record.state,
                    lock_held=True,
                )
        except asyncio.CancelledError:
            await self._finish(execution_id, SkillExecutionState.failed, lock_held=True)
            raise
        except Exception as error:
            LOGGER.exception("Python Skill stop failed: %s", execution_id)
            await self._report_hook_failed(execution_id, str(error))
            await self._finish(execution_id, SkillExecutionState.failed, lock_held=True)
        finally:
            await self._end_control(record)

    async def notify_e_stop(self, execution_id: str, outcome: SkillEStopOutcome) -> None:
        """Invoke on_e_stop after the scheduler transition and call ack_e_stop."""
        if not isinstance(outcome, SkillEStopOutcome):
            await self._report_hook_failed(execution_id, "invalid E-Stop outcome")
            return
        record = await self._try_begin_control(execution_id, *_NON_TERMINAL_STATES)
        if record is None:
            return
        instance = record.instance
        assert instance is not None
        target_state = (
            SkillExecutionState.paused
            if outcome is SkillEStopOutcome.paused
            else SkillExecutionState.stopped
        )
        async with self._lock:
            record.e_stop_state = target_state
            record.state = target_state
            record.pause_boundary = None
            record.stop_mode = None
            record.pause_epoch += 1
        try:
            readiness = await self._invoke(instance.on_e_stop, outcome)
            if record.terminal_claimed or record.terminal_state is not None:
                if record.cleanup_requested and not record.cleanup_completed:
                    await self._finish(
                        execution_id,
                        record.terminal_state or record.state,
                        lock_held=True,
                    )
                return
            if readiness is not None and not isinstance(readiness, SkillResumeReadiness):
                raise TypeError("on_e_stop must return Optional[SkillResumeReadiness]")
            ack_readiness = readiness if outcome is SkillEStopOutcome.paused else None
            try:
                await self._gateway.ack_e_stop(self._execution_key(execution_id), ack_readiness)
            except CallError as error:
                LOGGER.error("SkillHostGateway.ack_e_stop failed for %s: %r", execution_id, error)
                if outcome is SkillEStopOutcome.stopped:
                    await self._finish(execution_id, SkillExecutionState.stopped, lock_held=True)
                return
            if outcome is SkillEStopOutcome.stopped:
                await self._finish(
                    execution_id,
                    SkillExecutionState.stopped,
                    lock_held=True,
                )
        except asyncio.CancelledError:
            raise
        except Exception as error:
            LOGGER.exception("Python Skill E-Stop hook failed: %s", execution_id)
            await self._report_hook_failed(execution_id, str(error))
            if outcome is SkillEStopOutcome.paused:
                await self._finish(execution_id, SkillExecutionState.failed, lock_held=True)
            else:
                await self._finish(execution_id, SkillExecutionState.stopped, lock_held=True)
        finally:
            await self._end_control(record)

    async def abort_execution(self, execution_id: str) -> None:
        """Dispose the hosted execution instance after forced termination (idempotent)."""
        async with self._lock:
            record = self._records.get(execution_id)
            if record is None:
                return
            record.terminal_claimed = True
            if record.terminal_state is None:
                record.terminal_state = SkillExecutionState.stopped
            record.state = record.terminal_state
        await self._finish(
            execution_id,
            record.terminal_state or SkillExecutionState.stopped,
            wait_for_control=True,
        )

    async def abort_all(self) -> None:
        """Abort all local executions and pending commands without contacting the gateway."""
        self.begin_drain()
        for task in tuple(self._command_tasks):
            if not task.done():
                task.cancel()
        if self._command_tasks:
            await asyncio.gather(*tuple(self._command_tasks), return_exceptions=True)
        for execution_id in tuple(self._records.keys()):
            await self.abort_execution(execution_id)
        if self._cleanup_tasks:
            await asyncio.gather(*tuple(self._cleanup_tasks), return_exceptions=True)

    async def close(self, *, cancel_running: bool = False) -> Result[None, RuntimeFailure]:
        """Stop accepting work and release local Skill resources."""
        return await self._close(cancel_running=cancel_running)

    async def _close(self, *, cancel_running: bool = False) -> Result[None, RuntimeFailure]:
        """Stop accepting work and optionally cancel local tasks during shutdown."""
        self.begin_drain()
        if self._command_tasks:
            await asyncio.gather(*tuple(self._command_tasks), return_exceptions=True)
        inflight = [
            record.terminal_inflight
            for record in tuple(self._records.values())
            if record.terminal_inflight is not None and not record.terminal_inflight.is_set()
        ]
        if inflight:
            await asyncio.gather(*(event.wait() for event in inflight), return_exceptions=True)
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
                if self._records.get(record.execution.execution_id) is not record:
                    continue
                try:
                    await self._report_task_cancellation(
                        record,
                        failure_message="Python SkillHost is shutting down",
                    )
                except CallError as error:
                    LOGGER.error(
                        "Behavior rejected shutdown terminal report for %s: %r",
                        record.execution.execution_id,
                        error.failure,
                    )
                except Exception:
                    LOGGER.exception(
                        "failed to report canceled execution %s",
                        record.execution.execution_id,
                    )
        if self._cleanup_tasks:
            await asyncio.gather(*tuple(self._cleanup_tasks), return_exceptions=True)
        for record in tuple(self._records.values()):
            if record.terminal_state is None and record.e_stop_state is None:
                continue
            await self._finish(
                record.execution.execution_id,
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

    async def _report_hook_failed(self, execution_id: str, diagnostic_message: str) -> None:
        try:
            await self._gateway.report_hook_failed(
                self._execution_key(execution_id),
                diagnostic_message,
            )
        except CallError as error:
            LOGGER.error(
                "SkillHostGateway.report_hook_failed failed for %s: %r",
                execution_id,
                error.failure,
            )
        except Exception:
            LOGGER.exception("Failed to send report_hook_failed for %s", execution_id)

    def _can_reserve(self, definition: SkillDefinition) -> bool:
        """Apply the cross-version max_concurrent_executions rule locally."""
        skill_id = definition.metadata.skill_ref.skill_id
        active_records = tuple(
            record
            for record in self._records.values()
            if record.definition.metadata.skill_ref.skill_id == skill_id
        )
        resulting_count = len(active_records) + 1
        limits = [definition.metadata.max_concurrent_executions]
        limits.extend(
            record.definition.metadata.max_concurrent_executions for record in active_records
        )
        return all(resulting_count <= limit for limit in limits)

    async def _try_begin_control(
        self,
        execution_id: str,
        *allowed: SkillExecutionState,
        wait_for_pause_report: bool = False,
    ) -> _ExecutionRecord | None:
        async with self._lock:
            record = self._records.get(execution_id)
            if record is None:
                LOGGER.debug("Ignoring control command for unknown execution %s", execution_id)
                return None
        if record.lock is None:
            return None
        await record.lock.acquire()
        try:
            if wait_for_pause_report:
                while True:
                    async with self._lock:
                        inflight = (
                            record.pause_report_inflight
                            if self._records.get(execution_id) is record
                            else None
                        )
                    if inflight is None or inflight.is_set():
                        break
                    await inflight.wait()
            async with self._lock:
                if self._records.get(execution_id) is not record:
                    record.lock.release()
                    return None
                cleanup_retry = (
                    record.terminal_state is SkillExecutionState.failed
                    and record.cleanup_requested
                    and not record.cleanup_completed
                    and SkillExecutionState.failed in allowed
                )
                if not cleanup_retry and (
                    record.terminal_claimed or record.control_claimed or record.state not in allowed
                ):
                    LOGGER.debug(
                        "Ignoring control command for execution %s in state %s",
                        execution_id,
                        record.state.name,
                    )
                    record.lock.release()
                    return None
                record.control_claimed = True
        except asyncio.CancelledError:
            if record.lock.locked():
                record.lock.release()
            raise
        return record

    @staticmethod
    def _is_terminal_record(record: _ExecutionRecord | None) -> bool:
        return (
            record is None
            or record.terminal_claimed
            or record.terminal_state is not None
            or record.e_stop_state is SkillExecutionState.stopped
        )

    def _ensure_reporting_state(self, execution_id: str, operation: str) -> _ExecutionRecord:
        record = self._records.get(execution_id)
        if self._is_terminal_record(record):
            raise _call_error(
                SkillReportingError.already_terminal,
                f"execution is terminal: {execution_id}",
            )
        assert record is not None
        if not self._is_reporting_state_allowed(record, operation):
            raise _call_error(
                SkillReportingError.invalid_state,
                f"{operation} is not allowed in state {record.state.name}: {execution_id}",
            )
        return record

    @staticmethod
    def _is_reporting_state_allowed(record: _ExecutionRecord, operation: str) -> bool:
        state = record.state
        if operation == "report_progress":
            if record.e_stop_state is not None:
                return False
            if state in (
                SkillExecutionState.starting,
                SkillExecutionState.running,
                SkillExecutionState.resuming,
            ):
                return True
            if state is SkillExecutionState.pausing:
                return record.pause_boundary is not SkillPauseBoundary.immediate
            if state is SkillExecutionState.stopping:
                return record.stop_mode is SkillStopMode.graceful
            return False
        if operation == "report_checkpoint":
            if record.e_stop_state is not None:
                return False
            if state in (
                SkillExecutionState.starting,
                SkillExecutionState.running,
                SkillExecutionState.pausing,
                SkillExecutionState.resuming,
            ):
                return True
            if state is SkillExecutionState.stopping:
                return record.stop_mode is SkillStopMode.graceful
            return False
        if operation == "report_paused":
            return record.e_stop_state is None and state is SkillExecutionState.pausing
        if operation in ("require_resume_intervention", "clear_resume_intervention"):
            return state is SkillExecutionState.paused
        return False

    def _ensure_child_control_state(self, execution_id: str, operation: str) -> _ExecutionRecord:
        record = self._records.get(execution_id)
        if self._is_terminal_record(record):
            raise _call_error(
                SkillExecutionError.already_terminal,
                f"execution is terminal: {execution_id}",
            )
        assert record is not None
        if not self._is_child_control_state_allowed(record, operation):
            raise _call_error(
                SkillExecutionError.invalid_state,
                f"{operation} is not allowed in state {record.state.name}: {execution_id}",
            )
        return record

    @staticmethod
    def _is_child_control_state_allowed(record: _ExecutionRecord, operation: str) -> bool:
        if record.e_stop_state is not None:
            return False
        state = record.state
        if operation == "start_child":
            if state in (
                SkillExecutionState.starting,
                SkillExecutionState.running,
                SkillExecutionState.resuming,
            ):
                return True
            if state is SkillExecutionState.pausing:
                return record.pause_boundary is not SkillPauseBoundary.immediate
            if state is SkillExecutionState.stopping:
                return record.stop_mode is SkillStopMode.graceful
            return False
        if operation == "pause_child":
            if state in (
                SkillExecutionState.starting,
                SkillExecutionState.running,
                SkillExecutionState.resuming,
                SkillExecutionState.pausing,
            ):
                return True
            if state is SkillExecutionState.stopping:
                return record.stop_mode is SkillStopMode.graceful
            return False
        if operation == "resume_child":
            return state in (
                SkillExecutionState.starting,
                SkillExecutionState.running,
                SkillExecutionState.resuming,
            )
        if operation == "stop_child":
            return state in (
                SkillExecutionState.starting,
                SkillExecutionState.running,
                SkillExecutionState.resuming,
                SkillExecutionState.pausing,
                SkillExecutionState.stopping,
            )
        return False

    async def _begin_report_paused(self, execution_id: str) -> tuple[_ExecutionRecord, int]:
        async with self._lock:
            record = self._ensure_reporting_state(execution_id, "report_paused")
            if record.pause_report_inflight is None or record.pause_report_inflight.is_set():
                record.pause_report_inflight = asyncio.Event()
            record.pause_report_count += 1
            return record, record.pause_epoch

    async def _complete_report_paused(
        self,
        execution_id: str,
        record: _ExecutionRecord,
        epoch: int,
    ) -> None:
        async with self._lock:
            if (
                self._records.get(execution_id) is record
                and record.state is SkillExecutionState.pausing
                and record.pause_epoch == epoch
                and not record.terminal_claimed
                and record.terminal_state is None
                and record.e_stop_state is None
            ):
                record.state = SkillExecutionState.paused

    async def _end_report_paused(self, record: _ExecutionRecord) -> None:
        async with self._lock:
            record.pause_report_count = max(0, record.pause_report_count - 1)
            if record.pause_report_count == 0 and record.pause_report_inflight is not None:
                record.pause_report_inflight.set()
                record.pause_report_inflight = None

    async def _claim_terminal(
        self,
        execution_id: str,
        *,
        report_kind: str,
    ) -> _ExecutionRecord:
        """Claim the one terminal report slot before contacting Behavior."""
        async with self._lock:
            record = self._records.get(execution_id)
            if self._is_terminal_record(record):
                raise _call_error(
                    SkillReportingError.already_terminal,
                    f"execution is terminal: {execution_id}",
                )
            assert record is not None
            state = record.state
            if report_kind == "succeeded":
                allowed = record.e_stop_state is None and (
                    state
                    in (
                        SkillExecutionState.starting,
                        SkillExecutionState.running,
                        SkillExecutionState.resuming,
                    )
                    or (
                        state is SkillExecutionState.pausing
                        and record.pause_boundary is not SkillPauseBoundary.immediate
                    )
                    or (
                        state is SkillExecutionState.stopping
                        and record.stop_mode is SkillStopMode.graceful
                    )
                )
            elif report_kind == "failed":
                allowed = state in (
                    SkillExecutionState.starting,
                    SkillExecutionState.restoring,
                    SkillExecutionState.running,
                    SkillExecutionState.pausing,
                    SkillExecutionState.paused,
                    SkillExecutionState.resuming,
                ) or (
                    state is SkillExecutionState.stopping
                    and record.stop_mode is SkillStopMode.graceful
                )
            elif report_kind == "stopped":
                allowed = record.e_stop_state is None and state is SkillExecutionState.stopping
            else:
                allowed = False
            if not allowed:
                raise _call_error(
                    SkillReportingError.invalid_state,
                    f"report_{report_kind} is not allowed in state {state.name}: {execution_id}",
                )
            record.claimed_from_state = record.state
            record.terminal_claimed = True
            record.terminal_inflight = asyncio.Event()
            return record

    async def _end_control(self, record: _ExecutionRecord) -> None:
        """Release the control slot and the per-execution hook lock."""
        async with self._lock:
            if self._records.get(record.execution.execution_id) is record:
                record.control_claimed = False
        if record.lock is not None and record.lock.locked():
            record.lock.release()

    async def _release_terminal(self, record: _ExecutionRecord) -> None:
        """Release a failed terminal report so the caller may retry it."""
        async with self._lock:
            if self._records.get(record.execution.execution_id) is not record:
                return
            if not record.terminal_claimed:
                return
            record.terminal_claimed = False
            record.state = record.claimed_from_state

    async def _finish(
        self,
        execution_id: str,
        state: SkillExecutionState,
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
                    identity = record.definition.metadata.skill_ref.skill_id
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
                    record.execution.execution_id,
                    record.terminal_state or record.state,
                    lock_held=True,
                )
            finally:
                record.lock.release()

    async def _build_failure_document(
        self,
        record: _ExecutionRecord,
        error: BaseException,
        fallback_message: str,
    ) -> str:
        failure_factory = record.definition.failure_factory
        if failure_factory is not None:
            failure_doc = await self._invoke(failure_factory, error)
            if isinstance(failure_doc, str):
                return failure_doc
            LOGGER.error(
                "failure_factory for %s returned %r; using the default failure document",
                record.execution.execution_id,
                type(failure_doc),
            )
        return json.dumps({"code": 1, "message": fallback_message})

    async def _report_task_cancellation(
        self,
        record: _ExecutionRecord,
        *,
        failure_message: str = "Python Skill run task was cancelled",
    ) -> None:
        """Report cancellation as Stopped during stop, otherwise as Failed."""
        async with self._lock:
            if (
                self._records.get(record.execution.execution_id) is not record
                or record.terminal_claimed
                or record.terminal_state is not None
            ):
                return
            if record.e_stop_state is not None:
                return
            stopping = record.state is SkillExecutionState.stopping
        if stopping:
            await record.context.report_stopped()
        else:
            failure_doc = await self._build_failure_document(
                record,
                asyncio.CancelledError(failure_message),
                failure_message,
            )
            await record.context.report_failed(failure_doc)

    async def _run_skill(self, record: _ExecutionRecord) -> None:
        run = getattr(record.instance, "run")
        execution_id = record.execution.execution_id
        try:
            await self._invoke(run)
            if record.e_stop_state is not None:
                record.task = None
                return
            if record.state is SkillExecutionState.stopping:
                try:
                    await record.context.report_stopped()
                except CallError as error:
                    LOGGER.error(
                        "Behavior rejected stop report for %s: %r",
                        execution_id,
                        error.failure,
                    )
        except asyncio.CancelledError:
            if record.e_stop_state is not None:
                record.task = None
            if self._records.get(execution_id) is record:
                try:
                    await self._report_task_cancellation(record)
                except CallError as error:
                    LOGGER.error(
                        "Behavior rejected cancellation report for %s: %r",
                        execution_id,
                        error.failure,
                    )
                except Exception:
                    LOGGER.exception(
                        "could not report canceled Python Skill task %s",
                        execution_id,
                    )
            raise
        except Exception as error:
            if record.e_stop_state is not None:
                record.task = None
                return
            LOGGER.exception("Python Skill task failed: %s", execution_id)
            try:
                failure_doc = await self._build_failure_document(record, error, str(error))
                try:
                    await record.context.report_failed(failure_doc)
                except CallError as report_error:
                    LOGGER.error(
                        "Behavior rejected failure report for %s: %r",
                        execution_id,
                        report_error.failure,
                    )
            except Exception:
                LOGGER.exception(
                    "could not report failed Python Skill task %s",
                    execution_id,
                )

    async def _invoke(self, callback: Any, *args: Any) -> Any:
        if inspect.iscoroutinefunction(callback):
            return await callback(*args)
        value = callback(*args)
        if inspect.isawaitable(value):
            return await value
        return value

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
