"""Transport error categories for remote calls."""

from __future__ import annotations

from enum import Enum


class TransportError(Enum):
    """Actionable categories for a remote operation."""

    TIMEOUT = 1
    DISCONNECTED = 2
    CANCELED = 3
    ACCESS_DENIED = 4
    OVERLOADED = 5
    PROTOCOL = 6
    PEER_FAULT = 7
    UNKNOWN = 8
    DISPATCH_FAILURE = 9

    @property
    def is_retryable(self) -> bool:
        return self in (
            TransportError.TIMEOUT,
            TransportError.DISCONNECTED,
            TransportError.OVERLOADED,
        )

    @classmethod
    def _missing_(cls, value: object) -> TransportError | None:
        # Proto3 zero and unrecognized numeric wire values share one domain category.
        return cls.UNKNOWN if type(value) is int else None
