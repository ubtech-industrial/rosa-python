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
    CalibrateZeroBias: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    GetDeviceInfo: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    GetLatestMeasurement: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ListSensorIds: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ListSensors: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ObserveStatus: grpc.aio.UnaryStreamMultiCallable[Message, Message]
    SubscribeMeasurements: grpc.aio.UnaryStreamMultiCallable[Message, Message]

class _ClientState:
    def __init__(self, channel: grpc.aio.Channel, unary_timeout: float | None, max_unary: int) -> None:
        if unary_timeout is not None and (not math.isfinite(unary_timeout) or unary_timeout <= 0):
            raise ValueError('unary_timeout must be finite and positive, or None')
        if type(max_unary) is not int or max_unary <= 0:
            raise ValueError('max_unary must be a positive integer')
        self._max_unary = max_unary
        self._unary_timeout = unary_timeout
        self._stub = cast(_Stub, getattr(hardware_pb2_grpc, "ImuSensorServiceStub")(channel))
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


    async def stream_observe_status(self, sensor_id: _ts2x_builtins.str) -> AsyncIterator[Snapshot[rosa.hardware.ImuSensorStatus, TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_imu_sensor_service_observe_status_request(sensor_id)
        call = self._stub.ObserveStatus(wire_request)
        last: rosa.hardware.ImuSensorStatus | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_imu_sensor_service_observe_status_notification(response)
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
            failed: Snapshot[rosa.hardware.ImuSensorStatus, TransportError] = Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
            yield failed
        finally:
            call.cancel()

    async def stream_subscribe_measurements(self, sensor_id: _ts2x_builtins.str) -> AsyncIterator[Event[rosa.hardware.ImuMeasurement, TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_imu_sensor_service_subscribe_measurements_request(sensor_id)
        call = self._stub.SubscribeMeasurements(wire_request)
        last: rosa.hardware.ImuMeasurement | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_imu_sensor_service_subscribe_measurements_notification(response)
                except codec.CodecInvariantError:
                    yield Event('discontinuity')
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
            failed: Event[rosa.hardware.ImuMeasurement, TransportError] = Event('issue', issue=issue)
            yield failed
            if delivered:
                yield Event('discontinuity')
        finally:
            call.cancel()

class ImuSensorServiceProxy:
    """Remote access to all IMU sensors on the robot."""
    def __init__(self, state: _ClientState) -> None:
        self.__state = state

    async def calibrate_zero_bias(self, sensor_id: _ts2x_builtins.str, duration: _ts2x_builtins.int) -> Result[None, rosa.hardware.ImuCalibrationError | TransportError]:
        """Runs zero-bias calibration; see rosa.hardware.ImuSensor.calibrate_zero_bias."""
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_imu_sensor_service_calibrate_zero_bias_request(sensor_id, duration)
        call = self.__state._stub.CalibrateZeroBias(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_imu_sensor_service_calibrate_zero_bias_response(response)

    async def get_device_info(self, sensor_id: _ts2x_builtins.str) -> Result[Optional[rosa.hardware.ImuDeviceInfo], TransportError]:
        """Gets specifications of a specific IMU."""
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_imu_sensor_service_get_device_info_request(sensor_id)
        call = self.__state._stub.GetDeviceInfo(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_imu_sensor_service_get_device_info_response(response)

    async def get_latest_measurement(self, sensor_id: _ts2x_builtins.str) -> Result[Optional[rosa.hardware.ImuMeasurement], TransportError]:
        """Gets latest sample snapshot; see rosa.hardware.ImuSensor.get_latest_measurement."""
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_imu_sensor_service_get_latest_measurement_request(sensor_id)
        call = self.__state._stub.GetLatestMeasurement(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_imu_sensor_service_get_latest_measurement_response(response)

    async def list_sensor_ids(self) -> Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]:
        """Lists logical identifiers of all registered IMUs."""
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_imu_sensor_service_list_sensor_ids_request()
        call = self.__state._stub.ListSensorIds(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_imu_sensor_service_list_sensor_ids_response(response)

    async def list_sensors(self) -> Result[_ts2x_builtins.list[rosa.hardware.ImuDeviceInfo], TransportError]:
        """Lists specifications of all registered IMUs."""
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_imu_sensor_service_list_sensors_request()
        call = self.__state._stub.ListSensors(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_imu_sensor_service_list_sensors_response(response)

    def observe_status(self, sensor_id: _ts2x_builtins.str) -> StateView[rosa.hardware.ImuSensorStatus, TransportError]:
        """Observes health and calibration status; see rosa.hardware.ImuSensor.observe_status."""
        self.__state._ensure_open()
        handle: StateView[rosa.hardware.ImuSensorStatus, TransportError] = StateView(lambda: self.__state.stream_observe_status(sensor_id), remote=True)
        return self.__state._scope.track(handle)

    def subscribe_measurements(self, sensor_id: _ts2x_builtins.str) -> EventStream[rosa.hardware.ImuMeasurement, TransportError]:
        """Subscribes to the continuous high-frequency measurement stream of an IMU."""
        self.__state._ensure_open()
        handle: EventStream[rosa.hardware.ImuMeasurement, TransportError] = EventStream(lambda: self.__state.stream_subscribe_measurements(sensor_id), remote=True)
        return self.__state._scope.track(handle)

class ImuSensorServiceClient:
    "Owns this client's RPCs and subscriptions; the caller owns the channel."
    def __init__(self, channel: grpc.aio.Channel, *, unary_timeout: float | None = None, max_unary: int = 256) -> None:
        self._state = _ClientState(channel, unary_timeout, max_unary)
        self.proxy = ImuSensorServiceProxy(self._state)

    async def __aenter__(self) -> ImuSensorServiceProxy:
        self._state._ensure_open()
        return self.proxy

    async def __aexit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None) -> None:
        await self.close()

    async def close(self) -> None:
        "Cancel this client's RPCs and streams without closing the shared channel."
        await self._state.close()

