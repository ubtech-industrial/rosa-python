"""Coordinates C++ Behavior SkillHostGateway session and command execution."""

from __future__ import annotations

import asyncio
import inspect
import logging
import re
from collections.abc import Sequence
from enum import Enum
from typing import Any

from rosa import CallError, Discontinuity, Duration, EventFault, Value
from rosa.behavior._internal.skill_host_gateway import (
    SkillHostGateway,
    SkillHostSessionError,
)
from rosa.behavior.runtime.skill_host_service import SkillHostService
from rosa.behavior.runtime.skill_package import SkillPackage
from rosa.remote import TransportError
from rosa.runtime.core import RosaRuntime, RuntimeFailure
from rosa.runtime.result import Failure, Result

LOGGER = logging.getLogger(__name__)
_MIN_HEARTBEAT_INTERVAL_SECONDS = 0.01
_HOST_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
_FATAL_TRANSPORT_ERRORS = frozenset(
    {
        TransportError.CANCELED,
        TransportError.ACCESS_DENIED,
        TransportError.PROTOCOL,
    }
)


class SkillPackageState(Enum):
    """Lifecycle states of a hosted skill package."""

    NEW = "new"
    REGISTERING = "registering"
    ACTIVE = "active"
    DRAINING = "draining"
    UNKNOWN = "unknown"
    CLOSED = "closed"


def _failure(reason: RuntimeFailure, message: str) -> Failure[RuntimeFailure]:
    return Failure(reason, int(reason), message)


class SkillHosting:
    """Manages one SkillHostGateway session, heartbeat, command stream, and package.

    The Python Factory table remains local. The C++ Behavior SkillHostGateway
    receives only metadata and pushes downward lifecycle commands over the
    session's command stream.
    """

    def __init__(
        self,
        runtime: RosaRuntime,
        package: SkillPackage,
        *,
        host_id: str | None = None,
        stale_timeout: Duration | None = None,
    ) -> None:
        self.runtime = runtime
        self.package = package
        self._host_id = host_id
        self._stale_timeout = stale_timeout
        self.host: SkillHostService | None = None
        self._session_id: str | None = None
        self._gateway: SkillHostGateway | None = None
        self._heartbeat_task: asyncio.Task[None] | None = None
        self._command_task: asyncio.Task[None] | None = None
        self._session_loss_task: asyncio.Task[None] | None = None
        self._session_lost = asyncio.Event()
        self._session_loss_reason: str | None = None
        self._state = SkillPackageState.NEW
        self._state_lock = asyncio.Lock()

    @classmethod
    def from_modules(
        cls,
        runtime: RosaRuntime,
        package_id: str,
        module_names: Sequence[str],
        *,
        host_id: str | None = None,
        stale_timeout: Duration | None = None,
    ) -> Result[SkillHosting, RuntimeFailure]:
        """Collect configured Skill modules into one package host."""
        package_result = SkillPackage.from_modules(package_id, module_names)
        if package_result.error is not None:
            return Result(
                error=_failure(
                    RuntimeFailure.INVALID_ARGUMENT,
                    f"could not collect Python Skills: {package_result.error.message}",
                )
            )
        assert package_result.value is not None
        return Result(
            value=cls(
                runtime,
                package_result.value,
                host_id=host_id,
                stale_timeout=stale_timeout,
            )
        )

    @property
    def state(self) -> SkillPackageState:
        """Return the package lifecycle state without exposing session tokens."""
        return self._state

    @property
    def session_lost(self) -> bool:
        """Return whether the gateway session was lost unexpectedly."""
        return self._session_lost.is_set()

    @property
    def session_loss_reason(self) -> str | None:
        """Return the diagnostic reason recorded when the session was lost."""
        return self._session_loss_reason

    async def wait_session_lost(self) -> None:
        """Wait until the active gateway session is lost unexpectedly."""
        await self._session_lost.wait()

    def _resolved_host_id(self) -> str:
        if self._host_id:
            return self._host_id
        config = getattr(self.runtime, "config", None)
        provider_id = getattr(config, "provider_id", None)
        if isinstance(provider_id, str) and provider_id:
            return provider_id
        return self.package.package_id

    async def start(self) -> Result[SkillHostService, RuntimeFailure]:
        """Open a gateway session, start loops, and register skills; failures are values."""
        return await self._start()

    async def _start(self) -> Result[SkillHostService, RuntimeFailure]:
        """Open session, subscribe to commands & start heartbeat, then register skills."""
        async with self._state_lock:
            if self._state is SkillPackageState.UNKNOWN:
                return Result(
                    error=_failure(
                        RuntimeFailure.OUTCOME_UNKNOWN,
                        "Skill package registration is quarantined after an unknown "
                        "result; confirm external cleanup before retrying",
                    )
                )
            if self._state is SkillPackageState.ACTIVE:
                return Result(
                    error=_failure(
                        RuntimeFailure.INVALID_ARGUMENT,
                        "Skill package is already registered",
                    )
                )
            if self._state is not SkillPackageState.NEW:
                return Result(
                    error=_failure(
                        RuntimeFailure.INVALID_ARGUMENT,
                        f"cannot start Skill package in {self._state.value} state",
                    )
                )
            validation = self.package.validate()
            if validation.error is not None:
                return Result(
                    error=_failure(
                        RuntimeFailure.INVALID_ARGUMENT,
                        f"invalid Skill package: {validation.error.message}",
                    )
                )
            skills = self.package.skill_metadata()
            package_ids = {item.skill_ref.package_id for item in skills}
            if package_ids != {self.package.package_id}:
                self._state = SkillPackageState.NEW
                return Result(
                    error=_failure(
                        RuntimeFailure.INVALID_ARGUMENT,
                        "a SkillHostGateway batch must contain metadata for exactly "
                        f"package {self.package.package_id!r}",
                    )
                )
            host_id = self._resolved_host_id()
            if not isinstance(host_id, str) or _HOST_ID_RE.fullmatch(host_id) is None:
                return Result(
                    error=_failure(
                        RuntimeFailure.INVALID_ARGUMENT,
                        f"invalid host_id {host_id!r}: must match [a-z0-9][a-z0-9._-]*",
                    )
                )
            if self._stale_timeout is not None and self._stale_timeout <= Duration.ZERO:
                return Result(
                    error=_failure(
                        RuntimeFailure.INVALID_ARGUMENT,
                        "stale_timeout must be strictly positive",
                    )
                )
            self._session_lost.clear()
            self._session_loss_reason = None
            self._state = SkillPackageState.REGISTERING

            gateway_result = await self.runtime.app_context.get_system_service(SkillHostGateway)
            if gateway_result.error is not None:
                self._state = SkillPackageState.NEW
                return Result(error=gateway_result.error)
            gateway = gateway_result.value
            if gateway is None:
                self._state = SkillPackageState.NEW
                return Result(
                    error=_failure(
                        RuntimeFailure.INTERNAL,
                        "SkillHostGateway lookup returned no value",
                    )
                )

            try:
                lease = await gateway.open_session(host_id, self._stale_timeout)
            except CallError as error:
                unknown = isinstance(error.reason, TransportError)
                self._state = SkillPackageState.UNKNOWN if unknown else SkillPackageState.NEW
                return Result(
                    error=_failure(
                        RuntimeFailure.OUTCOME_UNKNOWN if unknown else RuntimeFailure.INTERNAL,
                        f"SkillHostGateway.OpenSession failed: {error.failure!r}",
                    )
                )
            if lease is None or not lease.session_id:
                self._state = SkillPackageState.UNKNOWN
                return Result(
                    error=_failure(
                        RuntimeFailure.OUTCOME_UNKNOWN,
                        "Behavior returned an empty SkillHost session lease",
                    )
                )

            session_id = lease.session_id
            host = SkillHostService(
                self.package,
                gateway,
                session_id=session_id,
                service_resolver=self.runtime.app_context.get_system_service,
                entity_resolver=self.runtime.app_context.get_system_entity,
            )

            subscribed = asyncio.Event()
            command_task = asyncio.create_task(
                self._command_loop(gateway, host, session_id, subscribed),
                name=f"rosa-skill-commands-{session_id}",
            )
            heartbeat_interval = max(
                lease.heartbeat_interval.total_seconds(),
                _MIN_HEARTBEAT_INTERVAL_SECONDS,
            )
            heartbeat_task = asyncio.create_task(
                self._heartbeat_loop(gateway, session_id, heartbeat_interval),
                name=f"rosa-skill-heartbeat-{session_id}",
            )

            subscribed_waiter = asyncio.create_task(subscribed.wait())
            try:
                await asyncio.wait(
                    (subscribed_waiter, command_task),
                    return_when=asyncio.FIRST_COMPLETED,
                )
            finally:
                if not subscribed_waiter.done():
                    subscribed_waiter.cancel()
                    await asyncio.gather(subscribed_waiter, return_exceptions=True)

            if not subscribed.is_set():
                rollback = await self._rollback(
                    host, gateway, session_id, command_task, heartbeat_task
                )
                if rollback.error is not None:
                    return Result(error=rollback.error)
                return Result(
                    error=_failure(
                        RuntimeFailure.INTERNAL,
                        "SkillHostGateway.ObserveCommands ended before subscription became active",
                    )
                )

            try:
                await gateway.register_skills(session_id, list(skills))
            except CallError as error:
                rollback = await self._rollback(
                    host, gateway, session_id, command_task, heartbeat_task
                )
                if rollback.error is not None:
                    return Result(error=rollback.error)
                return Result(
                    error=_failure(
                        RuntimeFailure.INTERNAL,
                        f"SkillHostGateway.RegisterSkills failed: {error.failure!r}",
                    )
                )

            self.host = host
            self._session_id = session_id
            self._gateway = gateway
            self._command_task = command_task
            self._heartbeat_task = heartbeat_task
            self._state = SkillPackageState.ACTIVE
            return Result(value=host)

    async def _heartbeat_loop(
        self,
        gateway: SkillHostGateway,
        session_id: str,
        interval_seconds: float,
    ) -> None:
        """Periodically renew the SkillHostGateway session lease."""
        try:
            while True:
                await asyncio.sleep(interval_seconds)
                try:
                    await gateway.keep_alive(session_id)
                except CallError as error:
                    LOGGER.warning(
                        "SkillHostGateway.KeepAlive failed for session %s: %r",
                        session_id,
                        error.failure,
                    )
                    if error.reason is SkillHostSessionError.session_not_found:
                        self._trigger_session_loss(
                            session_id,
                            "SkillHostGateway session not found during heartbeat",
                        )
                        return
                except Exception:
                    LOGGER.exception(
                        "Unexpected error in SkillHostGateway.KeepAlive for session %s",
                        session_id,
                    )
        except asyncio.CancelledError:
            raise

    async def _command_loop(
        self,
        gateway: SkillHostGateway,
        host: SkillHostService,
        session_id: str,
        subscribed: asyncio.Event,
    ) -> None:
        """Consume downward lifecycle commands from SkillHostGateway.ObserveCommands."""
        last_sequence = -1
        try:
            stream: Any = gateway.observe_commands(session_id)
            if inspect.isawaitable(stream):
                stream = await stream
            if stream is None:
                return
            async with stream.subscribe() as subscription:
                subscribed.set()
                async for frame in subscription:
                    if isinstance(frame, Value):
                        command = frame.value
                        if command.sequence <= last_sequence:
                            LOGGER.debug(
                                "Skipping out-of-order/duplicate command seq=%d (last=%d)",
                                command.sequence,
                                last_sequence,
                            )
                            continue
                        last_sequence = command.sequence
                        host.dispatch_command(command)
                    elif isinstance(frame, Discontinuity):
                        LOGGER.warning(
                            "SkillHostGateway command stream discontinuity for session %s",
                            session_id,
                        )
                    elif isinstance(frame, EventFault):
                        LOGGER.error(
                            "SkillHostGateway command stream fault for session %s: %r",
                            session_id,
                            frame.fault,
                        )
                        if (
                            isinstance(frame.fault.reason, SkillHostSessionError)
                            or frame.fault.reason in _FATAL_TRANSPORT_ERRORS
                        ):
                            self._trigger_session_loss(
                                session_id,
                                f"command stream fault: {frame.fault.reason!r}",
                            )
                            return
            if subscribed.is_set():
                self._trigger_session_loss(
                    session_id,
                    "SkillHostGateway command stream ended unexpectedly",
                )
        except asyncio.CancelledError:
            raise
        except Exception as error:
            LOGGER.exception(
                "SkillHostGateway.ObserveCommands loop failed for session %s",
                session_id,
            )
            if subscribed.is_set():
                self._trigger_session_loss(
                    session_id,
                    f"SkillHostGateway command loop failed: {error}",
                )

    def _trigger_session_loss(self, session_id: str, reason: str) -> None:
        if self._session_loss_task is not None and not self._session_loss_task.done():
            return
        self._session_loss_task = asyncio.create_task(
            self._handle_session_loss(session_id, reason),
            name=f"rosa-skill-session-loss-{session_id}",
        )

    async def _handle_session_loss(self, session_id: str, reason: str) -> None:
        async with self._state_lock:
            if self._session_id != session_id or self._state in (
                SkillPackageState.CLOSED,
                SkillPackageState.DRAINING,
            ):
                return
            LOGGER.error(
                "SkillHostGateway session %s lost (%s); aborting local executions",
                session_id,
                reason,
            )
            self._session_loss_reason = reason
            command_task = self._command_task
            self._command_task = None
            heartbeat_task = self._heartbeat_task
            self._heartbeat_task = None
            await self._cancel_task(command_task)
            await self._cancel_task(heartbeat_task)
            if self.host is not None:
                await self.host.abort_all()
            self.host = None
            self._session_id = None
            self._gateway = None
            self._state = SkillPackageState.CLOSED
            self._session_lost.set()

    @staticmethod
    async def _cancel_task(task: asyncio.Task[None] | None) -> None:
        if task is None:
            return
        if not task.done():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)

    async def _rollback(
        self,
        host: SkillHostService,
        gateway: SkillHostGateway,
        session_id: str,
        command_task: asyncio.Task[None] | None,
        heartbeat_task: asyncio.Task[None] | None,
    ) -> Result[None, RuntimeFailure]:
        """Undo a partially started package without raising."""
        failed = False
        await self._cancel_task(command_task)
        await self._cancel_task(heartbeat_task)
        closed_host = await host.close(cancel_running=True)
        if closed_host.error is not None:
            failed = True
            LOGGER.error(
                "failed to close SkillHost during rollback: %r",
                closed_host.error,
            )
        try:
            await gateway.close_session(session_id)
        except CallError as error:
            failed = True
            LOGGER.error(
                "failed to roll back Behavior SkillHost session: %r",
                error.failure,
            )
        if failed:
            self._state = SkillPackageState.UNKNOWN
            return Result(
                error=_failure(
                    RuntimeFailure.ROLLBACK_INCOMPLETE,
                    f"Skill package {self.package.package_id!r} rollback is incomplete",
                )
            )
        self._state = SkillPackageState.NEW
        self._session_id = None
        self._gateway = None
        return Result()

    async def close(self, *, cancel_running: bool = False) -> Result[None, RuntimeFailure]:
        """Drain local work, stop background loops, and close the gateway session."""
        return await self._close(cancel_running=cancel_running)

    async def _close(self, *, cancel_running: bool = False) -> Result[None, RuntimeFailure]:
        """Drain local work, cancel loops, and close the SkillHostGateway session."""
        async with self._state_lock:
            if self._state is SkillPackageState.CLOSED:
                return Result()
            if self._state is SkillPackageState.UNKNOWN:
                return Result(
                    error=_failure(
                        RuntimeFailure.OUTCOME_UNKNOWN,
                        "cannot close a Skill package with unknown remote ownership; "
                        "resolve it through controlled cleanup",
                    )
                )
            if self.host is None:
                self._state = SkillPackageState.CLOSED
                return Result()
            self._state = SkillPackageState.DRAINING
            self.host.begin_drain()
            closed_host = await self.host.close(cancel_running=cancel_running)
            if closed_host.error is not None and not cancel_running:
                return Result(error=closed_host.error)
            await self._cancel_task(self._command_task)
            self._command_task = None
            await self._cancel_task(self._heartbeat_task)
            self._heartbeat_task = None
            close_session_error: Failure[RuntimeFailure] | None = None
            if self._gateway is None or self._session_id is None:
                close_session_error = _failure(
                    RuntimeFailure.INTERNAL,
                    "Skill package is missing its gateway or session",
                )
            else:
                try:
                    await self._gateway.close_session(self._session_id)
                except CallError as error:
                    reason = (
                        RuntimeFailure.TRANSPORT
                        if isinstance(error.reason, TransportError)
                        else RuntimeFailure.INTERNAL
                    )
                    close_session_error = _failure(
                        reason,
                        f"SkillHostGateway.CloseSession failed: {error.failure!r}",
                    )
            if close_session_error is not None:
                if cancel_running:
                    self.host = None
                    self._session_id = None
                    self._gateway = None
                    self._state = SkillPackageState.CLOSED
                return Result(error=closed_host.error or close_session_error)
            self.host = None
            self._session_id = None
            self._gateway = None
            self._state = SkillPackageState.CLOSED
            if closed_host.error is not None:
                return Result(error=closed_host.error)
            return Result()
