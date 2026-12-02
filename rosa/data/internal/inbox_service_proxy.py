# ts2x-generated: DO NOT EDIT.
from __future__ import annotations
import builtins as _ts2x_builtins
import grpc
import math
import asyncio
from types import TracebackType
from typing import TYPE_CHECKING, AsyncIterator, Optional, Protocol, cast
from google.protobuf.message import Message
from rosa.data.grpc import data_pb2_grpc
from . import data_codec as codec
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
    Acknowledge: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    GetLatestSnapshot: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    GetPayloads: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    GetPendingItems: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ObservePendingAvailable: grpc.aio.UnaryStreamMultiCallable[Message, Message]

class _ClientState:
    def __init__(self, channel: grpc.aio.Channel, unary_timeout: float | None, max_unary: int) -> None:
        if unary_timeout is not None and (not math.isfinite(unary_timeout) or unary_timeout <= 0):
            raise ValueError('unary_timeout must be finite and positive, or None')
        if type(max_unary) is not int or max_unary <= 0:
            raise ValueError('max_unary must be a positive integer')
        self._max_unary = max_unary
        self._unary_timeout = unary_timeout
        self._stub = cast(_Stub, getattr(data_pb2_grpc, "InboxServiceStub")(channel))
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


    async def stream_observe_pending_available(self, inbox_id: _ts2x_builtins.str, type_: _ts2x_builtins.str) -> AsyncIterator[Snapshot[_ts2x_builtins.bool, TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_inbox_service_observe_pending_available_request(inbox_id, type_)
        call = self._stub.ObservePendingAvailable(wire_request)
        last: _ts2x_builtins.bool | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_inbox_service_observe_pending_available_notification(response)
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
            failed: Snapshot[_ts2x_builtins.bool, TransportError] = Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
            yield failed
        finally:
            call.cancel()

class InboxServiceProxy:
    def __init__(self, state: _ClientState) -> None:
        self.__state = state

    async def acknowledge(self, inbox_id: _ts2x_builtins.str, type_: _ts2x_builtins.str, sequences: _ts2x_builtins.list[rosa.data.SequenceNumber]) -> Result[None, TransportError]:
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_inbox_service_acknowledge_request(inbox_id, type_, sequences)
        call = self.__state._stub.Acknowledge(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_inbox_service_acknowledge_response(response)

    async def get_latest_snapshot(self, inbox_id: _ts2x_builtins.str, type_: _ts2x_builtins.str) -> Result[_ts2x_builtins.list[rosa.data.InboxItem], TransportError]:
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_inbox_service_get_latest_snapshot_request(inbox_id, type_)
        call = self.__state._stub.GetLatestSnapshot(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_inbox_service_get_latest_snapshot_response(response)

    async def get_payloads(self, inbox_id: _ts2x_builtins.str, type_: _ts2x_builtins.str, sequences: _ts2x_builtins.list[rosa.data.SequenceNumber]) -> Result[_ts2x_builtins.list[rosa.data.ItemPayload], TransportError]:
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_inbox_service_get_payloads_request(inbox_id, type_, sequences)
        call = self.__state._stub.GetPayloads(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_inbox_service_get_payloads_response(response)

    async def get_pending_items(self, inbox_id: _ts2x_builtins.str, type_: _ts2x_builtins.str) -> Result[_ts2x_builtins.list[rosa.data.PendingInboxItem], TransportError]:
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_inbox_service_get_pending_items_request(inbox_id, type_)
        call = self.__state._stub.GetPendingItems(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_inbox_service_get_pending_items_response(response)

    def observe_pending_available(self, inbox_id: _ts2x_builtins.str, type_: _ts2x_builtins.str) -> StateView[_ts2x_builtins.bool, TransportError]:
        self.__state._ensure_open()
        handle: StateView[_ts2x_builtins.bool, TransportError] = StateView(lambda: self.__state.stream_observe_pending_available(inbox_id, type_), remote=True)
        return self.__state._scope.track(handle)

class InboxServiceClient:
    "Owns this client's RPCs and subscriptions; the caller owns the channel."
    def __init__(self, channel: grpc.aio.Channel, *, unary_timeout: float | None = None, max_unary: int = 256) -> None:
        self._state = _ClientState(channel, unary_timeout, max_unary)
        self.proxy = InboxServiceProxy(self._state)

    async def __aenter__(self) -> InboxServiceProxy:
        self._state._ensure_open()
        return self.proxy

    async def __aexit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None) -> None:
        await self.close()

    async def close(self) -> None:
        "Cancel this client's RPCs and streams without closing the shared channel."
        await self._state.close()

