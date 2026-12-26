"""Process-level initialization helpers for the Python ROSA runtime."""

from __future__ import annotations

import asyncio
from threading import Lock
from typing import TYPE_CHECKING, Any

from rosa.runtime.result import Result

if TYPE_CHECKING:
    from rosa.runtime.bindings import BindingCatalog
    from rosa.runtime.core import RosaRuntime
    from rosa.runtime.runtime_common import RuntimeConfig, RuntimeFailure


_state_lock = Lock()
_runtime: RosaRuntime | None = None
_transition_in_progress = False


async def init(
    config: RuntimeConfig,
    bindings: BindingCatalog,
    *,
    clients: Any | None = None,
    grpc_module: Any | None = None,
    iceoryx2_module: Any | None = None,
) -> Result[RosaRuntime, RuntimeFailure]:
    """Initialize the process Runtime and open its Registry session.

    Add every service binding before calling ``init`` because opening the
    Runtime freezes its ``BindingCatalog``. On success, the returned Runtime
    provides ``app_context`` and ``service_context`` for this process.
    """
    from rosa.runtime.runtime_common import RuntimeFailure, failure
    from rosa.runtime.core import RosaRuntime

    global _runtime, _transition_in_progress
    with _state_lock:
        if _runtime is not None or _transition_in_progress:
            return Result(
                error=failure(
                    RuntimeFailure.ALREADY_OPEN,
                    "ROSA process Runtime is already initialized or initializing",
                )
            )
        _transition_in_progress = True

    runtime: RosaRuntime | None = None
    try:
        runtime = RosaRuntime(
            config,
            bindings,
            clients=clients,
            grpc_module=grpc_module,
            iceoryx2_module=iceoryx2_module,
        )
        opened = await runtime.open()
    except asyncio.CancelledError:
        try:
            if runtime is not None:
                await runtime.close()
        finally:
            with _state_lock:
                _transition_in_progress = False
        raise
    except Exception as error:
        try:
            if runtime is not None:
                await runtime.close()
        finally:
            with _state_lock:
                _transition_in_progress = False
        return Result(
            error=failure(
                RuntimeFailure.INTERNAL,
                f"ROSA process initialization failed: {error!r}",
            )
        )

    assert runtime is not None
    if opened.error is not None:
        with _state_lock:
            _transition_in_progress = False
        return Result(error=opened.error)

    with _state_lock:
        _runtime = runtime
        _transition_in_progress = False
    return Result(value=runtime)


async def shutdown() -> Result[None, RuntimeFailure]:
    """Close the process Runtime; calling this before ``init`` is harmless."""
    from rosa.runtime.runtime_common import RuntimeFailure, failure

    global _runtime, _transition_in_progress
    with _state_lock:
        if _transition_in_progress:
            return Result(
                error=failure(
                    RuntimeFailure.ALREADY_OPEN,
                    "ROSA process Runtime is currently initializing or shutting down",
                )
            )
        runtime = _runtime
        if runtime is None:
            return Result()
        _transition_in_progress = True

    try:
        return await runtime.close()
    finally:
        with _state_lock:
            _runtime = None
            _transition_in_progress = False
