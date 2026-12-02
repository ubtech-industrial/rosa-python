# ts2x-generated: DO NOT EDIT.
from __future__ import annotations
import builtins as _ts2x_builtins
import grpc
import math
import asyncio
from types import TracebackType
from typing import TYPE_CHECKING, AsyncIterator, Optional, Protocol, cast
from google.protobuf.message import Message
from rosa.hardware.grpc import hardware_pb2_grpc
from . import hardware_codec as codec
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
    Disable: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    Enable: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    GetJointIds: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ObserveStates: grpc.aio.UnaryStreamMultiCallable[Message, Message]
    ObserveStatuses: grpc.aio.UnaryStreamMultiCallable[Message, Message]
    SetTargets: grpc.aio.UnaryUnaryMultiCallable[Message, Message]

class _ClientState:
    def __init__(self, channel: grpc.aio.Channel, unary_timeout: float | None, max_unary: int) -> None:
        if unary_timeout is not None and (not math.isfinite(unary_timeout) or unary_timeout <= 0):
            raise ValueError('unary_timeout must be finite and positive, or None')
        if type(max_unary) is not int or max_unary <= 0:
            raise ValueError('max_unary must be a positive integer')
        self._max_unary = max_unary
        self._unary_timeout = unary_timeout
        self._stub = cast(_Stub, getattr(hardware_pb2_grpc, "JointControlServiceStub")(channel))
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


    async def stream_observe_states(self, joint_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> AsyncIterator[Snapshot[rosa.hardware.JointStateGroup, TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_joint_control_service_observe_states_request(joint_ids)
        call = self._stub.ObserveStates(wire_request)
        last: rosa.hardware.JointStateGroup | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_joint_control_service_observe_states_notification(response)
                except codec.CodecInvariantError:
                    issue: Issue[TransportError] = Issue(TransportError.INTERNAL, 0, 'undecodable frame')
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
            issue: Issue[TransportError] = Issue(_transport(error), _status_code(error), error.details() or '')
            failed: Snapshot[rosa.hardware.JointStateGroup, TransportError] = Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
            yield failed
        finally:
            call.cancel()

    async def stream_observe_statuses(self, joint_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> AsyncIterator[Snapshot[rosa.hardware.JointStatusGroup, TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_joint_control_service_observe_statuses_request(joint_ids)
        call = self._stub.ObserveStatuses(wire_request)
        last: rosa.hardware.JointStatusGroup | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_joint_control_service_observe_statuses_notification(response)
                except codec.CodecInvariantError:
                    issue: Issue[TransportError] = Issue(TransportError.INTERNAL, 0, 'undecodable frame')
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
            issue: Issue[TransportError] = Issue(_transport(error), _status_code(error), error.details() or '')
            failed: Snapshot[rosa.hardware.JointStatusGroup, TransportError] = Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
            yield failed
        finally:
            call.cancel()

class JointControlServiceProxy:
    """Remote control of arbitrary joints of the robot.
    
    Each operation behaves as the rosa.hardware.JointGroupController method of the same name for
    the given joints. Unknown joints fail enabling and commanding with `JointNotFound`, are ignored
    by disabling, and make observations unavailable.
    """
    def __init__(self, state: _ClientState) -> None:
        self.__state = state

    async def disable(self, joint_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> Result[None, TransportError]:
        """Cuts joint drive output; see rosa.hardware.JointGroupController.disable.
        
        Args:
            joint_ids: Identifiers of the joints; an empty list has no effect.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_joint_control_service_disable_request(joint_ids)
        call = self.__state._stub.Disable(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_joint_control_service_disable_response(response)

    async def enable(self, joint_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> Result[None, rosa.hardware.EnableJointError | TransportError]:
        """Powers joint drives atomically; see rosa.hardware.JointGroupController.enable.
        
        Args:
            joint_ids: Identifiers of the joints; an empty list has no effect.
        
        Raises:
            rosa.hardware.EnableJointError.joint_not_found: A joint does not exist.
            rosa.hardware.EnableJointError.e_stopped: An emergency stop is engaged on a joint.
            rosa.hardware.EnableJointError.faulted: A joint drive is faulted.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_joint_control_service_enable_request(joint_ids)
        call = self.__state._stub.Enable(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_joint_control_service_enable_response(response)

    async def get_joint_ids(self) -> Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]:
        """Lists all joints of the robot.
        
        Returns:
            The identifiers of every joint.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_joint_control_service_get_joint_ids_request()
        call = self.__state._stub.GetJointIds(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_joint_control_service_get_joint_ids_response(response)

    def observe_states(self, joint_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> StateView[rosa.hardware.JointStateGroup, TransportError]:
        """Observes the measured motion state of joints; see rosa.hardware.JointGroupController.observe_states.
        
        Args:
            joint_ids: Identifiers of the joints, in reporting order.
        
        Returns:
            The state view of the joints.
        """
        self.__state._ensure_open()
        handle: StateView[rosa.hardware.JointStateGroup, TransportError] = StateView(lambda: self.__state.stream_observe_states(joint_ids), remote=True)
        return self.__state._scope.track(handle)

    def observe_statuses(self, joint_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> StateView[rosa.hardware.JointStatusGroup, TransportError]:
        """Observes the drive status of joints; see rosa.hardware.JointGroupController.observe_statuses.
        
        Args:
            joint_ids: Identifiers of the joints, in reporting order.
        
        Returns:
            The status view of the joints.
        """
        self.__state._ensure_open()
        handle: StateView[rosa.hardware.JointStatusGroup, TransportError] = StateView(lambda: self.__state.stream_observe_statuses(joint_ids), remote=True)
        return self.__state._scope.track(handle)

    async def set_targets(self, targets: _ts2x_builtins.list[rosa.hardware.JointTarget]) -> Result[None, rosa.hardware.SetJointTargetError | TransportError]:
        """Commands new joint targets atomically; see rosa.hardware.JointGroupController.set_targets.
        
        Args:
            targets: At most one target per joint; an empty list has no effect.
        
        Raises:
            rosa.hardware.SetJointTargetError.invalid_target: A target sets no field, or a joint appears
                more than once.
            rosa.hardware.SetJointTargetError.joint_not_found: A joint does not exist.
            rosa.hardware.SetJointTargetError.target_out_of_limit: A value exceeds the limits of its joint.
            rosa.hardware.SetJointTargetError.disabled: A joint is not enabled.
            rosa.hardware.SetJointTargetError.faulted: A joint drive is faulted.
            rosa.hardware.SetJointTargetError.e_stopped: An emergency stop is engaged on a joint.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_joint_control_service_set_targets_request(targets)
        call = self.__state._stub.SetTargets(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_joint_control_service_set_targets_response(response)

class JointControlServiceClient:
    "Owns this client's RPCs and subscriptions; the caller owns the channel."
    def __init__(self, channel: grpc.aio.Channel, *, unary_timeout: float | None = None, max_unary: int = 256) -> None:
        self._state = _ClientState(channel, unary_timeout, max_unary)
        self.proxy = JointControlServiceProxy(self._state)

    async def __aenter__(self) -> JointControlServiceProxy:
        self._state._ensure_open()
        return self.proxy

    async def __aexit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None) -> None:
        await self.close()

    async def close(self) -> None:
        "Cancel this client's RPCs and streams without closing the shared channel."
        await self._state.close()

