"""Registry-backed ``rosa.remote.TargetResolver`` implementation."""

from __future__ import annotations

import asyncio
from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING, Any

from rosa import CallError, ErrorInfo, StateSink, StateView
from rosa.remote import ResolvedTarget, RouteQuery, TransportError
from rosa.runtime.result import Failure
from rosa.runtime.runtime_common import RuntimeFailure

if TYPE_CHECKING:
    from rosa.context.context import Context
    from rosa.runtime.bindings import ServiceBinding, ServiceSelector

ROUTING_KEY_ATTRIBUTE_PREFIX = "routing_key."


def routing_key_attribute_name(routing_key: str) -> str:
    """Return the non-reserved Registry attribute name for a routing key."""
    return f"{ROUTING_KEY_ATTRIBUTE_PREFIX}{routing_key}"


def routing_key_attributes(keys: Iterable[str]) -> dict[str, str]:
    """Build Registry provider attributes declaring ownership of routing keys."""
    return {routing_key_attribute_name(key): "1" for key in keys if key}


def _transport_reason(reason: RuntimeFailure) -> TransportError:
    if reason in (
        RuntimeFailure.UNAVAILABLE,
        RuntimeFailure.TRANSPORT,
        RuntimeFailure.NOT_OPEN,
    ):
        return TransportError.DISCONNECTED
    if reason is RuntimeFailure.DEADLINE_EXCEEDED:
        return TransportError.TIMEOUT
    if reason is RuntimeFailure.CANCELLED:
        return TransportError.CANCELED
    if reason is RuntimeFailure.RESOURCE_EXHAUSTED:
        return TransportError.OVERLOADED
    if reason in (
        RuntimeFailure.INVALID_ENDPOINT,
        RuntimeFailure.CONTRACT_VERSION_MISMATCH,
        RuntimeFailure.IDENTITY_CONFLICT,
    ):
        return TransportError.PROTOCOL
    return TransportError.UNKNOWN


def _to_transport_error(err: Failure[RuntimeFailure]) -> ErrorInfo[TransportError]:
    return ErrorInfo(_transport_reason(err.reason), err.code, err.message)


class RegistryTargetResolver:
    """Adapts ROSA Registry discovery to ``rosa.remote.TargetResolver``.

    Generated ``rosa.remote`` clients pass ``RouteQuery`` into this resolver for
    both per-call unary dispatch and live topology observation via
    ``observe_targets()``.
    """

    def __init__(
        self,
        context: Context,
        binding: ServiceBinding[Any],
        selector: ServiceSelector,
        *,
        refresh_interval_seconds: float | None = None,
    ) -> None:
        self._context = context
        self._binding = binding
        self._selector = selector
        self._refresh_interval_seconds = refresh_interval_seconds

    def _refresh_interval(self) -> float:
        if self._refresh_interval_seconds is not None:
            return self._refresh_interval_seconds
        return self._context._runtime.config.target_refresh_interval_seconds

    def _effective_selector(self, query: RouteQuery) -> ServiceSelector:
        routing_key = query.routing_key
        if not routing_key:
            return self._selector
        attr_name = routing_key_attribute_name(routing_key)
        if any(existing_key == attr_name for existing_key, _ in self._selector.attributes):
            return self._selector
        return self._selector.with_attribute(attr_name, "1")

    async def resolve_targets(self, query: RouteQuery) -> Sequence[ResolvedTarget]:
        """Resolve current matching Registry endpoints into ``ResolvedTarget`` sessions."""
        selector = self._effective_selector(query)
        resolved = await self._context.resolve_remote_targets(self._binding, selector)
        if resolved.error is not None:
            if resolved.error.reason is RuntimeFailure.NOT_FOUND:
                return ()
            raise CallError(_to_transport_error(resolved.error))
        return tuple(resolved.value or ())

    def observe_targets(
        self, query: RouteQuery
    ) -> StateView[Sequence[ResolvedTarget], TransportError]:
        """Continuously publish Registry target topology changes for routed observations."""
        selector = self._effective_selector(query)

        async def activate(
            sink: StateSink[Sequence[ResolvedTarget], TransportError],
        ) -> None:
            last_signature: tuple[tuple[str, int], ...] | None = None
            interval = self._refresh_interval()
            while True:
                resolved = await self._context.resolve_remote_targets(self._binding, selector)
                if resolved.error is None:
                    targets = tuple(resolved.value or ())
                    signature = tuple((target.target_id, id(target.session)) for target in targets)
                    if signature != last_signature:
                        last_signature = signature
                        sink.set(targets)
                elif resolved.error.reason is RuntimeFailure.NOT_FOUND:
                    if last_signature != ():
                        last_signature = ()
                        sink.set(())
                elif resolved.error.reason is RuntimeFailure.NOT_OPEN:
                    sink.invalidate(_to_transport_error(resolved.error))
                    sink.complete()
                    return
                else:
                    last_signature = None
                    sink.report_fault(_to_transport_error(resolved.error))
                await asyncio.sleep(interval)

        return StateView.from_source(activate)


__all__ = [
    "ROUTING_KEY_ATTRIBUTE_PREFIX",
    "RegistryTargetResolver",
    "routing_key_attribute_name",
    "routing_key_attributes",
]
