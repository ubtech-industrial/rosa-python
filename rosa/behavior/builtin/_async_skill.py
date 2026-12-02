"""Async bridge for synchronous SkillLifecycle hooks."""

from __future__ import annotations

import asyncio
import logging
from threading import Lock
from typing import Any, Awaitable, Callable

from rosa.behavior.skill_lifecycle import SkillLifecycle

LOGGER = logging.getLogger(__name__)


class AsyncSkillLifecycle(SkillLifecycle):
    """Schedule async service calls while keeping lifecycle hooks synchronous."""

    def on_restore(self, instruction: str | None, checkpoint: str) -> None:
        """Reject restore unless a concrete skill explicitly implements it."""
        raise NotImplementedError("this skill does not support restore")

    def __init__(self, loop: asyncio.AbstractEventLoop | None = None) -> None:
        self._loop = loop
        self._loop_guard = Lock()
        self._operation_lock: asyncio.Lock | None = None

    def _submit(self, operation: Callable[[], Awaitable[None]]) -> None:
        loop = self._get_loop()

        async def run_serialized() -> None:
            if self._operation_lock is None:
                self._operation_lock = asyncio.Lock()
            async with self._operation_lock:
                await operation()

        self._schedule(loop, run_serialized)

    def _spawn(self, operation: Callable[[], Awaitable[None]]) -> asyncio.Task[None]:
        loop = asyncio.get_running_loop()
        task = loop.create_task(operation())
        task.add_done_callback(self._log_task_error)
        return task

    def _get_loop(self) -> asyncio.AbstractEventLoop:
        try:
            running_loop = asyncio.get_running_loop()
        except RuntimeError:
            running_loop = None
        with self._loop_guard:
            if self._loop is None:
                if running_loop is None:
                    raise RuntimeError(
                        "Skill lifecycle hooks need a running asyncio loop or an injected loop"
                    )
                self._loop = running_loop
            loop = self._loop
        if loop.is_closed():
            raise RuntimeError("Skill asyncio loop is closed")
        return loop

    def _schedule(
        self,
        loop: asyncio.AbstractEventLoop,
        operation: Callable[[], Awaitable[None]],
    ) -> None:
        try:
            running_loop = asyncio.get_running_loop()
        except RuntimeError:
            running_loop = None

        def create_task() -> None:
            task = loop.create_task(operation())
            task.add_done_callback(self._log_task_error)

        if running_loop is loop:
            create_task()
        else:
            loop.call_soon_threadsafe(create_task)

    @staticmethod
    def _log_task_error(task: asyncio.Task[Any]) -> None:
        if task.cancelled():
            return
        error = task.exception()
        if error is not None:
            LOGGER.error("Skill async operation failed: %s", error)

    @staticmethod
    async def _report(awaitable: Awaitable[Any], label: str) -> bool:
        try:
            result = await awaitable
        except Exception:
            LOGGER.exception("Skill context %s report raised", label)
            return False
        if result.error is not None:
            LOGGER.error("Skill context %s report failed: %s", label, result.error.message)
            return False
        return True
