"""Service and entity discovery operations."""

from __future__ import annotations

import ast
import asyncio
import inspect
import socket
from typing import Any, TYPE_CHECKING, get_origin

from rosa import EventStream, Failure, Result, StateView, TransportError
from rosa.runtime.bindings import (
    BroadcastAllEqual,
    BroadcastAllSuccess,
    ServiceBinding,
    ServiceSelector,
)
from rosa.runtime.runtime_common import (
    RuntimeFailure,
    binding_failure,
    call_external,
    failure,
    resolution_failure,
    registry_value,
    registry_resolution_failure,
    same_descriptor,
)
from rosa.service.service_types import (
    EndpointKind,
    EndpointScope,
    ServiceDescriptor,
    ServiceKey,
)

if TYPE_CHECKING:
    from rosa.context.context import Context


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

        observation_type = self._observation_type(name)
        if observation_type is not None:

            def observe(*args: Any, **kwargs: Any) -> Any:
                async def source() -> Any:
                    resolved = await self._context.resolve_proxies(self._binding, self._selector)
                    if resolved.error is not None:
                        raise RuntimeError(
                            f"service resolution failed for {name!r}: {resolved.error}"
                        )
                    proxies = resolved.value
                    if proxies is None:
                        raise RuntimeError(
                            f"service resolution returned no provider list for {name!r}"
                        )
                    if len(proxies) != 1:
                        raise RuntimeError(
                            f"observation method {name!r} requires exactly one provider"
                        )
                    if name in self._binding.method_policies:
                        raise RuntimeError(
                            f"observation method {name!r} cannot use a broadcast policy"
                        )
                    observed = await call_external(
                        f"service observation {name!r}",
                        lambda: getattr(proxies[0], name)(*args, **kwargs),
                    )
                    if observed.error is not None:
                        raise RuntimeError(str(observed.error))
                    view = observed.value
                    if not isinstance(view, observation_type):
                        raise TypeError(
                            f"service method {name!r} did not return {observation_type.__name__}"
                        )
                    async with view.subscribe() as subscription:
                        async for frame in subscription:
                            yield frame

                return observation_type(source, remote=True)

            observe.__name__ = name
            return observe

        async def invoke(*args: Any, **kwargs: Any) -> Any:
            return await self.invoke(name, args, kwargs)

        invoke.__name__ = name
        return invoke

    def _observation_type(self, name: str) -> type[Any] | None:
        """Return the synchronous stream handle type declared by the interface."""
        method = getattr(self._binding.interface, name, None)
        if not callable(method) or inspect.iscoroutinefunction(method):
            return None
        try:
            annotation = inspect.signature(method).return_annotation
        except (TypeError, ValueError):
            return None

        # Generated interfaces can refer to result types imported only under
        # TYPE_CHECKING. Resolving the entire annotation then raises NameError,
        # even though its outer type (the stream handle) is available.
        if isinstance(annotation, str):
            try:
                expression = ast.parse(annotation, mode="eval").body
            except SyntaxError:
                return None
            if isinstance(expression, ast.Subscript):
                expression = expression.value
            while isinstance(expression, ast.Attribute):
                expression = expression.value
            if not isinstance(expression, ast.Name):
                return None
            if expression.id == StateView.__name__:
                return StateView
            if expression.id == EventStream.__name__:
                return EventStream
            return None

        origin = get_origin(annotation) or annotation
        if origin in (StateView, EventStream):
            return origin
        return None

    async def invoke(self, name: str, args: tuple[Any, ...], kwargs: dict[str, Any]) -> Any:
        """Invoke the named service method according to its binding policy."""
        resolved = await self._context.resolve_proxies(self._binding, self._selector)
        if resolved.error is not None:
            return Result(error=resolved.error)
        proxies = resolved.value
        if proxies is None:
            return Result(
                error=failure(
                    RuntimeFailure.INTERNAL,
                    "service resolution returned no provider list",
                )
            )
        if not proxies:
            return Result(
                error=resolution_failure(RuntimeFailure.NOT_FOUND, "no matching provider")
            )
        policy = self._binding.method_policies.get(name)
        if policy is None and len(proxies) > 1:
            return Result(
                error=resolution_failure(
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
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_ARGUMENT,
                    "unsupported broadcast policy",
                )
            )
        for proxy in proxies:
            method_result = await call_external(
                f"service method lookup {name!r}",
                lambda proxy=proxy: getattr(proxy, name),
            )
            if method_result.error is not None:
                return Result(error=method_result.error)
            if not inspect.iscoroutinefunction(method_result.value):
                return Result(
                    error=failure(
                        RuntimeFailure.INVALID_ARGUMENT,
                        f"broadcast method {name!r} must be an async unary RPC",
                    )
                )
        completed = await asyncio.gather(
            *(
                self._context.invoke_method(proxy, name, args, kwargs, require_async=True)
                for proxy in proxies
            )
        )
        if isinstance(policy, BroadcastAllSuccess):
            return self._context.broadcast_all_success(completed)
        assert compare is not None
        return self._context.broadcast_all_equal(completed, compare)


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

    async def resolve_proxies(
        self: Context,
        binding: ServiceBinding[Any],
        selector: ServiceSelector,
    ) -> Result[list[Any], RuntimeFailure]:
        """Resolve matching service descriptors and create their proxies."""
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
        resolver = clients.resolver_client.proxy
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
        resolved_records: list[tuple[ServiceKey, Any]] = []
        calls = await asyncio.gather(
            *(
                call_external(
                    "ResolveServices",
                    lambda query=query, resolver=resolver: resolver.resolve_services(query),
                )
                for query in queries
            )
        )
        for query, call_result in zip(queries, calls):
            if call_result.error is not None:
                return Result(error=call_result.error)
            result = call_result.value
            if result is None:
                return Result(
                    error=failure(
                        RuntimeFailure.INTERNAL,
                        "ResolveServices returned no response",
                    )
                )
            unwrapped = registry_value(result, "ResolveServices")
            if unwrapped.error is not None:
                if unwrapped.error.reason is RuntimeFailure.TRANSPORT:
                    return Result(
                        error=registry_resolution_failure(result.error, "ResolveServices", query)
                    )
                return Result(error=unwrapped.error)
            resolved_records.extend((query, descriptor) for descriptor in (unwrapped.value or ()))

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
                locator_validator = binding.locator_validator
                if locator_validator is not None:
                    validation_result = await call_external(
                        "iceoryx2 locator validator",
                        lambda: locator_validator(locator),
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
                            error=failure(
                                RuntimeFailure.INTERNAL,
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
        """Invoke one proxy method and convert boundary errors to Results."""
        method_result = await call_external(
            f"service method lookup {name!r}", lambda: getattr(proxy, name)
        )
        if method_result.error is not None:
            return Result(error=method_result.error)
        method = method_result.value
        if not callable(method):
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_ARGUMENT,
                    f"service method {name!r} is not callable",
                )
            )
        if require_async and not inspect.iscoroutinefunction(method):
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_ARGUMENT,
                    f"broadcast method {name!r} must be an async unary RPC",
                )
            )
        called = await call_external(f"service method {name!r}", lambda: method(*args, **kwargs))
        if called.error is not None:
            return Result(error=called.error)
        return called.value

    @staticmethod
    def broadcast_all_success(results: list[Any]) -> Any:
        """Aggregate broadcast results using all-success semantics."""
        return ServiceDiscoveryMixin.aggregate_broadcast(results, None)

    @staticmethod
    def broadcast_all_equal(results: list[Any], compare: Any) -> Any:
        """Aggregate broadcast results and require equal values."""
        return ServiceDiscoveryMixin.aggregate_broadcast(results, compare)

    @staticmethod
    def aggregate_broadcast(results: list[Any], compare: Any | None) -> Any:
        """Validate and combine the results from broadcast method calls."""
        if not results or any(not isinstance(result, Result) for result in results):
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_ARGUMENT,
                    "broadcast methods must return ROSA Result values",
                )
            )
        successes = [result for result in results if result.error is None]
        if compare is None and any(result.value is not None for result in successes):
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_ARGUMENT,
                    "BroadcastAllSuccess requires a void Result method",
                )
            )
        first_error = next((result.error for result in results if result.error is not None), None)
        if first_error is not None:
            if not successes:
                return type(results[0])(error=first_error)
            return type(results[0])(
                error=Failure(
                    TransportError.FAILED_PRECONDITION,
                    1005,
                    f"at least one broadcast target failed: {first_error.message}",
                )
            )
        if compare is None:
            return type(results[0])(value=None)
        first_value = successes[0].value
        if any(not bool(compare(first_value, result.value)) for result in successes[1:]):
            return type(results[0])(
                error=Failure(
                    TransportError.ABORTED,
                    1004,
                    "broadcast targets returned different values",
                )
            )
        return type(results[0])(value=first_value)

    @staticmethod
    def matches_attributes(attributes: dict[str, str], selector: ServiceSelector) -> bool:
        """Check whether attributes satisfy the selector constraints."""
        return all(attributes.get(key) in values for key, values in selector.attributes)
