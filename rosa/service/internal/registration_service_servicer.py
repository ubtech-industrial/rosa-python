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

class RegistrationServiceServicer:
    def __init__(self, servant: rosa.service.RegistrationService) -> None:
        self._servant = servant

    async def CloseSession(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        try:
            arguments = codec.decode_registration_service_close_session_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.close_session(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_registration_service_close_session_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def KeepAlive(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        try:
            arguments = codec.decode_registration_service_keep_alive_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.keep_alive(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_registration_service_keep_alive_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def OpenSession(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        try:
            arguments = codec.decode_registration_service_open_session_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.open_session(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_registration_service_open_session_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def RegisterService(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        try:
            arguments = codec.decode_registration_service_register_service_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.register_service(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_registration_service_register_service_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ReportServiceState(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        try:
            arguments = codec.decode_registration_service_report_service_state_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.report_service_state(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_registration_service_report_service_state_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def UnregisterService(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        try:
            arguments = codec.decode_registration_service_unregister_service_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.unregister_service(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_registration_service_unregister_service_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

def add_registration_service_to_server(servicer: RegistrationServiceServicer, server: grpc.aio.Server) -> None:
    register = cast(Callable[[object, grpc.aio.Server], None], getattr(service_pb2_grpc, "add_RegistrationServiceServicer_to_server"))
    register(servicer, server)
