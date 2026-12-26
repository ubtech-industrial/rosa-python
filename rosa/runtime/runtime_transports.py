"""gRPC and iceoryx2 connection setup for ROSA Runtime."""

from __future__ import annotations

import ipaddress
import socket
from typing import Any, TYPE_CHECKING, cast

from rosa import Duration
from rosa.remote import SessionOptions, open_session
from rosa.runtime.bindings import ServiceBinding
from rosa.runtime.result import Result
from rosa.runtime.runtime_common import (
    RuntimeFailure,
    failure,
    unexpected_failure,
)
from rosa.service.service_types import Iceoryx2Locator

if TYPE_CHECKING:
    from rosa.runtime.core import RosaRuntime


def _session_options(unary_timeout: float) -> SessionOptions:
    ticks = max(1, int(round(unary_timeout * 1_000_000_000)))
    return SessionOptions(default_timeout=Duration.from_nanoseconds(ticks))


def _is_real_grpc_module(grpc_module: Any) -> bool:
    try:
        import grpc as real_grpc
    except ImportError:
        return False
    return grpc_module is real_grpc


class GeneratedClients:
    """Lazy adapter over rosa-python generated gRPC clients."""

    @classmethod
    def create(
        cls,
        target: str,
        unary_timeout_or_options: float | SessionOptions,
        grpc_module: Any | None,
    ) -> Result[GeneratedClients, RuntimeFailure]:
        """Build generated clients, returning missing bindings as a failure."""
        try:
            if grpc_module is None:
                import grpc as grpc_module
            from rosa.service._internal.registration_service_client import (
                RegistrationServiceClient,
            )
            from rosa.service._internal.service_resolver_client import (
                ServiceResolverClient,
            )
        except ImportError as error:
            return Result(
                error=failure(
                    RuntimeFailure.INTERNAL,
                    f"ROSA gRPC runtime requires grpcio and the generated rosa package: {error}",
                )
            )
        options = (
            unary_timeout_or_options
            if isinstance(unary_timeout_or_options, SessionOptions)
            else _session_options(unary_timeout_or_options)
        )
        try:
            return Result(
                value=cls(
                    target,
                    options,
                    RegistrationServiceClient,
                    ServiceResolverClient,
                )
            )
        except Exception as error:
            return Result(error=unexpected_failure("ROSA client creation", error))

    def __init__(
        self,
        target: str,
        unary_timeout_or_options: float | SessionOptions,
        registration_client: type[Any],
        resolver_client: type[Any],
    ) -> None:
        options = (
            unary_timeout_or_options
            if isinstance(unary_timeout_or_options, SessionOptions)
            else _session_options(unary_timeout_or_options)
        )
        self.session = open_session(target, options)
        self.registrar_client = registration_client(self.session)
        self.resolver_client = resolver_client(self.session)

    async def close(self) -> None:
        """Close the shared Registry session and its bound clients."""
        await self.session.close()


class RuntimeTransportMixin:
    """Connection and proxy operations for runtime transports."""

    def grpc_session(self: RosaRuntime, target: str) -> Result[Any, RuntimeFailure]:
        """Return the cached ``rosa.remote.Session`` or fake channel for one endpoint."""
        channel = self._proxy_channels.get(target)
        if channel is None:
            try:
                grpc = self._grpc
                if grpc is None:
                    return Result(error=failure(RuntimeFailure.NOT_OPEN, "gRPC is unavailable"))
                if _is_real_grpc_module(grpc):
                    channel = open_session(target, self.config.build_session_options())
                else:
                    channel = grpc.aio.insecure_channel(target)
            except Exception as error:
                return Result(error=unexpected_failure("gRPC channel creation", error))
            self._proxy_channels[target] = channel
        return Result(value=channel)

    def grpc_proxy_client(
        self: RosaRuntime, binding: ServiceBinding[Any], target: str
    ) -> Result[Any, RuntimeFailure]:
        """Return the cached gRPC client or creates it for one endpoint."""
        session_result = self.grpc_session(target)
        if session_result.error is not None:
            return session_result
        channel = session_result.value
        client_key = (binding.interface, target)
        client = self._proxy_clients.get(client_key)
        if client is None:
            factory = binding.grpc_proxy_factory
            if factory is None:
                return Result(
                    error=failure(
                        RuntimeFailure.INVALID_ARGUMENT,
                        "gRPC binding has no gRPC proxy factory",
                    )
                )
            try:
                client = factory(channel)
            except Exception as error:
                return Result(error=unexpected_failure("gRPC proxy factory", error))
            self._proxy_clients[client_key] = client
        return Result(value=client)

    def direct_proxy_client(
        self: RosaRuntime,
        binding: ServiceBinding[Any],
        locator: Iceoryx2Locator,
    ) -> Result[Any, RuntimeFailure]:
        """Return the cached direct client or creates it for one locator."""
        node_result = self.get_iceoryx2_node()
        if node_result.error is not None:
            return Result(error=node_result.error)
        target = locator.service_name
        client_key = (binding.interface, target)
        client = self._proxy_clients.get(client_key)
        if client is None:
            factory = binding.direct_proxy_factory
            if factory is None:
                return Result(
                    error=failure(
                        RuntimeFailure.INVALID_ARGUMENT,
                        "direct binding has no direct proxy factory",
                    )
                )
            try:
                client = factory(
                    node_result.value,
                    locator,
                    iox2=self._iceoryx2,
                )
            except Exception as error:
                return Result(error=unexpected_failure("direct proxy factory", error))
            self._proxy_clients[client_key] = client
        return Result(value=client)

    def get_iceoryx2_node(self) -> Result[Any, RuntimeFailure]:
        """Return the Runtime-owned IPC node used by direct service proxies."""
        if self._iceoryx2_node is not None:
            return Result(value=self._iceoryx2_node)
        if self._iceoryx2 is None:
            try:
                import iceoryx2  # ty: ignore[import-not-found]
            except ImportError as error:
                return Result(
                    error=failure(
                        RuntimeFailure.INTERNAL,
                        f"iceoryx2==0.8.1 is required for direct ROSA services: {error}",
                    )
                )
            # The native extension exports these members dynamically; its
            # Python package does not provide their static type information.
            self._iceoryx2 = cast(Any, iceoryx2)
        try:
            self._iceoryx2_node = self._iceoryx2.NodeBuilder.new().create(
                self._iceoryx2.ServiceType.Ipc
            )
        except Exception as error:
            return Result(error=unexpected_failure("iceoryx2 node creation", error))
        return Result(value=self._iceoryx2_node)

    def advertised_host(self: RosaRuntime) -> Result[str, RuntimeFailure]:
        """Use the explicit C++-compatible IPv4 or routes to the Registry."""
        if self._selected_advertised_host is not None:
            return Result(value=self._selected_advertised_host)
        explicit = self.config.advertised_host
        if explicit is not None:
            try:
                parsed = ipaddress.ip_address(explicit)
            except ValueError:
                return Result(
                    error=failure(
                        RuntimeFailure.INVALID_CONFIG,
                        "advertised_host must be an IPv4 literal",
                    )
                )
            if parsed.is_unspecified or parsed.is_loopback:
                return Result(
                    error=failure(
                        RuntimeFailure.INVALID_CONFIG,
                        "advertised_host must be a non-loopback address when publishing",
                    )
                )
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
                    probe.bind((explicit, 0))
            except OSError as error:
                return Result(
                    error=failure(
                        RuntimeFailure.INVALID_CONFIG,
                        f"advertised_host {explicit!r} is not configured locally: {error}",
                    )
                )
            self._selected_advertised_host = explicit
            return Result(value=explicit)

        from urllib.parse import urlsplit

        try:
            target = urlsplit(f"//{self.config.registry_target}")
            hostname = target.hostname
            port = target.port
        except ValueError as error:
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    f"registry_target is invalid: {error}",
                )
            )
        if hostname is None or port is None:
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    "registry_target must be host:port for automatic address selection",
                )
            )
        try:
            addresses = socket.getaddrinfo(hostname, port, socket.AF_INET, socket.SOCK_DGRAM)
        except OSError as error:
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    f"cannot resolve registry_target {self.config.registry_target!r}: {error}",
                )
            )
        for family, socktype, protocol, _canonical, address in addresses:
            try:
                with socket.socket(family, socktype, protocol) as probe:
                    probe.connect(address)
                    selected = probe.getsockname()[0]
                parsed = ipaddress.ip_address(selected)
                if parsed.version == 4 and not parsed.is_loopback and not parsed.is_unspecified:
                    self._selected_advertised_host = selected
                    return Result(value=selected)
            except OSError:
                continue
        return Result(
            error=failure(
                RuntimeFailure.INVALID_CONFIG,
                "could not select a non-loopback IPv4 address on the route to ROSA Registry",
            )
        )
