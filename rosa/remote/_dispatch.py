"""Shared routing/aggregation primitives and unary dispatch for generated Remote clients."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Mapping, Sequence, Set
from dataclasses import dataclass
from enum import Enum
from typing import Any, TypeVar, cast

from rosa import CallError, ErrorInfo

from ._call_context import current_call_context
from ._metadata import AggregationPolicy as Policy, DispatchMode
from ._session import _SessionClosedError
from ._transport_error import TransportError
from ._routing import (
    DispatchError,
    ResolvedTarget,
    RouteQuery,
    TargetResolver,
    _default_resolve_batch,
    _gather,
    _reason_name,
)

_T = TypeVar("_T")
_PRIORITY = {
    TransportError.ACCESS_DENIED: 1,
    TransportError.PROTOCOL: 2,
    TransportError.DISPATCH_FAILURE: 3,
    TransportError.PEER_FAULT: 3,
    TransportError.CANCELED: 4,
    TransportError.UNKNOWN: 5,
    TransportError.OVERLOADED: 6,
    TransportError.TIMEOUT: 7,
    TransportError.DISCONNECTED: 8,
}


def routing_key(value: str | int | Enum) -> str:
    if isinstance(value, Enum):
        name = getattr(value, "_contract_name", None)
        if isinstance(name, str):
            return name.rsplit(".", 1)[-1]
        raise ValueError("unknown enum routing key")
    if type(value) is str or type(value) is int:
        return str(value)
    raise ValueError("invalid routing key")


def dispatch_failure(
    reason: DispatchError, key: str | None = None, **fields: str
) -> ErrorInfo[TransportError]:
    details = {
        "rosa.dispatch_error": reason.value,
        **{"rosa." + key: value for key, value in fields.items()},
    }
    if key is not None:
        details["rosa.routing_key"] = key
    return ErrorInfo(
        TransportError.DISPATCH_FAILURE, message=reason.value.replace("_", " "), details=details
    )


def representative(failures: Sequence[tuple[str, ErrorInfo[Any]]]) -> tuple[str, ErrorInfo[Any]]:
    return min(
        failures, key=lambda item: (_PRIORITY.get(item[1].reason, 0), item[0].encode("utf-8"))
    )


def _map_key(value: Any) -> str:
    if isinstance(value, bool):
        return str(value).lower()
    return routing_key(value)


def targets_sorted(targets: Sequence[ResolvedTarget]) -> tuple[ResolvedTarget, ...]:
    ordered = tuple(sorted(targets, key=lambda target: target.target_id.encode("utf-8")))
    if any(
        left.target_id == right.target_id for left, right in zip(ordered, ordered[1:], strict=False)
    ):
        raise CallError(
            ErrorInfo(TransportError.PROTOCOL, message="resolver returned a duplicate target ID")
        )
    return ordered


def single_target(targets: Sequence[ResolvedTarget], key: str | None) -> ResolvedTarget:
    if len(targets) != 1:
        category = DispatchError.NO_TARGET if not targets else DispatchError.AMBIGUOUS_TARGET
        raise CallError(dispatch_failure(category, key))
    return targets[0]


@dataclass(frozen=True, slots=True)
class ScatterInput:
    container: Any
    key: Callable[[Any], str]

    def entries(self) -> tuple[tuple[str, Any], ...]:
        values = self.container.items() if isinstance(self.container, Mapping) else self.container
        return tuple(
            (self.key(entry[0] if isinstance(self.container, Mapping) else entry), entry)
            for entry in values
        )

    def batch(self, entries: Sequence[Any]) -> Any:
        if isinstance(self.container, Mapping):
            return dict(entries)
        if isinstance(self.container, Set):
            return set(entries)
        return list(entries)


def aggregate(policy: Policy, values: Sequence[Any]) -> Any:
    if policy is Policy.ALL_OK:
        if not values:
            raise CallError(dispatch_failure(DispatchError.NO_TARGET))
        return None
    if policy is Policy.CONCAT:
        return [item for value in values for item in value]
    if policy is Policy.UNION:
        return {item for value in values for item in value}
    if policy is Policy.MERGE_MAPS:
        merged: dict[Any, Any] = {}
        conflicts: set[str] = set()
        for value in values:
            conflicts.update(_map_key(key) for key in merged.keys() & value.keys())
            merged.update(value)
        if conflicts:
            raise CallError(dispatch_failure(DispatchError.AMBIGUOUS_TARGET, min(conflicts)))
        return merged
    if policy is Policy.FIRST_SOME:
        return next((value for value in values if value is not None), None)
    if policy is Policy.UNIQUE_SOME:
        present = [value for value in values if value is not None]
        if len(present) > 1:
            raise CallError(dispatch_failure(DispatchError.AMBIGUOUS_TARGET))
        return present[0] if present else None
    if policy is Policy.ALL_EQUAL:
        if not values:
            raise CallError(dispatch_failure(DispatchError.NO_TARGET))
        first = values[0]
        if any(value != first for value in values[1:]):
            raise CallError(dispatch_failure(DispatchError.AMBIGUOUS_TARGET))
        return first
    raise ValueError("invalid unary aggregation policy")


async def _with_budget(operation: Callable[[], Awaitable[_T]]) -> _T:
    remaining = current_call_context().remaining_call_time
    if remaining is not None and remaining.ticks <= 0:
        raise CallError(ErrorInfo(TransportError.TIMEOUT, 4, "call deadline exceeded"))
    limit = asyncio.timeout(None if remaining is None else remaining.total_seconds())
    try:
        async with limit:
            return await operation()
    except TimeoutError as error:
        if not limit.expired():
            raise
        raise CallError(ErrorInfo(TransportError.TIMEOUT, 4, "call deadline exceeded")) from error


async def _invoke_target(
    invoke: Callable[[ResolvedTarget, Any], Awaitable[_T]],
    target: ResolvedTarget,
    batch: Any,
) -> _T:
    try:
        return await invoke(target, batch)
    except _SessionClosedError:
        raise CallError(
            ErrorInfo(TransportError.CANCELED, 1, "Remote target Session is closed")
        ) from None


async def _invoke_many(
    groups: Sequence[tuple[ResolvedTarget, Any, tuple[int, ...]]],
    invoke: Callable[[ResolvedTarget, Any], Awaitable[_T]],
    policy: Policy,
) -> _T:
    async def attempt(
        target: ResolvedTarget, batch: Any
    ) -> tuple[_T | None, ErrorInfo[Any] | None]:
        try:
            return await _invoke_target(invoke, target, batch), None
        except CallError as error:
            return None, error.failure

    results = await _gather(*(attempt(target, batch) for target, batch, _ in groups))
    values: list[Any] = []
    failures: list[tuple[str, ErrorInfo[Any]]] = []
    for (target, _, _), (value, failure) in zip(groups, results, strict=True):
        if failure is not None:
            failures.append((target.target_id, failure))
        else:
            values.append(value)
    if failures:
        target_id, failure = representative(failures)
        if not values:
            raise CallError(failure)
        raise CallError(
            dispatch_failure(
                DispatchError.PARTIAL_FAILURE,
                succeeded_targets=str(len(values)),
                failed_targets=str(len(failures)),
                first_failed_target=target_id,
                first_error_reason=_reason_name(failure.reason),
                first_error_code=str(failure.code),
                first_error_message=failure.message[:256],
            )
        )
    if policy is Policy.CONCAT_BY_INPUT_ORDER:
        result: list[Any] = [None] * sum(len(indices) for _, _, indices in groups)
        for (_, _, indices), value in zip(groups, values, strict=True):
            if len(indices) != len(value):
                raise CallError(
                    ErrorInfo(
                        TransportError.PROTOCOL,
                        message="scatter batch returned an unexpected item count",
                    )
                )
            for index, item in zip(indices, value, strict=True):
                result[index] = item
        return cast(_T, result)
    return cast(_T, aggregate(policy, values))


async def _dispatch(
    resolver: TargetResolver,
    query: RouteQuery,
    mode: DispatchMode,
    policy: Policy | None,
    invoke: Callable[[ResolvedTarget, Any], Awaitable[_T]],
    scatter: ScatterInput | None,
) -> _T:
    if mode in (DispatchMode.SINGLE, DispatchMode.ROUTE_BY):
        return await _invoke_target(
            invoke, single_target(await resolver.resolve_targets(query), query.routing_key), None
        )
    assert policy is not None
    if mode is DispatchMode.BROADCAST:
        groups = [
            (target, None, ()) for target in targets_sorted(await resolver.resolve_targets(query))
        ]
        return await _invoke_many(groups, invoke, policy)
    assert scatter is not None
    entries = scatter.entries()
    if not entries:
        if policy is Policy.ALL_OK:
            return cast(_T, None)
        if policy is Policy.CONCAT_BY_INPUT_ORDER:
            return cast(_T, [])
        return cast(_T, aggregate(policy, ()))
    keys = tuple(sorted(set(key for key, _ in entries), key=lambda value: value.encode("utf-8")))
    resolve_batch = getattr(resolver, "resolve_batch", None)
    if resolve_batch is None:
        resolved = await _default_resolve_batch(resolver, query.service, query.scope, keys)
    else:
        resolved = await resolve_batch(query.service, query.scope, keys)
    selected = {key: single_target(resolved.get(key, ()), key) for key in keys}
    buckets: dict[str, tuple[ResolvedTarget, list[Any], list[int]]] = {}
    for index, (key, value) in enumerate(entries):
        target = selected[key]
        previous, items, indices = buckets.setdefault(target.target_id, (target, [], []))
        if previous.session is not target.session:
            raise CallError(
                ErrorInfo(TransportError.PROTOCOL, message="one target ID names multiple sessions")
            )
        items.append(value)
        indices.append(index)
    groups = [
        (target, scatter.batch(items), tuple(indices))
        for _, (target, items, indices) in sorted(buckets.items())
    ]
    return await _invoke_many(groups, invoke, policy)


async def dispatch_unary(
    resolver: TargetResolver,
    query: RouteQuery,
    mode: DispatchMode,
    policy: Policy | None,
    invoke: Callable[[ResolvedTarget, Any], Awaitable[_T]],
    scatter: ScatterInput | None = None,
) -> _T:
    return await _with_budget(lambda: _dispatch(resolver, query, mode, policy, invoke, scatter))
