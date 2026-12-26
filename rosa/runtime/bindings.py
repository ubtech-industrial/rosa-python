"""Explicit type bindings corresponding to ROSA C++ traits and factories."""

from __future__ import annotations

import operator
from collections.abc import Awaitable
from dataclasses import dataclass, field
from enum import IntEnum
from types import MappingProxyType
from typing import Any, Callable, Generic, Mapping, Protocol, TypeVar

from rosa.remote import ServiceBinding as RemoteServiceBinding
from rosa.runtime.hosting import ServiceHost
from rosa.runtime.result import Failure, Result
from rosa.service.service_types import EndpointKind, Iceoryx2Locator, ServiceKey

T = TypeVar("T")
InterfaceT = TypeVar("InterfaceT")


class BindingFailure(IntEnum):
    """Local binding and selector failure reasons."""

    INVALID_SERVICE = 0
    INVALID_CONTRACT = 1
    INVALID_PROTOCOL = 2
    UNSUPPORTED_CHANNEL = 3
    INVALID_FACTORY = 4
    INVALID_SERVICER = 5
    INVALID_POLICY = 6
    INVALID_SELECTOR = 7
    DUPLICATE_INTERFACE = 8
    DUPLICATE_KEY = 9
    NOT_BOUND = 10
    FROZEN = 11


def _failure(reason: BindingFailure, message: str) -> Failure[BindingFailure]:
    return Failure(reason, int(reason), message)


@dataclass(frozen=True)
class BroadcastAllSuccess:
    """Calls every matching provider; a void Result succeeds only if all do."""


@dataclass(frozen=True)
class BroadcastAllEqual:
    """Calls every matching provider and requires equal successful values."""

    compare: Callable[[Any, Any], bool] = operator.eq


BroadcastPolicy = BroadcastAllSuccess | BroadcastAllEqual


class GrpcProxyFactory(Protocol):
    """Builds a gRPC client from a Session or channel."""

    def __call__(self, session: Any, /) -> Any:
        """Construct a gRPC proxy for a session or channel."""
        ...


class DirectProxyFactory(Protocol):
    """Builds a direct client from the Runtime node and selected locator."""

    def __call__(
        self,
        node: Any,
        locator: Iceoryx2Locator,
        *,
        iox2: Any,
    ) -> Any:
        """Construct a direct proxy for a node and locator."""
        ...


@dataclass(frozen=True)
class ServiceBinding(Generic[InterfaceT]):
    """Defines an interface's exact ROSA identity and transport adapters.

    Construction never fails. Call :meth:`validate` and propagate its
    ``Result`` before using the binding.

    Args:
        interface: Python interface or Protocol type used by application code.
        key: Full service identity, including a pinned provider instance.
        contract_version: Exact version stored in `rosa.contract_version`, or
            ``None`` for external interfaces without ROSA contract metadata.
        protocol_fqn: gRPC service FQN in the endpoint descriptor, or ``None``
            when the external interface does not advertise one.
        grpc_proxy_factory: Builds a client wrapper from a gRPC channel and
            the Runtime's unary RPC timeout.
        direct_proxy_factory: Builds a direct client from the shared Runtime
            node, selected endpoint locator, and iceoryx2 module.
        servicer_factory: Wraps a local implementation in a generated servicer.
        add_servicer: Registers the generated servicer on a gRPC server.
        provider_factory: Creates an owned transport host for this binding. The
            host starts when a local implementation is registered and stops
            when its ServiceLease closes.
        channel: Fixed transport selected from the service descriptor.
        method_policies: Explicit per-method call policies. Methods omitted
            from this mapping retain the default single-provider behavior.
        locator_validator: Optional transport-specific endpoint check. It runs
            after endpoint selection and before the proxy factory, so invalid
            direct locators never construct a proxy.

    """

    interface: type[InterfaceT]
    key: ServiceKey
    contract_version: str | None
    protocol_fqn: str | None
    grpc_proxy_factory: GrpcProxyFactory | None = None
    direct_proxy_factory: DirectProxyFactory | None = None
    servicer_factory: Callable[[Any], Any] | None = None
    add_servicer: Callable[[Any, Any], None] | None = None
    provider_factory: Callable[[Any], Result[ServiceHost, Any]] | None = None
    channel: EndpointKind = EndpointKind.grpc
    method_policies: Mapping[str, BroadcastPolicy] = field(default_factory=dict)
    locator_validator: Callable[[Any], Result[None, Any]] | None = None
    remote_binding: RemoteServiceBinding[InterfaceT] | None = None

    @classmethod
    def from_remote(
        cls,
        remote_binding: RemoteServiceBinding[InterfaceT],
        *,
        key: ServiceKey,
        contract_version: str | None = "1",
        method_policies: Mapping[str, BroadcastPolicy] = MappingProxyType({}),
        servicer_factory: Callable[[Any], Any] | None = None,
        add_servicer: Callable[[Any, Any], None] | None = None,
    ) -> ServiceBinding[InterfaceT]:
        """Construct a Runtime ``ServiceBinding`` from a ts2x-generated remote binding."""
        return cls(
            interface=remote_binding.interface,
            key=key,
            contract_version=contract_version,
            protocol_fqn=remote_binding.metadata.wire_service_fqn,
            grpc_proxy_factory=remote_binding.create_client,
            servicer_factory=servicer_factory,
            add_servicer=add_servicer,
            channel=EndpointKind.grpc,
            method_policies=method_policies,
            remote_binding=remote_binding,
        )

    def __post_init__(self) -> None:
        """Freeze method policies after construction."""
        object.__setattr__(self, "method_policies", MappingProxyType(dict(self.method_policies)))

    def validate(self) -> Result[None, BindingFailure]:
        """Check the binding without raising."""
        if not self.key.ns or not self.key.name:
            return Result(
                error=_failure(
                    BindingFailure.INVALID_SERVICE,
                    "ServiceBinding requires namespace and service name",
                )
            )
        if self.contract_version == "":
            return Result(
                error=_failure(
                    BindingFailure.INVALID_CONTRACT,
                    "contract_version must be non-empty or None",
                )
            )
        if self.channel is EndpointKind.grpc and self.protocol_fqn == "":
            return Result(
                error=_failure(
                    BindingFailure.INVALID_PROTOCOL,
                    "protocol_fqn must be non-empty or None",
                )
            )
        if self.channel not in (EndpointKind.grpc, EndpointKind.iceoryx2):
            return Result(
                error=_failure(
                    BindingFailure.UNSUPPORTED_CHANNEL,
                    f"unsupported ROSA channel: {self.channel!r}",
                )
            )
        selected_proxy_factory = (
            self.grpc_proxy_factory
            if self.channel is EndpointKind.grpc
            else self.direct_proxy_factory
        )
        if not callable(selected_proxy_factory):
            return Result(
                error=_failure(
                    BindingFailure.INVALID_FACTORY,
                    f"a {self.channel.name} proxy factory is required",
                )
            )
        if (self.channel is EndpointKind.grpc and self.direct_proxy_factory is not None) or (
            self.channel is EndpointKind.iceoryx2 and self.grpc_proxy_factory is not None
        ):
            return Result(
                error=_failure(
                    BindingFailure.INVALID_FACTORY,
                    "proxy factory does not match the binding channel",
                )
            )
        if self.grpc_proxy_factory is not None and not callable(self.grpc_proxy_factory):
            return Result(
                error=_failure(
                    BindingFailure.INVALID_FACTORY,
                    "grpc_proxy_factory must be callable",
                )
            )
        if self.direct_proxy_factory is not None and not callable(self.direct_proxy_factory):
            return Result(
                error=_failure(
                    BindingFailure.INVALID_FACTORY,
                    "direct_proxy_factory must be callable",
                )
            )
        if self.locator_validator is not None and not callable(self.locator_validator):
            return Result(
                error=_failure(
                    BindingFailure.INVALID_FACTORY,
                    "locator_validator must be callable",
                )
            )
        if (self.servicer_factory is None) != (self.add_servicer is None):
            return Result(
                error=_failure(
                    BindingFailure.INVALID_SERVICER,
                    "servicer_factory and add_servicer must be configured together",
                )
            )
        if self.provider_factory is not None and not callable(self.provider_factory):
            return Result(
                error=_failure(
                    BindingFailure.INVALID_FACTORY,
                    "provider_factory must be callable",
                )
            )
        policies = dict(self.method_policies)
        if any(not name for name in policies):
            return Result(
                error=_failure(
                    BindingFailure.INVALID_POLICY,
                    "method policy names must not be empty",
                )
            )
        if any(
            not isinstance(policy, (BroadcastAllSuccess, BroadcastAllEqual))
            for policy in policies.values()
        ):
            return Result(
                error=_failure(
                    BindingFailure.INVALID_POLICY,
                    "method policies must use a supported Broadcast policy",
                )
            )
        if any(
            isinstance(policy, BroadcastAllEqual) and not callable(policy.compare)
            for policy in policies.values()
        ):
            return Result(
                error=_failure(
                    BindingFailure.INVALID_POLICY,
                    "BroadcastAllEqual.compare must be callable",
                )
            )
        if self.remote_binding is not None:
            if not isinstance(self.remote_binding, RemoteServiceBinding):
                return Result(
                    error=_failure(
                        BindingFailure.INVALID_FACTORY,
                        "remote_binding must be a rosa.remote.ServiceBinding",
                    )
                )
            if self.channel is not EndpointKind.grpc:
                return Result(
                    error=_failure(
                        BindingFailure.INVALID_FACTORY,
                        "remote_binding is only supported for gRPC bindings",
                    )
                )
            if self.remote_binding.interface is not self.interface:
                return Result(
                    error=_failure(
                        BindingFailure.INVALID_SERVICE,
                        "remote_binding interface must match ServiceBinding interface",
                    )
                )
        return Result()


@dataclass(frozen=True)
class ImplementationBinding(Generic[T, InterfaceT]):
    """Maps an implementation class to its service interface and local factory."""

    implementation: type[T]
    interface: type[InterfaceT]
    factory: Callable[..., T]

    def validate(self) -> Result[None, BindingFailure]:
        """Validate the implementation binding."""
        if not callable(self.factory):
            return Result(
                error=_failure(
                    BindingFailure.INVALID_FACTORY,
                    "implementation factory must be callable",
                )
            )
        return Result()


@dataclass(frozen=True)
class EntityBinding(Generic[T]):
    """Binds a client-side entity facade to its explicit construction hook.

    This is the Python counterpart of a C++ ``EntityFactory<T>``
    specialization. The entity id is never implicitly treated as a Registry
    service instance, and the entity is not registered anywhere. The factory
    receives the runtime, the validated id and the caller's selector, and is
    responsible for composing whatever service proxies the entity needs.

    The factory may return an entity or a Result directly, or return either
    form from an awaitable. Runtime preserves this behavior and converts
    factory failures into its declared Result failure.
    """

    entity: type[T]
    factory: Callable[
        [Any, str, ServiceSelector],
        T | Result[T, Any] | Awaitable[T | Result[T, Any]],
    ]

    def validate(self) -> Result[None, BindingFailure]:
        """Validate the entity binding."""
        if not isinstance(self.entity, type):
            return Result(
                error=_failure(
                    BindingFailure.INVALID_SERVICE,
                    "entity must be a class",
                )
            )
        if not callable(self.factory):
            return Result(
                error=_failure(
                    BindingFailure.INVALID_FACTORY,
                    "entity factory must be callable",
                )
            )
        return Result()


@dataclass(frozen=True)
class ServiceSelector:
    """Narrows a typed service lookup without changing its wire identity.

    An explicitly pinned ServiceBinding instance is always retained. Selectors
    can further restrict it, or choose candidates when the binding leaves the
    instance empty. Discovery runs for each method call. `require_all_instances`
    verifies the requested discovery snapshot before the call is sent.

    Construction and fluent helpers never fail. Call :meth:`validate` before
    discovery; an invalid selector is returned as a ``Failure``.
    """

    instances: tuple[str, ...] | None = None
    attributes: tuple[tuple[str, tuple[str, ...]], ...] = ()
    require_all_instances: bool = False

    def validate(self) -> Result[None, BindingFailure]:
        """Validate the service selector."""
        if self.instances is not None:
            if not self.instances or any(not value for value in self.instances):
                return Result(
                    error=_failure(
                        BindingFailure.INVALID_SELECTOR,
                        "selector instances must be non-empty",
                    )
                )
            if len(set(self.instances)) != len(self.instances):
                return Result(
                    error=_failure(
                        BindingFailure.INVALID_SELECTOR,
                        "selector instances must be unique",
                    )
                )
        keys = [key for key, _ in self.attributes]
        if any(not key for key in keys) or len(set(keys)) != len(keys):
            return Result(
                error=_failure(
                    BindingFailure.INVALID_SELECTOR,
                    "selector attribute keys must be non-empty and unique",
                )
            )
        if any(not values or any(not value for value in values) for _, values in self.attributes):
            return Result(
                error=_failure(
                    BindingFailure.INVALID_SELECTOR,
                    "selector attribute values must be non-empty",
                )
            )
        if self.require_all_instances and self.instances is None:
            return Result(
                error=_failure(
                    BindingFailure.INVALID_SELECTOR,
                    "require_all_instances needs an explicit instances list",
                )
            )
        return Result()

    @classmethod
    def for_instances(cls, *instances: str) -> ServiceSelector:
        """Select the listed provider instances."""
        return cls(instances=tuple(instances))

    def with_attribute(self, key: str, value: str) -> ServiceSelector:
        """Return a selector requiring an attribute value."""
        return ServiceSelector(
            instances=self.instances,
            attributes=(*self.attributes, (key, (value,))),
            require_all_instances=self.require_all_instances,
        )

    def with_attribute_in(self, key: str, values: tuple[str, ...] | list[str]) -> ServiceSelector:
        """Return a selector allowing any listed attribute value."""
        return ServiceSelector(
            instances=self.instances,
            attributes=(*self.attributes, (key, tuple(values))),
            require_all_instances=self.require_all_instances,
        )

    def requiring_all_instances(self) -> ServiceSelector:
        """Require every listed instance to appear in the discovery result."""
        return ServiceSelector(
            instances=self.instances,
            attributes=self.attributes,
            require_all_instances=True,
        )


class BindingCatalog:
    """Explicit, deterministic registry of service, implementation and entity types."""

    def __init__(self) -> None:
        self._services: dict[type[Any], ServiceBinding[Any]] = {}
        self._implementations: dict[type[Any], ImplementationBinding[Any, Any]] = {}
        self._entities: dict[type[Any], EntityBinding[Any]] = {}
        self._frozen = False

    def add_service(self, binding: ServiceBinding[Any]) -> Result[None, BindingFailure]:
        """Add a unique interface binding."""
        validation = self._ensure_mutable()
        if validation.error is not None:
            return validation
        validation = binding.validate()
        if validation.error is not None:
            return validation
        if binding.interface in self._services:
            return Result(
                error=_failure(
                    BindingFailure.DUPLICATE_INTERFACE,
                    f"interface is already bound: {binding.interface!r}",
                )
            )
        if any(item.key == binding.key for item in self._services.values()):
            return Result(
                error=_failure(
                    BindingFailure.DUPLICATE_KEY,
                    f"ServiceKey is already bound: {binding.key!r}",
                )
            )
        self._services[binding.interface] = binding
        return Result()

    def add_implementation(
        self, binding: ImplementationBinding[Any, Any]
    ) -> Result[None, BindingFailure]:
        """Add one local implementation-to-interface mapping."""
        validation = self._ensure_mutable()
        if validation.error is not None:
            return validation
        validation = binding.validate()
        if validation.error is not None:
            return validation
        if binding.implementation in self._implementations:
            return Result(
                error=_failure(
                    BindingFailure.DUPLICATE_INTERFACE,
                    f"implementation is already bound: {binding.implementation!r}",
                )
            )
        if binding.interface not in self._services:
            return Result(
                error=_failure(
                    BindingFailure.NOT_BOUND,
                    f"interface is not bound: {binding.interface!r}",
                )
            )
        self._implementations[binding.implementation] = binding
        return Result()

    def service(
        self, interface: type[InterfaceT]
    ) -> Result[ServiceBinding[InterfaceT], BindingFailure]:
        """Return a service binding by its exact Python interface type."""
        binding = self._services.get(interface)
        if binding is None:
            return Result(
                error=_failure(
                    BindingFailure.NOT_BOUND,
                    f"interface is not bound: {interface!r}",
                )
            )
        return Result(value=binding)

    def implementation(
        self, implementation: type[T]
    ) -> Result[ImplementationBinding[T, Any], BindingFailure]:
        """Return a local implementation binding by concrete class."""
        binding = self._implementations.get(implementation)
        if binding is None:
            return Result(
                error=_failure(
                    BindingFailure.NOT_BOUND,
                    f"implementation is not bound: {implementation!r}",
                )
            )
        return Result(value=binding)

    def add_entity(self, binding: EntityBinding[Any]) -> Result[None, BindingFailure]:
        """Add one explicit entity construction binding."""
        validation = self._ensure_mutable()
        if validation.error is not None:
            return validation
        validation = binding.validate()
        if validation.error is not None:
            return validation
        if binding.entity in self._entities:
            return Result(
                error=_failure(
                    BindingFailure.DUPLICATE_INTERFACE,
                    f"entity is already bound: {binding.entity!r}",
                )
            )
        self._entities[binding.entity] = binding
        return Result()

    def entity(self, entity: type[T]) -> Result[EntityBinding[T], BindingFailure]:
        """Return an entity binding by its exact Python type.

        A missing entry is the Python counterpart of referencing a C++
        ``EntityFactory<T>`` without a specialization: it is a local
        configuration error, not a Registry lookup.
        """
        binding = self._entities.get(entity)
        if binding is None:
            return Result(
                error=_failure(
                    BindingFailure.NOT_BOUND,
                    f"entity is not bound: {entity!r}",
                )
            )
        return Result(value=binding)

    def freeze(self) -> None:
        """Rejects further mutation after Runtime startup."""
        self._frozen = True

    def _ensure_mutable(self) -> Result[None, BindingFailure]:
        if self._frozen:
            return Result(
                error=_failure(
                    BindingFailure.FROZEN,
                    "BindingCatalog is frozen",
                )
            )
        return Result()
