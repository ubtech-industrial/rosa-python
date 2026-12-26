"""Client and server interceptor contracts and revocation primitives."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from threading import Lock
from typing import Protocol

from rosa import Duration, ErrorInfo

from ._call_context import CallContext, Credentials, Principal, _checked_baggage
from ._metadata import CallKind
from ._transport_error import TransportError


@dataclass(frozen=True, slots=True)
class CallInfo:
    service_fqn: str
    contract_module: str
    interface_name: str
    method_name: str
    call_kind: CallKind
    tags: tuple[str, ...]
    peer_address: str | None = None


class CredentialsProvider(Protocol):
    async def resolve(self, call: CallInfo) -> Credentials | None: ...


class CallStatus(Enum):
    OK = "ok"
    DOMAIN_FAILURE = "domainFailure"
    TRANSPORT_FAILURE = "transportFailure"
    CANCELED = "canceled"


@dataclass(frozen=True, slots=True)
class CallOutcome:
    duration: Duration
    status: CallStatus
    transport_failure: ErrorInfo[TransportError] | None = None
    error_reason: str | None = None
    error_code: int | None = None
    error_message: str | None = None
    principal: Principal | None = None


class _Call:
    def __init__(
        self, info: CallInfo, context: CallContext, hop_metadata: Mapping[str, str]
    ) -> None:
        self._info = info
        self._context = context
        self._hop_metadata = _checked_baggage(hop_metadata)

    @property
    def call_info(self) -> CallInfo:
        return self._info

    @property
    def context(self) -> CallContext:
        return self._context

    @property
    def hop_metadata(self) -> Mapping[str, str]:
        return self._hop_metadata

    def set_baggage(self, key: str, value: str) -> None:
        self._context = self._context.with_baggage(key, value)

    def remove_baggage(self, key: str) -> None:
        self._context = self._context.without_baggage(key)


class OutboundCall(_Call):
    def set_credentials(self, credentials: Credentials) -> None:
        self._context = self._context.with_credentials(credentials)

    def clear_credentials(self) -> None:
        self._context = self._context.without_credentials()

    def set_hop_metadata(self, key: str, value: str) -> None:
        self._hop_metadata = _checked_baggage({**self._hop_metadata, key: value})

    def remove_hop_metadata(self, key: str) -> None:
        self._hop_metadata = _checked_baggage(
            {name: value for name, value in self._hop_metadata.items() if name != key}
        )


class InboundCall(_Call):
    def __init__(
        self,
        info: CallInfo,
        context: CallContext,
        hop_metadata: Mapping[str, str],
        credentials: Credentials | None,
    ) -> None:
        super().__init__(info, context, hop_metadata)
        self._credentials = credentials

    @property
    def credentials(self) -> Credentials | None:
        return self._credentials

    def set_principal(self, principal: Principal) -> None:
        self._context = self._context._derive()
        object.__setattr__(self._context, "_principal", principal)


class RevocationWatch:
    def __init__(self) -> None:
        self._lock = Lock()
        self._failure: ErrorInfo[TransportError] | None = None
        self._waiters: set[asyncio.Future[ErrorInfo[TransportError]]] = set()

    async def _wait(self) -> ErrorInfo[TransportError]:
        with self._lock:
            if self._failure is not None:
                return self._failure
            waiter = asyncio.get_running_loop().create_future()
            self._waiters.add(waiter)
        try:
            return await waiter
        finally:
            with self._lock:
                self._waiters.discard(waiter)

    def _revoke(self, reason: ErrorInfo[TransportError]) -> None:
        with self._lock:
            if self._failure is not None:
                return
            self._failure = reason
            waiters = tuple(self._waiters)
            self._waiters.clear()

        def resolve(waiter: asyncio.Future[ErrorInfo[TransportError]]) -> None:
            if not waiter.done():
                waiter.set_result(reason)

        for waiter in waiters:
            loop = waiter.get_loop()
            try:
                loop.call_soon_threadsafe(resolve, waiter)
            except RuntimeError:
                if not loop.is_closed():
                    raise


class RevocationSource:
    def __init__(self) -> None:
        self._watch = RevocationWatch()

    @property
    def watch(self) -> RevocationWatch:
        return self._watch

    def revoke(self, reason: ErrorInfo[TransportError] | None = None) -> None:
        from ._wire import _error_trailers

        failure = reason if reason is not None else ErrorInfo(TransportError.ACCESS_DENIED)
        if failure.reason.is_retryable:
            raise ValueError("revocation failure must not be retryable")
        _error_trailers(failure)
        self._watch._revoke(failure)


@dataclass(frozen=True, slots=True)
class Allow:
    revocation: RevocationWatch | None = None


@dataclass(frozen=True, slots=True)
class Reject:
    failure: ErrorInfo[TransportError]

    def __post_init__(self) -> None:
        from ._wire import _error_trailers

        _error_trailers(self.failure)


InboundDecision = Allow | Reject


class ClientInterceptor(Protocol):
    async def on_outbound(self, call: OutboundCall) -> None: ...
    def on_outcome(self, info: CallInfo, outcome: CallOutcome) -> None: ...


class ServerInterceptor(Protocol):
    async def on_inbound(self, call: InboundCall) -> InboundDecision: ...
    def on_complete(self, info: CallInfo, outcome: CallOutcome) -> None: ...
