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
    NotifyEStop: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    PauseExecution: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    RestoreExecution: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ResumeExecution: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    StartExecution: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    StopExecution: grpc.aio.UnaryUnaryMultiCallable[Message, Message]

class _ClientState:
    def __init__(self, channel: grpc.aio.Channel, unary_timeout: float | None, max_unary: int) -> None:
        if unary_timeout is not None and (not math.isfinite(unary_timeout) or unary_timeout <= 0):
            raise ValueError('unary_timeout must be finite and positive, or None')
        if type(max_unary) is not int or max_unary <= 0:
            raise ValueError('max_unary must be a positive integer')
        self._max_unary = max_unary
        self._unary_timeout = unary_timeout
        self._stub = cast(_Stub, getattr(behavior_pb2_grpc, "SkillHostStub")(channel))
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


class SkillHostProxy:
    """Lifecycle commands sent by the control plane to a skill host process.
    
    The host invokes the matching rosa.behavior.SkillLifecycle hook of the local skill instance and
    returns once the hook returns. Completion of pausing and stopping is reported separately
    through rosa.behavior.internal.skill_execution_gateway.SkillExecutionGateway. An execution stays bound to the host it was assigned to
    and is never migrated.
    """
    def __init__(self, state: _ClientState) -> None:
        self.__state = state

    async def notify_e_stop(self, session_id: rosa.behavior.SkillHostSessionId, execution_id: rosa.behavior.SkillExecutionId, action: rosa.behavior.EStopAction) -> Result[None, rosa.behavior.ControlSkillExecutionError | rosa.behavior.SkillHostSessionError | TransportError]:
        """Notifies an execution of an emergency stop by invoking rosa.behavior.SkillLifecycle.on_e_stop.
        
        Args:
            session_id: Identifier of the host session the command targets.
            execution_id: Identifier of the execution.
            action: Whether the scheduler paused or stopped the execution.
        
        Raises:
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_not_found: The execution is not
                present on this host.
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_control_failed: The E-Stop hook threw.
            rosa.behavior.internal.skill_host.SkillHostSessionError: The session is not valid for the command.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_host_notify_e_stop_request(session_id, execution_id, action)
        call = self.__state._stub.NotifyEStop(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_host_notify_e_stop_response(response)

    async def pause_execution(self, session_id: rosa.behavior.SkillHostSessionId, execution_id: rosa.behavior.SkillExecutionId) -> Result[_ts2x_builtins.int, rosa.behavior.ControlSkillExecutionError | rosa.behavior.SkillHostSessionError | TransportError]:
        """Requests an execution to pause by invoking rosa.behavior.SkillLifecycle.on_pause.
        
        Args:
            session_id: Identifier of the host session the command targets.
            execution_id: Identifier of the execution.
        
        Returns:
            The time the skill needs to complete pausing.
        
        Raises:
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_not_found: The execution is not
                running on this host.
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.invalid_skill_execution_state: The execution is not
                running.
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_control_failed: The pause hook threw.
            rosa.behavior.internal.skill_host.SkillHostSessionError: The session is not valid for the command.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_host_pause_execution_request(session_id, execution_id)
        call = self.__state._stub.PauseExecution(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_host_pause_execution_response(response)

    async def restore_execution(self, session_id: rosa.behavior.SkillHostSessionId, execution: rosa.behavior.SkillExecution) -> Result[None, rosa.behavior.RestoreSkillExecutionError | rosa.behavior.SkillHostSessionError | TransportError]:
        """Restores a pending execution into rosa.behavior.SkillState.paused by invoking
        rosa.behavior.SkillLifecycle.on_restore.
        
        Args:
            session_id: Identifier of the host session the command targets.
            execution: The execution created by the scheduler with a checkpoint.
        
        Raises:
            rosa.behavior.internal.skill_host.SkillHostSessionError: The session is not valid for the command.
            rosa.behavior.internal.skill_host.RestoreSkillExecutionError.skill_not_hosted: The host does not provide the skill.
            rosa.behavior.internal.skill_host.RestoreSkillExecutionError.skill_execution_already_exists: The execution has
                already been started or restored on this host; the hook is not invoked again.
            rosa.behavior.internal.skill_host.RestoreSkillExecutionError.skill_execution_restore_failed: The restore hook threw.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_host_restore_execution_request(session_id, execution)
        call = self.__state._stub.RestoreExecution(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_host_restore_execution_response(response)

    async def resume_execution(self, session_id: rosa.behavior.SkillHostSessionId, execution_id: rosa.behavior.SkillExecutionId) -> Result[None, rosa.behavior.ControlSkillExecutionError | rosa.behavior.SkillHostSessionError | TransportError]:
        """Resumes a paused execution by invoking rosa.behavior.SkillLifecycle.on_resume.
        
        Args:
            session_id: Identifier of the host session the command targets.
            execution_id: Identifier of the execution.
        
        Raises:
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_not_found: The execution is not
                running on this host.
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.invalid_skill_execution_state: The execution is not
                paused.
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_control_failed: The resume hook threw.
            rosa.behavior.internal.skill_host.SkillHostSessionError: The session is not valid for the command.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_host_resume_execution_request(session_id, execution_id)
        call = self.__state._stub.ResumeExecution(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_host_resume_execution_response(response)

    async def start_execution(self, session_id: rosa.behavior.SkillHostSessionId, execution: rosa.behavior.SkillExecution) -> Result[None, rosa.behavior.SkillHostSessionError | rosa.behavior.StartSkillExecutionError | TransportError]:
        """Starts a pending execution by invoking rosa.behavior.SkillLifecycle.on_start.
        
        Args:
            session_id: Identifier of the host session the command targets.
            execution: The execution created by the scheduler.
        
        Raises:
            rosa.behavior.internal.skill_host.SkillHostSessionError: The session is not valid for the command.
            rosa.behavior.internal.skill_host.StartSkillExecutionError.skill_not_hosted: The host does not provide the skill.
            rosa.behavior.internal.skill_host.StartSkillExecutionError.skill_execution_already_exists: The execution has
                already been started on this host; the hook is not invoked again.
            rosa.behavior.internal.skill_host.StartSkillExecutionError.skill_execution_start_failed: The start hook threw.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_host_start_execution_request(session_id, execution)
        call = self.__state._stub.StartExecution(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_host_start_execution_response(response)

    async def stop_execution(self, session_id: rosa.behavior.SkillHostSessionId, execution_id: rosa.behavior.SkillExecutionId) -> Result[_ts2x_builtins.int, rosa.behavior.ControlSkillExecutionError | rosa.behavior.SkillHostSessionError | TransportError]:
        """Requests an execution to stop by invoking rosa.behavior.SkillLifecycle.on_stop.
        
        Idempotent: when the execution is already rosa.behavior.SkillState.stopping on this host, returns
        the remaining stop deadline without invoking rosa.behavior.SkillLifecycle.on_stop again.
        
        Args:
            session_id: Identifier of the host session the command targets.
            execution_id: Identifier of the execution.
        
        Returns:
            The time the skill needs to complete stopping.
        
        Raises:
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_not_found: The execution is not
                active on this host.
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_control_failed: The stop hook threw.
            rosa.behavior.internal.skill_host.SkillHostSessionError: The session is not valid for the command.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_host_stop_execution_request(session_id, execution_id)
        call = self.__state._stub.StopExecution(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_host_stop_execution_response(response)

class SkillHostClient:
    "Owns this client's RPCs and subscriptions; the caller owns the channel."
    def __init__(self, channel: grpc.aio.Channel, *, unary_timeout: float | None = None, max_unary: int = 256) -> None:
        self._state = _ClientState(channel, unary_timeout, max_unary)
        self.proxy = SkillHostProxy(self._state)

    async def __aenter__(self) -> SkillHostProxy:
        self._state._ensure_open()
        return self.proxy

    async def __aexit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None) -> None:
        await self.close()

    async def close(self) -> None:
        "Cancel this client's RPCs and streams without closing the shared channel."
        await self._state.close()

