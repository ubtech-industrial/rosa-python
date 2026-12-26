"""Scalar and temporal types for Core Foundation."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import ClassVar, NoReturn, final, overload


@dataclass(frozen=True, slots=True)
class Empty:
    """A present contract value with no payload."""


@final
class NoError:
    """Uninhabited marker for an observable with no declared faults."""

    def __new__(cls) -> NoReturn:
        raise TypeError("NoError has no values")


_EPOCH = date(1970, 1, 1)
_NANOS_PER_SECOND = 1_000_000_000
_SECONDS_PER_DAY = 86_400


def _validate_ticks(ticks: int) -> None:
    if type(ticks) is not int:
        raise TypeError("nanosecond ticks must be int")
    if not -(1 << 63) <= ticks < (1 << 63):
        raise OverflowError("nanosecond ticks outside int64 range")


@dataclass(frozen=True, slots=True, order=True)
class Duration:
    """An exact signed nanosecond duration."""

    ticks: int

    def __post_init__(self) -> None:
        _validate_ticks(self.ticks)

    ZERO: ClassVar[Duration]

    def __neg__(self) -> Duration:
        return Duration(-self.ticks)

    def __abs__(self) -> Duration:
        return Duration(abs(self.ticks))

    def __add__(self, other: Duration) -> Duration:
        if not isinstance(other, Duration):
            return NotImplemented
        return Duration(self.ticks + other.ticks)

    def __sub__(self, other: Duration) -> Duration:
        if not isinstance(other, Duration):
            return NotImplemented
        return Duration(self.ticks - other.ticks)

    @classmethod
    def from_seconds(cls, seconds: int) -> Duration:
        if type(seconds) is not int:
            raise TypeError("seconds must be int")
        return cls(seconds * _NANOS_PER_SECOND)

    @classmethod
    def from_milliseconds(cls, milliseconds: int) -> Duration:
        if type(milliseconds) is not int:
            raise TypeError("milliseconds must be int")
        return cls(milliseconds * 1_000_000)

    @classmethod
    def from_nanoseconds(cls, nanoseconds: int) -> Duration:
        return cls(nanoseconds)

    def total_seconds(self) -> float:
        return self.ticks / _NANOS_PER_SECOND

    @classmethod
    def from_timedelta(cls, duration: timedelta) -> Duration:
        seconds = duration.days * _SECONDS_PER_DAY + duration.seconds
        return cls(seconds * _NANOS_PER_SECOND + duration.microseconds * 1_000)

    def to_timedelta(self) -> timedelta:
        """Convert at microsecond precision, truncating towards zero."""
        magnitude = abs(self.ticks) // 1_000
        return timedelta(microseconds=-magnitude if self.ticks < 0 else magnitude)


Duration.ZERO = Duration(0)


@dataclass(frozen=True, slots=True, order=True)
class Timestamp:
    """Signed nanoseconds from the Unix epoch."""

    ticks: int

    def __post_init__(self) -> None:
        _validate_ticks(self.ticks)

    def __add__(self, other: Duration) -> Timestamp:
        if not isinstance(other, Duration):
            return NotImplemented
        return Timestamp(self.ticks + other.ticks)

    @overload
    def __sub__(self, other: Timestamp) -> Duration: ...

    @overload
    def __sub__(self, other: Duration) -> Timestamp: ...

    def __sub__(self, other: Timestamp | Duration) -> Duration | Timestamp:
        if isinstance(other, Timestamp):
            return Duration(self.ticks - other.ticks)
        if isinstance(other, Duration):
            return Timestamp(self.ticks - other.ticks)
        return NotImplemented

    def to_iso8601(self) -> str:
        seconds, nanos = divmod(self.ticks, _NANOS_PER_SECOND)
        days, seconds = divmod(seconds, _SECONDS_PER_DAY)
        calendar = _EPOCH + timedelta(days=days)
        hours, seconds = divmod(seconds, 3600)
        minutes, seconds = divmod(seconds, 60)
        fraction = f".{nanos:09d}".rstrip("0") if nanos else ""
        return f"{calendar.isoformat()}T{hours:02d}:{minutes:02d}:{seconds:02d}{fraction}Z"

    @classmethod
    def parse_iso8601(cls, value: str) -> Timestamp:
        match = re.fullmatch(
            r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([01][0-9]|2[0-3]):([0-5][0-9]):([0-5][0-9])"
            r"(?:\.([0-9]{1,9}))?(Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])",
            value,
        )
        if match is None:
            raise ValueError("malformed timestamp")
        year, month, day, hour, minute, second = map(int, match.groups()[:6])
        zone = match.group(8)
        offset = (
            0
            if zone == "Z"
            else (int(zone[1:3]) * 60 + int(zone[4:])) * (60 if zone[0] == "+" else -60)
        )
        days = (date(year, month, day) - _EPOCH).days
        seconds = days * _SECONDS_PER_DAY + hour * 3600 + minute * 60 + second - offset
        return cls(seconds * _NANOS_PER_SECOND + int((match.group(7) or "").ljust(9, "0")))


@dataclass(frozen=True, slots=True, order=True)
class Uptime:
    """Nanoseconds since this boot, including suspend; origin is caller-owned."""

    ticks: int

    def __post_init__(self) -> None:
        if type(self.ticks) is not int:
            raise TypeError("Uptime ticks must be int")
        if not 0 <= self.ticks <= 9223372036854775807:
            raise ValueError("Uptime outside nonnegative int64 range")

    def __sub__(self, other: Uptime) -> Duration:
        if not isinstance(other, Uptime):
            return NotImplemented
        return Duration(self.ticks - other.ticks)
