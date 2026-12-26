"""Managed gRPC server host."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from types import TracebackType

import grpc
from rosa import ErrorInfo

from ._endpoint import Endpoint
from ._interceptor import RevocationWatch
from ._policies import ServerOptions, _grpc_milliseconds
from ._transport_error import TransportError


class Server:
    """Register services before accepting traffic and drain them on shutdown."""

    def __init__(
        self,
        endpoint: str | Endpoint,
        options: ServerOptions = ServerOptions(),  # noqa: B008 - ServerOptions is a frozen dataclass.
    ) -> None:
        self._loop = asyncio.get_running_loop()
        if isinstance(endpoint, str):
            self._endpoint = Endpoint(endpoint)
        elif isinstance(endpoint, Endpoint):
            self._endpoint = endpoint
        else:
            raise TypeError("endpoint must be str or Endpoint")
        self._interceptors = options.interceptors
        self._grace = options.shutdown_grace
        self._transport = grpc.aio.server(
            options=(
                ("grpc.max_metadata_size", 64 * 1024),
                ("grpc.absolute_max_metadata_size", 64 * 1024),
                ("grpc.max_receive_message_length", options.max_receive_message_bytes),
                ("grpc.max_send_message_length", options.max_send_message_bytes),
                ("grpc.so_reuseport", int(options.allow_port_reuse)),
                (
                    "grpc.http2.min_ping_interval_without_data_ms",
                    _grpc_milliseconds(options.keepalive.min_ping_interval),
                ),
                (
                    "grpc.keepalive_permit_without_calls",
                    int(options.keepalive.permit_without_calls),
                ),
                ("grpc.http2.max_ping_strikes", options.keepalive.max_ping_strikes),
            )
        )
        self._starting: asyncio.Task[None] | None = None
        self._stopping: asyncio.Task[None] | None = None
        self._shutdown_watch = RevocationWatch()
        self._port: int | None = None

    @property
    def port(self) -> int | None:
        return self._port

    def _check_loop(self) -> None:
        if asyncio.get_running_loop() is not self._loop:
            raise RuntimeError("server belongs to another event loop")

    def _register(self, register: Callable[[grpc.aio.Server], None]) -> None:
        self._check_loop()
        if self._starting is not None or self._stopping is not None:
            raise RuntimeError("services must be registered before starting the server")
        register(self._transport)

    async def _start(self) -> None:
        port = self._transport.add_insecure_port(self._endpoint._target(listen=True))
        if port == 0:
            raise RuntimeError(f"could not bind server endpoint {self._endpoint.address!r}")
        await self._transport.start()
        self._port = None if self._endpoint.address.startswith("ipc://") else port

    async def start(self) -> None:
        self._check_loop()
        if self._stopping is not None:
            raise RuntimeError("server is closed")
        if self._starting is None:
            self._starting = self._loop.create_task(self._start())
        await asyncio.shield(self._starting)

    async def __aenter__(self) -> Server:
        try:
            await self.start()
        except BaseException:
            await self.close()
            raise
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.close()

    async def wait_terminated(self) -> None:
        self._check_loop()
        if self._starting is None:
            raise RuntimeError("server has not started")
        await asyncio.shield(self._starting)
        await self._transport.wait_for_termination()

    async def close(self) -> None:
        self._check_loop()
        if self._stopping is None:
            self._stopping = self._loop.create_task(self._shutdown())
        await asyncio.shield(self._stopping)

    async def _shutdown(self) -> None:
        if self._starting is not None:
            # A failed bind has already been reported by start.
            await asyncio.gather(self._starting, return_exceptions=True)
        self._shutdown_watch._revoke(
            ErrorInfo(TransportError.DISCONNECTED, message="server shutting down")
        )
        await self._transport.stop(self._grace.total_seconds())
