"""Extensible local Skill definitions and package-level validation."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from enum import IntEnum
from typing import Protocol, cast

from rosa.behavior.skill_context import SkillContext
from rosa.behavior.skill_lifecycle import (
    SkillEStopOutcome,
    SkillLifecycle,
    SkillPauseBoundary,
    SkillResumeReadiness,
    SkillStopMode,
)
from rosa.behavior.skill_registration import (
    validate_skill_lifecycle_hooks,
    validate_skill_metadata,
)
from rosa.behavior.skill_types import (
    SkillExecution,
    SkillMetadata,
    SkillRef,
)
from rosa.runtime.result import Failure, Result


class SkillContextPort(SkillContext, Protocol):
    """Execution-scoped interface passed to a Python Skill factory."""

    @property
    def execution(self) -> SkillExecution:
        """Return the active skill execution."""
        ...

    async def get_system_service(self, interface: type[object]) -> Result[object, object]:
        """Resolve a service through the ROSA Runtime used by this SkillHost."""
        ...

    async def get_system_entity(
        self, entity: type[object], entity_id: str
    ) -> Result[object, object]:
        """Resolve an entity through the ROSA Runtime used by this SkillHost."""
        ...


class PythonSkillLifecycle(Protocol):
    """Python host lifecycle; hooks may return directly or be awaitable."""

    def on_start(self, instruction: str | None) -> None | Awaitable[None]:
        """Start execution with an optional instruction."""
        ...

    def on_restore(
        self, instruction: str | None, checkpoint: str
    ) -> SkillResumeReadiness | Awaitable[SkillResumeReadiness]:
        """Restore execution from a checkpoint and return resume readiness."""
        ...

    def on_pause(self, boundary: SkillPauseBoundary) -> None | Awaitable[None]:
        """Pause the execution at the requested boundary."""
        ...

    def on_resume(self) -> None | Awaitable[None]:
        """Resume the execution."""
        ...

    def on_stop(self, mode: SkillStopMode) -> None | Awaitable[None]:
        """Stop the execution under the requested mode."""
        ...

    def on_e_stop(
        self, outcome: SkillEStopOutcome
    ) -> SkillResumeReadiness | None | Awaitable[SkillResumeReadiness | None]:
        """Handle an emergency stop outcome."""
        ...


class SkillPackageFailure(IntEnum):
    """Local Skill package validation reasons."""

    EMPTY_PACKAGE_ID = 0
    NO_DEFINITIONS = 1
    EMPTY_SKILL_ID = 2
    INVALID_VERSION = 3
    INVALID_SKILL_TYPE = 4
    INVALID_MAX_CONCURRENT_EXECUTIONS = 5
    INVALID_FACTORY = 6
    MISSING_FAILURE_FACTORY = 7
    INVALID_FAILURE_FACTORY = 8
    DUPLICATE_IDENTITY = 9
    PACKAGE_IMPORT_FAILED = 10
    INVALID_METADATA = 11


def _failure(reason: SkillPackageFailure, message: str) -> Failure[SkillPackageFailure]:
    return Failure(reason, int(reason), message)


@dataclass(frozen=True)
class SkillDefinition:
    """Binds Skill metadata and a concrete Python type to a local Factory.

    A Factory is never serialized or sent over gRPC. It is invoked once for each
    accepted execution, producing a new local object.
    """

    metadata: SkillMetadata
    skill_type: type[SkillLifecycle | PythonSkillLifecycle]
    factory: Callable[[SkillContextPort], SkillLifecycle | PythonSkillLifecycle]
    failure_factory: Callable[[BaseException], str] | None = None


@dataclass(frozen=True)
class SkillPackage:
    """One atomic package registration sent to the C++ Behavior SkillHostGateway."""

    package_id: str
    definitions: tuple[SkillDefinition, ...]

    def __init__(
        self,
        package_id: str,
        definitions: tuple[SkillDefinition, ...] | list[SkillDefinition],
    ) -> None:
        object.__setattr__(self, "package_id", package_id)
        object.__setattr__(self, "definitions", tuple(definitions))

    def validate(self) -> Result[None, SkillPackageFailure]:
        """Validate this package without raising."""
        if not self.package_id:
            return Result(
                error=_failure(
                    SkillPackageFailure.EMPTY_PACKAGE_ID,
                    "skill package ID must not be empty",
                )
            )
        items = self.definitions
        if not items:
            return Result(
                error=_failure(
                    SkillPackageFailure.NO_DEFINITIONS,
                    "at least one SkillDefinition is required",
                )
            )
        seen: set[tuple[str, int]] = set()
        for definition in items:
            metadata = definition.metadata
            skill_ref = metadata.skill_ref
            if skill_ref.package_id != self.package_id:
                return Result(
                    error=_failure(
                        SkillPackageFailure.INVALID_METADATA,
                        f"skill_ref.package_id {skill_ref.package_id!r} must match "
                        f"package_id {self.package_id!r}",
                    )
                )
            if not skill_ref.skill_id:
                return Result(
                    error=_failure(
                        SkillPackageFailure.EMPTY_SKILL_ID,
                        "skill_id must not be empty",
                    )
                )
            version = skill_ref.version
            if type(version) is not int or version <= 0:
                return Result(
                    error=_failure(
                        SkillPackageFailure.INVALID_VERSION,
                        f"version must be a positive integer for {skill_ref.skill_id}",
                    )
                )
            if not metadata.display_name:
                return Result(
                    error=_failure(
                        SkillPackageFailure.INVALID_METADATA,
                        f"display_name must not be empty for {skill_ref.skill_id}",
                    )
                )
            if metadata.supports_restore and not metadata.supports_pause:
                return Result(
                    error=_failure(
                        SkillPackageFailure.INVALID_SKILL_TYPE,
                        f"supports_restore requires supports_pause for {skill_ref.skill_id}",
                    )
                )
            hook_error = validate_skill_lifecycle_hooks(
                definition.skill_type,
                supports_pause=metadata.supports_pause,
                supports_restore=metadata.supports_restore,
                skill_id=skill_ref.skill_id,
            )
            if hook_error is not None:
                return Result(
                    error=_failure(
                        SkillPackageFailure.INVALID_SKILL_TYPE,
                        hook_error,
                    )
                )
            if (
                type(metadata.max_concurrent_executions) is not int
                or metadata.max_concurrent_executions <= 0
            ):
                return Result(
                    error=_failure(
                        SkillPackageFailure.INVALID_MAX_CONCURRENT_EXECUTIONS,
                        f"max_concurrent_executions must be positive for {skill_ref.skill_id}",
                    )
                )
            metadata_error = validate_skill_metadata(metadata)
            if metadata_error is not None:
                return Result(
                    error=_failure(
                        SkillPackageFailure.INVALID_METADATA,
                        f"{metadata_error} for {skill_ref.skill_id}",
                    )
                )
            if not callable(definition.factory):
                return Result(
                    error=_failure(
                        SkillPackageFailure.INVALID_FACTORY,
                        f"factory is missing for {skill_ref.skill_id}",
                    )
                )
            if metadata.failure_result_schema is not None and definition.failure_factory is None:
                return Result(
                    error=_failure(
                        SkillPackageFailure.MISSING_FAILURE_FACTORY,
                        "failure_factory is required when failure_result_schema is set",
                    )
                )
            if definition.failure_factory is not None and not callable(definition.failure_factory):
                return Result(
                    error=_failure(
                        SkillPackageFailure.INVALID_FAILURE_FACTORY,
                        f"failure_factory is invalid for {skill_ref.skill_id}",
                    )
                )
            identity = (skill_ref.skill_id, version)
            if identity in seen:
                return Result(
                    error=_failure(
                        SkillPackageFailure.DUPLICATE_IDENTITY,
                        f"duplicate Skill identity: {identity!r}",
                    )
                )
            seen.add(identity)
        return Result()

    @classmethod
    def create(
        cls,
        package_id: str,
        definitions: tuple[SkillDefinition, ...] | list[SkillDefinition],
    ) -> Result[SkillPackage, SkillPackageFailure]:
        """Build and validate a package, returning failures as values."""
        package = cls(package_id, definitions)
        validation = package.validate()
        if validation.error is not None:
            return Result(error=validation.error)
        return Result(value=package)

    @classmethod
    def from_module(
        cls, package_id: str, module_name: str
    ) -> Result[SkillPackage, SkillPackageFailure]:
        """Import a decorated Skill package and convert declarations locally."""
        return cls.from_modules(package_id, (module_name,))

    @classmethod
    def from_modules(
        cls, package_id: str, module_names: Sequence[str]
    ) -> Result[SkillPackage, SkillPackageFailure]:
        """Collect declarations from explicitly configured modules/packages."""
        from rosa.behavior.skill_registration import (
            get_skill_definitions,
            import_skill_package,
        )

        if isinstance(module_names, str) or any(
            not isinstance(name, str) or not name for name in module_names
        ):
            return Result(
                error=_failure(
                    SkillPackageFailure.PACKAGE_IMPORT_FAILED,
                    "module_names must contain non-empty importable module names",
                )
            )
        configured_modules = tuple(dict.fromkeys(module_names))
        for module_name in configured_modules:
            try:
                import_skill_package(module_name)
            except Exception as error:
                return Result(
                    error=_failure(
                        SkillPackageFailure.PACKAGE_IMPORT_FAILED,
                        f"could not import configured Skill module {module_name!r}: {error}",
                    )
                )
        declared_by_identity = {
            (item.module_name, item.skill_id, item.version): item
            for module_name in configured_modules
            for item in get_skill_definitions(module_name)
        }
        definitions = tuple(
            SkillDefinition(
                metadata=item.to_metadata(package_id),
                skill_type=item.skill_class,
                # The decorator contract requires a constructor accepting the
                # execution context; the generated lifecycle protocol does not
                # describe constructors.
                factory=cast(
                    Callable[[SkillContextPort], SkillLifecycle | PythonSkillLifecycle],
                    item.skill_class,
                ),
                failure_factory=item.failure_factory,
            )
            for item in declared_by_identity.values()
        )
        return cls.create(package_id, definitions)

    def skill_metadata(self) -> list[SkillMetadata]:
        """Build the wire metadata batch without exposing local Python types."""
        return [item.metadata for item in self.definitions]

    def definition_for(self, skill_ref: SkillRef) -> SkillDefinition | None:
        """Find the exact local definition for a scheduler-provided SkillRef."""
        if skill_ref.package_id != self.package_id:
            return None
        for definition in self.definitions:
            if definition.metadata.skill_ref == skill_ref:
                return definition
        return None
