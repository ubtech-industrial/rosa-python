"""Transport-neutral target resolution for generated Remote clients."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Any, Protocol, TypeVar

from rosa import CallError, ErrorInfo, StateSink, StateView

from ._metadata import ServiceMetadata
from ._session import Session
from ._transport_error import TransportError


class RouteScope(Mapping[str, str]):
    def __init__(self, values: Mapping[str, str] | None = None) -> None:
        self._values = MappingProxyType({} if values is None else dict(values))

    def __getitem__(self, key: str) -> str:
        return self._values[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)


@dataclass(frozen=True, slots=True)
class RouteQuery:
    service: ServiceMetadata
    routing_key: str | None = None
    scope: RouteScope = field(default_factory=RouteScope)


@dataclass(frozen=True, slots=True)
class ResolvedTarget:
    target_id: str
    session: Session

    def __post_init__(self) -> None:
        if not self.target_id:
            raise ValueError("target_id is required")
        self.target_id.encode("utf-8")


class TargetResolver(Protocol):
    async def resolve_targets(self, query: RouteQuery) -> Sequence[ResolvedTarget]: ...

    def observe_targets(
        self, query: RouteQuery
    ) -> StateView[Sequence[ResolvedTarget], TransportError]: ...


async def _default_resolve_batch(
    resolver: TargetResolver,
    service: ServiceMetadata,
    scope: RouteScope,
    unique_keys: Collection[str],
) -> Mapping[str, Sequence[ResolvedTarget]]:
    keys = tuple(dict.fromkeys(unique_keys))
    targets = await asyncio.gather(
        *(resolver.resolve_targets(RouteQuery(service, key, scope)) for key in keys)
    )
    return dict(zip(keys, targets, strict=True))


_T = TypeVar("_T")


async def _gather(*operations: Awaitable[_T]) -> list[_T]:
    tasks = [asyncio.ensure_future(operation) for operation in operations]
    try:
        return await asyncio.gather(*tasks)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


def _reason_name(reason: Any) -> str:
    if isinstance(reason, TransportError):
        return "TransportError." + reason.name.title().replace("_", "")
    if isinstance(reason, Enum):
        name = getattr(reason, "_contract_name", None)
        if isinstance(name, str):
            return name
        return f"{type(reason).__name__}.{reason.name}"
    return str(reason)


class DispatchError(Enum):
    NO_TARGET = "no_target"
    AMBIGUOUS_TARGET = "ambiguous_target"
    PARTIAL_FAILURE = "partial_failure"


@dataclass(frozen=True, slots=True)
class PartialFailureSummary:
    succeeded_targets: int
    failed_targets: int
    first_failed_target: str
    first_error_reason: str
    first_error_code: int
    first_error_message: str


def dispatch_error_of(value: CallError | ErrorInfo[Any]) -> DispatchError | None:
    failure = value.failure if isinstance(value, CallError) else value
    if failure.reason is not TransportError.DISPATCH_FAILURE:
        return None
    try:
        return DispatchError(failure.details.get("rosa.dispatch_error"))
    except ValueError:
        return None


def partial_failure_summary_of(value: CallError | ErrorInfo[Any]) -> PartialFailureSummary | None:
    if dispatch_error_of(value) is not DispatchError.PARTIAL_FAILURE:
        return None
    details = value.failure.details if isinstance(value, CallError) else value.details
    try:
        succeeded = int(details["rosa.succeeded_targets"])
        failed = int(details["rosa.failed_targets"])
        code = int(details["rosa.first_error_code"])
        target = details["rosa.first_failed_target"]
        reason = details["rosa.first_error_reason"]
        if not (
            0 < succeeded < 2**32
            and 0 < failed < 2**32
            and -(2**31) <= code < 2**31
            and target
            and reason
        ):
            return None
        return PartialFailureSummary(
            succeeded, failed, target, reason, code, details.get("rosa.first_error_message", "")
        )
    except (KeyError, ValueError):
        return None


def static_targets(targets: Collection[ResolvedTarget]) -> TargetResolver:
    """Publish one fixed set for each observation."""
    fixed = tuple(targets)

    class Fixed:
        async def resolve_targets(self, query: RouteQuery) -> Sequence[ResolvedTarget]:
            return fixed

        def observe_targets(
            self, query: RouteQuery
        ) -> StateView[Sequence[ResolvedTarget], TransportError]:
            async def publish(sink: StateSink[Sequence[ResolvedTarget], TransportError]) -> None:
                sink.set(fixed)
                sink.complete()

            return StateView.from_source(publish)

    return Fixed()
