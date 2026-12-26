"""Local Result and Failure value types for the hand-written ROSA runtime."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")
E = TypeVar("E")


@dataclass(frozen=True)
class Failure(Generic[E]):
    """Structured local runtime failure reason, code, and message."""

    reason: E
    code: int = 0
    message: str = ""


@dataclass(frozen=True)
class Result(Generic[T, E]):
    """Value-or-failure outcome returned by local runtime configuration APIs."""

    value: T | None = None
    error: Failure[E] | None = None
