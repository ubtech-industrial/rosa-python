"""State snapshot and event frame types for Core Foundation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Generic, TypeAlias, TypeVar

from ._errors import ErrorInfo

T = TypeVar("T")
E = TypeVar("E")
_Value = TypeVar("_Value", covariant=True)
_Error = TypeVar("_Error", covariant=True)


@dataclass(frozen=True, slots=True)
class Current(Generic[_Value]):
    value: _Value


@dataclass(frozen=True, slots=True)
class Stale(Generic[_Value, _Error]):
    last_value: _Value
    fault: ErrorInfo[_Error]


@dataclass(frozen=True, slots=True)
class Faulted(Generic[_Error]):
    fault: ErrorInfo[_Error]


StateSnapshot: TypeAlias = Current[T] | Stale[T, E] | Faulted[E]


@dataclass(frozen=True, slots=True)
class Value(Generic[_Value]):
    value: _Value


@dataclass(frozen=True, slots=True)
class EventFault(Generic[_Error]):
    fault: ErrorInfo[_Error]


@dataclass(frozen=True, slots=True)
class Discontinuity:
    pass


EventFrame: TypeAlias = Value[T] | EventFault[E] | Discontinuity
F = TypeVar("F", covariant=True, bound="EventFrame[Any, Any] | StateSnapshot[Any, Any]")
