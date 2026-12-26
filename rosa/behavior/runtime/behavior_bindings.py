"""Generated gRPC bindings for the C++ Behavior services."""

from __future__ import annotations

from typing import Any

from rosa.behavior._internal.skill_host_gateway import SkillHostGateway
from rosa.remote import ServiceBinding as RemoteServiceBinding
from rosa.runtime.bindings import (
    BindingCatalog,
    BindingFailure,
    ServiceBinding,
)
from rosa.runtime.result import Failure, Result
from rosa.service.service_types import ServiceKey


def _internal_remote_binding(
    interface: type[Any],
    client_cls: type[Any],
    servicer_cls: type[Any] | None = None,
) -> RemoteServiceBinding[Any]:
    return RemoteServiceBinding(
        interface,
        client_cls.METADATA,
        create_client=client_cls,
        create_routed_client=lambda resolver, scope=None: client_cls(resolver).with_route_scope(
            scope or {}
        ),
        register_to=(
            (lambda server, impl: servicer_cls(impl).register_to(server))
            if servicer_cls is not None
            else None
        ),
    )


def add_behavior_bindings(
    catalog: BindingCatalog, behavior_instance: str
) -> Result[None, BindingFailure]:
    """Add C++ Behavior client bindings pinned to one Provider instance.

    Args:
        catalog: Mutable catalog to populate before Runtime startup.
        behavior_instance: Exact `rosa.instance` used by all related Behavior
            service keys so sessions and execution calls stay on one Provider.

    """
    if not behavior_instance:
        return Result(
            error=Failure(
                BindingFailure.INVALID_SERVICE,
                int(BindingFailure.INVALID_SERVICE),
                "behavior_instance must be explicit and non-empty",
            )
        )
    from rosa.behavior._internal.skill_catalog_binding import SKILL_CATALOG_BINDING
    from rosa.behavior._internal.skill_host_gateway_client import SkillHostGatewayClient
    from rosa.behavior._internal.skill_host_gateway_servicer import SkillHostGatewayServicer
    from rosa.behavior._internal.skill_scheduler_binding import SKILL_SCHEDULER_BINDING
    from rosa.behavior._internal.workflow_scheduler_binding import WORKFLOW_SCHEDULER_BINDING
    from rosa.behavior._internal.workflow_store_binding import WORKFLOW_STORE_BINDING

    host_gateway_binding = _internal_remote_binding(
        SkillHostGateway,
        SkillHostGatewayClient,
        SkillHostGatewayServicer,
    )

    bindings: tuple[ServiceBinding[Any], ...] = (
        ServiceBinding.from_remote(
            host_gateway_binding,
            key=ServiceKey(
                ns="behavior.grpc",
                name="SkillHostGateway",
                instance=behavior_instance,
            ),
        ),
        ServiceBinding.from_remote(
            SKILL_CATALOG_BINDING,
            key=ServiceKey(
                ns="behavior.grpc",
                name="SkillCatalog",
                instance=behavior_instance,
            ),
        ),
        ServiceBinding.from_remote(
            WORKFLOW_SCHEDULER_BINDING,
            key=ServiceKey(
                ns="behavior.grpc",
                name="WorkflowScheduler",
                instance=behavior_instance,
            ),
        ),
        ServiceBinding.from_remote(
            SKILL_SCHEDULER_BINDING,
            key=ServiceKey(
                ns="behavior.grpc",
                name="SkillScheduler",
                instance=behavior_instance,
            ),
        ),
        ServiceBinding.from_remote(
            WORKFLOW_STORE_BINDING,
            key=ServiceKey(
                ns="behavior.grpc",
                name="WorkflowStore",
                instance=behavior_instance,
            ),
        ),
    )
    for binding in bindings:
        validation = binding.validate()
        if validation.error is not None:
            return validation
    for binding in bindings:
        added = catalog.add_service(binding)
        if added.error is not None:
            return added
    return Result()
