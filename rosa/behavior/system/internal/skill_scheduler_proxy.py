# ts2x-generated: DO NOT EDIT.
from __future__ import annotations
import builtins as _ts2x_builtins
import grpc
import math
import asyncio
from types import TracebackType
from typing import TYPE_CHECKING, AsyncIterator, Optional, Protocol, cast
from google.protobuf.message import Message
from rosa.behavior.system.grpc import system_pb2_grpc
from . import system_codec as codec
from rosa import DateTime, Uptime, Event, EventStream, Failure, Issue, NoIssue, Result, Snapshot, StateView, StreamScope, TransportError

if TYPE_CHECKING:
    import cruzry1.thing_model_sample
    import rosa.behavior
    import rosa.behavior.system
    import rosa.data
    import rosa.geometry
    import rosa.hardware
    import rosa.service

def _transport(error: grpc.aio.AioRpcError) -> TransportError:
    name = getattr(error.code(), 'name', '')
    return TransportError[name] if name in TransportError.__members__ else TransportError.UNKNOWN

def _status_code(error: grpc.aio.AioRpcError) -> int:
    return int(error.code().value[0])

class _Stub(Protocol):
    ClearResumeIntervention: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    GetInFlightSkillExecution: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ListInFlightSkillExecutions: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ObserveSkillStatus: grpc.aio.UnaryStreamMultiCallable[Message, Message]
    PauseSkill: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    QueryResumeInterventionRequired: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    RestoreSkill: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ResumeSkill: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    StartSkill: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    StopSkill: grpc.aio.UnaryUnaryMultiCallable[Message, Message]

class _ClientState:
    def __init__(self, channel: grpc.aio.Channel, unary_timeout: float | None, max_unary: int) -> None:
        if unary_timeout is not None and (not math.isfinite(unary_timeout) or unary_timeout <= 0):
            raise ValueError('unary_timeout must be finite and positive, or None')
        if type(max_unary) is not int or max_unary <= 0:
            raise ValueError('max_unary must be a positive integer')
        self._max_unary = max_unary
        self._unary_timeout = unary_timeout
        self._stub = cast(_Stub, getattr(system_pb2_grpc, "SkillSchedulerStub")(channel))
        self._handles: dict[str, object] = {}
        self._scope = StreamScope()
        self._calls: set[grpc.aio.UnaryUnaryCall[Message, Message]] = set()
        self._closed = False

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError('client is closed')

    async def close(self) -> None:
        self._closed = True
        calls = tuple(self._calls)
        for call in calls:
            call.cancel()
        if calls:
            await asyncio.gather(*calls, return_exceptions=True)
        self._calls.clear()
        await self._scope.aclose()


    async def stream_observe_skill_status(self, execution_id: rosa.behavior.SkillExecutionId) -> AsyncIterator[Snapshot[rosa.behavior.SkillStatus, rosa.behavior.system.SkillObservationError | TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_skill_scheduler_observe_skill_status_request(execution_id)
        call = self._stub.ObserveSkillStatus(wire_request)
        last: rosa.behavior.SkillStatus | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_skill_scheduler_observe_skill_status_notification(response)
                except codec.CodecInvariantError:
                    issue: Issue[rosa.behavior.system.SkillObservationError | TransportError] = Issue(TransportError.INTERNAL, 0, 'undecodable frame')
                    yield Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
                    continue
                if frame.kind == 'value':
                    delivered = True
                if frame.kind in ('current', 'stale'):
                    last = frame.value
                    has_last = True
                elif frame.kind == 'unavailable':
                    last = None
                    has_last = False
                yield frame
        except grpc.aio.AioRpcError as error:
            issue: Issue[rosa.behavior.system.SkillObservationError | TransportError] = Issue(_transport(error), _status_code(error), error.details() or '')
            failed: Snapshot[rosa.behavior.SkillStatus, rosa.behavior.system.SkillObservationError | TransportError] = Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
            yield failed
        finally:
            call.cancel()

class SkillSchedulerProxy:
    """The robot-wide scheduler through which the system directly starts, restores and controls skills.
    
    The scheduler owns every execution state and is the only creator of executions. Lifecycle
    operations propagate to all descendants:
    - Stopping is recursive across all descendants.
    - Pausing cascades down the execution tree: descendants whose ancestor chain supports pausing
      are requested to pause, and any descendant that does not support pausing (along with its
      subtree) is stopped.
    - Resuming a paused execution resumes only when explicitly requested; child skills are resumed
      by their parent skill as part of its own orchestration.
    - A system failure of an execution recursively stops its in-flight descendants.
    """
    def __init__(self, state: _ClientState) -> None:
        self.__state = state

    async def clear_resume_intervention(self, execution_id: rosa.behavior.SkillExecutionId) -> Result[None, rosa.behavior.system.SkillSchedulingError | TransportError]:
        """Clears resume intervention requirements across a paused execution and all its in-flight
        descendants after the operator confirms manual intervention has been completed.
        
        Lifting this scheduler gate relies on caller confirmation and does not independently verify
        physical safety. Keeps the execution in rosa.behavior.SkillState.paused; callers subsequently
        invoke rosa.behavior.system.SkillScheduler.resume_skill to resume execution. Idempotent when no
        intervention is currently required.
        
        Args:
            execution_id: Identifier of the paused execution.
        
        Raises:
            rosa.behavior.system.SkillSchedulingError.skill_execution_not_found: The execution is not in flight.
            rosa.behavior.system.SkillSchedulingError.pause_not_supported: The skill does not support pausing.
            rosa.behavior.system.SkillSchedulingError.invalid_skill_execution_state: The execution is not paused.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_scheduler_clear_resume_intervention_request(execution_id)
        call = self.__state._stub.ClearResumeIntervention(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_scheduler_clear_resume_intervention_response(response)

    async def get_in_flight_skill_execution(self, execution_id: rosa.behavior.SkillExecutionId) -> Result[Optional[rosa.behavior.SkillExecution], TransportError]:
        """Gets an in-flight execution.
        
        Args:
            execution_id: Identifier of the execution.
        
        Returns:
            The execution, or `none` when it is unknown or has terminated.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_scheduler_get_in_flight_skill_execution_request(execution_id)
        call = self.__state._stub.GetInFlightSkillExecution(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_scheduler_get_in_flight_skill_execution_response(response)

    async def list_in_flight_skill_executions(self) -> Result[_ts2x_builtins.list[rosa.behavior.SkillExecution], TransportError]:
        """Lists all currently in-flight skill executions (including root and descendant executions).
        
        Results are ordered by rosa.behavior.SkillExecution.started_at ascending. Callers can reconstruct the
        execution tree via rosa.behavior.SkillExecution.id and rosa.behavior.SkillExecution.starter.
        
        Returns:
            All in-flight executions.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_scheduler_list_in_flight_skill_executions_request()
        call = self.__state._stub.ListInFlightSkillExecutions(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_scheduler_list_in_flight_skill_executions_response(response)

    def observe_skill_status(self, execution_id: rosa.behavior.SkillExecutionId) -> StateView[rosa.behavior.SkillStatus, rosa.behavior.system.SkillObservationError | TransportError]:
        """Observes the status of a skill execution.
        
        Keeps the terminal status after the execution ends.
        
        Args:
            execution_id: Identifier of the execution.
        
        Returns:
            The status view of the execution.
        """
        self.__state._ensure_open()
        handle: StateView[rosa.behavior.SkillStatus, rosa.behavior.system.SkillObservationError | TransportError] = StateView(lambda: self.__state.stream_observe_skill_status(execution_id), remote=True)
        return self.__state._scope.track(handle)

    async def pause_skill(self, execution_id: rosa.behavior.SkillExecutionId) -> Result[None, rosa.behavior.system.SkillSchedulingError | TransportError]:
        """Requests an execution and its descendants to pause.
        
        Args:
            execution_id: Identifier of the execution.
        
        Raises:
            rosa.behavior.system.SkillSchedulingError.skill_execution_not_found: The execution is not in flight.
            rosa.behavior.system.SkillSchedulingError.pause_not_supported: The skill does not support pausing.
            rosa.behavior.system.SkillSchedulingError.invalid_skill_execution_state: The execution is not
                running.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_scheduler_pause_skill_request(execution_id)
        call = self.__state._stub.PauseSkill(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_scheduler_pause_skill_response(response)

    async def query_resume_intervention_required(self, execution_id: rosa.behavior.SkillExecutionId) -> Result[_ts2x_builtins.bool, rosa.behavior.system.SkillObservationError | TransportError]:
        """Queries whether an execution or any of its in-flight descendants currently requires human
        intervention before resuming.
        
        Returns `false` once the execution has terminated.
        
        Args:
            execution_id: Identifier of the execution.
        
        Returns:
            `true` when this execution or any in-flight descendant has an active resume
            intervention requirement; `false` otherwise.
        
        Raises:
            rosa.behavior.system.SkillObservationError.skill_execution_not_found: The execution identifier is
                unknown.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_scheduler_query_resume_intervention_required_request(execution_id)
        call = self.__state._stub.QueryResumeInterventionRequired(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_scheduler_query_resume_intervention_required_response(response)

    async def restore_skill(self, skill_ref: rosa.behavior.SkillRef, instruction: Optional[rosa.behavior.JsonDocument], checkpoint: rosa.behavior.JsonDocument) -> Result[rosa.behavior.SkillExecution, rosa.behavior.system.RestoreSkillError | TransportError]:
        """Restores a root execution of a skill from a checkpoint into rosa.behavior.SkillState.paused.
        
        The execution is created as pending with `system` as its starter and snapshots of the
        instruction and checkpoint, and becomes rosa.behavior.SkillState.paused after
        rosa.behavior.SkillLifecycle.on_restore returns. Call rosa.behavior.system.SkillScheduler.resume_skill to transition
        the restored execution to rosa.behavior.SkillState.running.
        
        Args:
            skill_ref: The exact skill version to restore.
            instruction: The initial instruction; ignored when the skill declares no instruction schema.
            checkpoint: The checkpoint from which to restore the execution.
        
        Returns:
            The created root execution.
        
        Raises:
            rosa.behavior.system.RestoreSkillError.skill_not_available: The skill is not registered or has no
                available host.
            rosa.behavior.system.RestoreSkillError.restore_not_supported: The skill does not declare
                rosa.behavior.SkillMetadata.supports_restore.
            rosa.behavior.system.RestoreSkillError.instruction_validation_failed: The instruction is missing or
                does not conform to the instruction schema.
            rosa.behavior.system.RestoreSkillError.skill_concurrency_conflict: The skill has reached its
                cross-version in-flight execution limit.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_scheduler_restore_skill_request(skill_ref, instruction, checkpoint)
        call = self.__state._stub.RestoreSkill(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_scheduler_restore_skill_response(response)

    async def resume_skill(self, execution_id: rosa.behavior.SkillExecutionId) -> Result[None, rosa.behavior.system.SkillSchedulingError | TransportError]:
        """Requests a paused execution to resume.
        
        Fails with rosa.behavior.system.SkillSchedulingError.resume_intervention_required when this execution or any
        of its in-flight descendants requires human intervention before resuming. Clear the
        requirement first via rosa.behavior.system.SkillScheduler.clear_resume_intervention.
        
        Args:
            execution_id: Identifier of the execution.
        
        Raises:
            rosa.behavior.system.SkillSchedulingError.skill_execution_not_found: The execution is not in flight.
            rosa.behavior.system.SkillSchedulingError.pause_not_supported: The skill does not support pausing.
            rosa.behavior.system.SkillSchedulingError.invalid_skill_execution_state: The execution is not paused.
            rosa.behavior.system.SkillSchedulingError.resume_intervention_required: Human intervention is required
                before resuming this execution tree.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_scheduler_resume_skill_request(execution_id)
        call = self.__state._stub.ResumeSkill(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_scheduler_resume_skill_response(response)

    async def start_skill(self, skill_ref: rosa.behavior.SkillRef, instruction: Optional[rosa.behavior.JsonDocument]) -> Result[rosa.behavior.SkillExecution, rosa.behavior.system.StartSkillError | TransportError]:
        """Starts a root execution of a skill.
        
        The execution is created as pending with `system` as its starter, a snapshot of the
        instruction and `none` as its checkpoint, and becomes running after
        rosa.behavior.SkillLifecycle.on_start returns. In-flight executions are counted across all versions
        of the same `(packageId, skillId)` against rosa.behavior.SkillMetadata.maximum_instances.
        
        Args:
            skill_ref: The exact skill version to start.
            instruction: The instruction; ignored when the skill declares no instruction schema.
        
        Returns:
            The created root execution.
        
        Raises:
            rosa.behavior.system.StartSkillError.skill_not_available: The skill is not registered or has no
                available host.
            rosa.behavior.system.StartSkillError.instruction_validation_failed: The instruction is missing or
                does not conform to the instruction schema.
            rosa.behavior.system.StartSkillError.skill_concurrency_conflict: The skill has reached its
                cross-version in-flight execution limit.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_scheduler_start_skill_request(skill_ref, instruction)
        call = self.__state._stub.StartSkill(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_scheduler_start_skill_response(response)

    async def stop_skill(self, execution_id: rosa.behavior.SkillExecutionId) -> Result[None, rosa.behavior.system.SkillSchedulingError | TransportError]:
        """Requests an execution and all its descendants to stop.
        
        Stopping preempts every non-terminal state. Idempotent: returns `ok` when the execution is
        already rosa.behavior.SkillState.stopping or has already reached a terminal state.
        
        Args:
            execution_id: Identifier of the execution.
        
        Raises:
            rosa.behavior.system.SkillSchedulingError.skill_execution_not_found: The execution identifier is
                unknown.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_scheduler_stop_skill_request(execution_id)
        call = self.__state._stub.StopSkill(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_scheduler_stop_skill_response(response)

class SkillSchedulerClient:
    "Owns this client's RPCs and subscriptions; the caller owns the channel."
    def __init__(self, channel: grpc.aio.Channel, *, unary_timeout: float | None = None, max_unary: int = 256) -> None:
        self._state = _ClientState(channel, unary_timeout, max_unary)
        self.proxy = SkillSchedulerProxy(self._state)

    async def __aenter__(self) -> SkillSchedulerProxy:
        self._state._ensure_open()
        return self.proxy

    async def __aexit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None) -> None:
        await self.close()

    async def close(self) -> None:
        "Cancel this client's RPCs and streams without closing the shared channel."
        await self._state.close()

