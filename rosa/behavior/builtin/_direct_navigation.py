"""Python interface and gRPC client for the C++ MapRepository service."""

from __future__ import annotations

import asyncio
import inspect
import math
from dataclasses import dataclass
from typing import Any, Protocol

import grpc

from rosa import Failure, Result, TransportError
from rosa.geometry.geometry_types import Point as GeometryPoint
from rosa.geometry.geometry_types import Pose, Quaternion
from rosa.hardware.chassis import Chassis, ChassisKinematicType, ChassisVelocity
from rosa.runtime.bindings import BindingCatalog, BindingFailure, ServiceBinding
from rosa.service.service_types import EndpointKind, ServiceKey


@dataclass(frozen=True)
class Point:
    x: float
    y: float


@dataclass(frozen=True)
class ConnectionNode:
    id: str
    angle: float


@dataclass(frozen=True)
class Marker:
    id: str
    type: int
    name: str
    position: Point
    rotation: float
    start_angle: float
    end_angle: float
    is_clockwise: bool
    is_entry_exit: bool
    has_connection_data: bool
    connected_nodes: tuple[ConnectionNode, ...]


@dataclass(frozen=True)
class LineSegment:
    start: Point
    end: Point


@dataclass(frozen=True)
class Polygon:
    points: tuple[Point, ...]


@dataclass(frozen=True)
class RobotMap:
    id: str
    name: str
    uuid: str
    w: int
    h: int
    resolution: float
    origin: Point
    base_map: str
    thumbnail: str
    markers: tuple[Marker, ...]
    virtual_walls: tuple[LineSegment, ...]
    nogo_zones: tuple[Polygon, ...]
    created_at: int
    updated_at: int


class MapRepository(Protocol):
    """Read maps from the C++ ROSA service ``rosanext.navigation/map-repository``."""

    async def find_map_by_uuid(self, uuid: str) -> Result[RobotMap | None, TransportError]:
        """Return the map with this UUID, or ``None`` when it does not exist."""
        ...


def _point(value: Any) -> Point:
    return Point(x=value.x, y=value.y)


def _robot_map(value: Any) -> RobotMap:
    return RobotMap(
        id=value.id,
        name=value.name,
        uuid=value.uuid,
        w=value.w,
        h=value.h,
        resolution=value.resolution,
        origin=_point(value.origin),
        base_map=value.base_map,
        thumbnail=value.thumbnail,
        markers=tuple(
            Marker(
                id=marker.id,
                type=marker.type,
                name=marker.name,
                position=_point(marker.position),
                rotation=marker.rotation,
                start_angle=marker.start_angle,
                end_angle=marker.end_angle,
                is_clockwise=marker.is_clockwise,
                is_entry_exit=marker.is_entry_exit,
                has_connection_data=marker.has_connection_data,
                connected_nodes=tuple(
                    ConnectionNode(id=node.id, angle=node.angle) for node in marker.connected_nodes
                ),
            )
            for marker in value.markers
        ),
        virtual_walls=tuple(
            LineSegment(start=_point(wall.start), end=_point(wall.end))
            for wall in value.virtual_walls
        ),
        nogo_zones=tuple(
            Polygon(points=tuple(_point(point) for point in zone.points))
            for zone in value.nogo_zones
        ),
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


class _MapRepositoryProxy:
    def __init__(self, channel: grpc.aio.Channel, unary_timeout: float) -> None:
        from . import _map_repository_pb2_grpc

        self._stub = _map_repository_pb2_grpc.MapRepositoryStub(channel)
        self._unary_timeout = unary_timeout

    async def find_map_by_uuid(self, uuid: str) -> Result[RobotMap | None, TransportError]:
        from ._map_repository_pb2 import MapRepositoryFindMapByUuidRequest

        request = MapRepositoryFindMapByUuidRequest(uuid=uuid)
        call = self._stub.FindMapByUuid(request, timeout=self._unary_timeout)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            code_name = getattr(error.code(), "name", "UNKNOWN")
            reason = TransportError.__members__.get(code_name, TransportError.UNKNOWN)
            status = error.code().value
            return Result(
                error=Failure(
                    reason=reason,
                    code=int(status[0]),
                    message=error.details() or code_name,
                )
            )
        if not response.HasField("value"):
            return Result(value=None)
        return Result(value=_robot_map(response.value))


class MapRepositoryClient:
    """Runtime factory for the discovered MapRepository gRPC endpoint."""

    def __init__(self, channel: grpc.aio.Channel, *, unary_timeout: float) -> None:
        self.proxy = _MapRepositoryProxy(channel, unary_timeout)


def add_map_repository_bindings(
    catalog: BindingCatalog,
) -> Result[None, BindingFailure]:
    """Binds the external map lookup service used by the conveyor root Skill."""
    return catalog.add_service(
        ServiceBinding(
            interface=MapRepository,
            key=ServiceKey(
                ns="rosanext.navigation",
                name="map-repository",
                instance="",
            ),
            contract_version=None,
            protocol_fqn=None,
            channel=EndpointKind.grpc,
            grpc_proxy_factory=MapRepositoryClient,
        )
    )


class DirectChassisNavigator:
    """Moves the chassis to map poses using odometry feedback and velocity commands."""

    def __init__(
        self,
        chassis: Chassis,
        *,
        timeout_seconds: float = 120.0,
        position_tolerance: float = 0.05,
        angle_tolerance: float = 0.07,
    ) -> None:
        self._chassis = chassis
        self._timeout_seconds = timeout_seconds
        self._position_tolerance = position_tolerance
        self._angle_tolerance = angle_tolerance

    async def set_map_origin(self, x: float, y: float, yaw: float) -> None:
        result = await self._chassis.reset_odometry(_pose(x, y, yaw))
        if result.error is not None:
            raise RuntimeError(f"could not align chassis odometry: {result.error.message}")

    async def stop(self) -> None:
        result = await self._chassis.stop()
        if result.error is not None:
            raise RuntimeError(f"could not stop chassis: {result.error.message}")

    async def go_to(
        self,
        x: float,
        y: float,
        yaw: float,
        *,
        continue_event: asyncio.Event | None = None,
        stop_event: asyncio.Event | None = None,
    ) -> bool:
        info = await self._chassis.get_device_info()
        if info.error is not None:
            raise RuntimeError(f"could not read chassis capabilities: {info.error.message}")
        capabilities = info.value
        if capabilities is None:
            raise RuntimeError("chassis returned no capabilities")
        if capabilities.kinematic_type == ChassisKinematicType.ackermann:
            raise RuntimeError("direct navigation does not support Ackermann chassis")
        max_x = min(capabilities.max_linear_speed_x, 0.35)
        max_y = min(capabilities.max_linear_speed_y, 0.25)
        max_yaw = min(capabilities.max_angular_speed_z, 0.5)
        if max_x <= 0 or max_yaw <= 0:
            raise RuntimeError("chassis reports unusable velocity limits")

        observation = self._chassis.observe_odometry()
        if inspect.isawaitable(observation):
            observation = await observation
        try:
            async with observation.subscribe() as updates:
                async with asyncio.timeout(self._timeout_seconds):
                    while True:
                        if stop_event is not None and stop_event.is_set():
                            return False
                        if continue_event is not None:
                            await continue_event.wait()
                        frame = await asyncio.wait_for(anext(updates), timeout=3.0)
                        if frame.value is None:
                            issue = frame.issue.message if frame.issue else frame.kind
                            raise RuntimeError(f"chassis odometry unavailable: {issue}")
                        pose = frame.value.pose.pose
                        current_x = pose.position.x
                        current_y = pose.position.y
                        current_yaw = _yaw(pose.orientation)
                        dx = x - current_x
                        dy = y - current_y
                        distance = math.hypot(dx, dy)
                        yaw_error = _angle_delta(yaw, current_yaw)
                        if (
                            distance <= self._position_tolerance
                            and abs(yaw_error) <= self._angle_tolerance
                        ):
                            return True

                        if capabilities.kinematic_type in (
                            ChassisKinematicType.omnidirectional,
                            ChassisKinematicType.mecanum,
                        ):
                            forward = math.cos(current_yaw) * dx + math.sin(current_yaw) * dy
                            lateral = -math.sin(current_yaw) * dx + math.cos(current_yaw) * dy
                            linear_x = _clip(0.8 * forward, max_x)
                            linear_y = _clip(0.8 * lateral, max_y)
                        else:
                            bearing = (
                                math.atan2(dy, dx) if distance > self._position_tolerance else yaw
                            )
                            heading_error = _angle_delta(bearing, current_yaw)
                            linear_x = (
                                0.0
                                if distance <= self._position_tolerance or abs(heading_error) > 0.25
                                else min(max_x, max(0.08, 0.7 * distance))
                            )
                            yaw_error = (
                                heading_error if distance > self._position_tolerance else yaw_error
                            )
                            linear_y = 0.0

                        command = await self._chassis.drive(
                            ChassisVelocity(
                                linear_x=linear_x,
                                linear_y=linear_y,
                                angular_z=_clip(1.2 * yaw_error, max_yaw),
                            ),
                            500_000_000,
                        )
                        if command.error is not None:
                            raise RuntimeError(f"chassis drive failed: {command.error.message}")
                        await asyncio.sleep(0.1)
        finally:
            await self._chassis.stop()


def _pose(x: float, y: float, yaw: float) -> Pose:
    return Pose(
        position=GeometryPoint(x=x, y=y, z=0.0),
        orientation=Quaternion(x=0.0, y=0.0, z=math.sin(yaw / 2), w=math.cos(yaw / 2)),
    )


def _yaw(orientation: Quaternion) -> float:
    return math.atan2(
        2 * (orientation.w * orientation.z + orientation.x * orientation.y),
        1 - 2 * (orientation.y * orientation.y + orientation.z * orientation.z),
    )


def _angle_delta(target: float, current: float) -> float:
    return (target - current + math.pi) % (2 * math.pi) - math.pi


def _clip(value: float, limit: float) -> float:
    return max(-limit, min(limit, value))
