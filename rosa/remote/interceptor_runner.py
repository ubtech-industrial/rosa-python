"""Interceptor lifetimes for transports. Keep the scope open through stream completion."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from ._interceptor import InboundCall, RevocationWatch, ServerInterceptor
from ._interceptor_engine import (
    _revocable_frames as revocable_frames,
    _run_inbound,
    _run_outbound as outbound,
)

__all__ = ("inbound", "outbound", "revocable_frames")


@asynccontextmanager
async def inbound(
    call: InboundCall,
    interceptors: tuple[ServerInterceptor, ...],
) -> AsyncGenerator[tuple[RevocationWatch, ...], None]:
    async with _run_inbound(call, interceptors) as watches:
        yield watches
