"""ROSA Runtime facade."""

from __future__ import annotations

import asyncio
from typing import Any

from rosa.context import AppContext, ServiceRuntimeContext
from rosa.runtime.bindings import BindingCatalog, ImplementationBinding
from rosa.runtime.result import Failure
from rosa.runtime.runtime_common import RuntimeConfig, RuntimeFailure
from rosa.runtime.runtime_hosting import ServiceLease, RuntimeHostingMixin
from rosa.runtime.runtime_session import RuntimeSessionMixin
from rosa.runtime.runtime_transports import RuntimeTransportMixin
from rosa.service.service_types import ServiceKey


class RosaRuntime(
    RuntimeSessionMixin,
    RuntimeHostingMixin,
    RuntimeTransportMixin,
):
    """Owns Python-side Registry sessions, service bindings, proxies, and hosts.

    The class is a client of the existing C++ Registry. It does not implement a
    Registry server, Catalog, or server-side lease semantics.
    """

    def __init__(
        self,
        config: RuntimeConfig,
        bindings: BindingCatalog,
        *,
        clients: Any | None = None,
        grpc_module: Any | None = None,
        iceoryx2_module: Any | None = None,
    ) -> None:
        self.config = config
        self.bindings = bindings
        self._clients = clients
        self._grpc = grpc_module
        self._iceoryx2 = iceoryx2_module
        self._iceoryx2_node: Any | None = None
        self._session_id: str | None = None
        self._session_closing = False
        self._startup_idle = asyncio.Event()
        self._startup_idle.set()
        self._heartbeat_interval_seconds = 0.0
        self._heartbeat_task: asyncio.Task[None] | None = None
        self._heartbeat_error: Failure[RuntimeFailure] | None = None
        self._leases: dict[ServiceKey, ServiceLease] = {}
        self._pending_keys: set[ServiceKey] = set()
        self._lease_lock = asyncio.Lock()
        self._registry_lock = asyncio.Lock()
        self._registrations_idle = asyncio.Event()
        self._registrations_idle.set()
        self._proxy_clients: dict[tuple[type[Any], str], Any] = {}
        self._proxy_channels: dict[str, Any] = {}
        self._selected_advertised_host: str | None = None
        self._opened = False
        self._closed = False
        self._close_task: asyncio.Task[Any] | None = None
        self.app_context = AppContext(self)
        self.service_context = ServiceRuntimeContext(self)


def implementation_binding(
    implementation: type[Any], interface: type[Any], factory: Any
) -> ImplementationBinding[Any, Any]:
    """Construct an explicit implementation binding."""
    return ImplementationBinding(implementation, interface, factory)
