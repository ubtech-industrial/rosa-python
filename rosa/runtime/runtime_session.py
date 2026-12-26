"""Registry Session and heartbeat lifecycle operations."""

from __future__ import annotations

import asyncio
from typing import Any, TYPE_CHECKING

from rosa import Duration, NoError, StateView
from rosa.remote import ConnectionState
from rosa.runtime.result import Failure, Result
from rosa.runtime.runtime_common import (
    LOGGER,
    RuntimeFailure,
    _DEFAULT_HEARTBEAT_INTERVAL_SECONDS,
    _UNKNOWN_REGISTRY_SESSION_CODE,
    call_registry,
    call_external,
    failure,
)
from rosa.runtime.runtime_transports import GeneratedClients
from rosa.service.service_types import ServiceState

if TYPE_CHECKING:
    from rosa.runtime.core import RosaRuntime


class RuntimeSessionMixin:
    """Registry session and heartbeat operations for a runtime."""

    @property
    def session_id(self) -> str | None:
        """Returns the active Registry session ID, or None when not open."""
        return self._session_id

    @property
    def heartbeat_error(self) -> Failure[RuntimeFailure] | None:
        """Returns the most recent keepalive failure, if any."""
        return self._heartbeat_error

    def registry_connection_state(self: RosaRuntime) -> StateView[ConnectionState, NoError] | None:
        """Observe the Registry ``Session`` connectivity state when available."""
        session = getattr(self._clients, "session", None)
        connection_state = getattr(session, "connection_state", None)
        if callable(connection_state):
            return connection_state()
        return None

    async def open(self: RosaRuntime) -> Result[None, RuntimeFailure]:
        """Open the Registry lease session; failures are returned as values."""
        return await self.open_runtime()

    async def open_runtime(self: RosaRuntime) -> Result[None, RuntimeFailure]:
        """Open the Registry lease session and schedules its heartbeat."""
        if self._closed or self._session_id is not None:
            return Result(
                error=failure(
                    RuntimeFailure.ALREADY_OPEN,
                    "ROSA Runtime is closed or already open",
                )
            )
        validation = self.config.validate()
        if validation.error is not None:
            return Result(error=validation.error)
        self._startup_idle.clear()
        try:
            if self._clients is None:
                clients = GeneratedClients.create(
                    self.config.registry_target,
                    self.config.build_session_options(),
                    self._grpc,
                )
                if clients.error is not None:
                    return await self.fail_open(clients.error)
                if clients.value is None:
                    return await self.fail_open(
                        failure(
                            RuntimeFailure.INTERNAL,
                            "Registry client creation returned no client",
                        )
                    )
                self._clients = clients.value
            if self._grpc is None:
                try:
                    import grpc
                except ImportError as error:
                    return await self.fail_open(
                        failure(
                            RuntimeFailure.INTERNAL,
                            f"grpcio is required to host or call ROSA services: {error}",
                        )
                    )
                self._grpc = grpc
            registry_clients = self._clients
            if registry_clients is None:
                return await self.fail_open(
                    failure(RuntimeFailure.INTERNAL, "Registry client is missing")
                )
            unwrapped = await call_registry(
                "OpenSession",
                lambda: registry_clients.registrar_client.open_session(),
            )
            if unwrapped.error is not None:
                return await self.fail_open(unwrapped.error)
            session = unwrapped.value
            if session is None or not session.session_id:
                return await self.fail_open(
                    failure(
                        RuntimeFailure.INTERNAL,
                        "Registry returned an empty session ID",
                    )
                )
            self._session_id = session.session_id
            self._opened = True
            # The wire field is nanoseconds. C++ RegistrarAdapter converts it
            # to a millisecond wait interval; preserve the same duration here.
            self._heartbeat_interval_seconds = self.heartbeat_interval(session.heartbeat_interval)
            self.bindings.freeze()
            self._heartbeat_task = asyncio.create_task(self.heartbeat())
            return Result()
        finally:
            self._startup_idle.set()

    async def fail_open(self, failure: Failure[RuntimeFailure]) -> Result[None, RuntimeFailure]:
        """Releases partial open resources, then marks this Runtime unusable."""
        await self.rollback_open()
        return Result(error=failure)

    async def rollback_open(self) -> None:
        """Close clients created by a failed open without waiting on startup.

        ``close_runtime()`` waits for ``_startup_idle``; calling it from ``open_runtime()``
        would deadlock because the event is only set in ``open_runtime()``'s finally
        block. This path therefore releases only the resources acquired before
        the failure.
        """
        clients = self._clients
        self._clients = None
        close_clients = getattr(clients, "close", None)
        if close_clients is not None:
            closed = await call_external("release ROSA clients", close_clients)
            if closed.error is not None:
                LOGGER.error(
                    "failed to release ROSA clients after open failure: %s",
                    closed.error.message,
                )
        self._closed = True

    async def __aenter__(self: RosaRuntime) -> Result[RosaRuntime, RuntimeFailure]:
        """Open this Runtime for use as an async context manager.

        The bound value is a ``Result`` because opening can fail. Callers that
        prefer a bare Runtime should call ``open()`` and check the result.
        """
        opened = await self.open()
        if opened.error is not None:
            return Result(error=opened.error)
        return Result(value=self)

    async def __aexit__(self: RosaRuntime, *_: Any) -> None:
        """Close services, proxies, and Registry session on context exit."""
        await self.close()

    async def heartbeat(self: RosaRuntime) -> None:
        """Run periodic Registry heartbeats until cancelled."""
        while True:
            await asyncio.sleep(self._heartbeat_interval_seconds)
            result = await self.heartbeat_tick()
            if result.error is not None:
                self._heartbeat_error = result.error
                LOGGER.error(
                    "ROSA Registry heartbeat failed: %s",
                    result.error.message,
                )

    async def heartbeat_tick(self: RosaRuntime) -> Result[None, RuntimeFailure]:
        """Renews the Registry lease and restores registrations on known loss."""
        clients = self._clients
        if clients is None:
            return Result(
                error=failure(
                    RuntimeFailure.NOT_OPEN,
                    "ROSA Runtime has no Registry client",
                )
            )
        async with self._registry_lock:
            if self._session_id is None:
                recovered = await self.ensure_registry_session_locked()
                if recovered.error is not None:
                    return Result(error=recovered.error)
                self._heartbeat_error = None
                return Result()
            session_result = await self.ensure_registry_session_locked()
            if session_result.error is not None:
                return Result(error=session_result.error)
            alive = await call_registry(
                "KeepAlive",
                lambda: clients.registrar_client.keep_alive(session_result.value),
            )
            if alive.error is not None:
                if alive.error.code != _UNKNOWN_REGISTRY_SESSION_CODE:
                    return Result(error=alive.error)
                self._session_id = None
                self._heartbeat_error = alive.error
                return Result()
            self._heartbeat_error = None
            return Result()

    async def ensure_registry_session_locked(
        self: RosaRuntime,
    ) -> Result[str, RuntimeFailure]:
        """Open a session and restores owned services after confirmed loss.

        The caller holds `_registry_lock`, keeping session recovery ordered with
        RegisterService, state reports, and UnregisterService.
        """
        clients = self._clients
        if clients is None:
            return Result(
                error=failure(
                    RuntimeFailure.NOT_OPEN,
                    "ROSA Runtime has no Registry client",
                )
            )
        proxy = clients.registrar_client
        if self._session_closing:
            if self._session_id is not None:
                fenced = await self.close_uncertain_session_locked(self._session_id)
                if fenced.error is not None:
                    return Result(error=fenced.error)
            else:
                self._session_closing = False
        if self._session_id is not None:
            return Result(value=self._session_id)

        opened = await call_registry("OpenSession(recovery)", lambda: proxy.open_session())
        if opened.error is not None:
            return Result(error=opened.error)
        session = opened.value
        if session is None or not session.session_id:
            return Result(
                error=failure(
                    RuntimeFailure.INTERNAL,
                    "Registry returned an empty session ID",
                )
            )
        self._session_id = session.session_id
        self._heartbeat_interval_seconds = self.heartbeat_interval(session.heartbeat_interval)
        for lease in tuple(self._leases.values()):
            if lease._registry_removed:
                continue
            restored = await call_registry(
                "RegisterService(recovery)",
                lambda: proxy.register_service(session.session_id, lease.key, lease.descriptor),
            )
            if restored.error is not None:
                return await self.rollback_registry_session(session.session_id, restored.error)
            stated = await call_registry(
                "ReportServiceState(Started recovery)",
                lambda: proxy.report_service_state(
                    session.session_id, lease.key, ServiceState.started
                ),
            )
            if stated.error is not None:
                return await self.rollback_registry_session(session.session_id, stated.error)
        return Result(value=session.session_id)

    async def close_uncertain_session_locked(self, session_id: str) -> Result[None, RuntimeFailure]:
        """Confirm a session fence before allowing a replacement session."""
        self._session_closing = True
        clients = self._clients
        if clients is None:
            return Result(
                error=failure(
                    RuntimeFailure.NOT_OPEN,
                    "ROSA Runtime has no Registry client",
                )
            )
        closed = await call_registry(
            "CloseSession(uncertain fence)",
            lambda: clients.registrar_client.close_session(session_id),
        )
        if closed.error is not None:
            return Result(error=closed.error)
        if self._session_id == session_id:
            self._session_id = None
        self._session_closing = False
        return Result()

    async def rollback_registry_session(
        self, session_id: str, failure: Failure[RuntimeFailure]
    ) -> Result[str, RuntimeFailure]:
        """Fence a failed replacement Registry session."""
        if self._clients is None:
            return Result(error=failure)
        proxy = self._clients.registrar_client
        self._session_closing = True
        closed = await call_registry(
            "CloseSession(recovery rollback)",
            lambda: proxy.close_session(session_id),
        )
        if closed.error is None:
            self._session_id = None
            self._session_closing = False
        else:
            # A partial restoration is fenced by closing the replacement
            # session. If CloseSession fails, retain its ID so a later tick can
            # confirm the fence before opening another session.
            LOGGER.error(
                "failed to close partially restored ROSA session: %s",
                closed.error.message,
            )
        return Result(error=failure)

    @staticmethod
    def heartbeat_interval(interval: Duration | int) -> float:
        """Convert a Registry heartbeat interval to seconds."""
        nanoseconds = interval.ticks if isinstance(interval, Duration) else interval
        if nanoseconds <= 0:
            return _DEFAULT_HEARTBEAT_INTERVAL_SECONDS
        return nanoseconds / 1_000_000_000

    def ensure_open(self) -> Result[None, RuntimeFailure]:
        """Check whether the runtime is open."""
        if self._closed or not self._opened:
            return Result(
                error=failure(
                    RuntimeFailure.NOT_OPEN,
                    "ROSA Runtime is not open",
                )
            )
        return Result()
