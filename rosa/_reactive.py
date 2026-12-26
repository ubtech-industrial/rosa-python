"""Shared reactive stream engine and subscription handle."""

from __future__ import annotations

import asyncio
from collections import deque
from collections.abc import AsyncGenerator, Awaitable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, AsyncIterator, Callable, Generic, Protocol, TypeVar, cast

from ._frames import Discontinuity, EventFrame, F, StateSnapshot

T = TypeVar("T")
E = TypeVar("E")
_Value = TypeVar("_Value", covariant=True)
_Error = TypeVar("_Error", covariant=True)


@dataclass(frozen=True, slots=True)
class _Completed:
    pass


@dataclass(frozen=True, slots=True)
class _Cancelled:
    pass


@dataclass(frozen=True, slots=True)
class _DriverFailed:
    cause: Exception


class _SharedStream(Generic[T, E]):
    """Bounded subscriptions confined to one asyncio event loop."""

    def __init__(self, *, state: bool = False, capacity: int = 64):
        if type(capacity) is not int or capacity <= 0:
            raise ValueError("event capacity must be a positive integer")
        self._activate: Callable[[object], Awaitable[None]] | None = None
        self._state = state
        self._capacity = capacity
        self._loop: asyncio.AbstractEventLoop | None = None
        self._subscribers: set[Subscription[Any]] = set()
        self._latest: Any | None = None
        self._task: asyncio.Task[None] | None = None
        self._finishing: asyncio.Task[None] | None = None
        self._retired: set[asyncio.Task[None]] = set()
        self._generation: object | None = None
        self._terminal: _Completed | _Cancelled | None = None
        self._open_guard: Callable[[], None] | None = None

    def set_open_guard(self, guard: Callable[[], None]) -> None:
        self._open_guard = guard

    @property
    def is_state(self) -> bool:
        return self._state

    def latest_snapshot(self) -> StateSnapshot[Any, Any] | None:
        self._check_loop()
        return self._latest if self._state else None

    def _check_loop(self, *, bind: bool = False) -> None:
        if bind or self._loop is not None:
            loop = asyncio.get_running_loop()
            if self._loop is None:
                self._loop = loop
            elif loop is not self._loop:
                raise RuntimeError("observable belongs to another event loop")

    @asynccontextmanager
    async def subscription(self) -> AsyncGenerator[Subscription[Any], None]:
        subscription = self.subscribe()
        try:
            yield subscription
        finally:
            await subscription.aclose()

    def subscribe(self) -> Subscription[Any]:
        self._check_loop(bind=True)
        if self._open_guard is not None:
            self._open_guard()
        subscription: Subscription[Any] = Subscription._create(self)
        previous_terminal, previous_latest = self._terminal, self._latest
        previous_generation = self._generation
        try:
            self._subscribers.add(subscription)
            if self._terminal is None and self._state and self._latest is not None:
                subscription._offer(self._latest)
            if self._terminal is not None:
                subscription._finish(self._terminal)
            elif self._activate is not None and self._task is None:
                generation = self._generation = object()
                producer = self._produce(generation, tuple(self._retired))
                try:
                    self._task = asyncio.create_task(producer)
                except BaseException:
                    producer.close()
                    raise
        except BaseException:
            self._subscribers.discard(subscription)
            self._terminal, self._latest = previous_terminal, previous_latest
            self._generation = previous_generation
            raise
        return subscription

    def publish(self, frame: Any, generation: object | None = None) -> None:
        self._check_loop()
        if generation is not None and self._generation is not generation:
            return
        if self._terminal is not None:
            return
        subscribers = tuple(self._subscribers)
        if self._state:
            self._latest = frame
        for subscription in subscribers:
            subscription._offer(frame)

    def finish(self, terminal: _Completed | _Cancelled, generation: object | None = None) -> None:
        self._check_loop()
        if generation is not None and self._generation is not generation:
            return
        if self._terminal is not None:
            return
        subscribers = tuple(self._subscribers)
        self._terminal = terminal
        if isinstance(terminal, _Cancelled):
            self._latest = None
        self._subscribers.clear()
        for subscription in subscribers:
            subscription._finish(terminal)

    def _stop(self, *, preserve_latest: bool = False) -> asyncio.Task[None] | None:
        # Invalidate frames and terminal callbacks BEFORE cancellation can run
        # user source cleanup and before another subscription starts a task.
        task, self._task = self._task, None
        self._generation = None
        if not preserve_latest and self._activate is not None and self._terminal is None:
            self._latest = None
        if task is not None:
            self._retired.add(task)
            task.add_done_callback(self._retired.discard)
            if task is not asyncio.current_task():
                task.cancel()
        return task

    async def _produce(self, generation: object, retired: tuple[asyncio.Task[None], ...]) -> None:
        # Eager task factories must let subscribe commit the generation first.
        await asyncio.sleep(0)
        if retired:
            await asyncio.shield(asyncio.gather(*retired, return_exceptions=True))
        if self._generation is generation:
            await self._run_activation(generation)

    async def _run_activation(self, generation: object) -> None:
        assert self._activate is not None
        terminal: _Cancelled | _DriverFailed = _Cancelled()
        try:
            await self._activate(generation)
            if self._generation is generation:
                raise RuntimeError("observable driver returned without completing")
        except asyncio.CancelledError:
            raise
        except Exception as error:
            terminal = _DriverFailed(error)
        finally:
            current = self._generation is generation
            if current:
                subscribers = tuple(self._subscribers)
                self._subscribers.clear()
                self._stop()
                for subscription in subscribers:
                    subscription._finish(terminal)
            if isinstance(terminal, _DriverFailed):
                asyncio.get_running_loop().call_exception_handler(
                    {
                        "message": "observable driver failed",
                        "exception": terminal.cause,
                    }
                )

    def complete(self, generation: object) -> None:
        self._check_loop()
        if self._generation is generation:
            self.finish(_Completed(), generation)
            task = self._stop()
            if task is not None and task is asyncio.current_task():
                self._finishing = task
                task.add_done_callback(self._finished)

    def end_activation(self, generation: object) -> None:
        self._check_loop()
        if self._generation is not generation:
            return
        subscribers = tuple(self._subscribers)
        self._subscribers.clear()
        task = self._stop(preserve_latest=True)
        for subscription in subscribers:
            subscription._finish(_Completed())
        if task is not None and task is asyncio.current_task():
            self._finishing = task
            task.add_done_callback(self._finished)

    def _finished(self, task: asyncio.Task[None]) -> None:
        if self._finishing is task:
            self._finishing = None

    async def remove(self, subscription: Subscription[Any]) -> None:
        self._check_loop()
        if subscription not in self._subscribers:
            return
        self._subscribers.remove(subscription)
        if not self._subscribers:
            task = self._stop()
            if task is not None and task is not asyncio.current_task():
                await asyncio.shield(asyncio.gather(task, return_exceptions=True))

    async def aclose(self, *, cancel: bool = False) -> None:
        self._check_loop(bind=True)
        if cancel:
            self._latest = None
        self.finish(_Cancelled() if cancel else _Completed())
        self._stop()
        current = asyncio.current_task()
        if self._finishing is not None and self._finishing is not current:
            self._finishing.cancel()
            self._finishing = None
        tasks = tuple(task for task in self._retired if task is not current)
        if tasks:
            await asyncio.shield(asyncio.gather(*tasks, return_exceptions=True))


class Subscription(AsyncIterator[F], Generic[F]):
    """Iterate frames while the subscription context is open."""

    _owner: _SharedStream[Any, Any]
    _buffer: deque[tuple[EventFrame[Any, Any] | StateSnapshot[Any, Any], bool]]
    _gap_tail: bool
    _ready: asyncio.Event
    _closed: bool
    _terminal: _Completed | _Cancelled | _DriverFailed | None

    def __init__(self) -> None:
        raise TypeError("Subscription is created when entering its async context")

    @classmethod
    def _create(cls, owner: _SharedStream[Any, Any]) -> Subscription[F]:
        subscription = object.__new__(cls)
        subscription._owner = owner
        subscription._buffer = deque()
        subscription._gap_tail = False
        subscription._ready = asyncio.Event()
        subscription._closed = False
        subscription._terminal = None
        return subscription

    def _offer(self, frame: EventFrame[Any, Any] | StateSnapshot[Any, Any]) -> None:
        if self._closed or self._terminal is not None:
            return
        if self._owner.is_state:
            self._buffer.clear()
            self._buffer.append((frame, False))
        elif isinstance(frame, Discontinuity):
            self._gap_tail = True
        else:
            if len(self._buffer) >= self._owner._capacity:
                self._buffer.clear()
                self._gap_tail = True
            self._buffer.append((frame, self._gap_tail))
            self._gap_tail = False
        self._ready.set()

    def _finish(self, terminal: _Completed | _Cancelled | _DriverFailed) -> None:
        self._terminal = terminal
        if isinstance(terminal, (_Cancelled, _DriverFailed)):
            self._buffer.clear()
            self._gap_tail = False
        self._ready.set()

    def __aiter__(self) -> Subscription[F]:
        return self

    async def __anext__(self) -> F:
        try:
            while True:
                if self._closed:
                    raise StopAsyncIteration
                if self._buffer:
                    frame, gap = self._buffer[0]
                    if gap:
                        self._buffer[0] = (frame, False)
                        return cast(F, Discontinuity())
                    return cast(F, self._buffer.popleft()[0])
                if self._gap_tail:
                    self._gap_tail = False
                    return cast(F, Discontinuity())
                if self._terminal is not None:
                    await self.aclose()
                    raise StopAsyncIteration
                self._ready.clear()
                await self._ready.wait()
        except asyncio.CancelledError:
            await self.aclose()
            raise

    async def aclose(self) -> None:
        """Unregister this subscription; the last subscriber cancels and awaits the source."""
        if not self._closed:
            self._closed = True
            self._ready.set()
            self._buffer.clear()
            self._gap_tail = False
            await self._owner.remove(self)


class ObservationResource(Protocol):
    async def aclose(self, *, cancel: bool = False) -> None: ...
    def set_open_guard(self, guard: Callable[[], None]) -> None: ...


def observation_resource(handle: Any) -> ObservationResource:
    return handle._shared
