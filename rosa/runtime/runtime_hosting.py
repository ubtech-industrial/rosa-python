"""Provider registration, service leases, and resource cleanup."""

from __future__ import annotations

import asyncio
import inspect
import socket
from typing import Any, TYPE_CHECKING

from rosa.runtime.hosting import ServiceHost, ServicePublication
from rosa.runtime.result import Failure, Result
from rosa.runtime.runtime_common import (
    LOGGER,
    RuntimeFailure,
    call_external,
    call_registry,
    failure,
)
from rosa.service.service_types import (
    Endpoint,
    EndpointKind,
    EndpointScope,
    ServiceDescriptor,
    ServiceKey,
    ServiceState,
)

if TYPE_CHECKING:
    from rosa.runtime.core import RosaRuntime


class ServiceLease:
    """Owns one advertised service and its local hosting resources."""

    def __init__(
        self,
        runtime: RosaRuntime,
        key: ServiceKey,
        server: Any | None,
        implementation: Any,
        descriptor: ServiceDescriptor,
        provider_host: ServiceHost | None = None,
        publication: ServicePublication | None = None,
    ) -> None:
        self._runtime = runtime
        self.key = key
        self.server = server
        self.implementation = implementation
        self.descriptor = descriptor
        self.provider_host = provider_host
        self.publication = publication
        self._closed = False
        self._registry_removed = False
        self._server_stopped = False
        self._provider_host_stopped = False
        self._publication_deactivated = False
        self._implementation_closed = False
        self._close_lock = asyncio.Lock()

    async def close(self, grace_seconds: float = 2.0) -> Result[None, RuntimeFailure]:
        """Unregisters the service and stops its server exactly once."""
        return await self.close_impl(grace_seconds)

    async def close_impl(self, grace_seconds: float = 2.0) -> Result[None, RuntimeFailure]:
        """Close this service lease once."""
        async with self._close_lock:
            if self._closed:
                return Result()
            closed = await self._runtime.close_lease(self, grace_seconds)
            if closed.error is not None:
                return closed
            self._closed = True
            self._runtime._leases.pop(self.key, None)
            return Result()


class RuntimeHostingMixin:
    """Service hosting and cleanup operations for a runtime."""

    async def hosting_failure(
        self,
        reason: RuntimeFailure,
        message: str,
        *,
        server: Any | None = None,
        implementation: Any | None = None,
        lease: ServiceLease | None = None,
        provider_host: ServiceHost | None = None,
        publication: ServicePublication | None = None,
        code: int = 0,
    ) -> Result[ServiceLease, RuntimeFailure]:
        """Releases local hosting resources before returning a failure value."""
        if lease is not None:
            closed = await lease.close(0)
            if closed.error is not None:
                return Result(
                    error=failure(
                        RuntimeFailure.ROLLBACK_INCOMPLETE,
                        f"service rollback is incomplete for {lease.key!r}: {closed.error.message}",
                    )
                )
        else:
            disposed = await self.dispose_local_service(
                server, implementation, provider_host, publication
            )
            if disposed.error is not None:
                return Result(error=disposed.error)
        return Result(error=failure(reason, message, code))

    async def hosting_boundary(
        self,
        operation: str,
        call: Any,
        *,
        server: Any | None = None,
        implementation: Any | None = None,
        provider_host: ServiceHost | None = None,
        publication: ServicePublication | None = None,
    ) -> Result[Any, RuntimeFailure]:
        """Run one external hosting callback and rolls back on its exception."""
        result = await call_external(operation, call, RuntimeFailure.HOSTING_FAILED)
        if result.error is None:
            return result
        failed = await self.hosting_failure(
            result.error.reason,
            result.error.message,
            server=server,
            implementation=implementation,
            provider_host=provider_host,
            publication=publication,
        )
        return Result(error=failed.error)

    @staticmethod
    def validate_provider_endpoints(endpoints: list[Endpoint], channel: EndpointKind) -> str | None:
        """Check Provider endpoints against the binding's fixed transport."""
        if not endpoints:
            return "provider returned no endpoints"
        for endpoint in endpoints:
            if not endpoint.id or endpoint.kind is not channel:
                return "provider endpoint does not match the binding channel"
            if channel is EndpointKind.grpc:
                locator = endpoint.grpc
                if (
                    locator is None
                    or not locator.host
                    or not 1 <= locator.port <= 65535
                    or not locator.service_fqn
                    or endpoint.iceoryx2 is not None
                ):
                    return "provider returned an invalid gRPC endpoint"
            elif channel is EndpointKind.iceoryx2:
                locator = endpoint.iceoryx2
                if (
                    endpoint.scope is not EndpointScope.intra_host
                    or locator is None
                    or not locator.domain
                    or locator.domain != socket.gethostname()
                    or not locator.service_name
                    or endpoint.grpc is not None
                ):
                    return "provider returned an invalid intra-host iceoryx2 endpoint"
            else:
                return f"unsupported provider channel: {channel!r}"
        return None

    @staticmethod
    async def dispose_local_service(
        server: Any | None,
        implementation: Any | None,
        provider_host: ServiceHost | None = None,
        publication: ServicePublication | None = None,
    ) -> Result[None, RuntimeFailure]:
        """Dispose resources belonging to a local service."""
        if server is not None:
            stopped_server = await call_external(
                "gRPC server stop",
                lambda: (
                    server.close() if callable(getattr(server, "close", None)) else server.stop(0)
                ),
                RuntimeFailure.CLOSE_FAILED,
            )
            if stopped_server.error is not None:
                return Result(error=stopped_server.error)
        elif provider_host is not None:
            stopped = await call_external(
                "provider host stop",
                lambda: provider_host.stop(),
                RuntimeFailure.CLOSE_FAILED,
            )
            if stopped.error is not None:
                return Result(error=stopped.error)
            if not isinstance(stopped.value, Result):
                return Result(
                    error=failure(
                        RuntimeFailure.CLOSE_FAILED,
                        "provider host stop did not return a Result",
                    )
                )
            if stopped.value.error is not None:
                return Result(
                    error=failure(
                        RuntimeFailure.CLOSE_FAILED,
                        f"provider host stop failed: {stopped.value.error!r}",
                    )
                )
        elif publication is not None:
            deactivated = await call_external(
                "publication deactivation",
                lambda: publication.deactivate(),
                RuntimeFailure.CLOSE_FAILED,
            )
            if deactivated.error is not None:
                return Result(error=deactivated.error)
            if not isinstance(deactivated.value, Result):
                return Result(
                    error=failure(
                        RuntimeFailure.CLOSE_FAILED,
                        "publication deactivation did not return a Result",
                    )
                )
            if deactivated.value.error is not None:
                return Result(
                    error=failure(
                        RuntimeFailure.CLOSE_FAILED,
                        f"borrowed publication deactivation failed: {deactivated.value.error!r}",
                    )
                )
        if implementation is not None and publication is None:

            def close_implementation() -> Any:
                close = getattr(implementation, "aclose", None)
                if close is None:
                    close = getattr(implementation, "close", None)
                if close is None:
                    return None
                return close()

            result = await call_external(
                "service implementation close",
                close_implementation,
                RuntimeFailure.CLOSE_FAILED,
            )
            if result.error is not None:
                return Result(error=result.error)
            if isinstance(result.value, Result) and result.value.error is not None:
                return Result(
                    error=failure(
                        RuntimeFailure.CLOSE_FAILED,
                        f"service implementation close failed: {result.value.error!r}",
                    )
                )
        return Result()

    async def close(self: RosaRuntime, grace_seconds: float = 2.0) -> Result[None, RuntimeFailure]:
        """Releases local services, proxies, heartbeat, and Registry session."""
        return await self.close_hosting_impl(grace_seconds)

    async def close_hosting_impl(
        self: RosaRuntime, grace_seconds: float = 2.0
    ) -> Result[None, RuntimeFailure]:
        """Releases local services, proxies, heartbeat, and Registry session."""
        close_task = self._close_task
        if close_task is not None and close_task.done() and not close_task.cancelled():
            return Result()

        if close_task is None or close_task.cancelled():
            self._closed = True
            close_task = asyncio.create_task(self.close_resources(grace_seconds))
            self._close_task = close_task

        return await asyncio.shield(close_task)

    async def close_resources(
        self: RosaRuntime, grace_seconds: float
    ) -> Result[None, RuntimeFailure]:
        """Run cleanup in one owned task so caller cancellation cannot stop it."""
        await self._startup_idle.wait()
        await self._registrations_idle.wait()
        errors: list[Failure[RuntimeFailure]] = []
        if self._heartbeat_task is not None:
            self._heartbeat_task.cancel()
            await asyncio.gather(self._heartbeat_task, return_exceptions=True)
            self._heartbeat_task = None
        for lease in reversed(tuple(self._leases.values())):
            closed = await lease.close(grace_seconds)
            if closed.error is not None:
                errors.append(closed.error)
        for client in self._proxy_clients.values():
            close = getattr(client, "close", None)
            if close is not None:
                try:
                    result = close()
                    if inspect.isawaitable(result):
                        result = await result
                    if isinstance(result, Result) and result.error is not None:
                        errors.append(
                            failure(
                                RuntimeFailure.CLOSE_FAILED,
                                f"proxy client close failed: {result.error!r}",
                            )
                        )
                except asyncio.CancelledError:
                    raise
                except Exception as error:
                    errors.append(
                        failure(
                            RuntimeFailure.CLOSE_FAILED,
                            f"proxy client close failed: {error!r}",
                        )
                    )
        self._proxy_clients.clear()
        # Dropping the shared node after its clients releases the IPC resources;
        # iceoryx2's Python binding owns the node lifetime through its handle.
        self._iceoryx2_node = None
        for channel in self._proxy_channels.values():
            try:
                await channel.close()
            except asyncio.CancelledError:
                raise
            except Exception as error:
                errors.append(
                    failure(
                        RuntimeFailure.CLOSE_FAILED,
                        f"proxy channel close failed: {error!r}",
                    )
                )
        self._proxy_channels.clear()
        if self._session_id is not None and self._clients is None:
            errors.append(
                failure(
                    RuntimeFailure.CLOSE_FAILED, "Registry client is missing during session close"
                )
            )
            self._session_id = None
        elif self._session_id is not None and self._clients is not None:
            session_id = self._session_id
            clients = self._clients
            try:
                closed_session = await call_registry(
                    "CloseSession",
                    lambda: clients.registrar_client.close_session(session_id),
                )
            except asyncio.CancelledError:
                raise
            except Exception as error:
                errors.append(
                    failure(
                        RuntimeFailure.CLOSE_FAILED,
                        f"CloseSession failed: {error!r}",
                    )
                )
            else:
                if closed_session.error is not None:
                    errors.append(closed_session.error)
            self._session_id = None
        # Closing the Registry session is the final fence for leases whose
        # individual UnregisterService result was unavailable. Stop their local
        # hosts only after that fence has been attempted.
        for lease in tuple(self._leases.values()):
            disposed = await self.dispose_lease_local(lease, grace_seconds)
            if disposed.error is not None:
                errors.append(disposed.error)
            lease._closed = True
            self._leases.pop(lease.key, None)
        close_clients = getattr(self._clients, "close", None)
        if close_clients is not None:
            try:
                await close_clients()
            except asyncio.CancelledError:
                raise
            except Exception as error:
                errors.append(
                    failure(
                        RuntimeFailure.CLOSE_FAILED,
                        f"Registry client close failed: {error!r}",
                    )
                )
        if errors:
            return Result(
                error=failure(
                    RuntimeFailure.CLOSE_FAILED,
                    f"ROSA Runtime closed with {len(errors)} cleanup error(s): {errors[0].message}",
                )
            )
        return Result()

    async def close_lease(
        self: RosaRuntime, lease: ServiceLease, grace_seconds: float
    ) -> Result[None, RuntimeFailure]:
        """Unregisters before stopping a host; failures leave the lease retryable."""
        if not lease._registry_removed:
            if self._clients is None:
                return Result(
                    error=failure(
                        RuntimeFailure.NOT_OPEN,
                        "ROSA Runtime has no Registry client",
                    )
                )
            proxy = self._clients.registrar_client
            async with self._registry_lock:
                session_result = await self.ensure_registry_session_locked()
                if session_result.error is not None:
                    return Result(error=session_result.error)
                session_id = session_result.value
                if session_id is None:
                    return Result(
                        error=failure(RuntimeFailure.INTERNAL, "Registry session is missing")
                    )
                stopping = await call_registry(
                    "ReportServiceState(Stopping)",
                    lambda: proxy.report_service_state(
                        session_id, lease.key, ServiceState.stopping
                    ),
                )
                if stopping.error is not None:
                    LOGGER.error(
                        "failed to report ROSA service stopping: %s: %s",
                        lease.key,
                        stopping.error.message,
                    )
                # The C++ RegistrarAdapter removes the key from its recovery
                # table before the control-plane send. A failed Unregister is
                # therefore never restored on the replacement session.
                lease._registry_removed = True
                unregistered = await call_registry(
                    "UnregisterService",
                    lambda: proxy.unregister_service(session_id, lease.key),
                )
                if unregistered.error is not None:
                    fenced = await self.close_uncertain_session_locked(session_id)
                    disposed = await self.dispose_lease_local(lease, grace_seconds)
                    if disposed.error is not None:
                        return Result(error=disposed.error)
                    if fenced.error is not None:
                        LOGGER.error(
                            "failed to fence uncertain ROSA session after "
                            "UnregisterService failure: %s",
                            fenced.error.message,
                        )
                    return Result(error=unregistered.error)
        return await self.dispose_lease_local(lease, grace_seconds)

    @staticmethod
    async def dispose_lease_local(
        lease: ServiceLease, grace_seconds: float
    ) -> Result[None, RuntimeFailure]:
        """Dispose the local resources of a service lease."""
        server = lease.server
        if server is not None and not lease._server_stopped:
            stopped_server = await call_external(
                "gRPC server stop",
                lambda: (
                    server.close()
                    if callable(getattr(server, "close", None))
                    else server.stop(grace_seconds)
                ),
                RuntimeFailure.CLOSE_FAILED,
            )
            if stopped_server.error is not None:
                return Result(error=stopped_server.error)
            lease._server_stopped = True
        provider_host = lease.provider_host
        if provider_host is not None and not lease._provider_host_stopped:
            stopped = await call_external(
                "provider host stop",
                lambda: provider_host.stop(),
                RuntimeFailure.CLOSE_FAILED,
            )
            if stopped.error is not None:
                return Result(error=stopped.error)
            if not isinstance(stopped.value, Result):
                return Result(
                    error=failure(
                        RuntimeFailure.CLOSE_FAILED,
                        "provider host stop did not return a Result",
                    )
                )
            if stopped.value.error is not None:
                return Result(
                    error=failure(
                        RuntimeFailure.CLOSE_FAILED,
                        f"provider host stop failed: {stopped.value.error!r}",
                    )
                )
            lease._provider_host_stopped = True
        publication = lease.publication
        if publication is not None and not lease._publication_deactivated:
            deactivated = await call_external(
                "publication deactivation",
                lambda: publication.deactivate(),
                RuntimeFailure.CLOSE_FAILED,
            )
            if deactivated.error is not None:
                return Result(error=deactivated.error)
            if not isinstance(deactivated.value, Result):
                return Result(
                    error=failure(
                        RuntimeFailure.CLOSE_FAILED,
                        "publication deactivation did not return a Result",
                    )
                )
            if deactivated.value.error is not None:
                return Result(
                    error=failure(
                        RuntimeFailure.CLOSE_FAILED,
                        f"borrowed publication deactivation failed: {deactivated.value.error!r}",
                    )
                )
            lease._publication_deactivated = True
        if lease._implementation_closed:
            return Result()
        if lease.publication is None:

            def close_implementation() -> Any:
                close = getattr(lease.implementation, "aclose", None)
                if close is None:
                    close = getattr(lease.implementation, "close", None)
                if close is None:
                    return None
                return close()

            result = await call_external(
                "service implementation close",
                close_implementation,
                RuntimeFailure.CLOSE_FAILED,
            )
            if result.error is not None:
                return Result(error=result.error)
            if isinstance(result.value, Result) and result.value.error is not None:
                return Result(
                    error=failure(
                        RuntimeFailure.CLOSE_FAILED,
                        f"service implementation close failed: {result.value.error!r}",
                    )
                )
        lease._implementation_closed = True
        return Result()
