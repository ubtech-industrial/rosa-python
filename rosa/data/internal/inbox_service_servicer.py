# ts2x-generated: DO NOT EDIT.
from __future__ import annotations
import builtins as _ts2x_builtins
import grpc
from typing import TYPE_CHECKING, AsyncIterator, Callable, cast
from google.protobuf.message import Message
from rosa.data.grpc import data_pb2_grpc
from . import data_codec as codec
from rosa import DateTime, Uptime, EventStream, NoIssue, Result, StateView, TransportError

if TYPE_CHECKING:
    import cruzry1.thing_model_sample
    import rosa.behavior
    import rosa.behavior.system
    import rosa.data
    import rosa.geometry
    import rosa.hardware
    import rosa.service

class InboxServiceServicer:
    def __init__(self, servant: rosa.data.InboxService) -> None:
        self._servant = servant

    async def Acknowledge(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        try:
            arguments = codec.decode_inbox_service_acknowledge_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.acknowledge(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_inbox_service_acknowledge_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def GetLatestSnapshot(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        try:
            arguments = codec.decode_inbox_service_get_latest_snapshot_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.get_latest_snapshot(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_inbox_service_get_latest_snapshot_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def GetPayloads(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        try:
            arguments = codec.decode_inbox_service_get_payloads_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.get_payloads(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_inbox_service_get_payloads_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def GetPendingItems(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        try:
            arguments = codec.decode_inbox_service_get_pending_items_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.get_pending_items(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_inbox_service_get_pending_items_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ObservePendingAvailable(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        try:
            arguments = codec.decode_inbox_service_observe_pending_available_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.observe_pending_available(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_inbox_service_observe_pending_available_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

def add_inbox_service_to_server(servicer: InboxServiceServicer, server: grpc.aio.Server) -> None:
    register = cast(Callable[[object, grpc.aio.Server], None], getattr(data_pb2_grpc, "add_InboxServiceServicer_to_server"))
    register(servicer, server)
