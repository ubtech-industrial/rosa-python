"""Convenience bindings for current ROSA gRPC hardware service interfaces."""

from __future__ import annotations

from typing import Any, Mapping

from rosa.hardware.camera import CameraService
from rosa.hardware.chassis import Chassis
from rosa.hardware.dexterous_hand import DexterousHandService
from rosa.hardware.end_effector_mount import EndEffectorMountService
from rosa.hardware.entities import (
    CameraEntity,
    ImuEntity,
    JointEntity,
    Lidar2DEntity,
    make_camera_entity,
    make_imu_entity,
    make_joint_entity,
    make_lidar_2d_entity,
)
from rosa.hardware.gripper import GripperService
from rosa.hardware.imu import ImuService
from rosa.hardware.joint import JointControlService
from rosa.hardware.lidar_2d import Lidar2DService
from rosa.hardware.suction_gripper import SuctionGripperService
from rosa.runtime.bindings import (
    BindingCatalog,
    BindingFailure,
    EntityBinding,
    ServiceBinding,
)
from rosa.runtime.result import Failure, Result
from rosa.service.service_types import ServiceKey


def add_hardware_bindings(
    catalog: BindingCatalog,
    provider_instances: Mapping[type[Any], str | None],
) -> Result[None, BindingFailure]:
    """Add explicit gRPC bindings for selected hardware interfaces.

    Args:
        catalog: Mutable binding catalog used by a `RosaRuntime`.
        provider_instances: Exact ROSA `rosa.instance` for each service type,
            or `None` to leave it unpinned and select candidates per call.
            Only listed services are bound; an unspecified provider is never
            selected by taking the first Registry result.

    Returns:
        A value result, or a ``BindingFailure`` when the request is invalid.

    """
    from rosa.hardware._internal.camera_service_binding import CAMERA_SERVICE_BINDING
    from rosa.hardware._internal.chassis_binding import CHASSIS_BINDING
    from rosa.hardware._internal.dexterous_hand_service_binding import (
        DEXTEROUS_HAND_SERVICE_BINDING,
    )
    from rosa.hardware._internal.end_effector_mount_service_binding import (
        END_EFFECTOR_MOUNT_SERVICE_BINDING,
    )
    from rosa.hardware._internal.gripper_service_binding import GRIPPER_SERVICE_BINDING
    from rosa.hardware._internal.imu_service_binding import IMU_SERVICE_BINDING
    from rosa.hardware._internal.joint_control_service_binding import (
        JOINT_CONTROL_SERVICE_BINDING,
    )
    from rosa.hardware._internal.lidar2_d_service_binding import (
        LIDAR2_D_SERVICE_BINDING,
    )
    from rosa.hardware._internal.suction_gripper_service_binding import (
        SUCTION_GRIPPER_SERVICE_BINDING,
    )

    specs: dict[type[Any], tuple[str, Any]] = {
        CameraService: ("CameraService", CAMERA_SERVICE_BINDING),
        Chassis: ("Chassis", CHASSIS_BINDING),
        DexterousHandService: ("DexterousHandService", DEXTEROUS_HAND_SERVICE_BINDING),
        EndEffectorMountService: ("EndEffectorMountService", END_EFFECTOR_MOUNT_SERVICE_BINDING),
        GripperService: ("GripperService", GRIPPER_SERVICE_BINDING),
        ImuService: ("ImuService", IMU_SERVICE_BINDING),
        JointControlService: ("JointControlService", JOINT_CONTROL_SERVICE_BINDING),
        Lidar2DService: ("Lidar2DService", LIDAR2_D_SERVICE_BINDING),
        SuctionGripperService: ("SuctionGripperService", SUCTION_GRIPPER_SERVICE_BINDING),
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
        name, remote_binding = specs[interface]
        binding = ServiceBinding.from_remote(
            remote_binding,
            key=ServiceKey(
                ns="hardware.grpc",
                name=name,
                instance=instance or "",
            ),
            contract_version="1",
            method_policies={},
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
    """Add explicit client-side entity bindings for hardware services.

    Args:
        catalog: Mutable binding catalog used by a `RosaRuntime`.
        entities: Entity classes to bind. Defaults to `CameraEntity`,
            `ImuEntity`, `JointEntity`, and `Lidar2DEntity`.

    Returns:
        A value result, or a ``BindingFailure`` for unsupported or duplicate
        entity types.

    """
    factories = {
        CameraEntity: make_camera_entity,
        ImuEntity: make_imu_entity,
        JointEntity: make_joint_entity,
        Lidar2DEntity: make_lidar_2d_entity,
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
    pending = [EntityBinding(entity=entity, factory=factories[entity]) for entity in selected]
    for binding in pending:
        validation = binding.validate()
        if validation.error is not None:
            return validation
    for binding in pending:
        added = catalog.add_entity(binding)
        if added.error is not None:
            return added
    return Result()
