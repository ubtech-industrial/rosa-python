"""Managed gRPC client session."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable
from types import TracebackType
from typing import Any, Protocol
from weakref import WeakSet

import grpc
from rosa import Current, NoError, StateStore, StateView

from ._endpoint import ConnectionState, Endpoint
from ._policies import SessionOptions, _grpc_milliseconds

_CONNECTION_STATES = {
    grpc.ChannelConnectivity.IDLE: ConnectionState.IDLE,
    grpc.ChannelConnectivity.CONNECTING: ConnectionState.CONNECTING,
    grpc.ChannelConnectivity.READY: ConnectionState.READY,
    grpc.ChannelConnectivity.TRANSIENT_FAILURE: ConnectionState.DISCONNECTED,
}


class _SessionBinding(Protocol):
    def close(self) -> Awaitable[None]: ...


class _SessionClosedError(RuntimeError):
    """Internal marker for calls attempted on a closed Session."""


class Session:
    """Own a shared connection, its in-flight calls and its observations."""

    def __init__(
        self,
        endpoint: str | Endpoint,
        options: SessionOptions = SessionOptions(),  # noqa: B008 - SessionOptions is a frozen dataclass.
    ) -> None:
        self._loop = asyncio.get_running_loop()
        if isinstance(endpoint, str):
            address = Endpoint(endpoint)
        elif isinstance(endpoint, Endpoint):
            address = endpoint
        else:
            raise TypeError("endpoint must be str or Endpoint")
        channel_options = [
            ("grpc.max_metadata_size", 64 * 1024),
            ("grpc.absolute_max_metadata_size", 64 * 1024),
            ("grpc.max_receive_message_length", options.max_receive_message_bytes),
            ("grpc.max_send_message_length", options.max_send_message_bytes),
            ("grpc.enable_http_proxy", int(options.use_environment_proxy)),
        ]
        channel_options += (
            (
                "grpc.initial_reconnect_backoff_ms",
                _grpc_milliseconds(options.connect_backoff.initial_delay),
            ),
            (
                "grpc.max_reconnect_backoff_ms",
                _grpc_milliseconds(options.connect_backoff.max_delay),
            ),
        )
        if options.keepalive is not None:
            channel_options.extend(
                [
                    ("grpc.keepalive_time_ms", _grpc_milliseconds(options.keepalive.interval)),
                    ("grpc.keepalive_timeout_ms", _grpc_milliseconds(options.keepalive.timeout)),
                    (
                        "grpc.keepalive_permit_without_calls",
                        int(options.keepalive.permit_without_calls),
                    ),
                    ("grpc.http2.max_pings_without_data", 0),
                ]
            )
        self._channel = grpc.aio.insecure_channel(address._target(), options=channel_options)
        self._options = options
        self._bindings: WeakSet[_SessionBinding] = WeakSet()
        self._calls: set[grpc.aio.UnaryUnaryCall[Any, Any]] = set()
        self._closing: asyncio.Task[None] | None = None
        self._active_streams = 0
        self._connection = StateStore[ConnectionState, NoError](ConnectionState.IDLE)
        self._monitor: asyncio.Task[None] | None = None

    def connection_state(self) -> StateView[ConnectionState, NoError]:
        """Observe the shared channel state without requesting a connection."""
        self._check_loop()
        if self._closing is None and self._monitor is None:
            state = self._channel.get_state(try_to_connect=False)
            self._publish_connection_state(state)
            self._monitor = self._loop.create_task(self._monitor_connection())
        return self._connection.view()

    async def _monitor_connection(self) -> None:
        while self._closing is None:
            state = self._channel.get_state(try_to_connect=False)
            if state is grpc.ChannelConnectivity.SHUTDOWN:
                return
            self._publish_connection_state(state)
            await self._channel.wait_for_state_change(state)

    def _publish_connection_state(self, state: grpc.ChannelConnectivity) -> None:
        mapped = _CONNECTION_STATES.get(state)
        if mapped is not None and self._connection.snapshot() != Current(mapped):
            self._connection.set(mapped)

    def _check_loop(self) -> None:
        if asyncio.get_running_loop() is not self._loop:
            raise RuntimeError("session belongs to another event loop")

    def _ensure_open(self) -> None:
        self._check_loop()
        if self._closing is not None:
            raise _SessionClosedError("session is closed")

    async def __aenter__(self) -> Session:
        self._ensure_open()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.close()

    async def close(self) -> None:
        self._check_loop()
        if self._closing is None:
            self._closing = self._loop.create_task(self._shutdown())
        await asyncio.shield(self._closing)

    async def _shutdown(self) -> None:
        self._connection.set(ConnectionState.CLOSED)
        self._connection.close()
        try:
            calls = tuple(self._calls)
            for call in calls:
                call.cancel()
            await asyncio.gather(*calls, return_exceptions=True)
            self._calls.clear()
            bindings = tuple(self._bindings)
            await asyncio.gather(*(binding.close() for binding in bindings), return_exceptions=True)
        finally:
            closed = False
            try:
                await self._channel.close()
                closed = True
            finally:
                if self._monitor is not None:
                    if closed:
                        done, _ = await asyncio.wait((self._monitor,), timeout=0.05)
                        if not done:
                            self._monitor.cancel()
                    else:
                        self._monitor.cancel()
                    await asyncio.gather(self._monitor, return_exceptions=True)


def open_session(
    endpoint: str | Endpoint,
    options: SessionOptions = SessionOptions(),  # noqa: B008 - SessionOptions is a frozen dataclass.
) -> Session:
    """Open a session on the running event loop."""
    return Session(endpoint, options)
