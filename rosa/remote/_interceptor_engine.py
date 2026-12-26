"""Client and server interceptor execution and revocation engine."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncGenerator, AsyncIterator, Callable
from contextlib import asynccontextmanager
from time import monotonic_ns
from typing import TYPE_CHECKING, TypeVar

import grpc
from google.protobuf.message import Message
from rosa import CallError, Duration, ErrorInfo

from ._call_context import (
    CallContext,
    _call_context,
    call_context,
    current_call_context,
)
from ._interceptor import (
    CallInfo,
    CallOutcome,
    CallStatus,
    ClientInterceptor,
    InboundCall,
    OutboundCall,
    Reject,
    RevocationWatch,
    ServerInterceptor,
)
from ._metadata import CallKind, ServiceMetadata
from ._transport_error import TransportError
from ._wire import (
    _BAGGAGE_HEADER,
    _HOP_HEADER,
    _NANOS_PER_SECOND,
    _STATUS_CATEGORIES,
    _TRAILER_STATUS,
    _decode_values,
    _error_trailers,
    _inbound_credentials,
    _reason_name,
    _transport_failure,
)

if TYPE_CHECKING:
    from ._session import Session

_Frame = TypeVar("_Frame")


def _call_info(metadata: ServiceMetadata, name: str, peer_address: str | None = None) -> CallInfo:
    method = next(method for method in metadata.methods if method.name == name)
    return CallInfo(
        metadata.wire_service_fqn,
        metadata.contract_module,
        metadata.interface_name,
        method.name,
        method.call_kind,
        method.tags,
        peer_address,
    )


class _TransportRejection(CallError):
    pass


def _outcome(
    start: int,
    error: BaseException | None,
    *,
    transport_code: grpc.StatusCode | None = None,
    transport_message: str = "",
) -> CallOutcome:
    duration = Duration(monotonic_ns() - start)
    if error is None:
        return CallOutcome(duration, CallStatus.OK)
    if isinstance(error, (asyncio.CancelledError, GeneratorExit)):
        return CallOutcome(duration, CallStatus.CANCELED)
    if isinstance(error, CallError) and not isinstance(error.failure.reason, TransportError):
        failure = error.failure
        return CallOutcome(
            duration,
            CallStatus.DOMAIN_FAILURE,
            error_reason=_reason_name(failure.reason),
            error_code=failure.code,
            error_message=failure.message,
        )
    if isinstance(error, grpc.aio.AioRpcError):
        failure = _transport_failure(error)
    elif isinstance(error, CallError) and isinstance(error.failure.reason, TransportError):
        failure = ErrorInfo(
            error.failure.reason, error.code, error.message, error.retry_after, error.details
        )
    elif isinstance(error, grpc.aio.AbortError) and transport_code is not None:
        category = _STATUS_CATEGORIES.get(transport_code.name, TransportError.UNKNOWN)
        failure = ErrorInfo(category, int(transport_code.value[0]), transport_message)
    else:
        failure = ErrorInfo(TransportError.PEER_FAULT, message="call processing failed")
    status = (
        CallStatus.CANCELED
        if failure.reason is TransportError.CANCELED
        else CallStatus.TRANSPORT_FAILURE
    )
    return CallOutcome(
        duration, status, failure, _reason_name(failure.reason), failure.code, failure.message
    )


def _notify(
    callback: Callable[[CallInfo, CallOutcome], None], info: CallInfo, outcome: CallOutcome
) -> None:
    try:
        callback(info, outcome)
    except Exception:
        logging.getLogger(__name__).exception("Remote interceptor completion failed")


@asynccontextmanager
async def _outbound_call(
    session: Session,
    info: CallInfo,
    deadline: int | None = None,
) -> AsyncGenerator[OutboundCall, None]:
    async with _run_outbound(session._options.interceptors, info, deadline) as call:
        yield call


@asynccontextmanager
async def _run_outbound(
    interceptors: tuple[ClientInterceptor, ...],
    info: CallInfo,
    deadline: int | None = None,
) -> AsyncGenerator[OutboundCall, None]:
    start = monotonic_ns()
    call = OutboundCall(info, current_call_context()._limit(deadline), {})
    entered = []
    error: BaseException | None = None
    try:
        remaining = call.context.remaining_call_time
        if remaining is not None and remaining.ticks <= 0:
            raise _TransportRejection(
                ErrorInfo(TransportError.TIMEOUT, 4, "call deadline exceeded")
            )
        limit = asyncio.timeout(None if remaining is None else remaining.ticks / _NANOS_PER_SECOND)
        try:
            async with limit:
                provider = call.context._provider
                if provider is not None:
                    with call_context(call.context):
                        credentials = await provider.resolve(info)
                    if credentials is not None:
                        call.set_credentials(credentials)
                    else:
                        call.clear_credentials()
                for interceptor in interceptors:
                    entered.append(interceptor)
                    with call_context(call.context):
                        await interceptor.on_outbound(call)
        except CallError:
            raise
        except Exception as failure:
            if limit.expired() and isinstance(failure, TimeoutError):
                raise _TransportRejection(
                    ErrorInfo(TransportError.TIMEOUT, 4, "call deadline exceeded")
                ) from failure
            raise _TransportRejection(
                ErrorInfo(TransportError.PEER_FAULT, message="outbound admission failed")
            ) from failure
        yield call
    except BaseException as caught:
        error = caught
        raise
    finally:
        if entered:
            outcome = _outcome(start, error)
            for interceptor in reversed(entered):
                _notify(interceptor.on_outcome, info, outcome)


@asynccontextmanager
async def _server_call_context(
    transport: grpc.aio.ServicerContext[Message, Message],
    info: CallInfo,
    interceptors: tuple[ServerInterceptor, ...],
) -> AsyncGenerator[tuple[RevocationWatch, ...], None]:
    metadata = tuple(transport.invocation_metadata() or ())
    remaining = transport.time_remaining()
    deadline = None if remaining is None else monotonic_ns() + int(remaining * _NANOS_PER_SECOND)
    try:
        context = CallContext(_deadline=deadline, baggage=_decode_values(metadata, _BAGGAGE_HEADER))
        call = InboundCall(
            info, context, _decode_values(metadata, _HOP_HEADER), _inbound_credentials(metadata)
        )
    except ValueError:
        await transport.abort(grpc.StatusCode.INVALID_ARGUMENT, "invalid request metadata")
        return
    try:
        async with _run_inbound(call, interceptors, transport) as watches:
            yield watches
    except _TransportRejection as caught:
        status = caught.failure
        assert isinstance(status.reason, TransportError)
        await transport.abort(
            _TRAILER_STATUS[status.reason],
            status.message,
            trailing_metadata=_error_trailers(status),
        )
        raise


@asynccontextmanager
async def _run_inbound(
    call: InboundCall,
    interceptors: tuple[ServerInterceptor, ...],
    transport: grpc.aio.ServicerContext[Message, Message] | None = None,
) -> AsyncGenerator[tuple[RevocationWatch, ...], None]:
    info = call.call_info
    start = monotonic_ns()
    entered = []
    watches: list[RevocationWatch] = []
    error: BaseException | None = None
    try:
        for interceptor in interceptors:
            entered.append(interceptor)
            token = _call_context.set(call.context)
            try:
                decision = await interceptor.on_inbound(call)
            finally:
                _call_context.reset(token)
            if isinstance(decision, Reject):
                raise _TransportRejection(decision.failure)
            if decision.revocation is not None and info.call_kind != CallKind.UNARY:
                watches.append(decision.revocation)
        token = _call_context.set(call.context)
        try:
            yield tuple(watches)
        finally:
            _call_context.reset(token)
    except BaseException as caught:
        error = caught
        raise
    finally:
        if entered:
            from dataclasses import replace

            raw_code = (
                transport.code()
                if transport is not None and isinstance(error, grpc.aio.AbortError)
                else None
            )
            raw_message = (
                (transport.details() or "")
                if transport is not None and isinstance(error, grpc.aio.AbortError)
                else ""
            )
            outcome = replace(
                _outcome(start, error, transport_code=raw_code, transport_message=raw_message),
                principal=call.context.principal,
            )
            for interceptor in reversed(entered):
                _notify(interceptor.on_complete, info, outcome)


async def _revocable_frames(
    subscription: AsyncIterator[_Frame],
    watches: tuple[RevocationWatch, ...],
) -> AsyncGenerator[_Frame, None]:
    if not watches:
        async for frame in subscription:
            yield frame
        return

    async def advance() -> _Frame:
        return await anext(subscription)

    revoked = tuple(asyncio.create_task(watch._wait()) for watch in watches)
    pending = None
    try:
        while True:
            pending = asyncio.create_task(advance())
            await asyncio.wait((pending, *revoked), return_when=asyncio.FIRST_COMPLETED)
            for cancellation in revoked:
                if cancellation.done():
                    raise _TransportRejection(cancellation.result())
            try:
                yield pending.result()
            except StopAsyncIteration:
                return
    finally:
        tasks = revoked if pending is None else (*revoked, pending)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
