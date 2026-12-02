# ts2x-generated: DO NOT EDIT.
from __future__ import annotations
import builtins as _ts2x_builtins
import grpc
from typing import TYPE_CHECKING, AsyncIterator, Callable, cast
from google.protobuf.message import Message
from rosa.hardware.grpc import hardware_pb2_grpc
from . import hardware_codec as codec
from rosa import DateTime, Uptime, EventStream, NoIssue, Result, StateView, TransportError

if TYPE_CHECKING:
    import cruzry1.thing_model_sample
    import rosa.behavior
    import rosa.behavior.system
    import rosa.data
    import rosa.geometry
    import rosa.hardware
    import rosa.service

class Lidar2DSensorServiceServicer:
    """Remote access to all 2D laser range-finders on the robot."""
    def __init__(self, servant: rosa.hardware.Lidar2DSensorService) -> None:
        self._servant = servant

    async def GetDeviceInfo(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Gets specifications of a specific 2D lidar."""
        try:
            arguments = codec.decode_lidar2_d_sensor_service_get_device_info_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.get_device_info(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_lidar2_d_sensor_service_get_device_info_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def GetLatestScan(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Gets latest scan; see rosa.hardware.Lidar2DSensor.get_latest_scan."""
        try:
            arguments = codec.decode_lidar2_d_sensor_service_get_latest_scan_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.get_latest_scan(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_lidar2_d_sensor_service_get_latest_scan_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ListSensorIds(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Lists logical identifiers of all registered 2D lidars."""
        try:
            arguments = codec.decode_lidar2_d_sensor_service_list_sensor_ids_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.list_sensor_ids(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_lidar2_d_sensor_service_list_sensor_ids_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ListSensors(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Lists device specifications for all registered 2D lidars."""
        try:
            arguments = codec.decode_lidar2_d_sensor_service_list_sensors_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.list_sensors(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_lidar2_d_sensor_service_list_sensors_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ObserveStatus(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Observes operational status; see rosa.hardware.Lidar2DSensor.observe_status."""
        try:
            arguments = codec.decode_lidar2_d_sensor_service_observe_status_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.observe_status(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_lidar2_d_sensor_service_observe_status_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

    async def SetScanFrequency(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Configures scanning frequency; see rosa.hardware.Lidar2DSensor.set_scan_frequency."""
        try:
            arguments = codec.decode_lidar2_d_sensor_service_set_scan_frequency_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.set_scan_frequency(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_lidar2_d_sensor_service_set_scan_frequency_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def StartScanning(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Starts scanning on a specific sensor; see rosa.hardware.Lidar2DSensor.start_scanning."""
        try:
            arguments = codec.decode_lidar2_d_sensor_service_start_scanning_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.start_scanning(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_lidar2_d_sensor_service_start_scanning_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def StopScanning(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Stops scanning on a specific sensor; see rosa.hardware.Lidar2DSensor.stop_scanning."""
        try:
            arguments = codec.decode_lidar2_d_sensor_service_stop_scanning_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.stop_scanning(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_lidar2_d_sensor_service_stop_scanning_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def SubscribeScans(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Subscribes to the continuous scan stream of a specific lidar."""
        try:
            arguments = codec.decode_lidar2_d_sensor_service_subscribe_scans_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.subscribe_scans(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_lidar2_d_sensor_service_subscribe_scans_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

def add_lidar2_d_sensor_service_to_server(servicer: Lidar2DSensorServiceServicer, server: grpc.aio.Server) -> None:
    register = cast(Callable[[object, grpc.aio.Server], None], getattr(hardware_pb2_grpc, "add_Lidar2DSensorServiceServicer_to_server"))
    register(servicer, server)
