"""Service and entity discovery operations."""

from __future__ import annotations

import asyncio
import inspect
import socket
from typing import TYPE_CHECKING, Any

from rosa import (
    CallError,
    ErrorInfo,
    EventSink,
    EventStream,
    StateSink,
    StateView,
)
from rosa.remote import CallKind, ResolvedTarget, RouteScope, Session, TransportError
from rosa.runtime.bindings import (
    BroadcastAllEqual,
    BroadcastAllSuccess,
    ServiceBinding,
    ServiceSelector,
)
from rosa.runtime.resolver import RegistryTargetResolver
from rosa.runtime.result import Failure, Result
from rosa.runtime.runtime_common import (
    RuntimeFailure,
    binding_failure,
    call_external,
    failure,
    registry_resolution_failure,
    resolution_failure,
    same_descriptor,
)
from rosa.runtime.runtime_transports import _is_real_grpc_module
from rosa.service.service_types import (
    EndpointKind,
    EndpointScope,
    ServiceKey,
)

if TYPE_CHECKING:
    from rosa.context.context import Context


def _runtime_call_error(err: Failure[Any]) -> CallError:
    return CallError(ErrorInfo(err.reason, err.code, err.message))


def _camel_to_snake(name: str) -> str:
    chars: list[str] = []
    for index, char in enumerate(name):
        if char.isupper() and index > 0:
            chars.append("_")
        chars.append(char.lower())
    return "".join(chars)


def _observation_kind(
    binding: ServiceBinding[Any],
    name: str,
) -> tuple[str | None, bool]:
    """Identify StateView/EventStream members using ServiceMetadata first."""
    interface = binding.interface
    attr = getattr(interface, name, None)
    is_property = isinstance(attr, property)
    if binding.remote_binding is not None:
        for method in binding.remote_binding.metadata.methods:
            if _camel_to_snake(method.name) == name:
                if method.call_kind is CallKind.STATE_VIEW:
                    return ("state", is_property)
                if method.call_kind is CallKind.EVENT_STREAM:
                    return ("event", is_property)
                return (None, False)
    if is_property:
        ret = getattr(attr.fget, "__annotations__", {}).get("return", "")
        if isinstance(ret, str):
            stripped = ret.strip()
            if stripped.startswith("StateView["):
                return ("state", True)
            if stripped.startswith("EventStream["):
                return ("event", True)
        return (None, False)
    if callable(attr) and not inspect.iscoroutinefunction(attr):
        ret = getattr(attr, "__annotations__", {}).get("return", "")
        if isinstance(ret, str):
            stripped = ret.strip()
            if stripped.startswith("StateView["):
                return ("state", False)
            if stripped.startswith("EventStream["):
                return ("event", False)
    return (None, False)


class LazyServiceProxy:
    """One logical service proxy; each method call resolves a fresh snapshot."""

    def __init__(
        self,
        context: Context,
        binding: ServiceBinding[Any],
        selector: ServiceSelector,
    ) -> None:
        self._context = context
        self._binding = binding
        self._selector = selector

    def __getattr__(self, name: str) -> Any:
        """Resolve observation handles and unary methods by name."""
        if name.startswith("_"):
            raise AttributeError(name)

        obs_kind, is_property = _observation_kind(self._binding, name)
        if obs_kind == "state":
            if is_property:
                return self._observe_state(name, (), {}, is_property=True)

            def open_state(*args: Any, **kwargs: Any) -> StateView[Any, Any]:
                return self._observe_state(name, args, kwargs)

            open_state.__name__ = name
            return open_state
        if obs_kind == "event":
            if is_property:
                return self._observe_events(name, (), {}, is_property=True)

            def open_events(*args: Any, **kwargs: Any) -> EventStream[Any, Any]:
                return self._observe_events(name, args, kwargs)

            open_events.__name__ = name
            return open_events

        async def invoke(*args: Any, **kwargs: Any) -> Any:
            return await self.invoke(name, args, kwargs)

        invoke.__name__ = name
        return invoke

    def _observe_state(
        self,
        name: str,
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
        *,
        is_property: bool = False,
    ) -> StateView[Any, Any]:
        async def activate(sink: StateSink[Any, Any]) -> None:
            resolved = await self._context.resolve_proxies(self._binding, self._selector)
            if resolved.error is not None:
                sink.invalidate(
                    ErrorInfo(
                        TransportError.DISCONNECTED,
                        resolved.error.code,
                        resolved.error.message,
                    )
                )
                sink.complete()
                return
            proxies = resolved.value or []
            if len(proxies) != 1:
                message = (
                    "no matching provider"
                    if not proxies
                    else "a single-target method matched multiple providers"
                )
                sink.invalidate(ErrorInfo(TransportError.DISPATCH_FAILURE, 0, message))
                sink.complete()
                return
            try:
                member = getattr(proxies[0], name)
                view = member if is_property else member(*args, **kwargs)
                if inspect.isawaitable(view):
                    view = await view
            except CallError as error:
                sink.invalidate(error.failure)
                sink.complete()
                return
            except Exception as error:
                sink.invalidate(
                    ErrorInfo(
                        TransportError.UNKNOWN, 0, f"service method {name!r} failed: {error!r}"
                    )
                )
                sink.complete()
                return
            async with view.subscribe() as subscription:
                async for snapshot in subscription:
                    sink.publish(snapshot)
            sink.complete()

        return StateView.from_source(activate)

    def _observe_events(
        self,
        name: str,
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
        *,
        is_property: bool = False,
    ) -> EventStream[Any, Any]:
        async def activate(sink: EventSink[Any, Any]) -> None:
            resolved = await self._context.resolve_proxies(self._binding, self._selector)
            if resolved.error is not None:
                sink.emit_fault(
                    ErrorInfo(
                        TransportError.DISCONNECTED,
                        resolved.error.code,
                        resolved.error.message,
                    )
                )
                sink.complete()
                return
            proxies = resolved.value or []
            if len(proxies) != 1:
                message = (
                    "no matching provider"
                    if not proxies
                    else "a single-target method matched multiple providers"
                )
                sink.emit_fault(ErrorInfo(TransportError.DISPATCH_FAILURE, 0, message))
                sink.complete()
                return
            try:
                member = getattr(proxies[0], name)
                stream = member if is_property else member(*args, **kwargs)
                if inspect.isawaitable(stream):
                    stream = await stream
            except CallError as error:
                sink.emit_fault(error.failure)
                sink.complete()
                return
            except Exception as error:
                sink.emit_fault(
                    ErrorInfo(
                        TransportError.UNKNOWN, 0, f"service method {name!r} failed: {error!r}"
                    )
                )
                sink.complete()
                return
            async with stream.subscribe() as subscription:
                async for frame in subscription:
                    sink.emit_frame(frame)
            sink.complete()

        return EventStream.from_source(activate)

    async def invoke(self, name: str, args: tuple[Any, ...], kwargs: dict[str, Any]) -> Any:
        """Invoke the named service method according to its binding policy."""
        resolved = await self._context.resolve_proxies(self._binding, self._selector)
        if resolved.error is not None:
            raise _runtime_call_error(resolved.error)
        proxies = resolved.value
        if not proxies:
            raise _runtime_call_error(
                resolution_failure(RuntimeFailure.NOT_FOUND, "no matching provider")
            )
        policy = self._binding.method_policies.get(name)
        if policy is None and len(proxies) > 1:
            raise _runtime_call_error(
                resolution_failure(
                    RuntimeFailure.MULTIPLE_CANDIDATES,
                    "a single-target method matched multiple providers",
                )
            )
        if policy is None:
            return await self._context.invoke_method(proxies[0], name, args, kwargs)
        if isinstance(policy, BroadcastAllSuccess):
            compare = None
        elif isinstance(policy, BroadcastAllEqual):
            compare = policy.compare
        else:
            raise _runtime_call_error(
                failure(RuntimeFailure.INVALID_ARGUMENT, "unsupported broadcast policy")
            )
        for proxy in proxies:
            method_result = await call_external(
                f"service method lookup {name!r}",
                lambda proxy=proxy: getattr(proxy, name),
            )
            if method_result.error is not None:
                raise _runtime_call_error(method_result.error)
            if not inspect.iscoroutinefunction(method_result.value):
                raise _runtime_call_error(
                    failure(
                        RuntimeFailure.INVALID_ARGUMENT,
                        f"broadcast method {name!r} must be an async unary RPC",
                    )
                )

        async def call_one(proxy: Any) -> tuple[bool, Any]:
            try:
                value = await self._context.invoke_method(
                    proxy, name, args, kwargs, require_async=True
                )
            except CallError as error:
                return (False, error)
            return (True, value)

        outcomes = await asyncio.gather(*(call_one(proxy) for proxy in proxies))
        return self._context.aggregate_broadcast(list(outcomes), compare)


class ServiceDiscoveryMixin:
    """Provide Runtime-backed service and entity discovery operations."""

    async def discover_system_service(
        self: Context,
        interface: type[Any],
        selector: ServiceSelector | None = None,
    ) -> Result[Any, RuntimeFailure]:
        """Create a typed logical proxy; discovery waits until its first call.

        Each call returns a separate logical proxy. Discovery is lazy and is
        repeated for each method call, matching the C++ gateway's per-call
        candidate snapshot. Methods default to one provider; explicit policies
        in ServiceBinding can broadcast supported unary RPCs.
        """
        opened = self._runtime.ensure_open()
        if opened.error is not None:
            return Result(error=opened.error)
        binding_result = self._runtime.bindings.service(interface)
        if binding_result.error is not None:
            return Result(error=binding_failure(binding_result.error))
        binding = binding_result.value
        if binding is None:
            return Result(error=failure(RuntimeFailure.INTERNAL, "service binding is missing"))
        selected = selector or ServiceSelector()
        validation = selected.validate()
        if validation.error is not None:
            return Result(error=binding_failure(validation.error))
        if (
            binding.channel is EndpointKind.grpc
            and binding.remote_binding is not None
            and binding.remote_binding.create_routed_client is not None
            and not binding.method_policies
            and _is_real_grpc_module(self._runtime._grpc)
        ):
            resolver = RegistryTargetResolver(self, binding, selected)
            return Result(value=binding.remote_binding.create_routed_client(resolver, RouteScope()))
        return Result(value=LazyServiceProxy(self, binding, selected))

    async def discover_system_entity(
        self: Context,
        entity: type[Any],
        entity_id: str,
        selector: ServiceSelector | None = None,
        *,
        context: Any,
    ) -> Result[Any, RuntimeFailure]:
        """Create a client-side entity facade bound to one id.

        Mirrors C++ ``Context::getSystemEntity``: an empty id is rejected
        before the factory runs, the selector is forwarded unchanged, and the
        entity is never registered with the Registry. A missing
        ``EntityBinding`` is the Python counterpart of referencing a C++
        ``EntityFactory<T>`` without a specialization.
        """
        if not entity_id:
            return Result(
                error=failure(
                    RuntimeFailure.EMPTY_ENTITY_ID,
                    "a system entity id cannot be empty",
                )
            )
        opened = self._runtime.ensure_open()
        if opened.error is not None:
            return Result(error=opened.error)
        binding_result = self._runtime.bindings.entity(entity)
        if binding_result.error is not None:
            return Result(error=binding_failure(binding_result.error))
        binding = binding_result.value
        if binding is None:
            return Result(error=failure(RuntimeFailure.INTERNAL, "entity binding is missing"))
        selected = selector or ServiceSelector()
        validation = selected.validate()
        if validation.error is not None:
            return Result(error=binding_failure(validation.error))
        created_result = await call_external(
            "entity factory",
            lambda: binding.factory(context, entity_id, selected),
        )
        if created_result.error is not None:
            return Result(error=created_result.error)
        created = created_result.value
        if isinstance(created, Result):
            if created.error is not None:
                if isinstance(created.error.reason, RuntimeFailure):
                    return Result(error=created.error)
                return Result(
                    error=failure(
                        RuntimeFailure.INTERNAL,
                        f"entity factory failed: {created.error!r}",
                    )
                )
            created = created.value
        return Result(value=created)

    async def _resolve_compatible_descriptors(
        self: Context,
        binding: ServiceBinding[Any],
        selector: ServiceSelector,
    ) -> Result[list[tuple[str, Any]], RuntimeFailure]:
        """Resolve and validate matching Registry descriptors for one binding."""
        opened = self._runtime.ensure_open()
        if opened.error is not None:
            return Result(error=opened.error)
        clients = self._runtime._clients
        if clients is None:
            return Result(
                error=failure(
                    RuntimeFailure.NOT_OPEN,
                    "ROSA Runtime has no Registry client",
                )
            )
        query_instances = selector.instances
        if binding.key.instance:
            query_instances = (
                (binding.key.instance,)
                if selector.instances is None or binding.key.instance in selector.instances
                else ()
            )
        queries = tuple(
            ServiceKey(ns=binding.key.ns, name=binding.key.name, instance=instance)
            for instance in (query_instances if query_instances is not None else ("",))
        )

        async def resolve_one(query: ServiceKey) -> Result[list[Any], RuntimeFailure]:
            try:
                descriptors = await clients.resolver_client.resolve_services(query)
            except asyncio.CancelledError:
                raise
            except CallError as error:
                return Result(error=registry_resolution_failure(error, "ResolveServices", query))
            except Exception as error:
                return Result(
                    error=failure(RuntimeFailure.INTERNAL, f"ResolveServices failed: {error!r}")
                )
            if descriptors is None:
                return Result(
                    error=failure(RuntimeFailure.INTERNAL, "ResolveServices returned no result")
                )
            return Result(value=list(descriptors))

        resolved_records: list[tuple[ServiceKey, Any]] = []
        calls = await asyncio.gather(*(resolve_one(query) for query in queries))
        for query, call_result in zip(queries, calls):
            if call_result.error is not None:
                return Result(error=call_result.error)
            resolved_records.extend((query, descriptor) for descriptor in (call_result.value or ()))

        observed: dict[str, list[Any]] = {}
        for query, descriptor in resolved_records:
            contract_version = descriptor.attributes.get("rosa.contract_version")
            if (
                binding.contract_version is not None
                and contract_version != binding.contract_version
            ):
                return Result(
                    error=resolution_failure(
                        RuntimeFailure.CONTRACT_VERSION_MISMATCH,
                        f"provider record has contract version {contract_version!r}; "
                        f"expected {binding.contract_version!r}",
                    )
                )
            instance = descriptor.attributes.get("rosa.instance")
            if not instance and query.instance:
                instance = query.instance
            elif instance and query.instance and instance != query.instance:
                return Result(
                    error=resolution_failure(
                        RuntimeFailure.IDENTITY_CONFLICT,
                        "descriptor instance disagrees with the Registry query identity",
                    )
                )
            if not instance:
                # C++ skips wildcard-query records without a trustworthy
                # instance because it cannot deduplicate or safely route them.
                continue
            if query_instances is not None and instance not in query_instances:
                continue
            if not self.matches_attributes(descriptor.attributes, selector):
                continue
            observed.setdefault(instance, []).append(descriptor)
        compatible: list[tuple[str, Any]] = []
        for instance, records in observed.items():
            descriptor = records[0]
            for candidate in records[1:]:
                if not same_descriptor(descriptor, candidate):
                    return Result(
                        error=resolution_failure(
                            RuntimeFailure.IDENTITY_CONFLICT,
                            "the same service identity was discovered with conflicting records",
                        )
                    )
            compatible.append((instance, descriptor))
        if selector.require_all_instances:
            known_instances = {instance for instance, _descriptor in compatible}
            missing = [
                instance for instance in selector.instances or () if instance not in known_instances
            ]
            if missing:
                return Result(
                    error=resolution_failure(
                        RuntimeFailure.MISSING_TARGETS,
                        f"required service instances were not discovered: {missing!r}",
                    )
                )
        if not compatible:
            return Result(
                error=resolution_failure(
                    RuntimeFailure.NOT_FOUND,
                    f"no provider matches {binding.key!r} and its selector",
                )
            )
        return Result(value=compatible)

    async def resolve_remote_targets(
        self: Context,
        binding: ServiceBinding[Any],
        selector: ServiceSelector,
    ) -> Result[list[ResolvedTarget], RuntimeFailure]:
        """Resolve matching gRPC providers into ``rosa.remote.ResolvedTarget`` entries."""
        compatible_result = await self._resolve_compatible_descriptors(binding, selector)
        if compatible_result.error is not None:
            return Result(error=compatible_result.error)
        targets: list[ResolvedTarget] = []
        for instance, descriptor in compatible_result.value or ():
            endpoints = [
                endpoint
                for endpoint in descriptor.endpoints
                if endpoint.kind is EndpointKind.grpc
                and endpoint.grpc is not None
                and (
                    binding.protocol_fqn is None
                    or endpoint.grpc.service_fqn == binding.protocol_fqn
                )
                and endpoint.grpc.host
                and 1 <= endpoint.grpc.port <= 65535
            ]
            if not endpoints:
                transport = (
                    f"gRPC endpoint for {binding.protocol_fqn}"
                    if binding.protocol_fqn is not None
                    else "gRPC endpoint"
                )
                return Result(
                    error=resolution_failure(
                        RuntimeFailure.INVALID_ENDPOINT,
                        f"provider {instance!r} has no {transport}",
                    )
                )
            endpoint = min(endpoints, key=lambda item: (int(item.scope), item.id))
            locator = endpoint.grpc
            if locator is None:
                return Result(
                    error=resolution_failure(
                        RuntimeFailure.INVALID_ENDPOINT,
                        f"provider {instance!r} has no gRPC locator",
                    )
                )
            target = f"{locator.host}:{locator.port}"
            session_result = self._runtime.grpc_session(target)
            if session_result.error is not None:
                return Result(error=session_result.error)
            session = session_result.value
            if not isinstance(session, Session):
                return Result(
                    error=failure(
                        RuntimeFailure.INTERNAL,
                        "routed gRPC resolution requires a rosa.remote.Session",
                    )
                )
            targets.append(ResolvedTarget(target_id=instance, session=session))
        return Result(value=targets)

    async def resolve_proxies(
        self: Context,
        binding: ServiceBinding[Any],
        selector: ServiceSelector,
    ) -> Result[list[Any], RuntimeFailure]:
        """Resolve matching service descriptors and create their proxies."""
        compatible_result = await self._resolve_compatible_descriptors(binding, selector)
        if compatible_result.error is not None:
            return Result(error=compatible_result.error)
        compatible = compatible_result.value or []
        proxies: list[Any] = []
        for instance, descriptor in compatible:
            if binding.channel is EndpointKind.grpc:
                endpoints = [
                    endpoint
                    for endpoint in descriptor.endpoints
                    if endpoint.kind is EndpointKind.grpc
                    and endpoint.grpc is not None
                    and (
                        binding.protocol_fqn is None
                        or endpoint.grpc.service_fqn == binding.protocol_fqn
                    )
                    and endpoint.grpc.host
                    and 1 <= endpoint.grpc.port <= 65535
                ]
            else:
                endpoints = [
                    endpoint
                    for endpoint in descriptor.endpoints
                    if endpoint.kind is EndpointKind.iceoryx2
                    and endpoint.iceoryx2 is not None
                    and endpoint.scope is EndpointScope.intra_host
                    and endpoint.iceoryx2.domain
                    and endpoint.iceoryx2.service_name
                ]
            if not endpoints:
                transport = (
                    (
                        f"gRPC endpoint for {binding.protocol_fqn}"
                        if binding.protocol_fqn is not None
                        else "gRPC endpoint"
                    )
                    if binding.channel is EndpointKind.grpc
                    else "intra-host iceoryx2 endpoint"
                )
                return Result(
                    error=resolution_failure(
                        RuntimeFailure.INVALID_ENDPOINT,
                        f"provider {instance!r} has no {transport}",
                    )
                )
            endpoint = min(endpoints, key=lambda item: (int(item.scope), item.id))
            if binding.channel is EndpointKind.grpc:
                locator = endpoint.grpc
                if locator is None:
                    return Result(
                        error=resolution_failure(
                            RuntimeFailure.INVALID_ENDPOINT,
                            f"provider {instance!r} has no gRPC locator",
                        )
                    )
                if self._runtime._grpc is None:
                    return Result(
                        error=failure(
                            RuntimeFailure.INTERNAL,
                            "grpcio is required to call ROSA services",
                        )
                    )
                target = f"{locator.host}:{locator.port}"
                created = self._runtime.grpc_proxy_client(binding, target)
                if created.error is not None:
                    return Result(error=created.error)
                client = created.value
            else:
                locator = endpoint.iceoryx2
                if locator is None:
                    return Result(
                        error=resolution_failure(
                            RuntimeFailure.INVALID_ENDPOINT,
                            f"provider {instance!r} has no iceoryx2 locator",
                        )
                    )
                if locator.domain != socket.gethostname():
                    return Result(
                        error=resolution_failure(
                            RuntimeFailure.UNAVAILABLE,
                            f"provider {instance!r} iceoryx2 endpoint belongs to host "
                            f"{locator.domain!r}, current host is {socket.gethostname()!r}",
                        )
                    )
                validator = binding.locator_validator
                if validator is not None:
                    validation_result = await call_external(
                        "iceoryx2 locator validator",
                        lambda: validator(locator),
                    )
                    if validation_result.error is not None:
                        return Result(
                            error=resolution_failure(
                                RuntimeFailure.INVALID_ENDPOINT,
                                validation_result.error.message,
                            )
                        )
                    validated = validation_result.value
                    if validated is None:
                        return Result(
                            error=resolution_failure(
                                RuntimeFailure.INVALID_ENDPOINT,
                                "locator validator returned no result",
                            )
                        )
                    if validated.error is not None:
                        if isinstance(validated.error.reason, RuntimeFailure):
                            return Result(error=validated.error)
                        return Result(
                            error=resolution_failure(
                                RuntimeFailure.INVALID_ENDPOINT,
                                f"locator validation failed: {validated.error.message}",
                            )
                        )
                created = self._runtime.direct_proxy_client(binding, locator)
                if created.error is not None:
                    return Result(error=created.error)
                client = created.value
            proxies.append(getattr(client, "proxy", client))
        return Result(value=proxies)

    @staticmethod
    async def invoke_method(
        proxy: Any,
        name: str,
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
        *,
        require_async: bool = False,
    ) -> Any:
        """Invoke one proxy method, propagating CallError and wrapping unexpected errors."""
        method_result = await call_external(
            f"service method lookup {name!r}", lambda: getattr(proxy, name)
        )
        if method_result.error is not None:
            raise _runtime_call_error(method_result.error)
        method = method_result.value
        if not callable(method):
            raise _runtime_call_error(
                failure(RuntimeFailure.INVALID_ARGUMENT, f"{name!r} is not callable")
            )
        if require_async and not inspect.iscoroutinefunction(method):
            raise _runtime_call_error(
                failure(
                    RuntimeFailure.INVALID_ARGUMENT,
                    f"broadcast method {name!r} must be an async unary RPC",
                )
            )
        try:
            value = method(*args, **kwargs)
            if inspect.isawaitable(value):
                value = await value
        except asyncio.CancelledError:
            raise
        except CallError:
            raise
        except Exception as error:
            raise CallError(
                ErrorInfo(
                    RuntimeFailure.INTERNAL,
                    int(RuntimeFailure.INTERNAL),
                    f"service method {name!r} failed: {error!r}",
                )
            ) from None
        return value

    @staticmethod
    def aggregate_broadcast(outcomes: list[tuple[bool, Any]], compare: Any | None) -> Any:
        """Validate and combine outcomes from broadcast method calls."""
        if not outcomes:
            raise CallError(
                ErrorInfo(
                    RuntimeFailure.INVALID_ARGUMENT,
                    int(RuntimeFailure.INVALID_ARGUMENT),
                    "broadcast returned no outcomes",
                )
            )
        successes = [value for ok, value in outcomes if ok]
        errors = [error for ok, error in outcomes if not ok]
        if compare is None and any(value is not None for value in successes):
            raise CallError(
                ErrorInfo(
                    RuntimeFailure.INVALID_ARGUMENT,
                    int(RuntimeFailure.INVALID_ARGUMENT),
                    "BroadcastAllSuccess requires a void method",
                )
            )
        if errors:
            if not successes:
                raise errors[0]
            raise CallError(
                ErrorInfo(
                    TransportError.DISPATCH_FAILURE,
                    1005,
                    f"at least one broadcast target failed: {errors[0].message}",
                )
            )
        if compare is None:
            return None
        first_value = successes[0]
        if any(not bool(compare(first_value, value)) for value in successes[1:]):
            raise CallError(
                ErrorInfo(
                    TransportError.DISPATCH_FAILURE,
                    1004,
                    "broadcast targets returned different values",
                )
            )
        return first_value

    @staticmethod
    def matches_attributes(attributes: dict[str, str], selector: ServiceSelector) -> bool:
        """Check whether attributes satisfy the selector constraints."""
        return all(attributes.get(key) in values for key, values in selector.attributes)
