"""Core Foundation module."""

from __future__ import annotations

from ._errors import CallError, ErrorInfo
from ._events import EventEmitter, EventSink, EventSource, EventStream
from ._frames import (
    Current,
    Discontinuity,
    EventFault,
    EventFrame,
    Faulted,
    Stale,
    StateSnapshot,
    Value,
)
from ._reactive import Subscription
from ._state import StateSink, StateSource, StateStore, StateView
from ._types import Duration, Empty, NoError, Timestamp, Uptime

__all__ = (
    "CallError",
    "Current",
    "Discontinuity",
    "Duration",
    "Empty",
    "ErrorInfo",
    "EventEmitter",
    "EventFault",
    "EventFrame",
    "EventSink",
    "EventSource",
    "EventStream",
    "Faulted",
    "NoError",
    "Stale",
    "StateSink",
    "StateSnapshot",
    "StateSource",
    "StateStore",
    "StateView",
    "Subscription",
    "Timestamp",
    "Uptime",
    "Value",
)
