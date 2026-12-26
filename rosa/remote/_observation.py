"""Client observation lifecycle, reconnect loop, and session/server hooks."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, Callable
from contextlib import aclosing
from typing import Any, TypeVar
from weakref import WeakSet

import grpc
from google.protobuf.message import Message
from rosa import (
    CallError,
    Current,
    Discontinuity,
    ErrorInfo,
    EventFault,
    EventFrame,
    EventSink,
    EventStream,
    Faulted,
    Stale,
    StateSink,
    StateSnapshot,
    StateView,
    Value,
)
from rosa._reactive import ObservationResource, observation_resource

from ._call_context import current_call_context
from ._interceptor import CallInfo, RevocationWatch, ServerInterceptor
from ._interceptor_engine import _outbound_call
from ._server import Server
from ._session import Session, _SessionBinding
from ._transport_error import TransportError
from ._wire import (
    _Headers,
    _NANOS_PER_SECOND,
    _call_deadline,
    _outgoing_headers,
    _transport_failure,
)

_Handle = TypeVar("_Handle", bound=EventStream[Any, Any] | StateView[Any, Any])
_Item = TypeVar("_Item")


class _ObservationScope:
    def __init__(self, check_open: Callable[[], None] | None = None) -> None:
        self._streams: WeakSet[ObservationResource] = WeakSet()
        self._check_open = check_open
        self._closed = False

    def track(self, stream: _Handle) -> _Handle:
        if self._closed:
            if self._check_open is not None:
                self._check_open()
            raise RuntimeError("client is closed")
        resource = observation_resource(stream)
        if self._check_open is not None:
            resource.set_open_guard(self._check_open)
        self._streams.add(resource)
        return stream

    async def close(self) -> None:
        self._closed = True
        streams = tuple(self._streams)
        await asyncio.gather(
            *(stream.aclose(cancel=True) for stream in streams), return_exceptions=True
        )


async def _drive_observation(
    frames: AsyncGenerator[_Item | None, None],
    publish: Callable[[_Item], None],
    complete: Callable[[], None],
    end_activation: Callable[[], None],
) -> None:
    async with aclosing(frames):
        async for frame in frames:
            if frame is None:
                complete()
                return
            publish(frame)
    end_activation()


_Value = TypeVar("_Value")
_Error = TypeVar("_Error")


def _publish_event(sink: EventSink[_Value, _Error], frame: EventFrame[_Value, _Error]) -> None:
    if isinstance(frame, Value):
        sink.emit(frame.value)
    elif isinstance(frame, EventFault):
        sink.emit_fault(frame.fault)
    else:
        sink.emit_discontinuity()


def _publish_state(
    sink: StateSink[_Value, _Error],
    frame: StateSnapshot[_Value, _Error] | ErrorInfo[_Error],
) -> None:
    if isinstance(frame, Current):
        sink.set(frame.value)
    elif isinstance(frame, Stale):
        sink.publish(frame)
    elif isinstance(frame, Faulted):
        sink.invalidate(frame.fault)
    else:
        sink.report_fault(frame)


def _bind_client(session: Session, binding: _SessionBinding) -> grpc.aio.Channel:
    session._ensure_open()
    session._bindings.add(binding)
    return session._channel


def _ensure_session_open(session: Session) -> None:
    session._ensure_open()


def _session_is_closing(session: Session) -> bool:
    return session._closing is not None


def _session_deadline(session: Session) -> int:
    return _call_deadline(session._options.default_timeout)


def _has_unary_capacity(session: Session) -> bool:
    return len(session._calls) < session._options.max_unary


def _track_call(session: Session, call: grpc.aio.UnaryUnaryCall[Any, Any]) -> None:
    session._calls.add(call)


def _forget_call(session: Session, call: grpc.aio.UnaryUnaryCall[Any, Any]) -> None:
    session._calls.discard(call)


def _server_interceptors(server: Server) -> tuple[ServerInterceptor, ...]:
    return server._interceptors


def _server_shutdown_watch(server: Server) -> RevocationWatch:
    return server._shutdown_watch


def _register_service(server: Server, register: Callable[[grpc.aio.Server], None]) -> None:
    server._register(register)


async def _follow_observation(
    session: Session,
    info: CallInfo,
    attempt: Callable[[_Headers, float | None], grpc.aio.UnaryStreamCall[Message, Message]],
    decode: Callable[[Message], _Item | None],
    malformed: type[Exception],
    on_interrupt: Callable[[ErrorInfo[TransportError]], _Item],
    on_gap: Callable[[], _Item] | None,
) -> AsyncGenerator[_Item | None, None]:
    session._check_loop()
    policy = session._options.observation_recovery_policy
    backoff = policy.initial_delay.ticks
    started = False
    gap_pending = False
    while True:
        if session._closing is not None:
            raise asyncio.CancelledError("session closed during observation")
        if session._active_streams >= session._options.max_streams:
            failure = ErrorInfo(TransportError.OVERLOADED, 8, "client stream admission rejected")
        else:
            failure = ErrorInfo(TransportError.DISCONNECTED, 0, "observation disconnected")
            session._active_streams += 1
            publisher_completed = False
            try:
                async with _outbound_call(session, info) as outbound:
                    remaining = outbound.context.remaining_call_time
                    call = attempt(
                        _outgoing_headers(outbound),
                        remaining.ticks / _NANOS_PER_SECOND if remaining is not None else None,
                    )
                    try:
                        async for wire in call:
                            try:
                                frame = decode(wire)
                            except malformed as error:
                                raise CallError(
                                    ErrorInfo(
                                        TransportError.PROTOCOL,
                                        0,
                                        str(error) or "undecodable frame",
                                    )
                                ) from None
                            if frame is None:
                                publisher_completed = True
                                break
                            started = True
                            backoff = policy.initial_delay.ticks
                            if isinstance(frame, Discontinuity):
                                gap_pending = False
                            elif isinstance(frame, Value) and gap_pending and on_gap is not None:
                                gap_pending = False
                                yield on_gap()
                            yield frame
                        if not publisher_completed:
                            raise CallError(failure)
                    finally:
                        call.cancel()
                        del call
            except grpc.aio.AioRpcError as error:
                failure = _transport_failure(error)
            except CallError as error:
                if not isinstance(error.reason, TransportError):
                    raise
                failure = ErrorInfo(
                    error.reason, error.code, error.message, error.retry_after, error.details
                )
            finally:
                session._active_streams -= 1
            if publisher_completed:
                yield None
                return
        if session._closing is not None:
            raise asyncio.CancelledError("session closed during observation")
        yield on_interrupt(failure)
        remaining = current_call_context().remaining_call_time
        if not failure.reason.is_retryable or (remaining is not None and remaining.ticks == 0):
            return
        gap_pending = on_gap is not None and started
        hint = failure.retry_after
        delay = max(backoff, hint.ticks if hint is not None else 0)
        await asyncio.sleep(delay / 1_000_000_000)
        backoff = min(backoff * 2, policy.max_delay.ticks)
