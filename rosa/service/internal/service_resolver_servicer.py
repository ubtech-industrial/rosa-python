# ts2x-generated: DO NOT EDIT.
from __future__ import annotations
import builtins as _ts2x_builtins
import grpc
from typing import TYPE_CHECKING, AsyncIterator, Callable, cast
from google.protobuf.message import Message
from rosa.service.grpc import service_pb2_grpc
from . import service_codec as codec
from rosa import DateTime, Uptime, EventStream, NoIssue, Result, StateView, TransportError

if TYPE_CHECKING:
    import cruzry1.thing_model_sample
    import rosa.behavior
    import rosa.behavior.system
    import rosa.data
    import rosa.geometry
    import rosa.hardware
    import rosa.service

class ServiceResolverServicer:
    def __init__(self, servant: rosa.service.ServiceResolver) -> None:
        self._servant = servant

    async def ResolveServices(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        try:
            arguments = codec.decode_service_resolver_resolve_services_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.resolve_services(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_service_resolver_resolve_services_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

def add_service_resolver_to_server(servicer: ServiceResolverServicer, server: grpc.aio.Server) -> None:
    register = cast(Callable[[object, grpc.aio.Server], None], getattr(service_pb2_grpc, "add_ServiceResolverServicer_to_server"))
    register(servicer, server)
