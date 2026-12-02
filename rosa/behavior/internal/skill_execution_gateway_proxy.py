# ts2x-generated: DO NOT EDIT.
from __future__ import annotations
import builtins as _ts2x_builtins
import grpc
import math
import asyncio
from types import TracebackType
from typing import TYPE_CHECKING, AsyncIterator, Optional, Protocol, cast
from google.protobuf.message import Message
from rosa.behavior.grpc import behavior_pb2_grpc
from . import behavior_codec as codec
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
    ObserveChildStatus: grpc.aio.UnaryStreamMultiCallable[Message, Message]
    PauseChild: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ReportCheckpoint: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ReportFailed: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ReportPaused: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ReportProgress: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ReportResumeIntervention: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ReportStopped: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ReportSucceeded: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ResumeChild: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    StartChild: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    StopChild: grpc.aio.UnaryUnaryMultiCallable[Message, Message]

class _ClientState:
    def __init__(self, channel: grpc.aio.Channel, unary_timeout: float | None, max_unary: int) -> None:
        if unary_timeout is not None and (not math.isfinite(unary_timeout) or unary_timeout <= 0):
            raise ValueError('unary_timeout must be finite and positive, or None')
        if type(max_unary) is not int or max_unary <= 0:
            raise ValueError('max_unary must be a positive integer')
        self._max_unary = max_unary
        self._unary_timeout = unary_timeout
        self._stub = cast(_Stub, getattr(behavior_pb2_grpc, "SkillExecutionGatewayStub")(channel))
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


    async def stream_observe_child_status(self, session_id: rosa.behavior.SkillHostSessionId, parent_execution_id: rosa.behavior.SkillExecutionId, child_execution_id: rosa.behavior.SkillExecutionId) -> AsyncIterator[Snapshot[rosa.behavior.SkillStatus, rosa.behavior.ChildSkillObservationError | rosa.behavior.SkillHostSessionError | TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_skill_execution_gateway_observe_child_status_request(session_id, parent_execution_id, child_execution_id)
        call = self._stub.ObserveChildStatus(wire_request)
        last: rosa.behavior.SkillStatus | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_skill_execution_gateway_observe_child_status_notification(response)
                except codec.CodecInvariantError:
                    issue: Issue[rosa.behavior.ChildSkillObservationError | rosa.behavior.SkillHostSessionError | TransportError] = Issue(TransportError.INTERNAL, 0, 'undecodable frame')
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
            issue: Issue[rosa.behavior.ChildSkillObservationError | rosa.behavior.SkillHostSessionError | TransportError] = Issue(_transport(error), _status_code(error), error.details() or '')
            failed: Snapshot[rosa.behavior.SkillStatus, rosa.behavior.ChildSkillObservationError | rosa.behavior.SkillHostSessionError | TransportError] = Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
            yield failed
        finally:
            call.cancel()

class SkillExecutionGatewayProxy:
    """Control-plane gateway through which skill host processes report execution state and schedule
    child skills on behalf of rosa.behavior.SkillContext.
    """
    def __init__(self, state: _ClientState) -> None:
        self.__state = state

    async def clear_resume_intervention(self, session_id: rosa.behavior.SkillHostSessionId, execution_id: rosa.behavior.SkillExecutionId) -> Result[None, rosa.behavior.SkillHostSessionError | rosa.behavior.SkillReportingError | TransportError]:
        """Clears a previously reported resume intervention requirement for a hosted execution.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has terminated.
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not restoring, pausing, or paused.
            rosa.behavior.SkillReportingError.protocol_violation: The skill does not support pausing.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_execution_gateway_clear_resume_intervention_request(session_id, execution_id)
        call = self.__state._stub.ClearResumeIntervention(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_execution_gateway_clear_resume_intervention_response(response)

    def observe_child_status(self, session_id: rosa.behavior.SkillHostSessionId, parent_execution_id: rosa.behavior.SkillExecutionId, child_execution_id: rosa.behavior.SkillExecutionId) -> StateView[rosa.behavior.SkillStatus, rosa.behavior.ChildSkillObservationError | rosa.behavior.SkillHostSessionError | TransportError]:
        """Observes the status of a direct child execution.
        
        Args:
            session_id: Host session identity.
            parent_execution_id: Current parent execution identity.
            child_execution_id: Direct child execution identity.
        
        Returns:
            A live status view for the direct child.
        """
        self.__state._ensure_open()
        handle: StateView[rosa.behavior.SkillStatus, rosa.behavior.ChildSkillObservationError | rosa.behavior.SkillHostSessionError | TransportError] = StateView(lambda: self.__state.stream_observe_child_status(session_id, parent_execution_id, child_execution_id), remote=True)
        return self.__state._scope.track(handle)

    async def pause_child(self, session_id: rosa.behavior.SkillHostSessionId, parent_execution_id: rosa.behavior.SkillExecutionId, child_execution_id: rosa.behavior.SkillExecutionId) -> Result[None, rosa.behavior.ChildSkillSchedulingError | rosa.behavior.SkillHostSessionError | TransportError]:
        """Requests a direct child execution to pause.
        
        Args:
            session_id: Host session identity.
            parent_execution_id: Current parent execution identity.
            child_execution_id: Direct child execution identity.
        
        Raises:
            rosa.behavior.ChildSkillSchedulingError.child_skill_not_found: The child is not directly owned by the parent.
            rosa.behavior.ChildSkillSchedulingError.pause_not_supported: The child does not support pausing.
            rosa.behavior.ChildSkillSchedulingError.invalid_child_skill_execution_state: The child is not running.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_execution_gateway_pause_child_request(session_id, parent_execution_id, child_execution_id)
        call = self.__state._stub.PauseChild(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_execution_gateway_pause_child_response(response)

    async def report_checkpoint(self, session_id: rosa.behavior.SkillHostSessionId, execution_id: rosa.behavior.SkillExecutionId, checkpoint: rosa.behavior.JsonDocument) -> Result[None, rosa.behavior.SkillHostSessionError | rosa.behavior.SkillReportingError | TransportError]:
        """Stores the latest opaque checkpoint reported by a hosted skill.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
            checkpoint: Opaque checkpoint document.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has terminated.
            rosa.behavior.SkillReportingError.protocol_violation: The skill does not support restore.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_execution_gateway_report_checkpoint_request(session_id, execution_id, checkpoint)
        call = self.__state._stub.ReportCheckpoint(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_execution_gateway_report_checkpoint_response(response)

    async def report_failed(self, session_id: rosa.behavior.SkillHostSessionId, execution_id: rosa.behavior.SkillExecutionId, failure: rosa.behavior.JsonDocument) -> Result[None, rosa.behavior.SkillHostSessionError | rosa.behavior.SkillReportingError | TransportError]:
        """Reports skill-declared failure of an execution.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
            failure: Failure document.
        
        Raises:
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: Descendants are still in flight.
            rosa.behavior.SkillReportingError.protocol_violation: The failure document is invalid.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_execution_gateway_report_failed_request(session_id, execution_id, failure)
        call = self.__state._stub.ReportFailed(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_execution_gateway_report_failed_response(response)

    async def report_paused(self, session_id: rosa.behavior.SkillHostSessionId, execution_id: rosa.behavior.SkillExecutionId) -> Result[None, rosa.behavior.SkillHostSessionError | rosa.behavior.SkillReportingError | TransportError]:
        """Reports completion of a pause request.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
        
        Raises:
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not pausing.
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: Descendants have not converged.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_execution_gateway_report_paused_request(session_id, execution_id)
        call = self.__state._stub.ReportPaused(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_execution_gateway_report_paused_response(response)

    async def report_progress(self, session_id: rosa.behavior.SkillHostSessionId, execution_id: rosa.behavior.SkillExecutionId, progress: rosa.behavior.JsonDocument) -> Result[None, rosa.behavior.SkillHostSessionError | rosa.behavior.SkillReportingError | TransportError]:
        """Forwards an intermediate progress report from a hosted skill to the scheduler.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
            progress: Progress document.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has terminated.
            rosa.behavior.SkillReportingError.protocol_violation: The report violates skill metadata or schema.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_execution_gateway_report_progress_request(session_id, execution_id, progress)
        call = self.__state._stub.ReportProgress(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_execution_gateway_report_progress_response(response)

    async def report_resume_intervention(self, session_id: rosa.behavior.SkillHostSessionId, execution_id: rosa.behavior.SkillExecutionId) -> Result[None, rosa.behavior.SkillHostSessionError | rosa.behavior.SkillReportingError | TransportError]:
        """Marks a hosted execution as requiring human intervention before resuming.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has terminated.
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not restoring, pausing, or paused.
            rosa.behavior.SkillReportingError.protocol_violation: The skill does not support pausing.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_execution_gateway_report_resume_intervention_request(session_id, execution_id)
        call = self.__state._stub.ReportResumeIntervention(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_execution_gateway_report_resume_intervention_response(response)

    async def report_stopped(self, session_id: rosa.behavior.SkillHostSessionId, execution_id: rosa.behavior.SkillExecutionId) -> Result[None, rosa.behavior.SkillHostSessionError | rosa.behavior.SkillReportingError | TransportError]:
        """Reports completion of a stop request.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
        
        Raises:
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not stopping.
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: Descendants are still in flight.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_execution_gateway_report_stopped_request(session_id, execution_id)
        call = self.__state._stub.ReportStopped(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_execution_gateway_report_stopped_response(response)

    async def report_succeeded(self, session_id: rosa.behavior.SkillHostSessionId, execution_id: rosa.behavior.SkillExecutionId, result: Optional[rosa.behavior.JsonDocument]) -> Result[None, rosa.behavior.SkillHostSessionError | rosa.behavior.SkillReportingError | TransportError]:
        """Reports successful termination of an execution.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
            result: Optional success result.
        
        Raises:
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution cannot succeed in its current state.
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: Descendants are still in flight.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_execution_gateway_report_succeeded_request(session_id, execution_id, result)
        call = self.__state._stub.ReportSucceeded(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_execution_gateway_report_succeeded_response(response)

    async def resume_child(self, session_id: rosa.behavior.SkillHostSessionId, parent_execution_id: rosa.behavior.SkillExecutionId, child_execution_id: rosa.behavior.SkillExecutionId) -> Result[None, rosa.behavior.ChildSkillSchedulingError | rosa.behavior.SkillHostSessionError | TransportError]:
        """Resumes a direct child execution that is paused.
        
        Args:
            session_id: Host session identity.
            parent_execution_id: Current parent execution identity.
            child_execution_id: Direct child execution identity.
        
        Raises:
            rosa.behavior.ChildSkillSchedulingError.child_skill_not_found: The child is not directly owned by the parent.
            rosa.behavior.ChildSkillSchedulingError.pause_not_supported: The child does not support pausing.
            rosa.behavior.ChildSkillSchedulingError.invalid_child_skill_execution_state: The child is not paused.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_execution_gateway_resume_child_request(session_id, parent_execution_id, child_execution_id)
        call = self.__state._stub.ResumeChild(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_execution_gateway_resume_child_response(response)

    async def start_child(self, session_id: rosa.behavior.SkillHostSessionId, parent_execution_id: rosa.behavior.SkillExecutionId, skill_ref: rosa.behavior.SkillRef, instruction: Optional[rosa.behavior.JsonDocument]) -> Result[rosa.behavior.SkillExecution, rosa.behavior.SkillHostSessionError | rosa.behavior.StartChildSkillError | TransportError]:
        """Starts a direct child execution on behalf of the current skill context.
        
        The gateway derives and enforces the parent relationship from `parentExecutionId`.
        The child is created only after skill availability, call-cycle and instruction checks pass.
        
        Args:
            session_id: Host session identity.
            parent_execution_id: Current parent execution identity.
            skill_ref: Exact child skill version to start.
            instruction: Validated child instruction, or `none` when no instruction is needed.
        
        Returns:
            The created child execution.
        
        Raises:
            rosa.behavior.StartChildSkillError.skill_execution_already_terminated: The parent has terminated.
            rosa.behavior.StartChildSkillError.invalid_parent_skill_execution_state: The parent cannot start children in its current state.
            rosa.behavior.StartChildSkillError.skill_call_cycle_detected: The child would create a call cycle.
            rosa.behavior.StartChildSkillError.skill_not_available: The child skill has no available host.
            rosa.behavior.StartChildSkillError.instruction_validation_failed: The instruction is invalid.
            rosa.behavior.StartChildSkillError.skill_concurrency_conflict: The child skill limit is reached.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_execution_gateway_start_child_request(session_id, parent_execution_id, skill_ref, instruction)
        call = self.__state._stub.StartChild(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_execution_gateway_start_child_response(response)

    async def stop_child(self, session_id: rosa.behavior.SkillHostSessionId, parent_execution_id: rosa.behavior.SkillExecutionId, child_execution_id: rosa.behavior.SkillExecutionId) -> Result[None, rosa.behavior.ChildSkillSchedulingError | rosa.behavior.SkillHostSessionError | TransportError]:
        """Requests a direct child execution and its descendants to stop.
        
        Args:
            session_id: Host session identity.
            parent_execution_id: Current parent execution identity.
            child_execution_id: Direct child execution identity.
        
        Raises:
            rosa.behavior.ChildSkillSchedulingError.child_skill_not_found: The child is not directly owned by the parent.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_execution_gateway_stop_child_request(session_id, parent_execution_id, child_execution_id)
        call = self.__state._stub.StopChild(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_execution_gateway_stop_child_response(response)

class SkillExecutionGatewayClient:
    "Owns this client's RPCs and subscriptions; the caller owns the channel."
    def __init__(self, channel: grpc.aio.Channel, *, unary_timeout: float | None = None, max_unary: int = 256) -> None:
        self._state = _ClientState(channel, unary_timeout, max_unary)
        self.proxy = SkillExecutionGatewayProxy(self._state)

    async def __aenter__(self) -> SkillExecutionGatewayProxy:
        self._state._ensure_open()
        return self.proxy

    async def __aexit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None) -> None:
        await self.close()

    async def close(self) -> None:
        "Cancel this client's RPCs and streams without closing the shared channel."
        await self._state.close()

