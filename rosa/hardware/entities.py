"""Hand-written single-device entity facades over hardware services."""

from __future__ import annotations

import inspect
from collections.abc import AsyncIterator, Callable
from typing import Any, TypeVar

from rosa import (
    Event,
    EventStream,
    Failure,
    Issue,
    Result,
    Snapshot,
    StateView,
    TransportError,
)
from rosa.hardware import camera as camera_api
from rosa.hardware import imu as imu_api
from rosa.hardware import joint as joint_api
from rosa.hardware import lidar_2d as lidar_api
from rosa.runtime.bindings import ServiceSelector

T = TypeVar("T")


def _required(value: T | None, message: str) -> Result[T, TransportError]:
    """Turns a missing optional service value into a declared failure."""
    if value is None:
        return Result(error=Failure(TransportError.NOT_FOUND, 0, message))
    return Result(value=value)


def _event_stream(
    invoke: Callable[[], Any],
) -> EventStream[T, TransportError]:
    """Adapts a service stream to one EventStream handle."""

    async def frames() -> AsyncIterator[Event[T, TransportError]]:
        handle = invoke()
        if inspect.isawaitable(handle):
            handle = await handle
        if isinstance(handle, Result):
            if handle.error is not None:
                yield Event(
                    "issue",
                    issue=Issue(
                        TransportError.UNAVAILABLE,
                        int(getattr(handle.error, "code", 0) or 0),
                        getattr(
                            handle.error,
                            "message",
                            repr(handle.error),
                        ),
                    ),
                )
                return
            handle = handle.value
        if handle is None:
            return
        async with handle.subscribe() as subscription:
            async for frame in subscription:
                yield frame

    return EventStream(frames, remote=True)


def _state_view(
    invoke: Callable[[], Any],
) -> StateView[T, TransportError]:
    """Adapts a service state view to one StateView handle."""

    async def snapshots() -> AsyncIterator[Snapshot[T, TransportError]]:
        handle = invoke()
        if inspect.isawaitable(handle):
            handle = await handle
        if isinstance(handle, Result):
            if handle.error is not None:
                yield Snapshot(
                    "unavailable",
                    issue=Issue(
                        TransportError.UNAVAILABLE,
                        int(getattr(handle.error, "code", 0) or 0),
                        getattr(
                            handle.error,
                            "message",
                            repr(handle.error),
                        ),
                    ),
                )
                return
            handle = handle.value
        if handle is None:
            return
        async with handle.subscribe() as subscription:
            async for frame in subscription:
                yield frame

    return StateView(snapshots, remote=True)


class CameraEntity:
    """Adapts the multi-camera ``CameraService`` to one ``Camera``.

    The camera id is a product device id injected into every service call. It
    is not a Registry instance, and constructing this entity performs no
    discovery or registration.
    """

    def __init__(self, service: camera_api.CameraService, camera_id: str) -> None:
        self._service = service
        self._camera_id = camera_id

    @property
    def camera_id(self) -> str:
        return self._camera_id

    async def get_device_info(
        self,
    ) -> Result[camera_api.CameraDeviceInfo, TransportError]:
        result = await self._service.get_device_info(self._camera_id)
        if result.error is not None:
            return result
        return _required(result.value, f"unknown camera: {self._camera_id}")

    async def open(
        self,
    ) -> Result[None, camera_api.CameraControlError | TransportError]:
        return await self._service.open(self._camera_id)

    async def close(self) -> Result[None, TransportError]:
        return await self._service.close(self._camera_id)

    def observe_status(
        self,
    ) -> StateView[camera_api.CameraStatus, TransportError]:
        return _state_view(lambda: self._service.observe_status(self._camera_id))

    async def start_streams(
        self, stream_ids: list[str]
    ) -> Result[None, camera_api.StreamControlError | TransportError]:
        return await self._service.start_streams(self._camera_id, stream_ids)

    async def stop_streams(self, stream_ids: list[str]) -> Result[None, TransportError]:
        return await self._service.stop_streams(self._camera_id, stream_ids)

    async def stop_all_streams(self) -> Result[None, TransportError]:
        return await self._service.stop_all_streams(self._camera_id)

    async def capture_frame(
        self, stream_id: str
    ) -> Result[
        camera_api.CameraFrame,
        camera_api.CaptureError | TransportError,
    ]:
        return await self._service.capture_frame(self._camera_id, stream_id)

    async def capture_frames(
        self, stream_ids: list[str]
    ) -> Result[
        list[camera_api.CameraFrame],
        camera_api.CaptureError | TransportError,
    ]:
        return await self._service.capture_frames(self._camera_id, stream_ids)

    def stream_frames(
        self, stream_id: str
    ) -> EventStream[camera_api.CameraFrame, TransportError]:
        return _event_stream(
            lambda: self._service.stream_frames(self._camera_id, stream_id)
        )

    async def list_supported_stream_profiles(
        self,
    ) -> Result[list[camera_api.StreamProfile], TransportError]:
        return await self._service.list_supported_stream_profiles(self._camera_id)

    async def get_stream_profile(
        self, stream_id: str
    ) -> Result[camera_api.StreamProfile | None, TransportError]:
        return await self._service.get_stream_profile(self._camera_id, stream_id)

    async def set_stream_profile(
        self, profile: camera_api.StreamProfile
    ) -> Result[None, camera_api.StreamProfileError | TransportError]:
        return await self._service.set_stream_profile(self._camera_id, profile)

    def observe_stream_settings(
        self, stream_id: str
    ) -> StateView[camera_api.StreamSettings, TransportError]:
        return _state_view(
            lambda: self._service.observe_stream_settings(self._camera_id, stream_id)
        )

    async def set_stream_settings(
        self, settings: camera_api.StreamSettings
    ) -> Result[None, camera_api.StreamSettingsError | TransportError]:
        return await self._service.set_stream_settings(self._camera_id, settings)

    async def list_calibrations(
        self,
    ) -> Result[list[camera_api.CameraCalibration], TransportError]:
        return await self._service.list_calibrations(self._camera_id)

    def observe_calibration(
        self, stream_id: str
    ) -> StateView[camera_api.CameraCalibration, TransportError]:
        return _state_view(
            lambda: self._service.observe_calibration(self._camera_id, stream_id)
        )

    async def set_calibration(
        self, calibration: camera_api.CameraCalibration
    ) -> Result[None, camera_api.CalibrationError | TransportError]:
        return await self._service.set_calibration(self._camera_id, calibration)


class ImuSensorEntity:
    """Adapts the multi-sensor ``ImuSensorService`` to one ``ImuSensor``."""

    def __init__(self, service: imu_api.ImuSensorService, sensor_id: str) -> None:
        self._service = service
        self._sensor_id = sensor_id

    @property
    def sensor_id(self) -> str:
        return self._sensor_id

    @property
    def measurements(
        self,
    ) -> EventStream[imu_api.ImuMeasurement, TransportError]:
        return _event_stream(
            lambda: self._service.subscribe_measurements(self._sensor_id)
        )

    async def get_device_info(
        self,
    ) -> Result[imu_api.ImuDeviceInfo, TransportError]:
        result = await self._service.get_device_info(self._sensor_id)
        if result.error is not None:
            return result
        return _required(result.value, f"unknown imu sensor: {self._sensor_id}")

    async def get_latest_measurement(
        self,
    ) -> Result[imu_api.ImuMeasurement | None, TransportError]:
        return await self._service.get_latest_measurement(self._sensor_id)

    def observe_status(
        self,
    ) -> StateView[imu_api.ImuSensorStatus, TransportError]:
        return _state_view(lambda: self._service.observe_status(self._sensor_id))

    async def calibrate_zero_bias(
        self, duration: int
    ) -> Result[None, imu_api.ImuCalibrationError | TransportError]:
        return await self._service.calibrate_zero_bias(self._sensor_id, duration)


class Lidar2DSensorEntity:
    """Adapts the multi-sensor ``Lidar2DSensorService`` to one sensor."""

    def __init__(
        self,
        service: lidar_api.Lidar2DSensorService,
        sensor_id: str,
    ) -> None:
        self._service = service
        self._sensor_id = sensor_id

    @property
    def sensor_id(self) -> str:
        return self._sensor_id

    @property
    def scans(
        self,
    ) -> EventStream[lidar_api.LaserScan, TransportError]:
        return _event_stream(lambda: self._service.subscribe_scans(self._sensor_id))

    async def get_device_info(
        self,
    ) -> Result[lidar_api.Lidar2DDeviceInfo, TransportError]:
        result = await self._service.get_device_info(self._sensor_id)
        if result.error is not None:
            return result
        return _required(result.value, f"unknown lidar sensor: {self._sensor_id}")

    async def start_scanning(
        self,
    ) -> Result[None, lidar_api.ScanControlError | TransportError]:
        return await self._service.start_scanning(self._sensor_id)

    async def stop_scanning(self) -> Result[None, TransportError]:
        return await self._service.stop_scanning(self._sensor_id)

    async def set_scan_frequency(
        self, frequency_hz: float
    ) -> Result[None, lidar_api.ScanFrequencyError | TransportError]:
        return await self._service.set_scan_frequency(self._sensor_id, frequency_hz)

    async def get_latest_scan(
        self,
    ) -> Result[lidar_api.LaserScan | None, TransportError]:
        return await self._service.get_latest_scan(self._sensor_id)

    def observe_status(
        self,
    ) -> StateView[lidar_api.Lidar2DStatus, TransportError]:
        return _state_view(lambda: self._service.observe_status(self._sensor_id))


class JointEntity:
    """Adapts the multi-joint ``JointControlService`` to one joint.

    Selects a joint in each call, and ``set_target`` rejects a target for
    another joint
    with ``joint_not_found`` before sending anything.
    """

    def __init__(self, service: joint_api.JointControlService, joint_id: str) -> None:
        self._service = service
        self._joint_id = joint_id

    @property
    def joint_id(self) -> str:
        return self._joint_id

    async def enable(
        self,
    ) -> Result[None, joint_api.EnableJointError | TransportError]:
        return await self._service.enable([self._joint_id])

    async def disable(self) -> Result[None, TransportError]:
        return await self._service.disable([self._joint_id])

    def observe_states(
        self,
    ) -> StateView[joint_api.JointStateGroup, TransportError]:
        return _state_view(lambda: self._service.observe_states([self._joint_id]))

    def observe_statuses(
        self,
    ) -> StateView[joint_api.JointStatusGroup, TransportError]:
        return _state_view(lambda: self._service.observe_statuses([self._joint_id]))

    async def set_target(
        self, target: joint_api.JointTarget
    ) -> Result[None, joint_api.SetJointTargetError | TransportError]:
        if target.joint_id != self._joint_id:
            return Result(
                error=Failure(
                    joint_api.SetJointTargetError.joint_not_found,
                    0,
                    f"target joint {target.joint_id!r} is not {self._joint_id!r}",
                )
            )
        return await self._service.set_targets([target])


async def make_camera_entity(
    context: Any, entity_id: str, selector: ServiceSelector
) -> Result[CameraEntity, Any]:
    """Builds one camera entity from the caller's service selector."""
    service = await context.get_system_service(camera_api.CameraService, selector)
    if service.error is not None:
        return Result(error=service.error)
    return Result(value=CameraEntity(service.value, entity_id))


async def make_imu_sensor_entity(
    context: Any, entity_id: str, selector: ServiceSelector
) -> Result[ImuSensorEntity, Any]:
    """Builds one IMU entity from the caller's service selector."""
    service = await context.get_system_service(imu_api.ImuSensorService, selector)
    if service.error is not None:
        return Result(error=service.error)
    return Result(value=ImuSensorEntity(service.value, entity_id))


async def make_lidar_2d_sensor_entity(
    context: Any, entity_id: str, selector: ServiceSelector
) -> Result[Lidar2DSensorEntity, Any]:
    """Builds one 2D lidar entity from the caller's service selector."""
    service = await context.get_system_service(lidar_api.Lidar2DSensorService, selector)
    if service.error is not None:
        return Result(error=service.error)
    return Result(value=Lidar2DSensorEntity(service.value, entity_id))


async def make_joint_entity(
    context: Any, entity_id: str, selector: ServiceSelector
) -> Result[JointEntity, Any]:
    """Builds one joint entity from the caller's service selector."""
    service = await context.get_system_service(joint_api.JointControlService, selector)
    if service.error is not None:
        return Result(error=service.error)
    return Result(value=JointEntity(service.value, entity_id))


__all__ = [
    "CameraEntity",
    "ImuSensorEntity",
    "JointEntity",
    "Lidar2DSensorEntity",
    "make_camera_entity",
    "make_imu_sensor_entity",
    "make_joint_entity",
    "make_lidar_2d_sensor_entity",
]
