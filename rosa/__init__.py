"""The Python Foundation runtime emitted by ts2x."""

from __future__ import annotations

import asyncio
import re
from datetime import date
from collections import deque
from dataclasses import dataclass
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Callable, Generic, TypeVar, cast
from weakref import WeakSet

if TYPE_CHECKING:
    from rosa.runtime.bindings import BindingCatalog
    from rosa.runtime.core import RosaRuntime
    from rosa.runtime.runtime_common import RuntimeConfig, RuntimeFailure

T = TypeVar("T")
I = TypeVar("I")  # noqa: E741


class NoIssue:
    """Uninhabited marker for a capability with no declared issues."""

    def __new__(cls) -> NoIssue:
        """Reject attempts to construct the uninhabited issue marker."""
        raise TypeError("NoIssue has no values")


@dataclass(frozen=True)
class DateTime:
    """UTC Gregorian components, year 1–9999; no leap seconds or local zone."""

    year: int
    month: int
    day: int
    hour: int = 0
    minute: int = 0
    second: int = 0
    nanosecond: int = 0

    def __post_init__(self) -> None:
        """Validate the generated value after construction."""
        components = (
            self.year,
            self.month,
            self.day,
            self.hour,
            self.minute,
            self.second,
            self.nanosecond,
        )
        if any(type(value) is not int for value in components):
            raise TypeError("DateTime components must be integers")
        date(self.year, self.month, self.day)
        if not (
            0 <= self.hour <= 23
            and 0 <= self.minute <= 59
            and 0 <= self.second <= 59
            and 0 <= self.nanosecond <= 999999999
        ):
            raise ValueError("invalid UTC DateTime components")

    def to_wire(self) -> str:
        """Encode the timestamp as a UTC wire string."""
        text = (
            f"{self.year:04d}-{self.month:02d}-{self.day:02d}T"
            f"{self.hour:02d}:{self.minute:02d}:{self.second:02d}"
        )
        if self.nanosecond:
            text += f".{self.nanosecond:09d}"
        return text + "Z"

    @classmethod
    def from_wire(cls, value: str) -> DateTime:
        """Decode a UTC wire timestamp."""
        match = re.fullmatch(
            r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})(?:\.([0-9]{1,9}))?Z",
            value,
        )
        if match is None:
            raise ValueError("malformed UTC DateTime")
        year, month, day, hour, minute, second = map(int, match.groups()[:6])
        nanos = int((match.group(7) or "").ljust(9, "0"))
        return cls(year, month, day, hour, minute, second, nanos)


@dataclass(frozen=True, order=True)
class Uptime:
    """Nanoseconds since this boot, including suspend; origin is caller-owned."""

    ticks: int

    def __post_init__(self) -> None:
        """Validate the generated value after construction."""
        if type(self.ticks) is not int:
            raise TypeError("Uptime ticks must be int")
        if not 0 <= self.ticks <= 9223372036854775807:
            raise ValueError("Uptime outside nonnegative int64 range")

    def __sub__(self, other: Uptime) -> int:
        """Return the elapsed nanoseconds between uptime readings."""
        if not isinstance(other, Uptime):
            return NotImplemented
        return self.ticks - other.ticks


class TransportError(IntEnum):
    """Fixed transport reason categories; Failure.code stores the separate numeric status code."""

    CANCELLED = 0
    UNKNOWN = 1
    INVALID_ARGUMENT = 2
    DEADLINE_EXCEEDED = 3
    NOT_FOUND = 4
    ALREADY_EXISTS = 5
    PERMISSION_DENIED = 6
    RESOURCE_EXHAUSTED = 7
    FAILED_PRECONDITION = 8
    ABORTED = 9
    OUT_OF_RANGE = 10
    UNIMPLEMENTED = 11
    INTERNAL = 12
    UNAVAILABLE = 13
    UNAUTHENTICATED = 14


@dataclass(frozen=True)
class Failure(Generic[I]):
    """A typed unary failure with a reason, numeric code and explanatory message."""

    reason: I
    code: int
    message: str


@dataclass(frozen=True)
class Issue(Generic[I]):
    """A typed reactive issue with a reason, numeric code and explanatory message."""

    reason: I
    code: int
    message: str


@dataclass(frozen=True)
class Result(Generic[T, I]):
    """An explicit unary success value or declared Failure; void success has value None."""

    value: T | None = None
    error: Failure[I] | None = None


@dataclass(frozen=True)
class Event(Generic[T, I]):
    """An event frame: value, issue, discontinuity or completed."""

    kind: str
    value: T | None = None
    issue: Issue[I] | None = None


@dataclass(frozen=True)
class Snapshot(Generic[T, I]):
    """A state observation: current, stale, unavailable, or completed."""

    kind: str
    value: T | None = None
    issue: Issue[I] | None = None


F = TypeVar("F", bound="Event[Any, Any] | Snapshot[Any, Any]")


@dataclass(frozen=True)
class _Completed:
    pass


@dataclass(frozen=True)
class _Failed:
    error: BaseException


class _SharedStream(Generic[T, I]):
    """Bounded subscriptions confined to one asyncio event loop."""

    def __init__(
        self,
        source: Callable[[], AsyncIterator[Any]] | None,
        state: bool = False,
        *,
        remote: bool = False,
    ):
        self._source = source
        self._state = state
        self._remote = remote
        self._closed = False
        self._subscribers: set[_Subscription[Any]] = set()
        self._latest: Any | None = None
        self._task: asyncio.Task[None] | None = None
        self._retired: set[asyncio.Task[None]] = set()
        self._generation: object | None = None
        self._terminal: _Completed | _Failed | None = None

    @property
    def is_state(self) -> bool:
        return self._state

    def latest_snapshot(self) -> Snapshot[Any, Any] | None:
        return self._latest if self._state and isinstance(self._latest, Snapshot) else None

    def subscribe(self) -> _Subscription[Any]:
        subscription: _Subscription[Any] = _Subscription(self)
        previous_terminal, previous_latest = self._terminal, self._latest
        previous_generation = self._generation
        if self._remote and not self._closed and self._task is None:
            # Completion belongs to a connection; a new observer starts a new
            # connection without replaying the old connection's state.
            self._terminal = None
            self._latest = None
        try:
            self._subscribers.add(subscription)
            if self._state and self._latest is not None:
                subscription.offer(self._latest)
            if self._terminal is not None:
                subscription.finish(self._terminal)
            elif self._source is not None and self._task is None:
                generation = self._generation = object()
                producer = self._produce(generation)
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
        if generation is not None and self._generation is not generation:
            return
        if self._terminal is not None:
            raise RuntimeError("producer is closed")
        subscribers = tuple(self._subscribers)
        if self._state:
            if frame.kind in ("stale", "unavailable") and frame.issue is None:
                raise ValueError("missing state issue")
            if frame.kind == "unavailable" and frame.value is not None:
                raise ValueError("unavailable state carries a value")
            self._latest = frame
        for subscription in subscribers:
            subscription.offer(frame)

    def finish(self, terminal: _Completed | _Failed, generation: object | None = None) -> None:
        if generation is not None and self._generation is not generation:
            return
        subscribers = tuple(self._subscribers)
        self._terminal = terminal
        self._subscribers.clear()
        for subscription in subscribers:
            subscription.finish(terminal)

    def _stop(self) -> asyncio.Task[None] | None:
        # Invalidate frames and terminal callbacks BEFORE cancellation can run
        # user source cleanup and before another subscription starts a task.
        task, self._task = self._task, None
        self._generation = None
        if task is not None:
            self._retired.add(task)
            task.add_done_callback(self._retired.discard)
            task.cancel()
        return task

    def detach(self, subscription: _Subscription[Any]) -> None:
        self._subscribers.discard(subscription)
        if not self._subscribers:
            self._stop()

    async def _produce(self, generation: object) -> None:
        # Even an eager task factory must not enter source code before subscribe
        # has committed task ownership. Cancellation before this point has no source.
        await asyncio.sleep(0)
        assert self._source is not None
        source: AsyncIterator[Any] | None = None
        terminal: _Completed | _Failed = _Completed()
        cancelled = False
        try:
            source = self._source()
            async for frame in source:
                if self._generation is not generation:
                    return
                if frame.kind == "completed":
                    break
                self.publish(frame, generation)
        except asyncio.CancelledError:
            cancelled = True
            raise
        except Exception as error:
            terminal = _Failed(error)
        finally:
            try:
                close = getattr(source, "aclose", None)
                if close is not None:
                    await close()
            except Exception as error:
                terminal = _Failed(error)
            finally:
                if self._generation is generation:
                    if not cancelled:
                        self.finish(terminal, generation)
                    self._task = None
                    self._generation = None

    async def remove(self, subscription: _Subscription[Any]) -> None:
        self._subscribers.discard(subscription)
        if not self._subscribers:
            task = self._stop()
            if task is not None and task is not asyncio.current_task():
                await asyncio.gather(task, return_exceptions=True)

    async def aclose(self) -> None:
        self._closed = True
        self.finish(_Completed())
        self._stop()
        tasks = tuple(task for task in self._retired if task is not asyncio.current_task())
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)


class _Subscription(AsyncIterator[F], Generic[F]):
    def __init__(self, owner: _SharedStream[Any, Any]):
        self._owner = owner
        self._buffer: deque[F] = deque()
        self._ready = asyncio.Event()
        self._closed = False
        self._terminal: _Completed | _Failed | None = None
        self._completion_observed = False

    def offer(self, frame: F) -> None:
        if self._closed or self._terminal is not None:
            return
        if (
            self._owner.is_state
            and self._buffer
            and self._buffer[-1].kind == frame.kind == "current"
        ):
            self._buffer[-1] = frame
        elif len(self._buffer) >= 64:
            if self._owner.is_state:
                self.finish(_Failed(BufferError("state transition buffer overflow")))
                self._owner.detach(self)
                return
            self._buffer.clear()
            self._buffer.append(cast(F, Event("discontinuity")))
            self._buffer.append(frame)
        else:
            self._buffer.append(frame)
        self._ready.set()

    def finish(self, terminal: _Completed | _Failed) -> None:
        self._terminal = terminal
        self._ready.set()

    def __aiter__(self) -> _Subscription[F]:
        return self

    async def __anext__(self) -> F:
        try:
            while True:
                if self._closed:
                    raise StopAsyncIteration
                if self._buffer:
                    return self._buffer.popleft()
                if self._terminal is not None:
                    terminal = self._terminal
                    if isinstance(terminal, _Completed) and not self._completion_observed:
                        self._completion_observed = True
                        # The owner selects the frame family for this subscription.
                        return cast(
                            F, Snapshot("completed") if self._owner.is_state else Event("completed")
                        )
                    await self.aclose()
                    if isinstance(terminal, _Failed):
                        raise terminal.error
                    raise StopAsyncIteration
                self._ready.clear()
                await self._ready.wait()
        except asyncio.CancelledError:
            await self.aclose()
            raise

    async def __aenter__(self) -> _Subscription[F]:
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Unregister this subscription; the last subscriber cancels and awaits the source."""
        if not self._closed:
            self._closed = True
            self._ready.set()
            self._buffer.clear()
            await self._owner.remove(self)


class EventStream(Generic[T, I]):
    """A shared async event source; acquire subscriptions with async with stream.subscribe()."""

    def __init__(
        self, source: Callable[[], AsyncIterator[Event[T, I]]] | None, *, remote: bool = False
    ):
        self._shared = _SharedStream(source, remote=remote)

    def subscribe(self) -> _Subscription[Event[T, I]]:
        """Acquire an async context subscription; the first subscriber starts the source."""
        return self._shared.subscribe()

    async def aclose(self) -> None:
        """Close the handle and await cancellation of all owned source tasks."""
        await self._shared.aclose()

    @classmethod
    def from_producer(cls) -> tuple[EventProducer[T, I], EventStream[T, I]]:
        """Return a local EventProducer and its shared EventStream."""
        stream = cls(None)
        return EventProducer(stream._shared), stream


class StateView(Generic[T, I]):
    """A shared state source replaying its latest real snapshot to new subscriptions."""

    def __init__(
        self, source: Callable[[], AsyncIterator[Snapshot[T, I]]] | None, *, remote: bool = False
    ):
        self._shared = _SharedStream(source, state=True, remote=remote)

    def subscribe(self) -> _Subscription[Snapshot[T, I]]:
        """Acquire an async context subscription and replay the latest snapshot, if present."""
        return self._shared.subscribe()

    async def aclose(self) -> None:
        """Close the view and await cancellation of all owned source tasks."""
        await self._shared.aclose()

    @classmethod
    def from_producer(cls) -> tuple[StateProducer[T, I], StateView[T, I]]:
        """Return a local StateProducer and its shared StateView, initially without a snapshot."""
        view = cls(None)
        return StateProducer(view._shared), view


class EventProducer(Generic[T, I]):
    """Publishes local events; events without subscribers are not retained."""

    def __init__(self, shared: _SharedStream[T, I]):
        self._shared = shared

    async def emit(self, value: T) -> None:
        """Publish a value to active subscribers."""
        self._shared.publish(Event("value", value=value))

    async def issue(self, issue: Issue[I]) -> None:
        """Publish a declared issue without completing the stream."""
        self._shared.publish(Event("issue", issue=issue))

    async def close(self) -> None:
        """Publish completion and prevent further emissions."""
        self._shared.finish(_Completed())


class StateProducer(Generic[T, I]):
    """Publishes current/stale snapshots and preserves the last value."""

    def __init__(self, shared: _SharedStream[T, I]):
        self._shared = shared

    async def update(self, value: T) -> None:
        """Publish and cache a current value, including None for Option contracts."""
        self._shared.publish(Snapshot("current", value=value))

    async def issue(self, issue: Issue[I]) -> None:
        """Publish stale with the last value, or unavailable before the first value."""
        latest = self._shared.latest_snapshot()
        if latest is not None and latest.kind in ("current", "stale"):
            self._shared.publish(Snapshot("stale", value=latest.value, issue=issue))
        else:
            self._shared.publish(Snapshot("unavailable", issue=issue))

    async def close(self) -> None:
        """Publish completion and prevent further updates."""
        self._shared.finish(_Completed())


S = TypeVar("S", bound="EventStream[Any, Any] | StateView[Any, Any]")


class StreamScope:
    """Owns remote connections while their handles or subscriptions are alive."""

    def __init__(self) -> None:
        self._streams: WeakSet[_SharedStream[Any, Any]] = WeakSet()
        self._closed = False

    def track(self, stream: S) -> S:
        """Register a handle for lifecycle closure and return the same typed handle."""
        if self._closed:
            raise RuntimeError("proxy is closed")
        self._streams.add(stream._shared)
        return stream

    async def aclose(self) -> None:
        """Close every live tracked connection and await its source cancellation."""
        self._closed = True
        await asyncio.gather(*(stream.aclose() for stream in tuple(self._streams)))


async def init(
    config: RuntimeConfig,
    bindings: BindingCatalog,
    *,
    clients: Any | None = None,
    grpc_module: Any | None = None,
    iceoryx2_module: Any | None = None,
) -> Result[RosaRuntime, RuntimeFailure]:
    """Initialize this process's ROSA Runtime and open its Registry session."""
    from rosa.initialize import init as initialize_runtime

    return await initialize_runtime(
        config,
        bindings,
        clients=clients,
        grpc_module=grpc_module,
        iceoryx2_module=iceoryx2_module,
    )


async def shutdown() -> Result[None, RuntimeFailure]:
    """Close the process Runtime initialized by ``rosa.init``."""
    from rosa.initialize import shutdown as shutdown_runtime

    return await shutdown_runtime()
