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
    CaptureFrame: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    CaptureFrames: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    Close: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    GetDeviceInfo: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    GetStreamProfile: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ListCalibrations: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ListCameraIds: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ListCameras: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ListSupportedStreamProfiles: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ObserveCalibration: grpc.aio.UnaryStreamMultiCallable[Message, Message]
    ObserveStatus: grpc.aio.UnaryStreamMultiCallable[Message, Message]
    ObserveStreamSettings: grpc.aio.UnaryStreamMultiCallable[Message, Message]
    Open: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    SetCalibration: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    SetStreamProfile: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    SetStreamSettings: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    StartStreams: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    StopAllStreams: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    StopStreams: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    StreamFrames: grpc.aio.UnaryStreamMultiCallable[Message, Message]

class _ClientState:
    def __init__(self, channel: grpc.aio.Channel, unary_timeout: float | None, max_unary: int) -> None:
        if unary_timeout is not None and (not math.isfinite(unary_timeout) or unary_timeout <= 0):
            raise ValueError('unary_timeout must be finite and positive, or None')
        if type(max_unary) is not int or max_unary <= 0:
            raise ValueError('max_unary must be a positive integer')
        self._max_unary = max_unary
        self._unary_timeout = unary_timeout
        self._stub = cast(_Stub, getattr(hardware_pb2_grpc, "CameraServiceStub")(channel))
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


    async def stream_observe_calibration(self, camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str) -> AsyncIterator[Snapshot[rosa.hardware.CameraCalibration, TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_camera_service_observe_calibration_request(camera_id, stream_id)
        call = self._stub.ObserveCalibration(wire_request)
        last: rosa.hardware.CameraCalibration | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_camera_service_observe_calibration_notification(response)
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
            failed: Snapshot[rosa.hardware.CameraCalibration, TransportError] = Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
            yield failed
        finally:
            call.cancel()

    async def stream_observe_status(self, camera_id: _ts2x_builtins.str) -> AsyncIterator[Snapshot[rosa.hardware.CameraStatus, TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_camera_service_observe_status_request(camera_id)
        call = self._stub.ObserveStatus(wire_request)
        last: rosa.hardware.CameraStatus | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_camera_service_observe_status_notification(response)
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
            failed: Snapshot[rosa.hardware.CameraStatus, TransportError] = Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
            yield failed
        finally:
            call.cancel()

    async def stream_observe_stream_settings(self, camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str) -> AsyncIterator[Snapshot[rosa.hardware.StreamSettings, TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_camera_service_observe_stream_settings_request(camera_id, stream_id)
        call = self._stub.ObserveStreamSettings(wire_request)
        last: rosa.hardware.StreamSettings | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_camera_service_observe_stream_settings_notification(response)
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
            failed: Snapshot[rosa.hardware.StreamSettings, TransportError] = Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
            yield failed
        finally:
            call.cancel()

    async def stream_stream_frames(self, camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str) -> AsyncIterator[Event[rosa.hardware.CameraFrame, TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_camera_service_stream_frames_request(camera_id, stream_id)
        call = self._stub.StreamFrames(wire_request)
        last: rosa.hardware.CameraFrame | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_camera_service_stream_frames_notification(response)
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
            failed: Event[rosa.hardware.CameraFrame, TransportError] = Event('issue', issue=issue)
            yield failed
            if delivered:
                yield Event('discontinuity')
        finally:
            call.cancel()

class CameraServiceProxy:
    """Remote access to all cameras of the robot.
    
    Each camera operation behaves as the rosa.hardware.Camera method of the same name for the camera
    identified by `cameraId`. For an unknown camera, stream, capture, profile, settings and
    calibration operations fail with `CameraNotOpen`, `close` and stop operations have no effect,
    and observations are unavailable.
    """
    def __init__(self, state: _ClientState) -> None:
        self.__state = state

    async def capture_frame(self, camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str) -> Result[rosa.hardware.CameraFrame, rosa.hardware.CaptureError | TransportError]:
        """Captures the next frame of an active stream; see rosa.hardware.Camera.capture_frame.
        
        Args:
            camera_id: Identifier of the camera.
            stream_id: Identifier of the stream.
        
        Returns:
            The captured frame.
        
        Raises:
            rosa.hardware.CaptureError.camera_not_open: The camera is unknown or not open.
            rosa.hardware.CaptureError.stream_not_found: The stream is not supported by the camera.
            rosa.hardware.CaptureError.stream_not_active: The stream is not running.
            rosa.hardware.CaptureError.timeout: No frame arrived in time.
            rosa.hardware.CaptureError.hardware_fault: The device reported a hardware fault.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_capture_frame_request(camera_id, stream_id)
        call = self.__state._stub.CaptureFrame(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_capture_frame_response(response)

    async def capture_frames(self, camera_id: _ts2x_builtins.str, stream_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> Result[_ts2x_builtins.list[rosa.hardware.CameraFrame], rosa.hardware.CaptureError | TransportError]:
        """Captures the next frame of each of several active streams; see rosa.hardware.Camera.capture_frames.
        
        Args:
            camera_id: Identifier of the camera.
            stream_ids: Identifiers of the streams.
        
        Returns:
            One frame per stream, in the order of `streamIds`.
        
        Raises:
            rosa.hardware.CaptureError.camera_not_open: The camera is unknown or not open.
            rosa.hardware.CaptureError.stream_not_found: A stream is not supported by the camera.
            rosa.hardware.CaptureError.stream_not_active: A stream is not running.
            rosa.hardware.CaptureError.timeout: A frame did not arrive in time.
            rosa.hardware.CaptureError.hardware_fault: The device reported a hardware fault.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_capture_frames_request(camera_id, stream_ids)
        call = self.__state._stub.CaptureFrames(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_capture_frames_response(response)

    async def close(self, camera_id: _ts2x_builtins.str) -> Result[None, TransportError]:
        """Closes a camera; see rosa.hardware.Camera.close.
        
        Args:
            camera_id: Identifier of the camera.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_close_request(camera_id)
        call = self.__state._stub.Close(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_close_response(response)

    async def get_device_info(self, camera_id: _ts2x_builtins.str) -> Result[Optional[rosa.hardware.CameraDeviceInfo], TransportError]:
        """Gets the device information of a camera; see rosa.hardware.Camera.get_device_info.
        
        Args:
            camera_id: Identifier of the camera.
        
        Returns:
            The device information, or `none` when the camera is unknown.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_get_device_info_request(camera_id)
        call = self.__state._stub.GetDeviceInfo(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_get_device_info_response(response)

    async def get_stream_profile(self, camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str) -> Result[Optional[rosa.hardware.StreamProfile], TransportError]:
        """Gets the profile in effect for a stream; see rosa.hardware.Camera.get_stream_profile.
        
        Args:
            camera_id: Identifier of the camera.
            stream_id: Identifier of the stream.
        
        Returns:
            The current profile, or `none` when the stream has not been configured.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_get_stream_profile_request(camera_id, stream_id)
        call = self.__state._stub.GetStreamProfile(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_get_stream_profile_response(response)

    async def list_calibrations(self, camera_id: _ts2x_builtins.str) -> Result[_ts2x_builtins.list[rosa.hardware.CameraCalibration], TransportError]:
        """Lists the calibrations of all streams of a camera; see rosa.hardware.Camera.list_calibrations.
        
        Args:
            camera_id: Identifier of the camera.
        
        Returns:
            One calibration per calibrated stream.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_list_calibrations_request(camera_id)
        call = self.__state._stub.ListCalibrations(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_list_calibrations_response(response)

    async def list_camera_ids(self) -> Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]:
        """Lists the identifiers of all cameras of the robot.
        
        Returns:
            The identifiers of every camera.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_list_camera_ids_request()
        call = self.__state._stub.ListCameraIds(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_list_camera_ids_response(response)

    async def list_cameras(self) -> Result[_ts2x_builtins.list[rosa.hardware.CameraDeviceInfo], TransportError]:
        """Lists all cameras of the robot.
        
        Returns:
            The device information of every camera.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_list_cameras_request()
        call = self.__state._stub.ListCameras(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_list_cameras_response(response)

    async def list_supported_stream_profiles(self, camera_id: _ts2x_builtins.str) -> Result[_ts2x_builtins.list[rosa.hardware.StreamProfile], TransportError]:
        """Lists the profiles supported by a camera; see rosa.hardware.Camera.list_supported_stream_profiles.
        
        Args:
            camera_id: Identifier of the camera.
        
        Returns:
            All supported combinations of stream, resolution, frame rate and encoding.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_list_supported_stream_profiles_request(camera_id)
        call = self.__state._stub.ListSupportedStreamProfiles(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_list_supported_stream_profiles_response(response)

    def observe_calibration(self, camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str) -> StateView[rosa.hardware.CameraCalibration, TransportError]:
        """Observes the calibration of a stream; see rosa.hardware.Camera.observe_calibration.
        
        Args:
            camera_id: Identifier of the camera.
            stream_id: Identifier of the stream.
        
        Returns:
            The calibration view of the stream.
        """
        self.__state._ensure_open()
        handle: StateView[rosa.hardware.CameraCalibration, TransportError] = StateView(lambda: self.__state.stream_observe_calibration(camera_id, stream_id), remote=True)
        return self.__state._scope.track(handle)

    def observe_status(self, camera_id: _ts2x_builtins.str) -> StateView[rosa.hardware.CameraStatus, TransportError]:
        """Observes the status of a camera; see rosa.hardware.Camera.observe_status.
        
        Args:
            camera_id: Identifier of the camera.
        
        Returns:
            The status view of the camera.
        """
        self.__state._ensure_open()
        handle: StateView[rosa.hardware.CameraStatus, TransportError] = StateView(lambda: self.__state.stream_observe_status(camera_id), remote=True)
        return self.__state._scope.track(handle)

    def observe_stream_settings(self, camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str) -> StateView[rosa.hardware.StreamSettings, TransportError]:
        """Observes the settings in effect for a stream; see rosa.hardware.Camera.observe_stream_settings.
        
        Args:
            camera_id: Identifier of the camera.
            stream_id: Identifier of the stream.
        
        Returns:
            The settings view of the stream.
        """
        self.__state._ensure_open()
        handle: StateView[rosa.hardware.StreamSettings, TransportError] = StateView(lambda: self.__state.stream_observe_stream_settings(camera_id, stream_id), remote=True)
        return self.__state._scope.track(handle)

    async def open(self, camera_id: _ts2x_builtins.str) -> Result[None, rosa.hardware.CameraControlError | TransportError]:
        """Opens a camera for exclusive use; see rosa.hardware.Camera.open.
        
        Args:
            camera_id: Identifier of the camera.
        
        Raises:
            rosa.hardware.CameraControlError.device_not_found: The camera is unknown or not present.
            rosa.hardware.CameraControlError.device_disconnected: The camera was disconnected.
            rosa.hardware.CameraControlError.permission_denied: The caller is not allowed to access the
                device.
            rosa.hardware.CameraControlError.device_busy: The camera is held by another client or process.
            rosa.hardware.CameraControlError.hardware_fault: The device reported a hardware fault.
            rosa.hardware.CameraControlError.timeout: The device did not respond in time.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_open_request(camera_id)
        call = self.__state._stub.Open(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_open_response(response)

    async def set_calibration(self, camera_id: _ts2x_builtins.str, calibration: rosa.hardware.CameraCalibration) -> Result[None, rosa.hardware.CalibrationError | TransportError]:
        """Replaces and persists the calibration of a stream; see rosa.hardware.Camera.set_calibration.
        
        Args:
            camera_id: Identifier of the camera.
            calibration: The calibration to apply to the stream it identifies.
        
        Raises:
            rosa.hardware.CalibrationError.camera_not_open: The camera is unknown or not open.
            rosa.hardware.CalibrationError.stream_not_found: The stream is not supported by the camera.
            rosa.hardware.CalibrationError.invalid_calibration_data: The matrices have wrong lengths or the
                image size does not match the stream.
            rosa.hardware.CalibrationError.persistence_failed: The calibration could not be persisted.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_set_calibration_request(camera_id, calibration)
        call = self.__state._stub.SetCalibration(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_set_calibration_response(response)

    async def set_stream_profile(self, camera_id: _ts2x_builtins.str, profile: rosa.hardware.StreamProfile) -> Result[None, rosa.hardware.StreamProfileError | TransportError]:
        """Sets the profile of a stopped stream; see rosa.hardware.Camera.set_stream_profile.
        
        Args:
            camera_id: Identifier of the camera.
            profile: The profile to apply; its type and viewpoint must match the stream.
        
        Raises:
            rosa.hardware.StreamProfileError.camera_not_open: The camera is unknown or not open.
            rosa.hardware.StreamProfileError.stream_not_found: The stream is not supported by the camera.
            rosa.hardware.StreamProfileError.stream_already_active: The stream is running.
            rosa.hardware.StreamProfileError.unsupported_profile: The profile is not supported by the
                stream.
            rosa.hardware.StreamProfileError.device_busy: The device cannot apply the profile now.
            rosa.hardware.StreamProfileError.hardware_fault: The device reported a hardware fault.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_set_stream_profile_request(camera_id, profile)
        call = self.__state._stub.SetStreamProfile(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_set_stream_profile_response(response)

    async def set_stream_settings(self, camera_id: _ts2x_builtins.str, settings: rosa.hardware.StreamSettings) -> Result[None, rosa.hardware.StreamSettingsError | TransportError]:
        """Changes the settings of a stream; see rosa.hardware.Camera.set_stream_settings.
        
        Args:
            camera_id: Identifier of the camera.
            settings: The settings to change; `none` fields keep their current value.
        
        Raises:
            rosa.hardware.StreamSettingsError.camera_not_open: The camera is unknown or not open.
            rosa.hardware.StreamSettingsError.stream_not_found: The stream is not supported by the camera.
            rosa.hardware.StreamSettingsError.unsupported_parameter: A given parameter is not supported by
                the stream.
            rosa.hardware.StreamSettingsError.parameter_out_of_range: A value is outside the supported range.
            rosa.hardware.StreamSettingsError.parameter_conflict: The given parameters conflict with each
                other or with the current settings.
            rosa.hardware.StreamSettingsError.hardware_fault: The device reported a hardware fault.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_set_stream_settings_request(camera_id, settings)
        call = self.__state._stub.SetStreamSettings(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_set_stream_settings_response(response)

    async def start_streams(self, camera_id: _ts2x_builtins.str, stream_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> Result[None, rosa.hardware.StreamControlError | TransportError]:
        """Starts streams of a camera atomically; see rosa.hardware.Camera.start_streams.
        
        Args:
            camera_id: Identifier of the camera.
            stream_ids: Identifiers of the streams to start.
        
        Raises:
            rosa.hardware.StreamControlError.camera_not_open: The camera is unknown or not open.
            rosa.hardware.StreamControlError.stream_not_found: A stream is not supported by the camera.
            rosa.hardware.StreamControlError.stream_already_active: A stream is already running.
            rosa.hardware.StreamControlError.device_busy: The device cannot start the streams now.
            rosa.hardware.StreamControlError.hardware_fault: The device reported a hardware fault.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_start_streams_request(camera_id, stream_ids)
        call = self.__state._stub.StartStreams(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_start_streams_response(response)

    async def stop_all_streams(self, camera_id: _ts2x_builtins.str) -> Result[None, TransportError]:
        """Stops every active stream of a camera; see rosa.hardware.Camera.stop_all_streams.
        
        Args:
            camera_id: Identifier of the camera.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_stop_all_streams_request(camera_id)
        call = self.__state._stub.StopAllStreams(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_stop_all_streams_response(response)

    async def stop_streams(self, camera_id: _ts2x_builtins.str, stream_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> Result[None, TransportError]:
        """Stops streams of a camera; see rosa.hardware.Camera.stop_streams.
        
        Args:
            camera_id: Identifier of the camera.
            stream_ids: Identifiers of the streams to stop.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_camera_service_stop_streams_request(camera_id, stream_ids)
        call = self.__state._stub.StopStreams(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_camera_service_stop_streams_response(response)

    def stream_frames(self, camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str) -> EventStream[rosa.hardware.CameraFrame, TransportError]:
        """Streams the frames of an active stream; see rosa.hardware.Camera.stream_frames.
        
        Args:
            camera_id: Identifier of the camera.
            stream_id: Identifier of the stream.
        
        Returns:
            The frames produced after subscription.
        """
        self.__state._ensure_open()
        handle: EventStream[rosa.hardware.CameraFrame, TransportError] = EventStream(lambda: self.__state.stream_stream_frames(camera_id, stream_id), remote=True)
        return self.__state._scope.track(handle)

class CameraServiceClient:
    "Owns this client's RPCs and subscriptions; the caller owns the channel."
    def __init__(self, channel: grpc.aio.Channel, *, unary_timeout: float | None = None, max_unary: int = 256) -> None:
        self._state = _ClientState(channel, unary_timeout, max_unary)
        self.proxy = CameraServiceProxy(self._state)

    async def __aenter__(self) -> CameraServiceProxy:
        self._state._ensure_open()
        return self.proxy

    async def __aexit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None) -> None:
        await self.close()

    async def close(self) -> None:
        "Cancel this client's RPCs and streams without closing the shared channel."
        await self._state.close()

