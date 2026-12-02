"""Generated gRPC bindings for the C++ Behavior services and Python SkillHost."""

from __future__ import annotations

from typing import Any

from rosa import Failure, Result
from rosa.behavior.skill_catalog import SkillCatalog
from rosa.behavior.internal.skill_host import SkillHost
from rosa.behavior.internal.skill_execution_gateway import SkillExecutionGateway
from rosa.behavior.internal.skill_registry import SkillRegistry
from rosa.behavior.workflow_scheduler import WorkflowScheduler
from rosa.behavior.workflow_store import WorkflowStore
from rosa.behavior.system.skill_scheduler import SkillScheduler
from rosa.runtime.bindings import (
    BindingCatalog,
    BindingFailure,
    ImplementationBinding,
    ServiceBinding,
)
from rosa.service.service_types import ServiceKey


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
    from rosa.behavior.internal.skill_catalog_proxy import SkillCatalogClient
    from rosa.behavior.internal.skill_execution_gateway_proxy import (
        SkillExecutionGatewayClient,
    )
    from rosa.behavior.internal.skill_registry_proxy import SkillRegistryClient
    from rosa.behavior.internal.workflow_scheduler_proxy import WorkflowSchedulerClient
    from rosa.behavior.internal.workflow_store_proxy import WorkflowStoreClient
    from rosa.behavior.system.internal.skill_scheduler_proxy import SkillSchedulerClient

    bindings: tuple[ServiceBinding[Any], ...] = (
        ServiceBinding(
            interface=SkillRegistry,
            key=ServiceKey(
                ns="behavior.grpc",
                name="SkillRegistry",
                instance=behavior_instance,
            ),
            contract_version="1",
            protocol_fqn="rosa.behavior.grpc.SkillRegistry",
            grpc_proxy_factory=SkillRegistryClient,
        ),
        ServiceBinding(
            interface=SkillExecutionGateway,
            key=ServiceKey(
                ns="behavior.grpc",
                name="SkillExecutionGateway",
                instance=behavior_instance,
            ),
            contract_version="1",
            protocol_fqn="rosa.behavior.grpc.SkillExecutionGateway",
            grpc_proxy_factory=SkillExecutionGatewayClient,
        ),
        ServiceBinding(
            interface=SkillCatalog,
            key=ServiceKey(
                ns="behavior.grpc",
                name="SkillCatalog",
                instance=behavior_instance,
            ),
            contract_version="1",
            protocol_fqn="rosa.behavior.grpc.SkillCatalog",
            grpc_proxy_factory=SkillCatalogClient,
        ),
        ServiceBinding(
            interface=WorkflowScheduler,
            key=ServiceKey(
                ns="behavior.grpc",
                name="WorkflowScheduler",
                instance=behavior_instance,
            ),
            contract_version="1",
            protocol_fqn="rosa.behavior.grpc.WorkflowScheduler",
            grpc_proxy_factory=WorkflowSchedulerClient,
        ),
        ServiceBinding(
            interface=SkillScheduler,
            key=ServiceKey(
                ns="behavior.system.grpc",
                name="SkillScheduler",
                instance=behavior_instance,
            ),
            contract_version="1",
            protocol_fqn="rosa.behavior.system.grpc.SkillScheduler",
            grpc_proxy_factory=SkillSchedulerClient,
        ),
        ServiceBinding(
            interface=WorkflowStore,
            key=ServiceKey(
                ns="behavior.grpc",
                name="WorkflowStore",
                instance=behavior_instance,
            ),
            contract_version="1",
            protocol_fqn="rosa.behavior.grpc.WorkflowStore",
            grpc_proxy_factory=WorkflowStoreClient,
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


def add_skill_host_service_binding(
    catalog: BindingCatalog,
    provider_id: str,
) -> Result[None, BindingFailure]:
    """Add the local Python SkillHost server and implementation factory."""
    from rosa.behavior.internal.skill_host_proxy import SkillHostClient
    from rosa.behavior.internal.skill_host_servicer import (
        SkillHostServicer,
        add_skill_host_to_server,
    )
    from rosa.behavior.runtime.skill_host_service import SkillHostService

    binding = ServiceBinding(
        interface=SkillHost,
        key=ServiceKey(ns="behavior.grpc", name="SkillHost", instance=provider_id),
        contract_version="1",
        protocol_fqn="rosa.behavior.grpc.SkillHost",
        grpc_proxy_factory=SkillHostClient,
        servicer_factory=SkillHostServicer,
        add_servicer=add_skill_host_to_server,
    )
    added = catalog.add_service(binding)
    if added.error is not None:
        return added
    implementation = ImplementationBinding(
        implementation=SkillHostService,
        interface=SkillHost,
        factory=lambda host: host,
    )
    return catalog.add_implementation(implementation)
