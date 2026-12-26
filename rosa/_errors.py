"""Structured error types for Core Foundation."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Any, Callable, Generic, TypeVar

from ._types import Duration

T = TypeVar("T")
_Reason = TypeVar("_Reason", covariant=True)


@dataclass(frozen=True, slots=True)
class ErrorInfo(Generic[_Reason]):
    reason: _Reason
    code: int = 0
    message: str = ""
    retry_after: Duration | None = None
    details: Mapping[str, str] = field(default_factory=dict)

    def map_reason(self, transform: Callable[[_Reason], T]) -> ErrorInfo[T]:
        return ErrorInfo(
            transform(self.reason), self.code, self.message, self.retry_after, self.details
        )

    def __post_init__(self) -> None:
        if self.reason is None:
            raise TypeError("ErrorInfo requires a reason")
        if type(self.code) is not int:
            raise TypeError("code must be an integer")
        if not -(1 << 31) <= self.code < (1 << 31):
            raise ValueError("code must fit Int32")
        if self.retry_after is not None and self.retry_after < Duration.ZERO:
            raise ValueError("retry_after must be nonnegative")
        object.__setattr__(self, "details", MappingProxyType(dict(self.details)))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ErrorInfo):
            return NotImplemented
        return (
            type(self.reason) is type(other.reason)
            and self.reason == other.reason
            and self.code == other.code
            and self.message == other.message
            and self.retry_after == other.retry_after
            and self.details == other.details
        )

    def __hash__(self) -> int:
        return hash(
            (
                type(self.reason),
                self.reason,
                self.code,
                self.message,
                self.retry_after,
                frozenset(self.details.items()),
            )
        )


class CallError(Exception):
    """A declared failure of one contract call."""

    def __init__(self, failure: ErrorInfo[Any]) -> None:
        reason = failure.reason
        default_message = (
            f"{type(reason).__name__}.{reason.name}" if isinstance(reason, Enum) else str(reason)
        )
        super().__init__(failure.message or default_message)
        self.failure = failure

    @property
    def reason(self) -> Any:
        return self.failure.reason

    @property
    def code(self) -> int:
        return self.failure.code

    @property
    def message(self) -> str:
        return self.failure.message

    @property
    def retry_after(self) -> Duration | None:
        return self.failure.retry_after

    @property
    def details(self) -> Mapping[str, str]:
        return self.failure.details
