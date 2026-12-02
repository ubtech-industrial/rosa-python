"""Convenience bindings for current ROSA gRPC hardware service interfaces."""

from __future__ import annotations

from typing import Any, Mapping

from rosa import Failure, Result
from rosa.hardware.camera import CameraService
from rosa.hardware.chassis import Chassis
from rosa.hardware.entities import (
    CameraEntity,
    ImuSensorEntity,
    JointEntity,
    Lidar2DSensorEntity,
    make_camera_entity,
    make_imu_sensor_entity,
    make_joint_entity,
    make_lidar_2d_sensor_entity,
)
from rosa.hardware.imu import ImuSensorService
from rosa.hardware.joint import JointControlService
from rosa.hardware.lidar_2d import Lidar2DSensorService
from rosa.runtime.bindings import (
    BindingFailure,
    BindingCatalog,
    BroadcastAllSuccess,
    EntityBinding,
    ServiceBinding,
)
from rosa.service.service_types import ServiceKey


def add_hardware_bindings(
    catalog: BindingCatalog,
    provider_instances: Mapping[type[Any], str | None],
) -> Result[None, BindingFailure]:
    """Adds explicit gRPC bindings for selected hardware interfaces.

    Args:
        catalog: Mutable binding catalog used by a `RosaRuntime`.
        provider_instances: Exact ROSA `rosa.instance` for each service type,
            or `None` to leave it unpinned and select candidates per call.
            Only listed services are bound; an unspecified provider is never
            selected by taking the first Registry result.

    Returns:
        A value result, or a ``BindingFailure`` when the request is invalid.
    """
    from rosa.hardware.internal.camera_service_proxy import CameraServiceClient
    from rosa.hardware.internal.chassis_proxy import ChassisClient
    from rosa.hardware.internal.imu_sensor_service_proxy import ImuSensorServiceClient
    from rosa.hardware.internal.joint_control_service_proxy import (
        JointControlServiceClient,
    )
    from rosa.hardware.internal.lidar2_d_sensor_service_proxy import (
        Lidar2DSensorServiceClient,
    )

    specs: dict[type[Any], tuple[str, str, Any]] = {
        CameraService: (
            "CameraService",
            "rosa.hardware.grpc.CameraService",
            CameraServiceClient,
        ),
        Chassis: ("Chassis", "rosa.hardware.grpc.Chassis", ChassisClient),
        ImuSensorService: (
            "ImuSensorService",
            "rosa.hardware.grpc.ImuSensorService",
            ImuSensorServiceClient,
        ),
        JointControlService: (
            "JointControlService",
            "rosa.hardware.grpc.JointControlService",
            JointControlServiceClient,
        ),
        Lidar2DSensorService: (
            "Lidar2DSensorService",
            "rosa.hardware.grpc.Lidar2DSensorService",
            Lidar2DSensorServiceClient,
        ),
    }
    unknown = set(provider_instances).difference(specs)
    if unknown:
        return Result(
            error=Failure(
                BindingFailure.INVALID_SERVICE,
                int(BindingFailure.INVALID_SERVICE),
                f"unsupported hardware service types: {unknown!r}",
            )
        )
    pending = []
    for interface, instance in provider_instances.items():
        if instance == "":
            return Result(
                error=Failure(
                    BindingFailure.INVALID_SERVICE,
                    int(BindingFailure.INVALID_SERVICE),
                    f"provider instance is empty for {interface!r}",
                )
            )
        name, protocol_fqn, grpc_proxy_factory = specs[interface]
        binding = ServiceBinding(
            interface=interface,
            key=ServiceKey(
                ns="hardware.grpc",
                name=name,
                instance=instance or "",
            ),
            contract_version="1",
            protocol_fqn=protocol_fqn,
            grpc_proxy_factory=grpc_proxy_factory,
            method_policies=(
                {"start_scanning": BroadcastAllSuccess()}
                if interface is Lidar2DSensorService
                else {}
            ),
        )
        validation = binding.validate()
        if validation.error is not None:
            return validation
        pending.append(binding)
    for binding in pending:
        added = catalog.add_service(binding)
        if added.error is not None:
            return added
    return Result()


def add_hardware_entity_bindings(
    catalog: BindingCatalog,
    entities: tuple[type[Any], ...] | None = None,
) -> Result[None, BindingFailure]:
    """Adds explicit client-side entity bindings for hardware services.

    Args:
        catalog: Mutable binding catalog used by a `RosaRuntime`.
        entities: Entity classes to bind. Defaults to `CameraEntity`,
            `ImuSensorEntity`, `JointEntity`, and `Lidar2DSensorEntity`.

    Returns:
        A value result, or a ``BindingFailure`` for unsupported or duplicate
        entity types.
    """
    factories = {
        CameraEntity: make_camera_entity,
        ImuSensorEntity: make_imu_sensor_entity,
        JointEntity: make_joint_entity,
        Lidar2DSensorEntity: make_lidar_2d_sensor_entity,
    }
    selected = tuple(factories) if entities is None else entities
    unknown = set(selected).difference(factories)
    if unknown:
        return Result(
            error=Failure(
                BindingFailure.INVALID_SERVICE,
                int(BindingFailure.INVALID_SERVICE),
                f"unsupported hardware entity types: {unknown!r}",
            )
        )
    pending = [
        EntityBinding(entity=entity, factory=factories[entity]) for entity in selected
    ]
    for binding in pending:
        validation = binding.validate()
        if validation.error is not None:
            return validation
    for binding in pending:
        added = catalog.add_entity(binding)
        if added.error is not None:
            return added
    return Result()
