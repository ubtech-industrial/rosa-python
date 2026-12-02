"""Coordinates C++ Behavior Skill registration with Python SkillHost publishing."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Sequence
from enum import Enum
from typing import Any

from rosa import Failure, Result, TransportError
from rosa.behavior.internal.skill_execution_gateway import SkillExecutionGateway
from rosa.behavior.internal.skill_registry import SkillRegistry
from rosa.behavior.runtime.skill_host_service import SkillHostService
from rosa.behavior.runtime.skill_package import SkillPackage
from rosa.runtime.core import RosaRuntime, RuntimeFailure, ServiceLease

LOGGER = logging.getLogger(__name__)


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
    """Registers one package batch and publishes its Python SkillHost.

    The Python Factory table remains local. The C++ Behavior SkillRegistry
    receives only metadata and returns the session used by subsequent commands.
    Every metadata entry in a batch must have this package's single package ID.
    """

    def __init__(self, runtime: RosaRuntime, package: SkillPackage) -> None:
        self.runtime = runtime
        self.package = package
        self.host: SkillHostService | None = None
        self._session_id: str | None = None
        self._service_lease: ServiceLease | None = None
        self._skill_registry: Any | None = None
        self._state = SkillPackageState.NEW
        self._state_lock = asyncio.Lock()
        self._metadata_registered = False

    @classmethod
    def from_modules(
        cls,
        runtime: RosaRuntime,
        package_id: str,
        module_names: Sequence[str],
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
        return Result(value=cls(runtime, package_result.value))

    @property
    def state(self) -> SkillPackageState:
        """Returns the package lifecycle state without exposing session tokens."""
        return self._state

    async def start(self) -> Result[SkillHostService, RuntimeFailure]:
        """Register metadata and publishes SkillHost; failures are values."""
        return await self._start()

    async def _start(self) -> Result[SkillHostService, RuntimeFailure]:
        """Register metadata, binds the session, then publishes SkillHost."""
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
            qualified_skills = self.package.qualified_metadata()
            package_ids = {item.package_id for item in qualified_skills}
            if package_ids != {self.package.package_id}:
                self._state = SkillPackageState.NEW
                return Result(
                    error=_failure(
                        RuntimeFailure.INVALID_ARGUMENT,
                        "a SkillRegistry batch must contain metadata for exactly "
                        f"package {self.package.package_id!r}",
                    )
                )
            self._state = SkillPackageState.REGISTERING

            registry_result = await self.runtime.app_context.get_system_service(SkillRegistry)
            if registry_result.error is not None:
                self._state = SkillPackageState.NEW
                return Result(error=registry_result.error)
            registry = registry_result.value
            if registry is None:
                self._state = SkillPackageState.NEW
                return Result(
                    error=_failure(
                        RuntimeFailure.INTERNAL, "SkillRegistry lookup returned no value"
                    )
                )
            gateway_result = await self.runtime.app_context.get_system_service(
                SkillExecutionGateway
            )
            if gateway_result.error is not None:
                self._state = SkillPackageState.NEW
                return Result(error=gateway_result.error)
            gateway = gateway_result.value
            if gateway is None:
                self._state = SkillPackageState.NEW
                return Result(
                    error=_failure(
                        RuntimeFailure.INTERNAL, "SkillExecutionGateway lookup returned no value"
                    )
                )

            host = SkillHostService(
                self.package,
                gateway,
                service_resolver=self.runtime.app_context.get_system_service,
                entity_resolver=self.runtime.app_context.get_system_entity,
            )
            response = await registry.register_skills(list(qualified_skills))
            if response.error is not None:
                unknown = isinstance(response.error.reason, TransportError)
                self._state = SkillPackageState.UNKNOWN if unknown else SkillPackageState.NEW
                return Result(
                    error=_failure(
                        RuntimeFailure.OUTCOME_UNKNOWN if unknown else RuntimeFailure.INTERNAL,
                        f"SkillRegistry.RegisterSkills failed: {response.error!r}",
                    )
                )
            session_id = response.value
            if not session_id:
                self._state = SkillPackageState.UNKNOWN
                return Result(
                    error=_failure(
                        RuntimeFailure.OUTCOME_UNKNOWN,
                        "Behavior returned an empty Skill session",
                    )
                )

            self._metadata_registered = True
            session_result = host.set_session(session_id)
            if session_result.error is not None:
                rollback = await self._rollback(host, registry, session_id)
                if rollback.error is not None:
                    return rollback
                return Result(
                    error=_failure(
                        RuntimeFailure.INTERNAL,
                        session_result.error.message,
                    )
                )

            lease_result = await self.runtime.service_context.register_service(
                type(host),
                host,
                attributes={"behavior.package_id": self.package.package_id},
            )
            if lease_result.error is not None:
                rollback = await self._rollback(host, registry, session_id)
                if rollback.error is not None:
                    return rollback
                if lease_result.error.reason is RuntimeFailure.OUTCOME_UNKNOWN:
                    self._state = SkillPackageState.UNKNOWN
                else:
                    self._state = SkillPackageState.NEW
                self._session_id = session_id
                self._skill_registry = registry
                return lease_result

            self.host = host
            self._session_id = session_id
            self._service_lease = lease_result.value
            self._skill_registry = registry
            self._state = SkillPackageState.ACTIVE
            return Result(value=host)

    async def _rollback(
        self,
        host: SkillHostService,
        registry: Any,
        session_id: str,
    ) -> Result[None, RuntimeFailure]:
        """Undoes a partially started package without raising."""
        failed = False
        if self._metadata_registered:
            response = await registry.unregister_skills(session_id)
            if response.error is None:
                self._metadata_registered = False
            else:
                failed = True
                LOGGER.error(
                    "failed to roll back Behavior Skill registration: %r",
                    response.error,
                )
        if self._service_lease is not None:
            closed = await self._service_lease.close(0)
            if closed.error is None:
                self._service_lease = None
            else:
                failed = True
                LOGGER.error(
                    "failed to roll back uncertain SkillHost lease: %r",
                    closed.error,
                )
        closed_host = await host.close(cancel_running=True)
        if closed_host.error is not None:
            failed = True
            LOGGER.error(
                "failed to close SkillHost during rollback: %r",
                closed_host.error,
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
        self._skill_registry = None
        return Result()

    async def close(self, *, cancel_running: bool = False) -> Result[None, RuntimeFailure]:
        """Drains, unregisters metadata, then closes the endpoint."""
        return await self._close(cancel_running=cancel_running)

    async def _close(self, *, cancel_running: bool = False) -> Result[None, RuntimeFailure]:
        """Drains local work, unregisters Behavior metadata, then endpoint."""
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
            if closed_host.error is not None:
                return Result(error=closed_host.error)
            if self._service_lease is None or self._skill_registry is None:
                return Result(
                    error=_failure(
                        RuntimeFailure.INTERNAL,
                        "Skill package is missing its service lease or registry",
                    )
                )
            if self._metadata_registered:
                if self._session_id is None:
                    return Result(
                        error=_failure(
                            RuntimeFailure.INTERNAL,
                            "Skill package metadata is registered without a session",
                        )
                    )
                response = await self._skill_registry.unregister_skills(self._session_id)
                if response.error is not None:
                    reason = (
                        RuntimeFailure.TRANSPORT
                        if isinstance(response.error.reason, TransportError)
                        else RuntimeFailure.INTERNAL
                    )
                    return Result(
                        error=_failure(
                            reason,
                            f"SkillRegistry.UnregisterSkills failed: {response.error!r}",
                        )
                    )
                self._metadata_registered = False
            closed_lease = await self._service_lease.close()
            if closed_lease.error is not None:
                return Result(error=closed_lease.error)
            self.host = None
            self._session_id = None
            self._service_lease = None
            self._skill_registry = None
            self._state = SkillPackageState.CLOSED
            return Result()
