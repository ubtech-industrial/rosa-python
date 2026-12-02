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

class CameraServiceServicer:
    """Remote access to all cameras of the robot.
    
    Each camera operation behaves as the rosa.hardware.Camera method of the same name for the camera
    identified by `cameraId`. For an unknown camera, stream, capture, profile, settings and
    calibration operations fail with `CameraNotOpen`, `close` and stop operations have no effect,
    and observations are unavailable.
    """
    def __init__(self, servant: rosa.hardware.CameraService) -> None:
        self._servant = servant

    async def CaptureFrame(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_camera_service_capture_frame_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.capture_frame(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_capture_frame_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def CaptureFrames(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_camera_service_capture_frames_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.capture_frames(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_capture_frames_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def Close(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Closes a camera; see rosa.hardware.Camera.close.
        
        Args:
            camera_id: Identifier of the camera.
        """
        try:
            arguments = codec.decode_camera_service_close_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.close(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_close_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def GetDeviceInfo(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Gets the device information of a camera; see rosa.hardware.Camera.get_device_info.
        
        Args:
            camera_id: Identifier of the camera.
        
        Returns:
            The device information, or `none` when the camera is unknown.
        """
        try:
            arguments = codec.decode_camera_service_get_device_info_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.get_device_info(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_get_device_info_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def GetStreamProfile(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Gets the profile in effect for a stream; see rosa.hardware.Camera.get_stream_profile.
        
        Args:
            camera_id: Identifier of the camera.
            stream_id: Identifier of the stream.
        
        Returns:
            The current profile, or `none` when the stream has not been configured.
        """
        try:
            arguments = codec.decode_camera_service_get_stream_profile_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.get_stream_profile(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_get_stream_profile_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ListCalibrations(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Lists the calibrations of all streams of a camera; see rosa.hardware.Camera.list_calibrations.
        
        Args:
            camera_id: Identifier of the camera.
        
        Returns:
            One calibration per calibrated stream.
        """
        try:
            arguments = codec.decode_camera_service_list_calibrations_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.list_calibrations(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_list_calibrations_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ListCameraIds(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Lists the identifiers of all cameras of the robot.
        
        Returns:
            The identifiers of every camera.
        """
        try:
            arguments = codec.decode_camera_service_list_camera_ids_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.list_camera_ids(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_list_camera_ids_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ListCameras(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Lists all cameras of the robot.
        
        Returns:
            The device information of every camera.
        """
        try:
            arguments = codec.decode_camera_service_list_cameras_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.list_cameras(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_list_cameras_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ListSupportedStreamProfiles(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Lists the profiles supported by a camera; see rosa.hardware.Camera.list_supported_stream_profiles.
        
        Args:
            camera_id: Identifier of the camera.
        
        Returns:
            All supported combinations of stream, resolution, frame rate and encoding.
        """
        try:
            arguments = codec.decode_camera_service_list_supported_stream_profiles_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.list_supported_stream_profiles(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_list_supported_stream_profiles_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ObserveCalibration(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Observes the calibration of a stream; see rosa.hardware.Camera.observe_calibration.
        
        Args:
            camera_id: Identifier of the camera.
            stream_id: Identifier of the stream.
        
        Returns:
            The calibration view of the stream.
        """
        try:
            arguments = codec.decode_camera_service_observe_calibration_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.observe_calibration(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_camera_service_observe_calibration_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

    async def ObserveStatus(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Observes the status of a camera; see rosa.hardware.Camera.observe_status.
        
        Args:
            camera_id: Identifier of the camera.
        
        Returns:
            The status view of the camera.
        """
        try:
            arguments = codec.decode_camera_service_observe_status_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.observe_status(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_camera_service_observe_status_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

    async def ObserveStreamSettings(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Observes the settings in effect for a stream; see rosa.hardware.Camera.observe_stream_settings.
        
        Args:
            camera_id: Identifier of the camera.
            stream_id: Identifier of the stream.
        
        Returns:
            The settings view of the stream.
        """
        try:
            arguments = codec.decode_camera_service_observe_stream_settings_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.observe_stream_settings(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_camera_service_observe_stream_settings_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

    async def Open(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_camera_service_open_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.open(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_open_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def SetCalibration(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_camera_service_set_calibration_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.set_calibration(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_set_calibration_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def SetStreamProfile(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_camera_service_set_stream_profile_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.set_stream_profile(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_set_stream_profile_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def SetStreamSettings(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_camera_service_set_stream_settings_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.set_stream_settings(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_set_stream_settings_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def StartStreams(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_camera_service_start_streams_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.start_streams(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_start_streams_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def StopAllStreams(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Stops every active stream of a camera; see rosa.hardware.Camera.stop_all_streams.
        
        Args:
            camera_id: Identifier of the camera.
        """
        try:
            arguments = codec.decode_camera_service_stop_all_streams_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.stop_all_streams(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_stop_all_streams_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def StopStreams(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Stops streams of a camera; see rosa.hardware.Camera.stop_streams.
        
        Args:
            camera_id: Identifier of the camera.
            stream_ids: Identifiers of the streams to stop.
        """
        try:
            arguments = codec.decode_camera_service_stop_streams_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.stop_streams(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_camera_service_stop_streams_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def StreamFrames(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Streams the frames of an active stream; see rosa.hardware.Camera.stream_frames.
        
        Args:
            camera_id: Identifier of the camera.
            stream_id: Identifier of the stream.
        
        Returns:
            The frames produced after subscription.
        """
        try:
            arguments = codec.decode_camera_service_stream_frames_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.stream_frames(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_camera_service_stream_frames_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

def add_camera_service_to_server(servicer: CameraServiceServicer, server: grpc.aio.Server) -> None:
    register = cast(Callable[[object, grpc.aio.Server], None], getattr(hardware_pb2_grpc, "add_CameraServiceServicer_to_server"))
    register(servicer, server)
