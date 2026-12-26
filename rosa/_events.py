"""Event stream consumers and producers for Core Foundation."""

from __future__ import annotations

from collections.abc import Awaitable
from contextlib import AbstractAsyncContextManager
from types import TracebackType
from typing import Any, Callable, Generic, TypeVar

from ._errors import ErrorInfo
from ._frames import Discontinuity, EventFault, EventFrame, Value
from ._reactive import Subscription, _Completed, _SharedStream

T = TypeVar("T")
E = TypeVar("E")
_Value = TypeVar("_Value", covariant=True)
_Error = TypeVar("_Error", covariant=True)


class EventStream(Generic[_Value, _Error]):
    """A shared async event source; acquire subscriptions with async with stream.subscribe()."""

    _shared: _SharedStream[Any, Any]

    def __init__(self) -> None:
        raise TypeError("EventStream is created by its producer")

    @staticmethod
    def _create(shared: _SharedStream[T, E]) -> EventStream[T, E]:
        handle: EventStream[T, E] = object.__new__(EventStream)
        handle._shared = shared
        return handle

    def subscribe(self) -> AbstractAsyncContextManager[Subscription[EventFrame[_Value, _Error]]]:
        """Acquire an async context subscription; the first subscriber starts the source."""
        return self._shared.subscription()

    @staticmethod
    def from_source(
        activate: Callable[[EventSink[T, E]], Awaitable[None]], *, capacity: int = 64
    ) -> EventStream[T, E]:
        return EventSource(activate, capacity=capacity).stream()


class EventSink(Generic[T, E]):
    _shared: _SharedStream[T, E]
    _generation: object

    def __init__(self) -> None:
        raise TypeError("EventSink is created by its producer")

    @classmethod
    def _create(cls, shared: _SharedStream[T, E], generation: object) -> EventSink[T, E]:
        handle = object.__new__(cls)
        handle._shared = shared
        handle._generation = generation
        return handle

    def emit_frame(self, frame: EventFrame[T, E]) -> None:
        self._shared.publish(frame, self._generation)

    def emit(self, value: T) -> None:
        self.emit_frame(Value(value))

    def emit_fault(self, fault: ErrorInfo[E]) -> None:
        self.emit_frame(EventFault(fault))

    def emit_discontinuity(self) -> None:
        self.emit_frame(Discontinuity())

    def end_activation(self) -> None:
        """Drain this activation's subscriptions and allow a new activation."""
        self._shared.end_activation(self._generation)

    def complete(self) -> None:
        self._shared.complete(self._generation)


class EventSource(Generic[T, E]):
    def __init__(
        self, activate: Callable[[EventSink[T, E]], Awaitable[None]], *, capacity: int = 64
    ) -> None:
        self._stream: EventStream[T, E] = EventStream._create(_SharedStream(capacity=capacity))
        shared = self._stream._shared
        shared._activate = lambda generation: activate(EventSink._create(shared, generation))

    def stream(self) -> EventStream[T, E]:
        return self._stream

    async def __aenter__(self) -> EventSource[T, E]:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        await self._stream._shared.aclose()


class EventEmitter(Generic[T, E]):
    def __init__(self, *, capacity: int = 64) -> None:
        self._stream: EventStream[T, E] = EventStream._create(_SharedStream(capacity=capacity))

    def stream(self) -> EventStream[T, E]:
        return self._stream

    def emit_frame(self, frame: EventFrame[T, E]) -> None:
        self._stream._shared.publish(frame)

    def emit(self, value: T) -> None:
        self.emit_frame(Value(value))

    def emit_fault(self, fault: ErrorInfo[E]) -> None:
        self.emit_frame(EventFault(fault))

    def emit_discontinuity(self) -> None:
        self._stream._shared.publish(Discontinuity())

    def close(self) -> None:
        self._stream._shared.finish(_Completed())
