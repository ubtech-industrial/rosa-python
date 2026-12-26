"""gRPC wire header/trailer encoding, status mapping, and deadline helpers."""

from __future__ import annotations

import re
from enum import Enum
from time import monotonic_ns
from typing import TYPE_CHECKING, Any
from urllib.parse import quote, unquote_to_bytes

import grpc
from rosa import Duration, ErrorInfo

from ._call_context import (
    BinaryCredentials,
    Credentials,
    TextCredentials,
    _METADATA_KEY,
    current_call_context,
)
from ._transport_error import TransportError

if TYPE_CHECKING:
    from ._interceptor import OutboundCall

_NANOS_PER_SECOND = 1_000_000_000
_Headers = tuple[tuple[str, str | bytes], ...]


def _decode_value(encoded: str | bytes) -> str:
    if isinstance(encoded, bytes):
        encoded = encoded.decode("ascii")
    if not _PERCENT_VALUE.fullmatch(encoded):
        raise ValueError("invalid metadata encoding")
    return unquote_to_bytes(encoded).decode("utf-8")


def _decode_values(metadata: _Headers, prefix: str) -> dict[str, str]:
    values: dict[str, str] = {}
    size = 0
    for name, encoded in metadata:
        if not name.startswith(prefix):
            continue
        key = name[len(prefix) :]
        size += len(key) + len(encoded)
        if key in values or len(values) >= 32 or size > 8192 or not _METADATA_KEY.fullmatch(key):
            raise ValueError("invalid metadata keys or size")
        values[key] = _decode_value(encoded)
    return values


def _inbound_credentials(metadata: _Headers) -> Credentials | None:
    credentials: Credentials | None = None
    for name, payload in metadata:
        if name not in (_AUTH_HEADER, _AUTH_HEADER + "-bin"):
            continue
        if credentials is not None or len(payload) > 16384:
            raise ValueError("invalid inbound credentials")
        if name == _AUTH_HEADER and isinstance(payload, str):
            scheme, separator, value = payload.partition(" ")
            if not separator:
                raise ValueError("invalid text credentials")
            credentials = TextCredentials(scheme, _decode_value(value))
        elif name == _AUTH_HEADER + "-bin" and isinstance(payload, bytes) and payload:
            size = payload[0]
            if not 1 <= size <= 32 or len(payload) < size + 1:
                raise ValueError("invalid binary credentials")
            credentials = BinaryCredentials(
                payload[1 : size + 1].decode("ascii"), payload[size + 1 :]
            )
        else:
            raise ValueError("invalid credentials header")
    return credentials


def _encode_entry(name: str, value: str) -> tuple[str, str | bytes]:
    encoded = quote(value, safe="")
    return name, encoded.encode("ascii") if name.endswith("-bin") else encoded


def _outgoing_headers(call: OutboundCall) -> _Headers:
    headers: list[tuple[str, str | bytes]] = []
    for key, value in call.context.baggage.items():
        headers.append(_encode_entry(_BAGGAGE_HEADER + key, value))
    for key, value in call.hop_metadata.items():
        headers.append(_encode_entry(_HOP_HEADER + key, value))
    credentials = call.context.credentials
    if isinstance(credentials, TextCredentials):
        headers.append((_AUTH_HEADER, f"{credentials.scheme} {quote(credentials.value, safe='')}"))
    elif isinstance(credentials, BinaryCredentials):
        scheme = credentials.scheme.encode("ascii")
        headers.append((_AUTH_HEADER + "-bin", bytes([len(scheme)]) + scheme + credentials.payload))
    return tuple(headers)


_TRAILER_STATUS = {
    TransportError.TIMEOUT: grpc.StatusCode.DEADLINE_EXCEEDED,
    TransportError.DISCONNECTED: grpc.StatusCode.UNAVAILABLE,
    TransportError.CANCELED: grpc.StatusCode.CANCELLED,
    TransportError.ACCESS_DENIED: grpc.StatusCode.PERMISSION_DENIED,
    TransportError.OVERLOADED: grpc.StatusCode.RESOURCE_EXHAUSTED,
    TransportError.PROTOCOL: grpc.StatusCode.INVALID_ARGUMENT,
    TransportError.PEER_FAULT: grpc.StatusCode.INTERNAL,
    TransportError.DISPATCH_FAILURE: grpc.StatusCode.INTERNAL,
    TransportError.UNKNOWN: grpc.StatusCode.UNKNOWN,
}


def _error_trailers(failure: ErrorInfo[TransportError]) -> _Headers:
    if not -(1 << 31) <= failure.code < (1 << 31):
        raise ValueError("transport error code is outside the signed 32-bit range")
    trailers: list[tuple[str, str | bytes]] = [(_ERROR_CODE, str(failure.code))]
    details = failure.details
    if len(details) > 32:
        raise ValueError("too many transport error details")
    size = 0
    for key, value in sorted(details.items()):
        if not _METADATA_KEY.fullmatch(key):
            raise ValueError("invalid transport error detail key")
        entry = _encode_entry(_ERROR_DETAIL + key, value)
        size += len(entry[0]) + len(entry[1])
        if size > 4096:
            raise ValueError("transport error details exceed their encoded size limit")
        trailers.append(entry)
    if failure.retry_after is not None:
        delay_ms = min((failure.retry_after.ticks + 999_999) // 1_000_000, (1 << 31) - 1)
        trailers.append(("grpc-retry-pushback-ms", str(delay_ms)))
    return tuple(trailers)


def _call_deadline(default_timeout: Duration) -> int:
    inherited = current_call_context()._deadline
    return inherited if inherited is not None else monotonic_ns() + default_timeout.ticks


def _remaining_seconds(deadline: int) -> float:
    return max(0, deadline - monotonic_ns()) / _NANOS_PER_SECOND


_STATUS_CATEGORIES = {
    "CANCELLED": TransportError.CANCELED,
    "INVALID_ARGUMENT": TransportError.PROTOCOL,
    "DEADLINE_EXCEEDED": TransportError.TIMEOUT,
    "NOT_FOUND": TransportError.PEER_FAULT,
    "ALREADY_EXISTS": TransportError.PEER_FAULT,
    "PERMISSION_DENIED": TransportError.ACCESS_DENIED,
    "RESOURCE_EXHAUSTED": TransportError.OVERLOADED,
    "FAILED_PRECONDITION": TransportError.PROTOCOL,
    "ABORTED": TransportError.PEER_FAULT,
    "OUT_OF_RANGE": TransportError.PROTOCOL,
    "UNIMPLEMENTED": TransportError.PROTOCOL,
    "INTERNAL": TransportError.PEER_FAULT,
    "UNAVAILABLE": TransportError.DISCONNECTED,
    "DATA_LOSS": TransportError.PROTOCOL,
    "UNAUTHENTICATED": TransportError.ACCESS_DENIED,
}


def _category(error: grpc.aio.AioRpcError) -> TransportError:
    return _STATUS_CATEGORIES.get(error.code().name, TransportError.UNKNOWN)


def _status_code(error: grpc.aio.AioRpcError) -> int:
    return int(error.code().value[0])


def _retry_after(error: grpc.aio.AioRpcError) -> Duration | None:
    metadata = error.trailing_metadata()
    value: str | bytes | None = metadata.get("grpc-retry-pushback-ms") if metadata else None
    if isinstance(value, str) and 0 < len(value) <= 10 and value.isascii() and value.isdecimal():
        milliseconds = int(value)
        if milliseconds <= 2_147_483_647:
            return Duration(milliseconds * 1_000_000)
    return None


_WIRE_PREFIX = "rosa"
_BAGGAGE_HEADER = f"{_WIRE_PREFIX}-baggage-"
_AUTH_HEADER = f"{_WIRE_PREFIX}-auth"
_HOP_HEADER = f"{_WIRE_PREFIX}-meta-"
_ERROR_CODE = f"{_WIRE_PREFIX}-error-code"
_ERROR_DETAIL = f"{_WIRE_PREFIX}-error-detail-"
_DETAIL_KEY = re.compile(r"[a-z0-9._-]{1,64}")
_PERCENT_VALUE = re.compile(r"(?:[a-zA-Z0-9._~-]|%[a-fA-F0-9]{2})*")


def _transport_failure(error: grpc.aio.AioRpcError) -> ErrorInfo[TransportError]:
    code = _status_code(error)
    trailers = error.trailing_metadata()
    details: dict[str, str] = {}
    if trailers:
        raw_code = trailers.get(_ERROR_CODE)
        if isinstance(raw_code, str) and re.fullmatch(r"-?[0-9]{1,10}", raw_code):
            parsed = int(raw_code)
            if -(1 << 31) <= parsed < (1 << 31):
                code = parsed
        size = 0
        for name, entry in sorted(trailers, key=lambda trailer: trailer[0]):
            if not name.startswith(_ERROR_DETAIL):
                continue
            if isinstance(entry, bytes):
                try:
                    entry = entry.decode("ascii")
                except UnicodeDecodeError:
                    continue
            key = name[len(_ERROR_DETAIL) :]
            entry_size = len(name) + len(entry)
            if (
                key in details
                or len(details) == 32
                or size + entry_size > 4096
                or not _DETAIL_KEY.fullmatch(key)
                or not _PERCENT_VALUE.fullmatch(entry)
            ):
                continue
            try:
                details[key] = unquote_to_bytes(entry).decode("utf-8")
            except UnicodeDecodeError:
                continue
            size += entry_size
    return ErrorInfo(_category(error), code, error.details() or "", _retry_after(error), details)


def _reason_name(reason: Any) -> str:
    if isinstance(reason, TransportError):
        return "TransportError." + reason.name.title().replace("_", "")
    if isinstance(reason, Enum):
        contract = getattr(reason, "_contract_name", None)
        if isinstance(contract, str):
            return contract
        return f"{type(reason).__name__}.{reason.name}"
    return str(reason)
