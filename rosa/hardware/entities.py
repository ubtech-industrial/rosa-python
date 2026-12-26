"""Hand-written single-device entity facades over hardware services."""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import Callable
from typing import Any, TypeVar

from rosa import (
    CallError,
    Duration,
    ErrorInfo,
    EventSink,
    EventStream,
    StateSink,
    StateView,
)
from rosa.hardware import camera as camera_api
from rosa.hardware import imu as imu_api
from rosa.hardware import joint as joint_api
from rosa.hardware import lidar_2d as lidar_api
from rosa.remote import TransportError
from rosa.runtime.bindings import ServiceSelector
from rosa.runtime.result import Result

T = TypeVar("T")
E = TypeVar("E")


def _required(value: T | None, reason: Any, message: str) -> T:
    """Turn a missing optional service value into a declared CallError."""
    if value is None:
        code = int(reason) if isinstance(reason, int) else 0
        raise CallError(ErrorInfo(reason, code, message))
    return value


def _fault_info(error: CallError, allowed_reasons: tuple[type[Any], ...]) -> ErrorInfo[Any]:
    """Preserve declared domain/transport errors; map unexpected reasons to UNKNOWN."""
    if isinstance(error.reason, allowed_reasons):
        return error.failure
    return ErrorInfo(
        TransportError.UNKNOWN,
        error.code,
        error.message,
        error.retry_after,
        error.details,
    )


def _event_stream(
    invoke: Callable[[], Any],
    allowed_reasons: tuple[type[Any], ...],
) -> EventStream[T, E]:
    """Return a service ``EventStream`` directly, wrapping only async or failing providers."""
    try:
        handle = invoke()
    except CallError as error:
        fault = _fault_info(error, allowed_reasons)

        async def fail(sink: EventSink[T, E]) -> None:
            sink.emit_fault(fault)
            sink.complete()

        return EventStream.from_source(fail)
    if isinstance(handle, EventStream):
        return handle

    async def activate(sink: EventSink[T, E]) -> None:
        resolved = handle
        try:
            if inspect.isawaitable(resolved):
                resolved = await resolved
        except asyncio.CancelledError:
            raise
        except CallError as error:
            sink.emit_fault(_fault_info(error, allowed_reasons))
            sink.complete()
            return
        if resolved is None:
            sink.complete()
            return
        async with resolved.subscribe() as subscription:
            async for frame in subscription:
                sink.emit_frame(frame)
        sink.complete()

    return EventStream.from_source(activate)


def _state_view(
    invoke: Callable[[], Any],
    allowed_reasons: tuple[type[Any], ...],
) -> StateView[T, E]:
    """Return a service ``StateView`` directly, wrapping only async or failing providers."""
    try:
        handle = invoke()
    except CallError as error:
        fault = _fault_info(error, allowed_reasons)

        async def fail(sink: StateSink[T, E]) -> None:
            sink.invalidate(fault)
            sink.complete()

        return StateView.from_source(fail)
    if isinstance(handle, StateView):
        return handle

    async def activate(sink: StateSink[T, E]) -> None:
        resolved = handle
        try:
            if inspect.isawaitable(resolved):
                resolved = await resolved
        except asyncio.CancelledError:
            raise
        except CallError as error:
            sink.invalidate(_fault_info(error, allowed_reasons))
            sink.complete()
            return
        if resolved is None:
            sink.complete()
            return
        async with resolved.subscribe() as subscription:
            async for frame in subscription:
                sink.publish(frame)
        sink.complete()

    return StateView.from_source(activate)


class CameraEntity:
    """Adapts the multi-camera ``CameraService`` to one ``Camera``.

    The camera id is a product device id injected into every service call. It
    is not a Registry instance, and constructing this entity performs no
    discovery or registration.
    """

    def __init__(self, service: camera_api.CameraService, camera_id: camera_api.CameraId) -> None:
        self._service = service
        self._camera_id = camera_id

    @property
    def camera_id(self) -> camera_api.CameraId:
        """Return the bound camera identifier."""
        return self._camera_id

    @property
    def status(
        self,
    ) -> StateView[camera_api.CameraStatus, camera_api.CameraError | TransportError]:
        """Observe live status updates for this camera."""
        return _state_view(
            lambda: self._service.observe_status(self._camera_id),
            (camera_api.CameraError, TransportError),
        )

    @property
    def calibration(
        self,
    ) -> StateView[camera_api.CameraCalibration | None, camera_api.CameraError | TransportError]:
        """Observe active optical calibration updates for this camera."""
        return _state_view(
            lambda: self._service.observe_calibration(self._camera_id),
            (camera_api.CameraError, TransportError),
        )

    async def query_descriptor(self) -> camera_api.CameraDescriptor:
        """Query static hardware specifications and supported stream profiles."""
        descriptor = await self._service.query_descriptor(self._camera_id)
        return _required(
            descriptor,
            camera_api.CameraError.camera_not_found,
            f"unknown camera: {self._camera_id}",
        )

    def observe_frames(
        self, stream_ids: list[camera_api.StreamId]
    ) -> EventStream[camera_api.CameraFrameSet, camera_api.CameraError | TransportError]:
        """Continuously stream synchronized frame sets from the specified streams."""
        return _event_stream(
            lambda: self._service.observe_frames(self._camera_id, stream_ids),
            (camera_api.CameraError, TransportError),
        )

    async def capture_frames(
        self,
        stream_ids: list[camera_api.StreamId],
        timeout: Duration | None = None,
    ) -> camera_api.CameraFrameSet:
        """Capture the next synchronized frame set from the specified streams."""
        return await self._service.capture_frames(self._camera_id, stream_ids, timeout)

    async def query_stream_profile(
        self, stream_id: camera_api.StreamId
    ) -> camera_api.StreamProfile:
        """Query the output profile currently active for a stream."""
        return await self._service.query_stream_profile(
            camera_api.CameraStreamKey(camera_id=self._camera_id, stream_id=stream_id)
        )

    async def set_stream_profile(
        self, stream_id: camera_api.StreamId, profile: camera_api.StreamProfile
    ) -> None:
        """Apply a complete advertised stream profile on this camera."""
        await self._service.set_stream_profile(
            camera_api.CameraStreamKey(camera_id=self._camera_id, stream_id=stream_id),
            profile,
        )


class ImuEntity:
    """Adapts the multi-IMU ``ImuService`` to one ``Imu``."""

    def __init__(self, service: imu_api.ImuService, imu_id: imu_api.ImuId) -> None:
        self._service = service
        self._imu_id = imu_id

    @property
    def imu_id(self) -> imu_api.ImuId:
        """Return the bound IMU identifier."""
        return self._imu_id

    @property
    def measurements(
        self,
    ) -> EventStream[imu_api.ImuMeasurement, imu_api.ImuError | TransportError]:
        """Return the continuous measurement stream for this IMU."""
        return _event_stream(
            lambda: self._service.observe_measurements(self._imu_id),
            (imu_api.ImuError, TransportError),
        )

    @property
    def status(self) -> StateView[imu_api.ImuStatus, imu_api.ImuError | TransportError]:
        """Observe health and calibration status for this IMU."""
        return _state_view(
            lambda: self._service.observe_status(self._imu_id),
            (imu_api.ImuError, TransportError),
        )

    async def query_descriptor(self) -> imu_api.ImuDescriptor:
        """Query static hardware specifications for this IMU."""
        descriptor = await self._service.query_descriptor(self._imu_id)
        return _required(
            descriptor,
            imu_api.ImuError.imu_not_found,
            f"unknown imu: {self._imu_id}",
        )


class Lidar2DEntity:
    """Adapts the multi-lidar ``Lidar2DService`` to one ``Lidar2D``."""

    def __init__(
        self,
        service: lidar_api.Lidar2DService,
        lidar_id: lidar_api.Lidar2DId,
    ) -> None:
        self._service = service
        self._lidar_id = lidar_id

    @property
    def lidar_id(self) -> lidar_api.Lidar2DId:
        """Return the bound 2D lidar identifier."""
        return self._lidar_id

    @property
    def scans(
        self,
    ) -> EventStream[lidar_api.LaserScan, lidar_api.Lidar2DError | TransportError]:
        """Return the continuous scan stream for this lidar."""
        return _event_stream(
            lambda: self._service.observe_scans(self._lidar_id),
            (lidar_api.Lidar2DError, TransportError),
        )

    @property
    def status(
        self,
    ) -> StateView[lidar_api.Lidar2DStatus, lidar_api.Lidar2DError | TransportError]:
        """Observe operational status for this lidar."""
        return _state_view(
            lambda: self._service.observe_status(self._lidar_id),
            (lidar_api.Lidar2DError, TransportError),
        )

    async def query_descriptor(self) -> lidar_api.Lidar2DDescriptor:
        """Query static hardware specifications for this lidar."""
        descriptor = await self._service.query_descriptor(self._lidar_id)
        return _required(
            descriptor,
            lidar_api.Lidar2DError.lidar2_d_not_found,
            f"unknown lidar: {self._lidar_id}",
        )

    async def set_scan_frequency(self, frequency_hz: float) -> None:
        """Configure the scan frequency in Hertz."""
        await self._service.set_scan_frequency(self._lidar_id, frequency_hz)


class JointEntity:
    """Adapts the multi-joint ``JointControlService`` to one joint.

    Selects a joint in each call, and ``set_target`` rejects a target for
    another joint with ``joint_not_found`` before sending anything.
    """

    def __init__(self, service: joint_api.JointControlService, joint_id: joint_api.JointId) -> None:
        self._service = service
        self._joint_id = joint_id

    @property
    def joint_id(self) -> joint_api.JointId:
        """Return the bound joint identifier."""
        return self._joint_id

    @property
    def states(
        self,
    ) -> StateView[joint_api.JointStatesSnapshot, joint_api.JointControlError | TransportError]:
        """Observe combined drive status and measured motion state for this joint."""
        return _state_view(
            lambda: self._service.observe_joint_states([self._joint_id]),
            (joint_api.JointControlError, TransportError),
        )

    async def query_descriptor(self) -> joint_api.JointDescriptor:
        """Query static kinematic and limit metadata for this joint."""
        descriptor = await self._service.query_joint_descriptor(self._joint_id)
        return _required(
            descriptor,
            joint_api.JointControlError.joint_not_found,
            f"unknown joint: {self._joint_id}",
        )

    async def enable(self) -> None:
        """Enable the drive for this joint."""
        await self._service.enable([self._joint_id])

    async def disable(self) -> None:
        """Disable the drive for this joint."""
        await self._service.disable([self._joint_id])

    async def stop_controlled(self) -> None:
        """Request an immediate Level-2 controlled stop for this joint."""
        await self._service.stop_controlled([self._joint_id])

    async def set_target(
        self,
        target: joint_api.JointTarget,
        watchdog_timeout: Duration | None = None,
    ) -> None:
        """Command a target for this joint."""
        if target.joint_id != self._joint_id:
            raise CallError(
                ErrorInfo(
                    joint_api.JointControlError.joint_not_found,
                    int(joint_api.JointControlError.joint_not_found),
                    f"target joint {target.joint_id!r} is not {self._joint_id!r}",
                )
            )
        await self._service.set_targets([target], watchdog_timeout)


async def make_camera_entity(
    context: Any, entity_id: str, selector: ServiceSelector
) -> Result[CameraEntity, Any]:
    """Build one camera entity from the caller's service selector."""
    service = await context.get_system_service(camera_api.CameraService, selector)
    if service.error is not None:
        return Result(error=service.error)
    return Result(value=CameraEntity(service.value, entity_id))


async def make_imu_entity(
    context: Any, entity_id: str, selector: ServiceSelector
) -> Result[ImuEntity, Any]:
    """Build one IMU entity from the caller's service selector."""
    service = await context.get_system_service(imu_api.ImuService, selector)
    if service.error is not None:
        return Result(error=service.error)
    return Result(value=ImuEntity(service.value, entity_id))


async def make_lidar_2d_entity(
    context: Any, entity_id: str, selector: ServiceSelector
) -> Result[Lidar2DEntity, Any]:
    """Build one 2D lidar entity from the caller's service selector."""
    service = await context.get_system_service(lidar_api.Lidar2DService, selector)
    if service.error is not None:
        return Result(error=service.error)
    return Result(value=Lidar2DEntity(service.value, entity_id))


async def make_joint_entity(
    context: Any, entity_id: str, selector: ServiceSelector
) -> Result[JointEntity, Any]:
    """Build one joint entity from the caller's service selector."""
    service = await context.get_system_service(joint_api.JointControlService, selector)
    if service.error is not None:
        return Result(error=service.error)
    return Result(value=JointEntity(service.value, entity_id))


__all__ = [
    "CameraEntity",
    "ImuEntity",
    "JointEntity",
    "Lidar2DEntity",
    "make_camera_entity",
    "make_imu_entity",
    "make_joint_entity",
    "make_lidar_2d_entity",
]
