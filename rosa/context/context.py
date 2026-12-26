"""Public Context operations over a Runtime-owned set of resources."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from rosa.context.service_discovery import ServiceDiscoveryMixin
from rosa.context.service_registration import register_service, unregister_service
from rosa.runtime.result import Result

if TYPE_CHECKING:
    from rosa.runtime.core import RosaRuntime
    from rosa.runtime.runtime_common import RuntimeFailure
    from rosa.runtime.runtime_hosting import ServiceLease
    from rosa.runtime.bindings import ServiceSelector
    from rosa.runtime.hosting import RegistrationOptions
    from rosa.service.service_types import ServiceKey


class Context(ServiceDiscoveryMixin):
    """Resolve services and entities and register services using one Runtime."""

    def __init__(self, runtime: RosaRuntime) -> None:
        self._runtime = runtime

    async def get_system_service(
        self, interface: type[Any], selector: ServiceSelector | None = None
    ) -> Result[Any, RuntimeFailure]:
        """Find a system service using the selected provider."""
        return await self.discover_system_service(interface, selector)

    async def get_system_entity(
        self, entity: type[Any], entity_id: str, selector: ServiceSelector | None = None
    ) -> Result[Any, RuntimeFailure]:
        """Find a system entity by type and identifier."""
        return await self.discover_system_entity(entity, entity_id, selector, context=self)

    async def register_service(
        self,
        implementation: type[Any],
        *factory_args: Any,
        attributes: dict[str, str] | None = None,
        options: RegistrationOptions | None = None,
        **factory_kwargs: Any,
    ) -> Result[ServiceLease, RuntimeFailure]:
        """Register a local service implementation."""
        return await register_service(
            self._runtime,
            implementation,
            *factory_args,
            attributes=attributes,
            options=options,
            **factory_kwargs,
        )


class AppContext(Context):
    """Application view of the Runtime's services and entities."""

    def __init__(self, runtime: RosaRuntime) -> None:
        super().__init__(runtime)


class ServiceRuntimeContext(Context):
    """Provider view of the Runtime's services and registrations."""

    async def unregister_service(self, key: ServiceKey) -> Result[None, RuntimeFailure]:
        """Unregister a locally hosted service by key."""
        return await unregister_service(self._runtime, key)
