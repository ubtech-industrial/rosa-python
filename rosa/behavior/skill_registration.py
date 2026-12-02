"""Collect ``@skill`` declarations for Runtime-owned package registration.

``SkillPackage.from_module()`` imports a package and turns its declarations
into factories that ``BehaviorContext`` registers with Behavior.
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib import import_module
from pkgutil import walk_packages
from threading import RLock
from typing import Callable, TypeVar

from rosa.behavior.skill_lifecycle import SkillLifecycle
from rosa.behavior.skill_types import JsonSchemaDocument, SkillMetadata

_SkillClass = TypeVar("_SkillClass", bound=type[SkillLifecycle])


@dataclass(frozen=True)
class SkillDeclaration:
    """A declared Skill implementation and the metadata published for it."""

    metadata: SkillMetadata
    skill_class: type[SkillLifecycle]
    module_name: str
    failure_factory: Callable[[BaseException], str] | None = None


_definitions: dict[tuple[str, str, int | None], SkillDeclaration] = {}
_lock = RLock()


def skill(
    skill_id: str,
    *,
    version: int | None = None,
    tags: set[str] | None = None,
    supports_pause: bool = False,
    supports_restore: bool = False,
    maximum_instances: int | None = None,
    instruction_schema: JsonSchemaDocument | None = None,
    progress_schema: JsonSchemaDocument | None = None,
    success_result_schema: JsonSchemaDocument | None = None,
    failure_result_schema: JsonSchemaDocument | None = None,
    view_route: str | None = None,
    failure_factory: Callable[[BaseException], str] | None = None,
):
    """Declare and collect a Skill class for its package's Python SkillHost.

    A decorated class must implement ``SkillLifecycle`` and accept a
    ``SkillContext`` in its constructor. Its module must be imported before the
    SkillHost process is created so the declaration is collected.
    """
    if not skill_id:
        raise ValueError("skill_id must not be empty")

    if supports_restore and not supports_pause:
        raise ValueError("supports_restore requires supports_pause")

    metadata = SkillMetadata(
        skill_id=skill_id,
        version=version,
        tags=set() if tags is None else set(tags),
        supports_pause=supports_pause,
        supports_restore=supports_restore,
        maximum_instances=maximum_instances,
        instruction_schema=instruction_schema,
        progress_schema=progress_schema,
        success_result_schema=success_result_schema,
        failure_result_schema=failure_result_schema,
        view_route=view_route,
    )

    def decorate(skill_class: _SkillClass) -> _SkillClass:
        key = (skill_class.__module__, skill_id, version)
        declaration = SkillDeclaration(
            metadata=metadata,
            skill_class=skill_class,
            module_name=skill_class.__module__,
            failure_factory=failure_factory,
        )
        with _lock:
            existing = _definitions.get(key)
            if existing is not None and existing.skill_class is not skill_class:
                raise ValueError(f"skill is already declared: {skill_id!r} version={version!r}")
            _definitions[key] = declaration
        return skill_class

    return decorate


def get_skill_definitions(package_name: str) -> tuple[SkillDeclaration, ...]:
    """Return a stable snapshot of the imported Python Skill declarations."""
    with _lock:
        return tuple(
            definition
            for definition in _definitions.values()
            if definition.module_name == package_name
            or definition.module_name.startswith(f"{package_name}.")
        )


def import_skill_package(package_name: str) -> None:
    """Import a Skill package and its submodules so decorators collect all Skills."""
    package = import_module(package_name)
    paths = getattr(package, "__path__", None)
    if paths is None:
        return
    for module in walk_packages(paths, prefix=f"{package.__name__}."):
        import_module(module.name)
