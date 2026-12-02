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
    GetDeviceInfo: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    GetLatestScan: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ListSensorIds: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ListSensors: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ObserveStatus: grpc.aio.UnaryStreamMultiCallable[Message, Message]
    SetScanFrequency: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    StartScanning: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    StopScanning: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    SubscribeScans: grpc.aio.UnaryStreamMultiCallable[Message, Message]

class _ClientState:
    def __init__(self, channel: grpc.aio.Channel, unary_timeout: float | None, max_unary: int) -> None:
        if unary_timeout is not None and (not math.isfinite(unary_timeout) or unary_timeout <= 0):
            raise ValueError('unary_timeout must be finite and positive, or None')
        if type(max_unary) is not int or max_unary <= 0:
            raise ValueError('max_unary must be a positive integer')
        self._max_unary = max_unary
        self._unary_timeout = unary_timeout
        self._stub = cast(_Stub, getattr(hardware_pb2_grpc, "Lidar2DSensorServiceStub")(channel))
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


    async def stream_observe_status(self, sensor_id: _ts2x_builtins.str) -> AsyncIterator[Snapshot[rosa.hardware.Lidar2DStatus, TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_lidar2_d_sensor_service_observe_status_request(sensor_id)
        call = self._stub.ObserveStatus(wire_request)
        last: rosa.hardware.Lidar2DStatus | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_lidar2_d_sensor_service_observe_status_notification(response)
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
            failed: Snapshot[rosa.hardware.Lidar2DStatus, TransportError] = Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
            yield failed
        finally:
            call.cancel()

    async def stream_subscribe_scans(self, sensor_id: _ts2x_builtins.str) -> AsyncIterator[Event[rosa.hardware.LaserScan, TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_lidar2_d_sensor_service_subscribe_scans_request(sensor_id)
        call = self._stub.SubscribeScans(wire_request)
        last: rosa.hardware.LaserScan | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_lidar2_d_sensor_service_subscribe_scans_notification(response)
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
            failed: Event[rosa.hardware.LaserScan, TransportError] = Event('issue', issue=issue)
            yield failed
            if delivered:
                yield Event('discontinuity')
        finally:
            call.cancel()

class Lidar2DSensorServiceProxy:
    """Remote access to all 2D laser range-finders on the robot."""
    def __init__(self, state: _ClientState) -> None:
        self.__state = state

    async def get_device_info(self, sensor_id: _ts2x_builtins.str) -> Result[Optional[rosa.hardware.Lidar2DDeviceInfo], TransportError]:
        """Gets specifications of a specific 2D lidar."""
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_lidar2_d_sensor_service_get_device_info_request(sensor_id)
        call = self.__state._stub.GetDeviceInfo(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_lidar2_d_sensor_service_get_device_info_response(response)

    async def get_latest_scan(self, sensor_id: _ts2x_builtins.str) -> Result[Optional[rosa.hardware.LaserScan], TransportError]:
        """Gets latest scan; see rosa.hardware.Lidar2DSensor.get_latest_scan."""
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_lidar2_d_sensor_service_get_latest_scan_request(sensor_id)
        call = self.__state._stub.GetLatestScan(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_lidar2_d_sensor_service_get_latest_scan_response(response)

    async def list_sensor_ids(self) -> Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]:
        """Lists logical identifiers of all registered 2D lidars."""
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_lidar2_d_sensor_service_list_sensor_ids_request()
        call = self.__state._stub.ListSensorIds(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_lidar2_d_sensor_service_list_sensor_ids_response(response)

    async def list_sensors(self) -> Result[_ts2x_builtins.list[rosa.hardware.Lidar2DDeviceInfo], TransportError]:
        """Lists device specifications for all registered 2D lidars."""
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_lidar2_d_sensor_service_list_sensors_request()
        call = self.__state._stub.ListSensors(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_lidar2_d_sensor_service_list_sensors_response(response)

    def observe_status(self, sensor_id: _ts2x_builtins.str) -> StateView[rosa.hardware.Lidar2DStatus, TransportError]:
        """Observes operational status; see rosa.hardware.Lidar2DSensor.observe_status."""
        self.__state._ensure_open()
        handle: StateView[rosa.hardware.Lidar2DStatus, TransportError] = StateView(lambda: self.__state.stream_observe_status(sensor_id), remote=True)
        return self.__state._scope.track(handle)

    async def set_scan_frequency(self, sensor_id: _ts2x_builtins.str, frequency_hz: _ts2x_builtins.float) -> Result[None, rosa.hardware.ScanFrequencyError | TransportError]:
        """Configures scanning frequency; see rosa.hardware.Lidar2DSensor.set_scan_frequency."""
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_lidar2_d_sensor_service_set_scan_frequency_request(sensor_id, frequency_hz)
        call = self.__state._stub.SetScanFrequency(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_lidar2_d_sensor_service_set_scan_frequency_response(response)

    async def start_scanning(self, sensor_id: _ts2x_builtins.str) -> Result[None, rosa.hardware.ScanControlError | TransportError]:
        """Starts scanning on a specific sensor; see rosa.hardware.Lidar2DSensor.start_scanning."""
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_lidar2_d_sensor_service_start_scanning_request(sensor_id)
        call = self.__state._stub.StartScanning(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_lidar2_d_sensor_service_start_scanning_response(response)

    async def stop_scanning(self, sensor_id: _ts2x_builtins.str) -> Result[None, TransportError]:
        """Stops scanning on a specific sensor; see rosa.hardware.Lidar2DSensor.stop_scanning."""
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_lidar2_d_sensor_service_stop_scanning_request(sensor_id)
        call = self.__state._stub.StopScanning(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_lidar2_d_sensor_service_stop_scanning_response(response)

    def subscribe_scans(self, sensor_id: _ts2x_builtins.str) -> EventStream[rosa.hardware.LaserScan, TransportError]:
        """Subscribes to the continuous scan stream of a specific lidar."""
        self.__state._ensure_open()
        handle: EventStream[rosa.hardware.LaserScan, TransportError] = EventStream(lambda: self.__state.stream_subscribe_scans(sensor_id), remote=True)
        return self.__state._scope.track(handle)

class Lidar2DSensorServiceClient:
    "Owns this client's RPCs and subscriptions; the caller owns the channel."
    def __init__(self, channel: grpc.aio.Channel, *, unary_timeout: float | None = None, max_unary: int = 256) -> None:
        self._state = _ClientState(channel, unary_timeout, max_unary)
        self.proxy = Lidar2DSensorServiceProxy(self._state)

    async def __aenter__(self) -> Lidar2DSensorServiceProxy:
        self._state._ensure_open()
        return self.proxy

    async def __aexit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None) -> None:
        await self.close()

    async def close(self) -> None:
        "Cancel this client's RPCs and streams without closing the shared channel."
        await self._state.close()

