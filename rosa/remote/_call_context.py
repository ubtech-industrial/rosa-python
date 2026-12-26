"""Call context, credentials, and principal propagation."""

from __future__ import annotations

import re
from collections.abc import AsyncGenerator, Generator, Mapping
from contextlib import asynccontextmanager, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from datetime import timedelta
from time import monotonic_ns
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Generic, TypeVar, cast
from urllib.parse import quote

from rosa import Duration

if TYPE_CHECKING:
    from ._interceptor import CredentialsProvider

_METADATA_KEY = re.compile(r"[a-z0-9._-]{1,64}")
_CREDENTIAL_SCHEME = re.compile(r"[A-Za-z0-9._-]{1,32}")
_T = TypeVar("_T")


def _checked_baggage(values: Mapping[str, str]) -> Mapping[str, str]:
    if len(values) > 32:
        raise ValueError("too many baggage entries")
    total = 0
    for key, value in values.items():
        if type(key) is not str or type(value) is not str:
            raise TypeError("baggage keys and values must be str")
        if not _METADATA_KEY.fullmatch(key):
            raise ValueError("invalid baggage key")
        total += len(key) + len(quote(value, safe=""))
        if total > 8192:
            raise ValueError("baggage exceeds its encoded size limit")
    return MappingProxyType(dict(values))


@dataclass(frozen=True, slots=True)
class TextCredentials:
    scheme: str
    value: str

    def __post_init__(self) -> None:
        if (
            not _CREDENTIAL_SCHEME.fullmatch(self.scheme)
            or len(self.scheme) + 1 + len(quote(self.value, safe="")) > 16384
        ):
            raise ValueError("invalid text credentials")


@dataclass(frozen=True, slots=True)
class BinaryCredentials:
    scheme: str
    payload: bytes

    def __post_init__(self) -> None:
        if (
            not _CREDENTIAL_SCHEME.fullmatch(self.scheme)
            or len(self.scheme) + 1 + len(self.payload) > 16384
        ):
            raise ValueError("invalid binary credentials")
        object.__setattr__(self, "payload", bytes(self.payload))


Credentials = TextCredentials | BinaryCredentials


def bearer_credentials(token: str) -> TextCredentials:
    return TextCredentials("Bearer", token)


@dataclass(frozen=True, slots=True, eq=False)
class PrincipalKey(Generic[_T]):
    name: str


@dataclass(frozen=True, slots=True)
class Principal:
    subject: str
    _extensions: Mapping[PrincipalKey[Any], Any]

    def __post_init__(self) -> None:
        object.__setattr__(self, "_extensions", MappingProxyType(dict(self._extensions)))

    @classmethod
    def create(
        cls,
        subject: str,
        *,
        extensions: Mapping[PrincipalKey[Any], Any] = MappingProxyType({}),
    ) -> Principal:
        return cls(subject, extensions)

    def extension(self, key: PrincipalKey[_T]) -> _T | None:
        return cast(_T | None, self._extensions.get(key))


@dataclass(frozen=True, slots=True, kw_only=True)
class CallContext:
    _deadline: int | None = field(default=None, repr=False)
    baggage: Mapping[str, str] = field(default_factory=dict)
    credentials: Credentials | None = field(default=None, repr=False)
    _provider: CredentialsProvider | None = field(default=None, repr=False)
    _principal: Principal | None = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "baggage", _checked_baggage(self.baggage))

    @property
    def remaining_call_time(self) -> Duration | None:
        if self._deadline is None:
            return None
        return Duration(max(0, min((1 << 63) - 1, self._deadline - monotonic_ns())))

    @property
    def principal(self) -> Principal | None:
        return self._principal

    def _derive(self, **changes: Any) -> CallContext:
        result = replace(self, **changes)
        object.__setattr__(result, "_principal", self._principal)
        return result

    def _limit(self, deadline: int | None) -> CallContext:
        if deadline is None or (self._deadline is not None and self._deadline <= deadline):
            return self
        return self._derive(_deadline=deadline)

    def with_timeout(self, timeout: Duration | timedelta) -> CallContext:
        if isinstance(timeout, timedelta):
            timeout = Duration.from_timedelta(timeout)
        elif not isinstance(timeout, Duration):
            raise TypeError("call timeout must be Duration or timedelta")
        if timeout.ticks < 0:
            raise ValueError("call timeout must be nonnegative")
        return self._limit(monotonic_ns() + timeout.ticks)

    def with_baggage(self, key: str, value: str) -> CallContext:
        return self._derive(baggage={**self.baggage, key: value})

    def without_baggage(self, key: str) -> CallContext:
        return self._derive(
            baggage={name: value for name, value in self.baggage.items() if name != key}
        )

    def without_all_baggage(self) -> CallContext:
        return self._derive(baggage={})

    def with_credentials(self, credentials: Credentials) -> CallContext:
        if not isinstance(credentials, (TextCredentials, BinaryCredentials)):
            raise TypeError("credentials must be TextCredentials or BinaryCredentials")
        return self._derive(credentials=credentials, _provider=None)

    def with_credentials_provider(self, provider: CredentialsProvider) -> CallContext:
        if provider is None or not callable(getattr(provider, "resolve", None)):
            raise TypeError("credentials provider must define a resolve method")
        return self._derive(credentials=None, _provider=provider)

    def without_credentials(self) -> CallContext:
        return self._derive(credentials=None, _provider=None)


_DEFAULT_CALL_CONTEXT = CallContext()
_call_context: ContextVar[CallContext | None] = ContextVar("remote_call_context", default=None)


def current_call_context() -> CallContext:
    context = _call_context.get()
    return _DEFAULT_CALL_CONTEXT if context is None else context


@contextmanager
def call_context(context: CallContext) -> Generator[None, None, None]:
    token = _call_context.set(context._limit(current_call_context()._deadline))
    try:
        yield
    finally:
        _call_context.reset(token)


@asynccontextmanager
async def call_timeout(timeout: Duration | timedelta) -> AsyncGenerator[None, None]:
    """Set a deadline for remote calls in this scope, including nested calls."""
    with call_context(current_call_context().with_timeout(timeout)):
        yield
