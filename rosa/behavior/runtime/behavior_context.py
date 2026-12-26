"""Behavior-specific operations for hosting local Python Skill packages."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from rosa.runtime.result import Failure, Result
from rosa.runtime.runtime_common import RuntimeFailure

if TYPE_CHECKING:
    from rosa.behavior.runtime.skill_package import SkillPackage
    from rosa.behavior.runtime.skill_hosting import SkillHosting
    from rosa.runtime.core import RosaRuntime


class SkillRegistration:
    """Handle for one Skill package hosted by a BehaviorContext."""

    def __init__(self, context: BehaviorContext, skill_hosting: SkillHosting) -> None:
        self._context = context
        self._skill_hosting = skill_hosting


class BehaviorSkillState:
    """Serializes Skill hosting and retains uncertain ownership per Runtime."""

    def __init__(self) -> None:
        self.lock = asyncio.Lock()
        self.hosting: SkillHosting | None = None
        self.registration: SkillRegistration | None = None


class BehaviorContext:
    """Registers and unregisters Python Skill packages with C++ Behavior.

    Keep one BehaviorContext for a Runtime. SkillHosting uses that Runtime's
    AppContext to discover SkillHostGateway and manages an outbound host
    session for receiving lifecycle commands and reporting execution status.
    """

    def __init__(self, runtime: RosaRuntime) -> None:
        self._runtime = runtime
        state = getattr(runtime, "_behavior_skill_state", None)
        if state is None:
            state = BehaviorSkillState()
            setattr(runtime, "_behavior_skill_state", state)
        self._skill_state: BehaviorSkillState = state

    async def register_skill(
        self, package: SkillPackage
    ) -> Result[SkillRegistration, RuntimeFailure]:
        """Register one local Skill package with the configured Behavior."""
        from rosa.behavior.runtime.skill_hosting import SkillHosting

        async with self._skill_state.lock:
            if self._skill_state.hosting is not None:
                return Result(
                    error=Failure(
                        RuntimeFailure.ALREADY_HOSTED,
                        int(RuntimeFailure.ALREADY_HOSTED),
                        "This Runtime already has a Skill package registration",
                    )
                )

            skill_hosting = SkillHosting(self._runtime, package)
            # Reserve the Runtime before startup can issue any asynchronous work.
            self._skill_state.hosting = skill_hosting
            try:
                started = await skill_hosting.start()
            except asyncio.CancelledError:
                # Match the C++ SkillHosting failure path: a canceled startup
                # must release the Runtime's local hosting slot so it can retry.
                # If the Registry committed before cancellation, its outcome
                # may still be unknown, just as with a canceled C++ RPC.
                self._skill_state.hosting = None
                self._skill_state.registration = None
                raise
            if started.error is not None:
                if started.error.reason not in (
                    RuntimeFailure.OUTCOME_UNKNOWN,
                    RuntimeFailure.ROLLBACK_INCOMPLETE,
                ):
                    self._skill_state.hosting = None
                return Result(error=started.error)

            registration = SkillRegistration(self, skill_hosting)
            self._skill_state.registration = registration
            return Result(value=registration)

    async def unregister_skill(
        self, registration: SkillRegistration
    ) -> Result[None, RuntimeFailure]:
        """Unregisters a Skill package previously registered by this context."""
        if not isinstance(registration, SkillRegistration) or registration._context is not self:
            return Result(
                error=Failure(
                    RuntimeFailure.INVALID_ARGUMENT,
                    int(RuntimeFailure.INVALID_ARGUMENT),
                    "Skill registration does not belong to this BehaviorContext",
                )
            )

        async with self._skill_state.lock:
            if registration is not self._skill_state.registration:
                return Result(
                    error=Failure(
                        RuntimeFailure.NOT_HOSTED,
                        int(RuntimeFailure.NOT_HOSTED),
                        "Skill registration is not active on this Runtime",
                    )
                )
            closed = await registration._skill_hosting.close()
            if closed.error is None:
                self._skill_state.hosting = None
                self._skill_state.registration = None
            return closed
