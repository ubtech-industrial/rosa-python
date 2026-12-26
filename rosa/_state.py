"""State view consumers and producers for Core Foundation."""

from __future__ import annotations

from collections.abc import Awaitable
from contextlib import AbstractAsyncContextManager
from types import TracebackType
from typing import Any, Callable, Generic, TypeVar

from ._errors import ErrorInfo
from ._frames import Current, Faulted, Stale, StateSnapshot
from ._reactive import Subscription, _Completed, _SharedStream

T = TypeVar("T")
E = TypeVar("E")
_Value = TypeVar("_Value", covariant=True)
_Error = TypeVar("_Error", covariant=True)


class StateView(Generic[_Value, _Error]):
    """A shared state source replaying its latest real snapshot to new subscriptions."""

    _shared: _SharedStream[Any, Any]

    def __init__(self) -> None:
        raise TypeError("StateView is created by its producer")

    @staticmethod
    def _create(shared: _SharedStream[T, E]) -> StateView[T, E]:
        handle: StateView[T, E] = object.__new__(StateView)
        handle._shared = shared
        return handle

    def subscribe(self) -> AbstractAsyncContextManager[Subscription[StateSnapshot[_Value, _Error]]]:
        """Acquire an async context subscription and replay the latest snapshot, if present."""
        return self._shared.subscription()

    def snapshot(self) -> StateSnapshot[_Value, _Error] | None:
        """Return the latest cached snapshot, if present."""
        return self._shared.latest_snapshot()

    @staticmethod
    def from_source(activate: Callable[[StateSink[T, E]], Awaitable[None]]) -> StateView[T, E]:
        return StateSource(activate).view()


class StateSink(Generic[T, E]):
    _shared: _SharedStream[T, E]
    _generation: object

    def __init__(self) -> None:
        raise TypeError("StateSink is created by its producer")

    @classmethod
    def _create(cls, shared: _SharedStream[T, E], generation: object) -> StateSink[T, E]:
        handle = object.__new__(cls)
        handle._shared = shared
        handle._generation = generation
        return handle

    def publish(self, snapshot: StateSnapshot[T, E]) -> None:
        self._shared.publish(snapshot, self._generation)

    def set(self, value: T) -> None:
        self.publish(Current(value))

    def report_fault(self, fault: ErrorInfo[E]) -> None:
        latest = self._shared.latest_snapshot()
        if isinstance(latest, Current):
            self.publish(Stale(latest.value, fault))
        elif isinstance(latest, Stale):
            self.publish(Stale(latest.last_value, fault))
        else:
            self.invalidate(fault)

    def invalidate(self, fault: ErrorInfo[E]) -> None:
        self.publish(Faulted(fault))

    def end_activation(self) -> None:
        """Drain this activation's subscriptions and allow a new activation."""
        self._shared.end_activation(self._generation)

    def complete(self) -> None:
        self._shared.complete(self._generation)


class StateSource(Generic[T, E]):
    def __init__(self, activate: Callable[[StateSink[T, E]], Awaitable[None]]) -> None:
        self._view: StateView[T, E] = StateView._create(_SharedStream(state=True))
        shared = self._view._shared
        shared._activate = lambda generation: activate(StateSink._create(shared, generation))

    def view(self) -> StateView[T, E]:
        return self._view

    async def __aenter__(self) -> StateSource[T, E]:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        await self._view._shared.aclose()


class StateStore(Generic[T, E]):
    def __init__(self, initial: T) -> None:
        self._view: StateView[T, E] = StateView._create(_SharedStream(state=True))
        self.set(initial)

    def view(self) -> StateView[T, E]:
        return self._view

    def snapshot(self) -> StateSnapshot[T, E]:
        snapshot = self._view.snapshot()
        assert snapshot is not None
        return snapshot

    def publish(self, snapshot: StateSnapshot[T, E]) -> None:
        self._view._shared.publish(snapshot)

    def set(self, value: T) -> None:
        self.publish(Current(value))

    def report_fault(self, fault: ErrorInfo[E]) -> None:
        snapshot = self.snapshot()
        if isinstance(snapshot, Current):
            self._view._shared.publish(Stale(snapshot.value, fault))
        elif isinstance(snapshot, Stale):
            self._view._shared.publish(Stale(snapshot.last_value, fault))
        else:
            self.invalidate(fault)

    def invalidate(self, fault: ErrorInfo[E]) -> None:
        self._view._shared.publish(Faulted(fault))

    def close(self) -> None:
        self._view._shared.finish(_Completed())
