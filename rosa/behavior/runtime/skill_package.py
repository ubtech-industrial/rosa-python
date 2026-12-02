"""Extensible local Skill definitions and package-level validation."""

from __future__ import annotations

from collections.abc import Awaitable, Sequence
from dataclasses import dataclass, replace
from enum import IntEnum
from typing import Callable, Protocol, cast

from rosa import Failure, Result
from rosa.behavior.skill_context import SkillContext
from rosa.behavior.skill_lifecycle import EStopAction, SkillLifecycle
from rosa.behavior.skill_types import (
    QualifiedSkillMetadata,
    SkillExecution,
    SkillMetadata,
    SkillRef,
)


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

    def on_restore(self, instruction: str | None, checkpoint: str) -> None | Awaitable[None]:
        """Restore execution from a checkpoint."""
        ...

    def on_pause(self) -> int | Awaitable[int]:
        """Pause the execution."""
        ...

    def on_resume(self) -> None | Awaitable[None]:
        """Resume the execution."""
        ...

    def on_stop(self) -> int | Awaitable[int]:
        """Stop the execution."""
        ...

    def on_e_stop(self, action: EStopAction) -> None | Awaitable[None]:
        """Handle an emergency stop action."""
        ...


class SkillPackageFailure(IntEnum):
    """Local Skill package validation reasons."""

    EMPTY_PACKAGE_ID = 0
    NO_DEFINITIONS = 1
    EMPTY_SKILL_ID = 2
    INVALID_VERSION = 3
    INVALID_SKILL_TYPE = 4
    INVALID_MAXIMUM_INSTANCES = 5
    INVALID_FACTORY = 6
    MISSING_FAILURE_FACTORY = 7
    INVALID_FAILURE_FACTORY = 8
    DUPLICATE_IDENTITY = 9
    PACKAGE_IMPORT_FAILED = 10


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
    """One atomic package registration sent to the C++ Behavior SkillRegistry."""

    package_id: str
    definitions: tuple[SkillDefinition, ...]

    def __init__(
        self,
        package_id: str,
        definitions: tuple[SkillDefinition, ...] | list[SkillDefinition],
    ) -> None:
        normalized: list[SkillDefinition] = []
        for definition in tuple(definitions):
            version = 1 if definition.metadata.version is None else definition.metadata.version
            normalized.append(
                replace(
                    definition,
                    metadata=replace(definition.metadata, version=version),
                )
            )
        object.__setattr__(self, "package_id", package_id)
        object.__setattr__(self, "definitions", tuple(normalized))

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
            if not metadata.skill_id:
                return Result(
                    error=_failure(
                        SkillPackageFailure.EMPTY_SKILL_ID,
                        "skill_id must not be empty",
                    )
                )
            version = metadata.version
            if type(version) is not int or version <= 0:
                return Result(
                    error=_failure(
                        SkillPackageFailure.INVALID_VERSION,
                        f"version must be a positive integer for {metadata.skill_id}",
                    )
                )
            if not isinstance(definition.skill_type, type):
                return Result(
                    error=_failure(
                        SkillPackageFailure.INVALID_SKILL_TYPE,
                        "skill_type must be a concrete Python class",
                    )
                )
            if metadata.supports_restore and not metadata.supports_pause:
                return Result(
                    error=_failure(
                        SkillPackageFailure.INVALID_SKILL_TYPE,
                        f"supports_restore requires supports_pause for {metadata.skill_id}",
                    )
                )
            if metadata.supports_restore and not callable(
                getattr(definition.skill_type, "on_restore", None)
            ):
                return Result(
                    error=_failure(
                        SkillPackageFailure.INVALID_SKILL_TYPE,
                        f"on_restore is required for {metadata.skill_id}",
                    )
                )
            if metadata.maximum_instances is not None and (
                type(metadata.maximum_instances) is not int or metadata.maximum_instances <= 0
            ):
                return Result(
                    error=_failure(
                        SkillPackageFailure.INVALID_MAXIMUM_INSTANCES,
                        f"maximum_instances must be positive for {metadata.skill_id}",
                    )
                )
            if not callable(definition.factory):
                return Result(
                    error=_failure(
                        SkillPackageFailure.INVALID_FACTORY,
                        f"factory is missing for {metadata.skill_id}",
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
                        f"failure_factory is invalid for {metadata.skill_id}",
                    )
                )
            identity = (metadata.skill_id, version)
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
        """Build and validates a package, returning failures as values."""
        package = cls(package_id, definitions)
        validation = package.validate()
        if validation.error is not None:
            return Result(error=validation.error)
        return Result(value=package)

    @classmethod
    def from_module(
        cls, package_id: str, module_name: str
    ) -> Result[SkillPackage, SkillPackageFailure]:
        """Import a decorated Skill package and converts declarations locally."""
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
            (item.module_name, item.metadata.skill_id, item.metadata.version): item
            for module_name in configured_modules
            for item in get_skill_definitions(module_name)
        }
        definitions = tuple(
            SkillDefinition(
                metadata=item.metadata,
                skill_type=item.skill_class,
                # The decorator contract requires a constructor accepting the
                # execution context; the generated lifecycle protocol does not
                # describe constructors.
                factory=cast(Callable[[SkillContextPort], SkillLifecycle], item.skill_class),
                failure_factory=item.failure_factory,
            )
            for item in declared_by_identity.values()
        )
        return cls.create(package_id, definitions)

    def qualified_metadata(self) -> list[QualifiedSkillMetadata]:
        """Build the wire metadata batch without exposing local Python types."""
        return [
            QualifiedSkillMetadata(package_id=self.package_id, metadata=item.metadata)
            for item in self.definitions
        ]

    def definition_for(self, skill_ref: SkillRef) -> SkillDefinition | None:
        """Find the exact local definition for a scheduler-provided SkillRef."""
        if skill_ref.package_id != self.package_id:
            return None
        for definition in self.definitions:
            metadata = definition.metadata
            if metadata.skill_id == skill_ref.skill_id and metadata.version == skill_ref.version:
                return definition
        return None
