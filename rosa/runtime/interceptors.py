"""Default observability interceptors built on ``rosa.remote`` contracts."""

from __future__ import annotations

import logging

from rosa.remote import (
    Allow,
    CallInfo,
    CallOutcome,
    CallStatus,
    InboundCall,
    InboundDecision,
    OutboundCall,
)

LOGGER = logging.getLogger("rosa.rpc")


class LoggingClientInterceptor:
    """Logs outbound ROSA RPC outcomes and optionally propagates caller baggage."""

    def __init__(
        self,
        *,
        logger: logging.Logger | None = None,
        caller_id: str | None = None,
    ) -> None:
        self._logger = logger or LOGGER
        self._caller_id = caller_id

    async def on_outbound(self, call: OutboundCall) -> None:
        """Attach optional caller identity baggage before dispatching an RPC."""
        if self._caller_id and "rosa.caller" not in call.context.baggage:
            call.set_baggage("rosa.caller", self._caller_id)

    def on_outcome(self, info: CallInfo, outcome: CallOutcome) -> None:
        """Record call latency and status once the outbound RPC completes."""
        duration_ms = outcome.duration.ticks / 1_000_000
        if outcome.status is CallStatus.OK:
            self._logger.debug(
                "client rpc %s.%s ok duration_ms=%.2f",
                info.interface_name,
                info.method_name,
                duration_ms,
            )
            return
        self._logger.warning(
            "client rpc %s.%s status=%s reason=%s code=%s duration_ms=%.2f message=%s",
            info.interface_name,
            info.method_name,
            outcome.status.value,
            outcome.error_reason,
            outcome.error_code,
            duration_ms,
            outcome.error_message or "",
        )


class LoggingServerInterceptor:
    """Logs inbound ROSA server RPC outcomes using ``rosa.remote.ServerInterceptor``."""

    def __init__(self, *, logger: logging.Logger | None = None) -> None:
        self._logger = logger or LOGGER

    async def on_inbound(self, call: InboundCall) -> InboundDecision:
        """Allow the inbound call after recording debug trace metadata."""
        self._logger.debug(
            "server rpc %s.%s inbound caller=%s",
            call.call_info.interface_name,
            call.call_info.method_name,
            call.context.baggage.get("rosa.caller", "-"),
        )
        return Allow()

    def on_complete(self, info: CallInfo, outcome: CallOutcome) -> None:
        """Record inbound call latency and status on completion."""
        duration_ms = outcome.duration.ticks / 1_000_000
        if outcome.status is CallStatus.OK:
            self._logger.debug(
                "server rpc %s.%s ok duration_ms=%.2f",
                info.interface_name,
                info.method_name,
                duration_ms,
            )
            return
        self._logger.warning(
            "server rpc %s.%s status=%s reason=%s code=%s duration_ms=%.2f message=%s",
            info.interface_name,
            info.method_name,
            outcome.status.value,
            outcome.error_reason,
            outcome.error_code,
            duration_ms,
            outcome.error_message or "",
        )


__all__ = [
    "LoggingClientInterceptor",
    "LoggingServerInterceptor",
]
