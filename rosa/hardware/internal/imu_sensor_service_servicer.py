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

class ImuSensorServiceServicer:
    """Remote access to all IMU sensors on the robot."""
    def __init__(self, servant: rosa.hardware.ImuSensorService) -> None:
        self._servant = servant

    async def CalibrateZeroBias(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Runs zero-bias calibration; see rosa.hardware.ImuSensor.calibrate_zero_bias."""
        try:
            arguments = codec.decode_imu_sensor_service_calibrate_zero_bias_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.calibrate_zero_bias(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_imu_sensor_service_calibrate_zero_bias_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def GetDeviceInfo(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Gets specifications of a specific IMU."""
        try:
            arguments = codec.decode_imu_sensor_service_get_device_info_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.get_device_info(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_imu_sensor_service_get_device_info_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def GetLatestMeasurement(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Gets latest sample snapshot; see rosa.hardware.ImuSensor.get_latest_measurement."""
        try:
            arguments = codec.decode_imu_sensor_service_get_latest_measurement_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.get_latest_measurement(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_imu_sensor_service_get_latest_measurement_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ListSensorIds(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Lists logical identifiers of all registered IMUs."""
        try:
            arguments = codec.decode_imu_sensor_service_list_sensor_ids_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.list_sensor_ids(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_imu_sensor_service_list_sensor_ids_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ListSensors(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Lists specifications of all registered IMUs."""
        try:
            arguments = codec.decode_imu_sensor_service_list_sensors_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.list_sensors(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_imu_sensor_service_list_sensors_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ObserveStatus(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Observes health and calibration status; see rosa.hardware.ImuSensor.observe_status."""
        try:
            arguments = codec.decode_imu_sensor_service_observe_status_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.observe_status(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_imu_sensor_service_observe_status_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

    async def SubscribeMeasurements(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Subscribes to the continuous high-frequency measurement stream of an IMU."""
        try:
            arguments = codec.decode_imu_sensor_service_subscribe_measurements_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.subscribe_measurements(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_imu_sensor_service_subscribe_measurements_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

def add_imu_sensor_service_to_server(servicer: ImuSensorServiceServicer, server: grpc.aio.Server) -> None:
    register = cast(Callable[[object, grpc.aio.Server], None], getattr(hardware_pb2_grpc, "add_ImuSensorServiceServicer_to_server"))
    register(servicer, server)
