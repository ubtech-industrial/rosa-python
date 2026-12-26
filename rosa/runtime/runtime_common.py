"""Shared ROSA Runtime configuration, failures, and value adapters."""

from __future__ import annotations

import asyncio
import inspect
import ipaddress
import logging
import math
import os
import re
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path
from typing import Any

from rosa import CallError, Duration
from rosa.remote import (
    ClientInterceptor,
    KeepalivePolicy,
    ObservationRecoveryPolicy,
    ServerInterceptor,
    ServerOptions,
    SessionOptions,
    TransportError,
)
from rosa.runtime.bindings import BindingFailure
from rosa.runtime.result import Failure, Result
from rosa.service.service_types import (
    Endpoint,
    GrpcLocator,
    Iceoryx2Locator,
    ServiceDescriptor,
    ServiceKey,
)

LOGGER = logging.getLogger(__name__)
_PACKAGE_ID = re.compile(r"^[A-Za-z0-9._:-]+$")
_UNKNOWN_REGISTRY_SESSION_CODE = 2002
_DEFAULT_HEARTBEAT_INTERVAL_SECONDS = 2.0


def reserved_attribute(name: str) -> bool:
    """Match the C++ ServiceHostingManager reserved attribute namespace."""
    return name == "pid" or name.startswith("rosa.")


class RuntimeFailure(IntEnum):
    """Local Runtime failure reasons returned through ``Result``."""

    INVALID_CONFIG = 0
    NOT_OPEN = 1
    ALREADY_OPEN = 2
    MISSING_BINDING = 3
    INVALID_SELECTOR = 4
    NOT_FOUND = 5
    MISSING_TARGETS = 6
    CONTRACT_VERSION_MISMATCH = 7
    MULTIPLE_CANDIDATES = 8
    IDENTITY_CONFLICT = 9
    INVALID_ENDPOINT = 10
    UNAVAILABLE = 11
    RESOURCE_EXHAUSTED = 12
    DEADLINE_EXCEEDED = 13
    CANCELLED = 14
    INTERNAL = 15
    ALREADY_HOSTED = 16
    HOSTING_FAILED = 17
    OUTCOME_UNKNOWN = 18
    ROLLBACK_INCOMPLETE = 19
    NOT_HOSTED = 20
    CLOSE_FAILED = 21
    EMPTY_ENTITY_ID = 22
    TRANSPORT = 23
    INVALID_ARGUMENT = 24


def failure(reason: RuntimeFailure, message: str, code: int = 0) -> Failure[RuntimeFailure]:
    """Create a runtime failure with its default code."""
    return Failure(reason, code or int(reason), message)


_RESOLUTION_CODES = {
    RuntimeFailure.NOT_FOUND: 1000,
    RuntimeFailure.MULTIPLE_CANDIDATES: 1001,
    RuntimeFailure.IDENTITY_CONFLICT: 1002,
    RuntimeFailure.MISSING_TARGETS: 1003,
    RuntimeFailure.DEADLINE_EXCEEDED: 1006,
    RuntimeFailure.CANCELLED: 1007,
    RuntimeFailure.INVALID_ENDPOINT: 1008,
    RuntimeFailure.INVALID_SELECTOR: 1009,
    RuntimeFailure.UNAVAILABLE: 1010,
    RuntimeFailure.RESOURCE_EXHAUSTED: 1011,
    RuntimeFailure.INTERNAL: 1012,
    RuntimeFailure.CONTRACT_VERSION_MISMATCH: 1013,
}


def resolution_failure(
    reason: RuntimeFailure, message: str, code: int = 0
) -> Failure[RuntimeFailure]:
    """Create a discovery failure with its resolution code."""
    return failure(reason, message, code or _RESOLUTION_CODES.get(reason, 0))


def binding_failure(binding_error: Failure[Any]) -> Failure[RuntimeFailure]:
    """Map a local binding failure to the Runtime failure surface."""
    if binding_error.reason is BindingFailure.INVALID_SELECTOR:
        return resolution_failure(RuntimeFailure.INVALID_SELECTOR, binding_error.message)
    return failure(RuntimeFailure.MISSING_BINDING, binding_error.message, binding_error.code)


def same_optional_grpc(left: GrpcLocator | None, right: GrpcLocator | None) -> bool:
    """Compare optional gRPC endpoint locators."""
    if left is None or right is None:
        return left is None and right is None
    return (
        left.host == right.host
        and left.port == right.port
        and left.service_fqn == right.service_fqn
    )


def same_optional_iceoryx2(left: Iceoryx2Locator | None, right: Iceoryx2Locator | None) -> bool:
    """Compare optional iceoryx2 endpoint locators."""
    if left is None or right is None:
        return left is None and right is None
    return left.domain == right.domain and left.service_name == right.service_name


def same_endpoint(left: Endpoint, right: Endpoint) -> bool:
    """Compare two service endpoints."""
    return (
        left.id == right.id
        and left.scope == right.scope
        and left.kind == right.kind
        and same_optional_grpc(left.grpc, right.grpc)
        and same_optional_iceoryx2(left.iceoryx2, right.iceoryx2)
    )


def same_descriptor(left: ServiceDescriptor, right: ServiceDescriptor) -> bool:
    """Match C++ routeTargets: endpoints are compared as a set."""
    if len(left.endpoints) != len(right.endpoints) or left.attributes != right.attributes:
        return False
    return all(
        any(same_endpoint(endpoint, candidate) for candidate in right.endpoints)
        for endpoint in left.endpoints
    )


def unexpected_failure(operation: str, error: BaseException) -> Failure[RuntimeFailure]:
    """Convert an unexpected Python exception into a Runtime failure value."""
    return failure(
        RuntimeFailure.INTERNAL,
        f"{operation} failed: {error!r}",
    )


async def call_external(
    operation: str,
    call: Any,
    reason: RuntimeFailure = RuntimeFailure.INTERNAL,
) -> Result[Any, RuntimeFailure]:
    """Convert exceptions from one Python or third-party boundary to Result."""
    try:
        value = call()
        if inspect.isawaitable(value):
            value = await value
    except asyncio.CancelledError:
        raise
    except Exception as error:
        return Result(error=failure(reason, f"{operation} failed: {error!r}"))
    return Result(value=value)


async def call_registry(
    operation: str,
    call: Any,
) -> Result[Any, RuntimeFailure]:
    """Convert exceptions and generated Registry CallErrors at one boundary."""
    try:
        called = call()
        if inspect.isawaitable(called):
            called = await called
    except asyncio.CancelledError:
        raise
    except CallError as error:
        reason = (
            RuntimeFailure.TRANSPORT
            if isinstance(error.reason, TransportError)
            else RuntimeFailure.INTERNAL
        )
        return Result(
            error=failure(
                reason,
                f"{operation} failed: {error.message or error.reason!r}",
                error.code,
            )
        )
    except Exception as error:
        return Result(error=failure(RuntimeFailure.INTERNAL, f"{operation} failed: {error!r}"))
    return Result(value=called)


def registry_value(result: Any, operation: str) -> Result[Any, RuntimeFailure]:
    """Wrap a Registry value or unwrap a local Result without raising."""
    if isinstance(result, Result):
        return value(result, operation)
    return Result(value=result)


def registry_resolution_failure(
    error: Any, operation: str, key: ServiceKey
) -> Failure[RuntimeFailure]:
    """Translate a generated Resolve error while containing decode failures."""
    try:
        return resolution_error(error, operation, key)
    except Exception as decode_error:
        return failure(
            RuntimeFailure.INTERNAL,
            f"{operation} Registry error could not be decoded: {decode_error!r}",
        )


@dataclass(frozen=True)
class RuntimeConfig:
    """Network and identity configuration for a Python ROSA process.

    Args:
        registry_target: Registry gRPC target, such as `127.0.0.1:50051`.
        provider_id: Stable ROSA ServiceKey instance for services hosted here.
        advertised_host: Optional IPv4 address; C++-style route selection is used
            when omitted and a gRPC Host is published.
        listen_host: Local address to bind service listeners.
        listen_port: Service port, or zero to ask the OS for an available port.
        rpc_timeout_seconds: Finite timeout for unary discovery and lifecycle RPCs.

    """

    registry_target: str
    provider_id: str
    advertised_host: str | None = None
    listen_host: str = "0.0.0.0"
    listen_port: int = 0
    rpc_timeout_seconds: float = 5.0
    keepalive: KeepalivePolicy | None = KeepalivePolicy.balanced()
    observation_recovery: ObservationRecoveryPolicy = ObservationRecoveryPolicy()
    shutdown_grace_seconds: float = 2.0
    target_refresh_interval_seconds: float = 2.0
    client_interceptors: tuple[ClientInterceptor, ...] = ()
    server_interceptors: tuple[ServerInterceptor, ...] = ()
    session_options: SessionOptions | None = None
    server_options: ServerOptions | None = None

    def build_session_options(self) -> SessionOptions:
        """Build ``rosa.remote.SessionOptions`` from this runtime configuration."""
        if self.session_options is not None:
            return self.session_options
        ticks = max(1, int(round(self.rpc_timeout_seconds * 1_000_000_000)))
        return SessionOptions(
            default_timeout=Duration.from_nanoseconds(ticks),
            observation_recovery_policy=self.observation_recovery,
            keepalive=self.keepalive,
            interceptors=self.client_interceptors,
        )

    def build_server_options(self) -> ServerOptions:
        """Build ``rosa.remote.ServerOptions`` from this runtime configuration."""
        if self.server_options is not None:
            return self.server_options
        ticks = max(0, int(round(self.shutdown_grace_seconds * 1_000_000_000)))
        return ServerOptions(
            shutdown_grace=Duration.from_nanoseconds(ticks),
            interceptors=self.server_interceptors,
        )

    @classmethod
    def from_system_config(
        cls,
        provider_id: str,
        advertised_host: str | None = None,
        *,
        path: str | Path | None = None,
        listen_host: str = "0.0.0.0",
        listen_port: int = 0,
        rpc_timeout_seconds: float = 5.0,
    ) -> Result[RuntimeConfig, RuntimeFailure]:
        """Load runtime settings from system configuration."""
        return cls.load_system_config(
            provider_id,
            advertised_host,
            path=path,
            listen_host=listen_host,
            listen_port=listen_port,
            rpc_timeout_seconds=rpc_timeout_seconds,
        )

    @classmethod
    def load_system_config(
        cls,
        provider_id: str,
        advertised_host: str | None = None,
        *,
        path: str | Path | None = None,
        listen_host: str = "0.0.0.0",
        listen_port: int = 0,
        rpc_timeout_seconds: float = 5.0,
    ) -> Result[RuntimeConfig, RuntimeFailure]:
        """Load `[registry].address` like the C++ ROSA Runtime.

        The default file is `/etc/robot/rosa/registry.toml`. When no explicit
        path is passed, `ROSA_REGISTRY_CONFIG` selects an alternate file.
        Python 3.10 uses the `tomli` package; Python 3.11+ uses `tomllib`.
        """
        selected = path
        if selected is None:
            selected = os.environ.get("ROSA_REGISTRY_CONFIG", "/etc/robot/rosa/registry.toml")
        if not isinstance(selected, (str, Path)):
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    "configuration path must be a string or pathlib.Path",
                )
            )
        try:
            import tomllib
        except ImportError:
            try:
                import tomli as tomllib  # ty: ignore[import-not-found]
            except ImportError as error:
                return Result(
                    error=failure(
                        RuntimeFailure.INVALID_CONFIG,
                        "Python 3.10 requires tomli to read ROSA TOML configuration",
                    )
                )
        try:
            with Path(selected).open("rb") as stream:
                parsed = tomllib.load(stream)
        except (OSError, ValueError) as error:
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    f"cannot read ROSA configuration {selected!r}: {error}",
                )
            )
        registry = parsed.get("registry")
        if not isinstance(registry, dict):
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    f"{selected} must define [registry] as a table",
                )
            )
        address = registry.get("address")
        if not isinstance(address, str) or not address.strip():
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    f"{selected} has no [registry].address",
                )
            )
        config = cls(
            registry_target=address.strip(),
            provider_id=provider_id,
            advertised_host=advertised_host,
            listen_host=listen_host,
            listen_port=listen_port,
            rpc_timeout_seconds=rpc_timeout_seconds,
        )
        validation = config.validate()
        if validation.error is not None:
            return Result(error=validation.error)
        return Result(value=config)

    def validate(self) -> Result[None, RuntimeFailure]:
        """Validate the configuration without raising."""
        return self.validate_config()

    def validate_config(self) -> Result[None, RuntimeFailure]:
        """Validate the runtime configuration."""
        if (
            not isinstance(self.registry_target, str)
            or not isinstance(self.provider_id, str)
            or not self.registry_target
            or not self.provider_id
        ):
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    "registry_target and provider_id are required",
                )
            )
        if _PACKAGE_ID.fullmatch(self.provider_id) is None:
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    "provider_id must contain only [A-Za-z0-9._:-], matching C++ ROSA",
                )
            )
        if self.advertised_host is not None:
            if not isinstance(self.advertised_host, str):
                return Result(
                    error=failure(
                        RuntimeFailure.INVALID_CONFIG,
                        "advertised_host must be an IPv4 literal",
                    )
                )
            try:
                address = ipaddress.ip_address(self.advertised_host)
            except ValueError:
                return Result(
                    error=failure(
                        RuntimeFailure.INVALID_CONFIG,
                        "advertised_host must be an IPv4 literal",
                    )
                )
            if address.version != 4:
                return Result(
                    error=failure(
                        RuntimeFailure.INVALID_CONFIG,
                        "advertised_host must be an IPv4 literal",
                    )
                )
        if not isinstance(self.listen_host, str) or not self.listen_host:
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    "listen_host must not be empty",
                )
            )
        if not isinstance(self.listen_port, int) or not 0 <= self.listen_port <= 65535:
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    "listen_port must be between 0 and 65535",
                )
            )
        if (
            not isinstance(self.rpc_timeout_seconds, (int, float))
            or self.rpc_timeout_seconds <= 0
            or (
                isinstance(self.rpc_timeout_seconds, float)
                and not math.isfinite(self.rpc_timeout_seconds)
            )
        ):
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    "rpc_timeout_seconds must be finite and positive",
                )
            )
        if (
            isinstance(self.shutdown_grace_seconds, bool)
            or not isinstance(self.shutdown_grace_seconds, (int, float))
            or self.shutdown_grace_seconds < 0
            or (
                isinstance(self.shutdown_grace_seconds, float)
                and not math.isfinite(self.shutdown_grace_seconds)
            )
        ):
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    "shutdown_grace_seconds must be finite and non-negative",
                )
            )
        if (
            isinstance(self.target_refresh_interval_seconds, bool)
            or not isinstance(self.target_refresh_interval_seconds, (int, float))
            or self.target_refresh_interval_seconds <= 0
            or (
                isinstance(self.target_refresh_interval_seconds, float)
                and not math.isfinite(self.target_refresh_interval_seconds)
            )
        ):
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    "target_refresh_interval_seconds must be finite and positive",
                )
            )
        if self.session_options is not None and not isinstance(
            self.session_options, SessionOptions
        ):
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    "session_options must be SessionOptions or None",
                )
            )
        if self.server_options is not None and not isinstance(self.server_options, ServerOptions):
            return Result(
                error=failure(
                    RuntimeFailure.INVALID_CONFIG,
                    "server_options must be ServerOptions or None",
                )
            )
        return Result()


def value(result: Any, operation: str) -> Result[Any, RuntimeFailure]:
    """Unwraps a ts2x Result into a Runtime Result without raising."""
    error = getattr(result, "error", None)
    if error is not None:
        code = int(getattr(error, "code", 0) or 0)
        reason = getattr(error, "reason", None)
        mapped = (
            RuntimeFailure.TRANSPORT
            if isinstance(reason, TransportError)
            else RuntimeFailure.INTERNAL
        )
        return Result(
            error=failure(
                mapped,
                f"{operation} failed: {getattr(error, 'message', error)!r}",
                code,
            )
        )
    return Result(value=getattr(result, "value", None))


def resolution_error(error: Any, operation: str, key: ServiceKey) -> Failure[RuntimeFailure]:
    """Map a generated Resolve error to a typed Runtime failure."""
    from rosa.service.discovery import ResolveError

    reason = getattr(error, "reason", None)
    code = int(getattr(error, "code", 0) or 0)
    if reason == ResolveError.invalid_request:
        mapped = RuntimeFailure.NOT_FOUND
    elif reason == ResolveError.unavailable or reason in (
        TransportError.CANCELED,
        TransportError.TIMEOUT,
        TransportError.OVERLOADED,
        TransportError.DISCONNECTED,
    ):
        mapped = RuntimeFailure.UNAVAILABLE
    else:
        mapped = RuntimeFailure.INTERNAL
    return resolution_failure(
        mapped,
        f"Registry resolution failed for {key!r}: {error!r}",
        code,
    )
