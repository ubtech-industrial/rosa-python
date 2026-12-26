"""Context service registration and unregistration orchestration."""

from __future__ import annotations

from typing import Any, Mapping, TYPE_CHECKING
from uuid import uuid4

from rosa.remote import Server
from rosa.runtime.hosting import RegistrationOptions, ServiceHost
from rosa.runtime.result import Failure, Result
from rosa.runtime.runtime_transports import _is_real_grpc_module
from rosa.runtime.runtime_common import (
    RuntimeFailure,
    binding_failure,
    call_external,
    call_registry,
    failure,
    reserved_attribute,
)
from rosa.service.service_types import (
    Endpoint,
    EndpointKind,
    EndpointScope,
    GrpcLocator,
    ServiceDescriptor,
    ServiceKey,
    ServiceState,
)

if TYPE_CHECKING:
    from rosa.runtime.core import RosaRuntime


from rosa.runtime.runtime_hosting import ServiceLease


async def register_service(
    self: RosaRuntime,
    implementation: type[Any],
    *factory_args: Any,
    attributes: dict[str, str] | None = None,
    options: RegistrationOptions | None = None,
    **factory_kwargs: Any,
) -> Result[ServiceLease, RuntimeFailure]:
    """Construct, serve, and register one bound implementation class."""
    opened = self.ensure_open()
    if opened.error is not None:
        return Result(error=opened.error)
    clients = self._clients
    if clients is None:
        return Result(
            error=failure(
                RuntimeFailure.NOT_OPEN,
                "ROSA Runtime has no Registry client",
            )
        )
    implementation_result = self.bindings.implementation(implementation)
    if implementation_result.error is not None:
        return Result(error=binding_failure(implementation_result.error))
    implementation_binding = implementation_result.value
    if implementation_binding is None:
        return Result(
            error=failure(
                RuntimeFailure.INTERNAL, "implementation binding lookup returned no value"
            )
        )
    binding_result = self.bindings.service(implementation_binding.interface)
    if binding_result.error is not None:
        return Result(error=binding_failure(binding_result.error))
    binding = binding_result.value
    if binding is None:
        return Result(
            error=failure(RuntimeFailure.INTERNAL, "service binding lookup returned no value")
        )
    contract_version = binding.contract_version
    protocol_fqn = binding.protocol_fqn
    if contract_version is None or (binding.channel is EndpointKind.grpc and protocol_fqn is None):
        return Result(
            error=failure(
                RuntimeFailure.INVALID_ARGUMENT,
                "provider bindings must specify contract_version and, for gRPC, protocol_fqn",
            )
        )
    if options is not None and not isinstance(options, RegistrationOptions):
        return Result(
            error=failure(
                RuntimeFailure.INVALID_ARGUMENT,
                "options must be RegistrationOptions",
            )
        )
    registration_options = options or RegistrationOptions()
    has_remote_register = (
        binding.remote_binding is not None and binding.remote_binding.register_to is not None
    )
    has_manual_servicer = binding.servicer_factory is not None and binding.add_servicer is not None
    if (
        binding.channel is EndpointKind.grpc
        and registration_options.publication is None
        and not has_remote_register
        and not has_manual_servicer
    ):
        return Result(
            error=failure(
                RuntimeFailure.INVALID_ARGUMENT,
                f"{binding.interface!r} has no gRPC provider binding",
            )
        )
    key = ServiceKey(
        ns=binding.key.ns,
        name=binding.key.name,
        instance=self.config.provider_id,
    )
    if key in self._leases:
        return Result(
            error=failure(
                RuntimeFailure.ALREADY_HOSTED,
                f"service key already hosted in this Runtime: {key!r}",
            )
        )
    if binding.key.instance and binding.key.instance != self.config.provider_id:
        return Result(
            error=failure(
                RuntimeFailure.INVALID_ARGUMENT,
                "local ServiceBinding instance must match Runtime provider_id",
            )
        )
    if attributes is not None and not isinstance(attributes, Mapping):
        return Result(
            error=failure(
                RuntimeFailure.INVALID_ARGUMENT,
                "service attributes must be a mapping",
            )
        )
    option_attributes = registration_options.attributes
    if not isinstance(option_attributes, Mapping):
        return Result(
            error=failure(
                RuntimeFailure.INVALID_ARGUMENT,
                "registration option attributes must be a mapping",
            )
        )
    if attributes and set(attributes).intersection(option_attributes):
        return Result(
            error=failure(
                RuntimeFailure.INVALID_ARGUMENT,
                "attributes and options.attributes contain duplicate keys",
            )
        )
    descriptor_attributes = dict(option_attributes)
    descriptor_attributes.update(attributes or {})
    if any(not isinstance(name, str) for name in descriptor_attributes):
        return Result(
            error=failure(
                RuntimeFailure.INVALID_ARGUMENT,
                "service attribute names must be strings",
            )
        )
    if any(reserved_attribute(name) for name in descriptor_attributes):
        return Result(
            error=failure(
                RuntimeFailure.INVALID_ARGUMENT,
                "pid and rosa.* descriptor attributes are runtime-reserved",
            )
        )
    async with self._lease_lock:
        if key in self._leases or key in self._pending_keys:
            return Result(
                error=failure(
                    RuntimeFailure.ALREADY_HOSTED,
                    f"service key already hosted in this Runtime: {key!r}",
                )
            )
        self._pending_keys.add(key)
        self._registrations_idle.clear()

    implementation_object: Any | None = None
    server: Any | None = None
    provider_host: ServiceHost | None = None
    publication = registration_options.publication
    lease: ServiceLease | None = None
    try:
        factory_result = await call_external(
            f"factory for {implementation!r}",
            lambda: implementation_binding.factory(*factory_args, **factory_kwargs),
            RuntimeFailure.HOSTING_FAILED,
        )
        if factory_result.error is not None:
            return await self.hosting_failure(
                factory_result.error.reason,
                factory_result.error.message,
                server=server,
                implementation=implementation_object,
                lease=lease,
                provider_host=provider_host,
                publication=publication,
            )
        implementation_object = factory_result.value
        if isinstance(implementation_object, Result):
            if implementation_object.error is not None:
                return Result(
                    error=failure(
                        RuntimeFailure.HOSTING_FAILED,
                        f"factory for {implementation!r} failed: {implementation_object.error!r}",
                    )
                )
            implementation_object = implementation_object.value
        if not isinstance(implementation_object, implementation):
            return await self.hosting_failure(
                RuntimeFailure.HOSTING_FAILED,
                f"factory for {implementation!r} returned {type(implementation_object)!r}",
                server=server,
                implementation=implementation_object,
            )
        endpoints: list[Endpoint] = []
        if binding.channel is EndpointKind.grpc and publication is None:
            grpc = self._grpc
            servicer_factory = binding.servicer_factory
            add_servicer = binding.add_servicer
            remote_register = (
                binding.remote_binding.register_to if binding.remote_binding is not None else None
            )
            if grpc is None or (
                remote_register is None and (servicer_factory is None or add_servicer is None)
            ):
                return await self.hosting_failure(
                    RuntimeFailure.HOSTING_FAILED,
                    "gRPC hosting dependencies are unavailable",
                    implementation=implementation_object,
                )
            host_result = self.advertised_host()
            if host_result.error is not None:
                return await self.hosting_failure(
                    host_result.error.reason,
                    host_result.error.message,
                    server=server,
                    implementation=implementation_object,
                    code=host_result.error.code,
                )
            advertised_host = host_result.value
            if advertised_host is None:
                return await self.hosting_failure(
                    RuntimeFailure.HOSTING_FAILED,
                    "advertised host is missing",
                    implementation=implementation_object,
                )
            real_grpc = _is_real_grpc_module(grpc)
            if real_grpc:
                server_result = await self.hosting_boundary(
                    "gRPC server creation",
                    lambda: Server(
                        f"{self.config.listen_host}:{self.config.listen_port}",
                        options=self.config.build_server_options(),
                    ),
                    implementation=implementation_object,
                )
            else:
                server_result = await self.hosting_boundary(
                    "gRPC server creation",
                    lambda: grpc.aio.server(),
                    implementation=implementation_object,
                )
            if server_result.error is not None:
                return server_result
            server = server_result.value
            if server is None:
                return await self.hosting_failure(
                    RuntimeFailure.HOSTING_FAILED,
                    "gRPC server creation returned no server",
                    implementation=implementation_object,
                )
            if real_grpc and remote_register is not None:
                added = await self.hosting_boundary(
                    "gRPC servicer registration",
                    lambda: remote_register(server, implementation_object),
                    server=server,
                    implementation=implementation_object,
                )
                if added.error is not None:
                    return added
            else:
                if servicer_factory is None or add_servicer is None:
                    return await self.hosting_failure(
                        RuntimeFailure.HOSTING_FAILED,
                        "gRPC hosting dependencies are unavailable",
                        server=server,
                        implementation=implementation_object,
                    )
                servicer_result = await self.hosting_boundary(
                    "gRPC servicer factory",
                    lambda: servicer_factory(implementation_object),
                    server=server,
                    implementation=implementation_object,
                )
                if servicer_result.error is not None:
                    return servicer_result
                added = await self.hosting_boundary(
                    "gRPC servicer registration",
                    lambda: add_servicer(servicer_result.value, server),
                    server=server,
                    implementation=implementation_object,
                )
                if added.error is not None:
                    return added
            if real_grpc:
                started_server = await self.hosting_boundary(
                    "gRPC server start",
                    lambda: server.start(),
                    server=server,
                    implementation=implementation_object,
                )
                if started_server.error is not None:
                    return started_server
                port = server.port
                if port is None or port == 0:
                    return await self.hosting_failure(
                        RuntimeFailure.HOSTING_FAILED,
                        "gRPC server could not bind its configured address",
                        server=server,
                        implementation=implementation_object,
                    )
            else:
                port_result = await self.hosting_boundary(
                    "gRPC port binding",
                    lambda: server.add_insecure_port(
                        f"{self.config.listen_host}:{self.config.listen_port}"
                    ),
                    server=server,
                    implementation=implementation_object,
                )
                if port_result.error is not None:
                    return port_result
                port = port_result.value
                if port is None or port == 0:
                    return await self.hosting_failure(
                        RuntimeFailure.HOSTING_FAILED,
                        "gRPC server could not bind its configured address",
                        server=server,
                        implementation=implementation_object,
                    )
                started_server = await self.hosting_boundary(
                    "gRPC server start",
                    lambda: server.start(),
                    server=server,
                    implementation=implementation_object,
                )
                if started_server.error is not None:
                    return started_server
            assert protocol_fqn is not None
            endpoints.append(
                Endpoint(
                    id=str(uuid4()),
                    scope=EndpointScope.base_subnet,
                    kind=EndpointKind.grpc,
                    grpc=GrpcLocator(
                        host=advertised_host,
                        port=port,
                        service_fqn=protocol_fqn,
                    ),
                    iceoryx2=None,
                )
            )
        elif publication is not None:
            publication_contract = await call_external(
                "publication hosting contract inspection",
                lambda: tuple(
                    getattr(publication, name, None) for name in ("activate", "ready", "deactivate")
                ),
                RuntimeFailure.HOSTING_FAILED,
            )
            if publication_contract.error is not None:
                return await self.hosting_failure(
                    publication_contract.error.reason,
                    publication_contract.error.message,
                    implementation=implementation_object,
                    publication=publication,
                )
            if publication_contract.value is None or not all(
                callable(method) for method in publication_contract.value
            ):
                return await self.hosting_failure(
                    RuntimeFailure.INVALID_ARGUMENT,
                    "publication does not implement the hosting contract",
                    implementation=implementation_object,
                )
            activated_call = await self.hosting_boundary(
                "publication activation",
                lambda: publication.activate(),
                implementation=implementation_object,
                publication=publication,
            )
            if activated_call.error is not None:
                return activated_call
            activated = activated_call.value
            if not isinstance(activated, Result):
                return await self.hosting_failure(
                    RuntimeFailure.HOSTING_FAILED,
                    "publication activation did not return a Result",
                    implementation=implementation_object,
                    publication=publication,
                )
            if activated.error is not None:
                return await self.hosting_failure(
                    RuntimeFailure.HOSTING_FAILED,
                    f"publication activation failed: {activated.error!r}",
                    implementation=implementation_object,
                    publication=publication,
                    code=getattr(activated.error, "code", 0),
                )
            readiness = await self.hosting_boundary(
                "publication readiness check",
                lambda: publication.ready(),
                implementation=implementation_object,
                publication=publication,
            )
            if readiness.error is not None:
                return readiness
            if not readiness.value:
                return await self.hosting_failure(
                    RuntimeFailure.UNAVAILABLE,
                    "borrowed service publication is not ready",
                    implementation=implementation_object,
                    publication=publication,
                )
            endpoints = list(activated.value or ())
        else:
            provider_factory = binding.provider_factory
            if provider_factory is None:
                return await self.hosting_failure(
                    RuntimeFailure.INVALID_ARGUMENT,
                    f"{binding.channel.name} binding has no provider factory",
                    implementation=implementation_object,
                )
            created_host_call = await self.hosting_boundary(
                "provider factory",
                lambda: provider_factory(implementation_object),
                implementation=implementation_object,
            )
            if created_host_call.error is not None:
                return created_host_call
            created_host = created_host_call.value
            if not isinstance(created_host, Result):
                return await self.hosting_failure(
                    RuntimeFailure.HOSTING_FAILED,
                    "provider factory did not return a Result",
                    implementation=implementation_object,
                )
            if created_host.error is not None:
                return await self.hosting_failure(
                    RuntimeFailure.HOSTING_FAILED,
                    f"provider host construction failed: {created_host.error!r}",
                    implementation=implementation_object,
                    code=getattr(created_host.error, "code", 0),
                )
            provider_host = created_host.value
            if provider_host is None:
                return await self.hosting_failure(
                    RuntimeFailure.HOSTING_FAILED,
                    "provider factory returned no host",
                    implementation=implementation_object,
                )
            provider_contract = await call_external(
                "provider hosting contract inspection",
                lambda: tuple(
                    getattr(provider_host, name, None) for name in ("start", "ready", "stop")
                ),
                RuntimeFailure.HOSTING_FAILED,
            )
            if provider_contract.error is not None:
                return await self.hosting_failure(
                    provider_contract.error.reason,
                    provider_contract.error.message,
                    implementation=implementation_object,
                    provider_host=provider_host,
                )
            if provider_contract.value is None or not all(
                callable(method) for method in provider_contract.value
            ):
                return await self.hosting_failure(
                    RuntimeFailure.HOSTING_FAILED,
                    "provider host does not implement the hosting contract",
                    implementation=implementation_object,
                )
            started_call = await self.hosting_boundary(
                "provider host start",
                lambda: provider_host.start(),
                implementation=implementation_object,
                provider_host=provider_host,
            )
            if started_call.error is not None:
                return started_call
            started = started_call.value
            if not isinstance(started, Result):
                return await self.hosting_failure(
                    RuntimeFailure.HOSTING_FAILED,
                    "provider host start did not return a Result",
                    implementation=implementation_object,
                    provider_host=provider_host,
                )
            if started.error is not None:
                return await self.hosting_failure(
                    RuntimeFailure.HOSTING_FAILED,
                    f"provider host start failed: {started.error!r}",
                    implementation=implementation_object,
                    provider_host=provider_host,
                    code=getattr(started.error, "code", 0),
                )
            readiness = await self.hosting_boundary(
                "provider host readiness check",
                lambda: provider_host.ready(),
                implementation=implementation_object,
                provider_host=provider_host,
            )
            if readiness.error is not None:
                return readiness
            if not readiness.value:
                return await self.hosting_failure(
                    RuntimeFailure.UNAVAILABLE,
                    "provider host did not become ready",
                    implementation=implementation_object,
                    provider_host=provider_host,
                )
            endpoints = list(started.value or ())

        endpoint_failure = self.validate_provider_endpoints(endpoints, binding.channel)
        if endpoint_failure is not None:
            return await self.hosting_failure(
                RuntimeFailure.INVALID_ENDPOINT,
                endpoint_failure,
                server=server,
                implementation=implementation_object,
                provider_host=provider_host,
                publication=publication,
            )
        descriptor_attributes["rosa.instance"] = self.config.provider_id
        descriptor_attributes["rosa.contract_version"] = contract_version
        descriptor = ServiceDescriptor(
            endpoints=endpoints,
            attributes=descriptor_attributes,
        )
        state_failure: Failure[RuntimeFailure] | None = None
        async with self._registry_lock:
            session_result = await self.ensure_registry_session_locked()
            if session_result.error is not None:
                return await self.hosting_failure(
                    session_result.error.reason,
                    session_result.error.message,
                    server=server,
                    implementation=implementation_object,
                    code=session_result.error.code,
                )
            session_id = session_result.value
            if session_id is None:
                return await self.hosting_failure(
                    RuntimeFailure.INTERNAL,
                    "Registry session is missing",
                    server=server,
                    implementation=implementation_object,
                    provider_host=provider_host,
                    publication=publication,
                )
            unwrapped = await call_registry(
                "RegisterService",
                lambda: clients.registrar_client.register_service(session_id, key, descriptor),
            )
            if unwrapped.error is not None:
                if unwrapped.error.reason is RuntimeFailure.TRANSPORT:
                    fenced = await self.close_uncertain_session_locked(session_id)
                    if fenced.error is None:
                        return await self.hosting_failure(
                            RuntimeFailure.HOSTING_FAILED,
                            f"registration failed for {key!r}: {unwrapped.error.message}",
                            server=server,
                            implementation=implementation_object,
                            provider_host=provider_host,
                            publication=publication,
                            code=unwrapped.error.code,
                        )
                    lease = ServiceLease(
                        self,
                        key,
                        server,
                        implementation_object,
                        descriptor,
                        provider_host,
                        publication,
                    )
                    self._leases[key] = lease
                    return Result(
                        error=failure(
                            RuntimeFailure.OUTCOME_UNKNOWN,
                            f"registration outcome is unknown for {key!r}: "
                            f"{unwrapped.error.message}",
                            code=unwrapped.error.code,
                        )
                    )
                return await self.hosting_failure(
                    unwrapped.error.reason,
                    unwrapped.error.message,
                    server=server,
                    implementation=implementation_object,
                    provider_host=provider_host,
                    publication=publication,
                    code=unwrapped.error.code,
                )
            lease = ServiceLease(
                self,
                key,
                server,
                implementation_object,
                descriptor,
                provider_host,
                publication,
            )
            self._leases[key] = lease
            state_value = await call_registry(
                "ReportServiceState(Started)",
                lambda: clients.registrar_client.report_service_state(
                    session_id, key, ServiceState.started
                ),
            )
            if state_value.error is not None:
                state_failure = state_value.error
        if state_failure is not None:
            return await self.hosting_failure(
                state_failure.reason,
                state_failure.message,
                server=server,
                implementation=implementation_object,
                lease=lease,
                provider_host=provider_host,
                publication=publication,
                code=state_failure.code,
            )
        return Result(value=lease)
    finally:
        async with self._lease_lock:
            self._pending_keys.discard(key)
            if not self._pending_keys:
                self._registrations_idle.set()


async def unregister_service(self: RosaRuntime, key: ServiceKey) -> Result[None, RuntimeFailure]:
    """Close a Runtime-owned service lease by exact key."""
    lease = self._leases.get(key)
    if lease is None:
        return Result(
            error=failure(
                RuntimeFailure.NOT_HOSTED,
                f"service is not hosted: {key!r}",
            )
        )
    return await lease.close()
