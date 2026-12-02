"""Closed-state behavior for generated ROSA client proxies."""

from __future__ import annotations

import inspect
from typing import Any

from rosa import (
    Event,
    EventStream,
    Failure,
    Issue,
    Result,
    Snapshot,
    StateView,
    TransportError,
)

_CLOSED_CODE = 14
_CLOSED_MESSAGE = "ROSA client is closed"


def closed_failure() -> Failure[TransportError]:
    """Return a failure for a closed proxy."""
    return Failure(TransportError.UNAVAILABLE, _CLOSED_CODE, _CLOSED_MESSAGE)


def closed_issue() -> Issue[TransportError]:
    """Return an issue for a closed proxy."""
    return Issue(TransportError.UNAVAILABLE, _CLOSED_CODE, _CLOSED_MESSAGE)


def is_event_stream(name: str) -> bool:
    """Determine whether an annotation describes an event stream."""
    return (
        name.startswith("stream_subscribe_")
        or name == "stream_change_events"
        or name == "stream_stream_frames"
        or name == "stream_frames"
    )


def client_state(proxy: Any) -> Any | None:
    """Find the generated ``__state`` attribute regardless of class name."""
    for name, value in vars(proxy).items():
        if name.endswith("__state"):
            return value
    return None


async def closed_snapshot_source():
    """Yield an unavailable snapshot for a closed proxy."""
    yield Snapshot("unavailable", issue=closed_issue())


async def closed_event_source():
    """Yield an issue event for a closed proxy."""
    yield Event("issue", issue=closed_issue())


class ProxyLifecycle:
    """Returns declared failures for RPC methods after a generated client closes."""

    def __getattribute__(self, name: str) -> Any:
        """Guard public method access after the proxy closes."""
        value = super().__getattribute__(name)
        if name.startswith("_") or not callable(value):
            return value
        if name in {"close", "__aenter__", "__aexit__"}:
            return value
        state = client_state(self)
        if state is None or not getattr(state, "_closed", False):
            return value
        if inspect.iscoroutinefunction(value):

            async def closed(*args: Any, **kwargs: Any) -> Any:
                return Result(error=closed_failure())

            return closed
        if inspect.isasyncgenfunction(value):
            if is_event_stream(name):

                async def closed_events(*args: Any, **kwargs: Any):
                    yield Event("issue", issue=closed_issue())

                return closed_events

            async def closed_snapshots(*args: Any, **kwargs: Any):
                yield Snapshot("unavailable", issue=closed_issue())

            return closed_snapshots
        if name.startswith("observe_"):

            def closed_view(*args: Any, **kwargs: Any) -> StateView[Any, Any]:
                return StateView(closed_snapshot_source)

            return closed_view
        if name.startswith("stream_"):

            def closed_stream(*args: Any, **kwargs: Any) -> EventStream[Any, Any]:
                return EventStream(closed_event_source)

            return closed_stream
        return value
