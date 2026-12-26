"""Lazy Remote observations driven by resolver topology."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TypeVar

from rosa import (
    CallError,
    Current,
    Discontinuity,
    EventFault,
    EventSink,
    EventStream,
    ErrorInfo,
    Faulted,
    Stale,
    StateSink,
    StateView,
    Value,
)

from ._metadata import AggregationPolicy as Policy, DispatchMode
from ._session import Session, _SessionClosedError
from ._transport_error import TransportError
from ._dispatch import (
    ScatterInput,
    aggregate,
    dispatch_failure,
    representative,
    single_target,
    targets_sorted,
)
from ._routing import DispatchError, ResolvedTarget, RouteQuery, TargetResolver

_T = TypeVar("_T")
_E = TypeVar("_E", covariant=True)
_MISSING = object()


@dataclass(slots=True)
class _Child:
    target: ResolvedTarget
    indices: tuple[int, ...]
    task: asyncio.Task[None]
    frame: Any = _MISSING
    fault: ErrorInfo[Any] | None = None
    ended: bool = False


def _fault_of(frame: Any) -> ErrorInfo[Any] | None:
    if isinstance(frame, (Stale, Faulted, EventFault)):
        return frame.fault
    return None


def _nonretryable(fault: ErrorInfo[Any] | None) -> bool:
    return (
        fault is not None
        and isinstance(fault.reason, TransportError)
        and not fault.reason.is_retryable
    )


async def _activate(
    resolver: TargetResolver,
    query: RouteQuery,
    mode: DispatchMode,
    policy: Policy | None,
    build: Callable[[ResolvedTarget, Any], StateView[Any, Any] | EventStream[Any, Any]],
    scatter: ScatterInput | None,
    sink: StateSink[Any, Any] | EventSink[Any, Any],
) -> None:
    entries = scatter.entries() if scatter is not None else ()
    if scatter is not None and not entries:
        if isinstance(sink, StateSink):
            assert policy is not None
            sink.set(aggregate(policy, ()))
        sink.complete()
        return
    keys = (
        tuple(dict.fromkeys(key for key, _ in entries))
        if scatter is not None
        else (query.routing_key,)
    )
    snapshots: dict[str | None, Any] = {}
    topology_done: set[str | None] = set()
    children: dict[str, _Child] = {}
    queue: asyncio.Queue[tuple[bool, Any, asyncio.Task[None], Any, bool]] = asyncio.Queue(64)
    tasks: set[asyncio.Task[None]] = set()
    retired: list[asyncio.Task[None]] = []
    have_targets = False
    topology_failure: ErrorInfo[Any] | None = None
    route_failure: ErrorInfo[Any] | None = None

    async def collect(
        topology: bool, key: str | None, source: StateView[Any, Any] | EventStream[Any, Any]
    ) -> None:
        owner = asyncio.current_task()
        assert owner is not None
        async with source.subscribe() as subscription:
            async for frame in subscription:
                await queue.put((topology, key, owner, frame, False))
        await queue.put((topology, key, owner, None, True))

    async def collect_child(target_id: str, target: ResolvedTarget, batch: Any) -> None:
        owner = asyncio.current_task()
        assert owner is not None
        closed_fault = ErrorInfo(TransportError.CANCELED, 1, "Remote target Session is closed")
        closed_frame: Any = (
            Faulted(closed_fault) if isinstance(sink, StateSink) else EventFault(closed_fault)
        )
        try:
            source = build(target, batch)
            async with source.subscribe() as subscription:
                async for frame in subscription:
                    await queue.put((False, target_id, owner, frame, False))
            if target.session._closing is not None:
                await queue.put((False, target_id, owner, closed_frame, False))
        except _SessionClosedError:
            await queue.put((False, target_id, owner, closed_frame, False))
        except asyncio.CancelledError:
            if owner.cancelling() > 0:
                raise
            await queue.put((False, target_id, owner, closed_frame, False))
        await queue.put((False, target_id, owner, None, True))

    def start(
        topology: bool, key: str | None, source: StateView[Any, Any] | EventStream[Any, Any]
    ) -> asyncio.Task[None]:
        task = asyncio.create_task(collect(topology, key, source))
        tasks.add(task)
        return task

    def start_child(target_id: str, target: ResolvedTarget, batch: Any) -> asyncio.Task[None]:
        task = asyncio.create_task(collect_child(target_id, target, batch))
        tasks.add(task)
        return task

    def groups() -> tuple[
        dict[str, tuple[ResolvedTarget, list[Any], list[int]]], ErrorInfo[Any] | None
    ]:
        result: dict[str, tuple[ResolvedTarget, list[Any], list[int]]] = {}
        error: ErrorInfo[Any] | None = None
        if scatter is None:
            snapshot = snapshots[keys[0]]
            try:
                targets = (
                    (single_target(snapshot.value, query.routing_key),)
                    if mode is not DispatchMode.BROADCAST
                    else targets_sorted(snapshot.value)
                )
                if not targets:
                    return {}, dispatch_failure(DispatchError.NO_TARGET)
                result = {target.target_id: (target, [], []) for target in targets}
            except CallError as failure:
                error = failure.failure
            return result, error

        resolved: dict[str, ResolvedTarget] = {}
        sessions: dict[str, Session] = {}
        conflicts: set[str] = set()
        key_errors: list[tuple[str, ErrorInfo[Any]]] = []
        for key in keys:
            assert key is not None
            snapshot = snapshots[key]
            if isinstance(snapshot, Current):
                candidates = snapshot.value
            elif isinstance(snapshot, Stale):
                candidates = snapshot.last_value
                if not candidates:
                    continue
            else:
                continue
            try:
                target = single_target(candidates, key)
                if sessions.setdefault(target.target_id, target.session) is not target.session:
                    conflicts.add(target.target_id)
                resolved[key] = target
            except CallError as failure:
                key_errors.append((key, failure.failure))
        if conflicts:
            key_errors.append(
                (
                    "",
                    ErrorInfo(
                        TransportError.PROTOCOL, message="one target ID names multiple sessions"
                    ),
                )
            )
        if key_errors:
            error = representative(key_errors)[1]
        for index, (key, value) in enumerate(entries):
            target = resolved.get(key)
            if target is None or target.target_id in conflicts:
                continue
            _, items, indices = result.setdefault(target.target_id, (target, [], []))
            items.append(value)
            indices.append(index)
        return result, error

    def publish_state() -> None:
        assert isinstance(sink, StateSink)
        if topology_failure is not None and scatter is None:
            sink.report_fault(topology_failure)
            return
        if len(snapshots) != len(keys):
            return
        available = []
        faults = [("", item) for item in (topology_failure, route_failure) if item is not None]
        pending = False
        for target_id, child in sorted(children.items()):
            frame = child.frame
            if isinstance(frame, Current):
                available.append(frame.value)
            elif isinstance(frame, Stale):
                available.append(frame.last_value)
            elif not isinstance(frame, Faulted):
                pending = True
            if child.fault is not None:
                faults.append((target_id, child.fault))
        fault = representative(faults)[1] if faults else None
        if pending and fault is None:
            return
        if fault is not None and (policy is not None or not available):
            sink.report_fault(fault)
            return
        if available or (mode is DispatchMode.BROADCAST and not children):
            try:
                value = available[0] if policy is None else aggregate(policy, available)
            except CallError as error:
                sink.report_fault(error.failure)
                return
            if fault is None:
                sink.set(value)
            else:
                sink.publish(Stale(value, fault))

    try:
        for key in keys:
            start(True, key, resolver.observe_targets(RouteQuery(query.service, key, query.scope)))
        while True:
            topology, key, owner, frame, ended = await _next(queue, tasks)
            refresh = False
            if topology:
                if ended:
                    topology_done.add(key)
                else:
                    refresh = True
                    snapshots[key] = frame
                    errors = [
                        (str(k), fault)
                        for k, item in snapshots.items()
                        if (fault := _fault_of(item)) is not None
                    ]
                    topology_failure = representative(errors)[1] if errors else None
                    if topology_failure is not None and _nonretryable(topology_failure):
                        if isinstance(sink, StateSink):
                            sink.report_fault(topology_failure)
                        elif isinstance(sink, EventSink):
                            sink.emit_fault(topology_failure)
                        sink.end_activation()
                        return
                    if (
                        topology_failure is not None
                        and scatter is None
                        and isinstance(sink, EventSink)
                    ):
                        sink.emit_fault(topology_failure)
                    if len(snapshots) == len(keys) and (
                        topology_failure is None or scatter is not None
                    ):
                        desired, route_failure = groups()
                        changed = False
                        for target_id, child in tuple(children.items()):
                            replacement = desired.get(target_id)
                            if (
                                replacement is None
                                or replacement[0].session is not child.target.session
                                or tuple(replacement[2]) != child.indices
                            ):
                                child.task.cancel()
                                retired.append(child.task)
                                del children[target_id]
                                changed = True
                        if retired:
                            await asyncio.gather(*retired, return_exceptions=True)
                            retired.clear()
                        if isinstance(sink, EventSink):
                            if have_targets and (changed or bool(desired.keys() - children.keys())):
                                sink.emit_discontinuity()
                            combined_faults = [
                                ("", item)
                                for item in (topology_failure, route_failure)
                                if item is not None
                            ]
                            if combined_faults:
                                sink.emit_fault(representative(combined_faults)[1])
                        have_targets |= bool(desired)
                        for target_id, (target, items, indices) in desired.items():
                            if target_id not in children:
                                batch = scatter.batch(items) if scatter is not None else None
                                task = start_child(target_id, target, batch)
                                children[target_id] = _Child(target, tuple(indices), task)
            elif (child := children.get(key)) is not None and child.task is owner:
                if ended:
                    child.ended = True
                    refresh = child.frame is _MISSING
                else:
                    refresh = True
                    child.frame = frame
                    if isinstance(sink, StateSink) or isinstance(frame, (Value, EventFault)):
                        child.fault = _fault_of(frame)
                    if isinstance(sink, EventSink):
                        if isinstance(frame, Value):
                            sink.emit(frame.value)
                        elif isinstance(frame, EventFault):
                            sink.emit_fault(frame.fault)
                        elif isinstance(frame, Discontinuity):
                            sink.emit_discontinuity()
            if refresh and isinstance(sink, StateSink):
                publish_state()
            if children and all(
                child.ended and _nonretryable(child.fault) for child in children.values()
            ):
                sink.end_activation()
                return
            if len(topology_done) == len(keys) and all(child.ended for child in children.values()):
                sink.complete()
                return
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def _next(
    queue: asyncio.Queue[tuple[bool, Any, asyncio.Task[None], Any, bool]],
    tasks: set[asyncio.Task[None]],
) -> tuple[bool, Any, asyncio.Task[None], Any, bool]:
    # Terminal notifications travel through the same bounded queue as frames.
    # If a producer raises, propagate it even when it cannot enqueue a terminal.
    current = asyncio.create_task(queue.get())
    try:
        while True:
            await asyncio.wait({current, *tasks}, return_when=asyncio.FIRST_COMPLETED)
            for task in tuple(tasks):
                if task.done():
                    tasks.remove(task)
                    if not task.cancelled():
                        task.result()
            if current.done():
                return current.result()
    finally:
        if not current.done():
            current.cancel()
            await asyncio.gather(current, return_exceptions=True)


def observe_state(
    resolver: TargetResolver,
    query: RouteQuery,
    mode: DispatchMode,
    policy: Policy | None,
    build: Callable[[ResolvedTarget, Any], StateView[_T, _E]],
    scatter: ScatterInput | None = None,
) -> StateView[_T, _E]:
    async def drive(sink: StateSink[_T, _E]) -> None:
        await _activate(resolver, query, mode, policy, build, scatter, sink)

    return StateView.from_source(drive)


def observe_events(
    resolver: TargetResolver,
    query: RouteQuery,
    mode: DispatchMode,
    policy: Policy | None,
    build: Callable[[ResolvedTarget, Any], EventStream[_T, _E]],
    scatter: ScatterInput | None = None,
) -> EventStream[_T, _E]:
    async def drive(sink: EventSink[_T, _E]) -> None:
        await _activate(resolver, query, mode, policy, build, scatter, sink)

    return EventStream.from_source(drive)
