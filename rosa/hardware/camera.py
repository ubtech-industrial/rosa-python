# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar



from rosa import TransportError, Result, EventStream, StateView

import enum

class Camera(Protocol):
    """One physical camera device and the image streams it produces.
    
    A camera is opened exclusively by one client at a time. Streams can only be started,
    captured, configured or calibrated while the camera is open. Frames and calibrations follow
    the ROS `sensor_msgs/Image` and `sensor_msgs/CameraInfo` conventions.
    """
    @property
    def camera_id(self) -> _ts2x_builtins.str:
        """Stable logical identifier configured by the product, such as `head_front`."""
        ...
    async def get_device_info(self, )-> Result[CameraDeviceInfo, TransportError]:
        """Gets the static description of the camera.
        
        Returns:
            The device information, including the streams the camera supports.
        """
        ...
    async def open(self, )-> Result[None, CameraControlError | TransportError]:
        """Opens the camera for exclusive use by the caller.
        
        Opening a camera already held by the caller succeeds without effect. A faulted camera
        must be closed and opened again to recover.
        
        Raises:
            rosa.hardware.CameraControlError.device_not_found: The camera is not present.
            rosa.hardware.CameraControlError.device_disconnected: The camera was disconnected.
            rosa.hardware.CameraControlError.permission_denied: The caller is not allowed to access the
                device.
            rosa.hardware.CameraControlError.device_busy: The camera is held by another client or process.
            rosa.hardware.CameraControlError.hardware_fault: The device reported a hardware fault.
            rosa.hardware.CameraControlError.timeout: The device did not respond in time.
        """
        ...
    async def close(self, )-> Result[None, TransportError]:
        """Closes the camera immediately and stops all its streams.
        
        Idempotent. A call from a client that does not hold the camera has no effect.
        """
        ...
    def observe_status(self, )-> StateView[CameraStatus, TransportError]:
        """Observes the current status of the camera."""
        ...
    async def start_streams(self, stream_ids: _ts2x_builtins.list[_ts2x_builtins.str])-> Result[None, StreamControlError | TransportError]:
        """Starts streams atomically; when any stream cannot be started, none is started.
        
        Args:
            stream_ids: Identifiers of the streams to start.
        
        Raises:
            rosa.hardware.StreamControlError.camera_not_open: The camera is not open.
            rosa.hardware.StreamControlError.stream_not_found: A stream is not supported by the camera.
            rosa.hardware.StreamControlError.stream_already_active: A stream is already running.
            rosa.hardware.StreamControlError.device_busy: The device cannot start the streams now.
            rosa.hardware.StreamControlError.hardware_fault: The device reported a hardware fault.
        """
        ...
    async def stop_streams(self, stream_ids: _ts2x_builtins.list[_ts2x_builtins.str])-> Result[None, TransportError]:
        """Stops streams.
        
        Idempotent; unknown or inactive streams are ignored.
        
        Args:
            stream_ids: Identifiers of the streams to stop.
        """
        ...
    async def stop_all_streams(self, )-> Result[None, TransportError]:
        """Stops every active stream; idempotent."""
        ...
    async def capture_frame(self, stream_id: _ts2x_builtins.str)-> Result[CameraFrame, CaptureError | TransportError]:
        """Captures the next frame of an active stream.
        
        Returns the first frame arriving after the call, never a previously buffered one.
        
        Args:
            stream_id: Identifier of the stream.
        
        Returns:
            The captured frame.
        
        Raises:
            rosa.hardware.CaptureError.camera_not_open: The camera is not open.
            rosa.hardware.CaptureError.stream_not_found: The stream is not supported by the camera.
            rosa.hardware.CaptureError.stream_not_active: The stream is not running.
            rosa.hardware.CaptureError.timeout: No frame arrived in time.
            rosa.hardware.CaptureError.hardware_fault: The device reported a hardware fault.
        """
        ...
    async def capture_frames(self, stream_ids: _ts2x_builtins.list[_ts2x_builtins.str])-> Result[_ts2x_builtins.list[CameraFrame], CaptureError | TransportError]:
        """Captures the next frame of each of several active streams.
        
        The frames are taken at the same moment when the device supports hardware
        synchronization.
        
        Args:
            stream_ids: Identifiers of the streams.
        
        Returns:
            One frame per stream, in the order of `streamIds`.
        
        Raises:
            rosa.hardware.CaptureError.camera_not_open: The camera is not open.
            rosa.hardware.CaptureError.stream_not_found: A stream is not supported by the camera.
            rosa.hardware.CaptureError.stream_not_active: A stream is not running.
            rosa.hardware.CaptureError.timeout: A frame did not arrive in time.
            rosa.hardware.CaptureError.hardware_fault: The device reported a hardware fault.
        """
        ...
    def stream_frames(self, stream_id: _ts2x_builtins.str)-> EventStream[CameraFrame, TransportError]:
        """Streams the frames of an active stream.
        
        Subscribing does not start the stream. The event stream completes when the stream
        stops or the camera closes.
        
        Args:
            stream_id: Identifier of the stream.
        
        Returns:
            The frames produced after subscription.
        """
        ...
    async def list_supported_stream_profiles(self, )-> Result[_ts2x_builtins.list[StreamProfile], TransportError]:
        """Lists the profiles supported by every stream of the camera.
        
        Returns:
            All supported combinations of stream, resolution, frame rate and encoding.
        """
        ...
    async def get_stream_profile(self, stream_id: _ts2x_builtins.str)-> Result[Optional[StreamProfile], TransportError]:
        """Gets the profile in effect for a stream.
        
        Args:
            stream_id: Identifier of the stream.
        
        Returns:
            The current profile, or `none` when the stream has not been configured.
        """
        ...
    async def set_stream_profile(self, profile: StreamProfile)-> Result[None, StreamProfileError | TransportError]:
        """Sets the profile of a stopped stream.
        
        Args:
            profile: The profile to apply; its type and viewpoint must match the stream.
        
        Raises:
            rosa.hardware.StreamProfileError.camera_not_open: The camera is not open.
            rosa.hardware.StreamProfileError.stream_not_found: The stream is not supported by the camera.
            rosa.hardware.StreamProfileError.stream_already_active: The stream is running.
            rosa.hardware.StreamProfileError.unsupported_profile: The profile is not supported by the
                stream.
            rosa.hardware.StreamProfileError.device_busy: The device cannot apply the profile now.
            rosa.hardware.StreamProfileError.hardware_fault: The device reported a hardware fault.
        """
        ...
    def observe_stream_settings(self, stream_id: _ts2x_builtins.str)-> StateView[StreamSettings, TransportError]:
        """Observes the settings in effect for a stream.
        
        Under automatic control the values reflect what the device currently applies.
        
        Args:
            stream_id: Identifier of the stream.
        
        Returns:
            The settings view of the stream.
        """
        ...
    async def set_stream_settings(self, settings: StreamSettings)-> Result[None, StreamSettingsError | TransportError]:
        """Changes the settings of a stream.
        
        Args:
            settings: The settings to change; `none` fields keep their current value.
        
        Raises:
            rosa.hardware.StreamSettingsError.camera_not_open: The camera is not open.
            rosa.hardware.StreamSettingsError.stream_not_found: The stream is not supported by the camera.
            rosa.hardware.StreamSettingsError.unsupported_parameter: A given parameter is not supported by
                the stream.
            rosa.hardware.StreamSettingsError.parameter_out_of_range: A value is outside the supported range.
            rosa.hardware.StreamSettingsError.parameter_conflict: The given parameters conflict with each
                other or with the current settings.
            rosa.hardware.StreamSettingsError.hardware_fault: The device reported a hardware fault.
        """
        ...
    async def list_calibrations(self, )-> Result[_ts2x_builtins.list[CameraCalibration], TransportError]:
        """Lists the calibrations of all streams.
        
        Returns:
            One calibration per calibrated stream.
        """
        ...
    def observe_calibration(self, stream_id: _ts2x_builtins.str)-> StateView[CameraCalibration, TransportError]:
        """Observes the calibration of a stream.
        
        Args:
            stream_id: Identifier of the stream.
        
        Returns:
            The calibration view of the stream.
        """
        ...
    async def set_calibration(self, calibration: CameraCalibration)-> Result[None, CalibrationError | TransportError]:
        """Replaces and persists the calibration of a stream.
        
        Args:
            calibration: The calibration to apply to the stream it identifies.
        
        Raises:
            rosa.hardware.CalibrationError.camera_not_open: The camera is not open.
            rosa.hardware.CalibrationError.stream_not_found: The stream is not supported by the camera.
            rosa.hardware.CalibrationError.invalid_calibration_data: The matrices have wrong lengths or the
                image size does not match the stream.
            rosa.hardware.CalibrationError.persistence_failed: The calibration could not be persisted.
        """
        ...


class CameraService(Protocol):
    """Remote access to all cameras of the robot.
    
    Each camera operation behaves as the rosa.hardware.Camera method of the same name for the camera
    identified by `cameraId`. For an unknown camera, stream, capture, profile, settings and
    calibration operations fail with `CameraNotOpen`, `close` and stop operations have no effect,
    and observations are unavailable.
    """
    async def list_cameras(self, )-> Result[_ts2x_builtins.list[CameraDeviceInfo], TransportError]:
        """Lists all cameras of the robot.
        
        Returns:
            The device information of every camera.
        """
        ...
    async def list_camera_ids(self, )-> Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]:
        """Lists the identifiers of all cameras of the robot.
        
        Returns:
            The identifiers of every camera.
        """
        ...
    async def get_device_info(self, camera_id: _ts2x_builtins.str)-> Result[Optional[CameraDeviceInfo], TransportError]:
        """Gets the device information of a camera; see rosa.hardware.Camera.get_device_info.
        
        Args:
            camera_id: Identifier of the camera.
        
        Returns:
            The device information, or `none` when the camera is unknown.
        """
        ...
    async def open(self, camera_id: _ts2x_builtins.str)-> Result[None, CameraControlError | TransportError]:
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
        ...
    async def close(self, camera_id: _ts2x_builtins.str)-> Result[None, TransportError]:
        """Closes a camera; see rosa.hardware.Camera.close.
        
        Args:
            camera_id: Identifier of the camera.
        """
        ...
    def observe_status(self, camera_id: _ts2x_builtins.str)-> StateView[CameraStatus, TransportError]:
        """Observes the status of a camera; see rosa.hardware.Camera.observe_status.
        
        Args:
            camera_id: Identifier of the camera.
        
        Returns:
            The status view of the camera.
        """
        ...
    async def start_streams(self, camera_id: _ts2x_builtins.str, stream_ids: _ts2x_builtins.list[_ts2x_builtins.str])-> Result[None, StreamControlError | TransportError]:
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
        ...
    async def stop_streams(self, camera_id: _ts2x_builtins.str, stream_ids: _ts2x_builtins.list[_ts2x_builtins.str])-> Result[None, TransportError]:
        """Stops streams of a camera; see rosa.hardware.Camera.stop_streams.
        
        Args:
            camera_id: Identifier of the camera.
            stream_ids: Identifiers of the streams to stop.
        """
        ...
    async def stop_all_streams(self, camera_id: _ts2x_builtins.str)-> Result[None, TransportError]:
        """Stops every active stream of a camera; see rosa.hardware.Camera.stop_all_streams.
        
        Args:
            camera_id: Identifier of the camera.
        """
        ...
    async def capture_frame(self, camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str)-> Result[CameraFrame, CaptureError | TransportError]:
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
        ...
    async def capture_frames(self, camera_id: _ts2x_builtins.str, stream_ids: _ts2x_builtins.list[_ts2x_builtins.str])-> Result[_ts2x_builtins.list[CameraFrame], CaptureError | TransportError]:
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
        ...
    def stream_frames(self, camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str)-> EventStream[CameraFrame, TransportError]:
        """Streams the frames of an active stream; see rosa.hardware.Camera.stream_frames.
        
        Args:
            camera_id: Identifier of the camera.
            stream_id: Identifier of the stream.
        
        Returns:
            The frames produced after subscription.
        """
        ...
    async def list_supported_stream_profiles(self, camera_id: _ts2x_builtins.str)-> Result[_ts2x_builtins.list[StreamProfile], TransportError]:
        """Lists the profiles supported by a camera; see rosa.hardware.Camera.list_supported_stream_profiles.
        
        Args:
            camera_id: Identifier of the camera.
        
        Returns:
            All supported combinations of stream, resolution, frame rate and encoding.
        """
        ...
    async def get_stream_profile(self, camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str)-> Result[Optional[StreamProfile], TransportError]:
        """Gets the profile in effect for a stream; see rosa.hardware.Camera.get_stream_profile.
        
        Args:
            camera_id: Identifier of the camera.
            stream_id: Identifier of the stream.
        
        Returns:
            The current profile, or `none` when the stream has not been configured.
        """
        ...
    async def set_stream_profile(self, camera_id: _ts2x_builtins.str, profile: StreamProfile)-> Result[None, StreamProfileError | TransportError]:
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
        ...
    def observe_stream_settings(self, camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str)-> StateView[StreamSettings, TransportError]:
        """Observes the settings in effect for a stream; see rosa.hardware.Camera.observe_stream_settings.
        
        Args:
            camera_id: Identifier of the camera.
            stream_id: Identifier of the stream.
        
        Returns:
            The settings view of the stream.
        """
        ...
    async def set_stream_settings(self, camera_id: _ts2x_builtins.str, settings: StreamSettings)-> Result[None, StreamSettingsError | TransportError]:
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
        ...
    async def list_calibrations(self, camera_id: _ts2x_builtins.str)-> Result[_ts2x_builtins.list[CameraCalibration], TransportError]:
        """Lists the calibrations of all streams of a camera; see rosa.hardware.Camera.list_calibrations.
        
        Args:
            camera_id: Identifier of the camera.
        
        Returns:
            One calibration per calibrated stream.
        """
        ...
    def observe_calibration(self, camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str)-> StateView[CameraCalibration, TransportError]:
        """Observes the calibration of a stream; see rosa.hardware.Camera.observe_calibration.
        
        Args:
            camera_id: Identifier of the camera.
            stream_id: Identifier of the stream.
        
        Returns:
            The calibration view of the stream.
        """
        ...
    async def set_calibration(self, camera_id: _ts2x_builtins.str, calibration: CameraCalibration)-> Result[None, CalibrationError | TransportError]:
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
        ...


@dataclass(frozen=True, kw_only=True)
class CameraDeviceInfo:
    """Static description of a camera device."""
    #: Stable logical identifier configured by the product.
    camera_id: _ts2x_builtins.str
    #: Sensor arrangement of the camera.
    type_: CameraType
    #: Device vendor, when known.
    vendor: Optional[_ts2x_builtins.str]
    #: Device model, when known.
    model: Optional[_ts2x_builtins.str]
    #: Streams the camera can produce.
    supported_streams: _ts2x_builtins.list[StreamDescriptor]


class CameraType(enum.IntEnum):
    """Sensor arrangements of a camera."""
    monocular = 0
    stereo = 1
    rgbd = 2
    stereo_rgbd = 3
    tof = 4


@dataclass(frozen=True, kw_only=True)
class StreamDescriptor:
    """Description of one stream a camera can produce."""
    #: Identifier of the stream, unique within the camera.
    stream_id: _ts2x_builtins.str
    #: Kind of image the stream carries.
    type_: StreamType
    #: Position on the camera of the sensor producing the stream.
    viewpoint: Viewpoint


class StreamType(enum.IntEnum):
    """Kinds of images carried by a stream."""
    monochrome = 0
    color = 1
    depth = 2
    infrared = 3
    confidence = 4


class Viewpoint(enum.IntEnum):
    """Position on the camera of the sensor producing a stream."""
    center = 0
    left = 1
    right = 2


class CameraControlError(enum.IntEnum):
    """Errors of opening a camera."""
    device_not_found = 0
    device_disconnected = 1
    permission_denied = 2
    device_busy = 3
    hardware_fault = 4
    timeout = 5


@dataclass(frozen=True, kw_only=True)
class CameraStatus:
    """Status of a camera at one moment."""
    #: Identifier of the camera.
    camera_id: _ts2x_builtins.str
    #: Time at which the status was produced.
    timestamp: _ts2x_builtins.int
    #: Lifecycle state of the camera.
    state: CameraState
    #: Identifiers of the running streams.
    active_streams: _ts2x_builtins.list[_ts2x_builtins.str]


class CameraState(enum.IntEnum):
    """Lifecycle states of a camera."""
    closed = 0
    open = 1
    streaming = 2
    faulted = 3


class StreamControlError(enum.IntEnum):
    """Errors of starting streams."""
    camera_not_open = 0
    stream_not_found = 1
    stream_already_active = 2
    device_busy = 3
    hardware_fault = 4


@dataclass(frozen=True, kw_only=True)
class CameraFrame:
    """One image of a stream, following ROS `sensor_msgs/Image`.
    
    Depth images follow ROS REP 118, in millimeters for `16UC1` and meters for `32FC1`.
    """
    #: Identifier of the stream that produced the frame.
    stream_id: _ts2x_builtins.str
    #: Name of the coordinate frame of the sensor, as used by TF.
    frame_id: _ts2x_builtins.str
    #: Time at which the image was captured.
    timestamp: _ts2x_builtins.int
    #: Image height in pixels.
    height: _ts2x_builtins.int
    #: Image width in pixels.
    width: _ts2x_builtins.int
    #: Pixel encoding as a ROS encoding name, such as `rgb8`, `mono8`, `16UC1` or `32FC1`.
    encoding: _ts2x_builtins.str
    #: Whether multi-byte pixel values are big-endian.
    is_big_endian: _ts2x_builtins.bool
    #: Length of one image row in bytes.
    step: _ts2x_builtins.int
    #: Pixel data of `step` times `height` bytes.
    data: _ts2x_builtins.bytes


class CaptureError(enum.IntEnum):
    """Errors of capturing frames."""
    camera_not_open = 0
    stream_not_found = 1
    stream_not_active = 2
    timeout = 3
    hardware_fault = 4


@dataclass(frozen=True, kw_only=True)
class StreamProfile:
    """Output format of a stream."""
    #: Identifier of the stream.
    stream_id: _ts2x_builtins.str
    #: Kind of image; must match the stream descriptor.
    type_: StreamType
    #: Sensor position; must match the stream descriptor.
    viewpoint: Viewpoint
    #: Image width in pixels.
    width: _ts2x_builtins.int
    #: Image height in pixels.
    height: _ts2x_builtins.int
    #: Frame rate in frames per second.
    frame_rate: _ts2x_builtins.int
    #: Pixel encoding as a ROS encoding name.
    encoding: _ts2x_builtins.str


class StreamProfileError(enum.IntEnum):
    """Errors of setting a stream profile."""
    camera_not_open = 0
    stream_not_found = 1
    stream_already_active = 2
    unsupported_profile = 3
    device_busy = 4
    hardware_fault = 5


@dataclass(frozen=True, kw_only=True)
class StreamSettings:
    """Image acquisition settings of a stream.
    
    When read, a `none` field is not supported by the stream. When written, a `none` field
    keeps its current value.
    """
    #: Identifier of the stream.
    stream_id: _ts2x_builtins.str
    #: Whether the device controls exposure automatically.
    auto_exposure: Optional[_ts2x_builtins.bool]
    #: Exposure time in microseconds; conflicts with enabling automatic exposure.
    exposure_time_us: Optional[_ts2x_builtins.int]
    #: Sensor gain as a device-specific dimensionless factor.
    gain: Optional[_ts2x_builtins.float]
    #: Whether the device controls white balance automatically.
    auto_white_balance: Optional[_ts2x_builtins.bool]
    #: White balance temperature in kelvins; conflicts with enabling automatic white balance.
    white_balance_temperature: Optional[_ts2x_builtins.int]


class StreamSettingsError(enum.IntEnum):
    """Errors of changing stream settings."""
    camera_not_open = 0
    stream_not_found = 1
    unsupported_parameter = 2
    parameter_out_of_range = 3
    parameter_conflict = 4
    hardware_fault = 5


@dataclass(frozen=True, kw_only=True)
class CameraCalibration:
    """Intrinsic calibration of a stream, following ROS `sensor_msgs/CameraInfo`.
    
    Matrices are stored in row-major order. For the right sensor of a stereo pair, the
    projection matrix carries the baseline translation `Tx`.
    """
    #: Identifier of the calibrated stream.
    stream_id: _ts2x_builtins.str
    #: Name of the coordinate frame of the sensor, as used by TF.
    frame_id: _ts2x_builtins.str
    #: Time at which the calibration was produced.
    timestamp: _ts2x_builtins.int
    #: Calibrated image height in pixels.
    height: _ts2x_builtins.int
    #: Calibrated image width in pixels.
    width: _ts2x_builtins.int
    #: Distortion model, such as `plumb_bob`, `rational_polynomial` or `equidistant`.
    distortion_model: _ts2x_builtins.str
    #: Distortion coefficients of the distortion model.
    d: _ts2x_builtins.list[_ts2x_builtins.float]
    #: 3x3 intrinsic camera matrix.
    k: _ts2x_builtins.list[_ts2x_builtins.float]
    #: 3x3 rectification matrix.
    r: _ts2x_builtins.list[_ts2x_builtins.float]
    #: 3x4 projection matrix.
    p: _ts2x_builtins.list[_ts2x_builtins.float]
    #: Horizontal binning factor; `0` and `1` both mean no binning.
    binning_x: _ts2x_builtins.int
    #: Vertical binning factor; `0` and `1` both mean no binning.
    binning_y: _ts2x_builtins.int
    #: Region of the full image that is captured.
    roi: RegionOfInterest


@dataclass(frozen=True, kw_only=True)
class RegionOfInterest:
    """A rectangular subwindow of the full image.
    
    All-zero offsets and sizes denote the full image.
    """
    #: Leftmost pixel of the region.
    x_offset: _ts2x_builtins.int
    #: Topmost pixel of the region.
    y_offset: _ts2x_builtins.int
    #: Height of the region in pixels.
    height: _ts2x_builtins.int
    #: Width of the region in pixels.
    width: _ts2x_builtins.int
    #: Whether the region applies to the rectified image instead of the raw image.
    do_rectify: _ts2x_builtins.bool


class CalibrationError(enum.IntEnum):
    """Errors of setting a calibration."""
    camera_not_open = 0
    stream_not_found = 1
    invalid_calibration_data = 2
    persistence_failed = 3



