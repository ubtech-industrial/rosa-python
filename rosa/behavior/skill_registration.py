"""Collect ``@skill`` declarations for Runtime-owned package registration.

``SkillPackage.from_module()`` imports a package and turns its declarations
into factories that ``BehaviorContext`` registers with Behavior.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from importlib import import_module
from pkgutil import walk_packages
from threading import RLock
from typing import Any, TypeVar

from rosa import Duration
from rosa.behavior.skill_types import (
    JsonSchemaDocument,
    SkillInstructionPreset,
    SkillMetadata,
    SkillRef,
)

_SkillClass = TypeVar("_SkillClass", bound=type[Any])

_TAG_SEGMENT_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
_PRESET_ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
_JSON_SCHEMA_DRAFT_2020_12 = "https://json-schema.org/draft/2020-12/schema"
_SCHEMA_MAP_KEYWORDS = frozenset({"properties", "$defs", "patternProperties", "dependentSchemas"})
_TAG_SEGMENT_MAX_LEN = 32
_TAG_TOTAL_MAX_LEN = 64


def _validate_tag(tag: Any) -> str | None:
    if not isinstance(tag, str) or not tag:
        return f"invalid tag {tag!r}: must be a non-empty string"
    if len(tag) > _TAG_TOTAL_MAX_LEN:
        return f"invalid tag {tag!r}: exceeds {_TAG_TOTAL_MAX_LEN} characters"
    parts = tag.split(":")
    if len(parts) > 2:
        return f"invalid tag {tag!r}: format must be [<namespace>:]<value>"
    for segment in parts:
        if (
            not segment
            or len(segment) > _TAG_SEGMENT_MAX_LEN
            or _TAG_SEGMENT_RE.fullmatch(segment) is None
        ):
            return (
                f"invalid tag {tag!r}: segment {segment!r} must match "
                "[a-z][a-z0-9]*(-[a-z0-9]+)* and be at most 32 characters"
            )
    return None


def _validate_schema_node(node: Any, field_name: str) -> str | None:
    if isinstance(node, dict):
        if "$ref" in node:
            ref = node["$ref"]
            if (
                not isinstance(ref, str)
                or not ref.startswith("#/$defs/")
                or len(ref) <= len("#/$defs/")
            ):
                return (
                    f"{field_name} contains disallowed $ref {ref!r}; "
                    "only local #/$defs/... references are allowed"
                )
        for key, value in node.items():
            if key in _SCHEMA_MAP_KEYWORDS and isinstance(value, dict):
                for sub_value in value.values():
                    error = _validate_schema_node(sub_value, field_name)
                    if error is not None:
                        return error
            else:
                error = _validate_schema_node(value, field_name)
                if error is not None:
                    return error
    elif isinstance(node, list):
        for item in node:
            error = _validate_schema_node(item, field_name)
            if error is not None:
                return error
    return None


def _validate_schema_document(document: Any, field_name: str) -> str | None:
    if not isinstance(document, str):
        return f"{field_name} must be a JSON string"
    try:
        parsed = json.loads(document)
    except json.JSONDecodeError as error:
        return f"{field_name} is not valid JSON: {error}"
    if not isinstance(parsed, dict):
        return f"{field_name} must be a JSON object"
    if parsed.get("$schema") != _JSON_SCHEMA_DRAFT_2020_12:
        return f'{field_name} must declare "$schema": "{_JSON_SCHEMA_DRAFT_2020_12}"'
    return _validate_schema_node(parsed, field_name)


def _validate_instruction_presets(
    presets: Sequence[Any],
    instruction_schema: JsonSchemaDocument | None,
) -> str | None:
    if presets and instruction_schema is None:
        return "instruction_presets requires instruction_schema"
    seen_ids: set[str] = set()
    for preset in presets:
        if not isinstance(preset, SkillInstructionPreset):
            return "instruction_presets entries must be SkillInstructionPreset instances"
        preset_id = preset.preset_id
        if not isinstance(preset_id, str) or _PRESET_ID_RE.fullmatch(preset_id) is None:
            return f"invalid preset_id {preset_id!r}: must match [a-z0-9]+(-[a-z0-9]+)*"
        if preset_id in seen_ids:
            return f"duplicate instruction preset_id: {preset_id!r}"
        seen_ids.add(preset_id)
        if not isinstance(preset.display_name, str) or not preset.display_name.strip():
            return f"preset {preset_id!r} display_name must not be empty"
        if not isinstance(preset.instruction, str):
            return f"preset {preset_id!r} instruction must be a JSON string"
        try:
            json.loads(preset.instruction)
        except json.JSONDecodeError as error:
            return f"preset {preset_id!r} instruction is not valid JSON: {error}"
    return None


def validate_skill_metadata(metadata: SkillMetadata) -> str | None:
    """Validate all static SkillMetadata invariants shared by @skill and SkillPackage."""
    skill_ref = metadata.skill_ref
    if not skill_ref.skill_id:
        return "skill_id must not be empty"
    if type(skill_ref.version) is not int or skill_ref.version < 1:
        return "version must be a positive integer"
    if not isinstance(metadata.display_name, str) or not metadata.display_name.strip():
        return "display_name must not be empty"
    if metadata.supports_restore and not metadata.supports_pause:
        return "supports_restore requires supports_pause"
    if (
        type(metadata.max_concurrent_executions) is not int
        or metadata.max_concurrent_executions < 1
    ):
        return "max_concurrent_executions must be a positive integer"
    if metadata.pause_timeout is not None:
        if not metadata.supports_pause:
            return "pause_timeout requires supports_pause"
        if metadata.pause_timeout <= Duration.ZERO:
            return "pause_timeout must be strictly positive"
    if metadata.stop_timeout is not None and metadata.stop_timeout <= Duration.ZERO:
        return "stop_timeout must be strictly positive"
    for tag in metadata.tags:
        tag_error = _validate_tag(tag)
        if tag_error is not None:
            return tag_error
    for field_name, document in (
        ("instruction_schema", metadata.instruction_schema),
        ("progress_schema", metadata.progress_schema),
        ("success_result_schema", metadata.success_result_schema),
        ("failure_result_schema", metadata.failure_result_schema),
    ):
        if document is not None:
            schema_error = _validate_schema_document(document, field_name)
            if schema_error is not None:
                return schema_error
    preset_error = _validate_instruction_presets(
        metadata.instruction_presets,
        metadata.instruction_schema,
    )
    if preset_error is not None:
        return preset_error
    return None


def validate_skill_lifecycle_hooks(
    skill_type: Any,
    *,
    supports_pause: bool,
    supports_restore: bool,
    skill_id: str,
) -> str | None:
    """Validate that a Skill class exposes all required lifecycle hook callables."""
    if not isinstance(skill_type, type):
        return "skill_type must be a concrete Python class"
    required = ["on_start", "on_stop", "on_e_stop"]
    if supports_pause:
        required.extend(["on_pause", "on_resume"])
    if supports_restore:
        required.append("on_restore")
    for hook_name in required:
        if not callable(getattr(skill_type, hook_name, None)):
            return f"{hook_name} is required for {skill_id}"
    return None


@dataclass(frozen=True)
class SkillDeclaration:
    """A declared Skill implementation and the metadata published for it."""

    skill_id: str
    version: int
    display_name: str
    description: str | None
    tags: frozenset[str]
    workflow_selectable: bool
    supports_pause: bool
    supports_restore: bool
    max_concurrent_executions: int
    pause_timeout: Duration | None
    stop_timeout: Duration | None
    instruction_schema: JsonSchemaDocument | None
    instruction_presets: tuple[SkillInstructionPreset, ...]
    progress_schema: JsonSchemaDocument | None
    success_result_schema: JsonSchemaDocument | None
    failure_result_schema: JsonSchemaDocument | None
    view_route: str | None
    skill_class: type[Any]
    module_name: str
    failure_factory: Callable[[BaseException], str] | None = None

    def to_metadata(self, package_id: str) -> SkillMetadata:
        """Assemble complete SkillMetadata bound to ``package_id``."""
        return SkillMetadata(
            skill_ref=SkillRef(
                package_id=package_id,
                skill_id=self.skill_id,
                version=self.version,
            ),
            display_name=self.display_name,
            description=self.description,
            tags=set(self.tags),
            workflow_selectable=self.workflow_selectable,
            supports_pause=self.supports_pause,
            supports_restore=self.supports_restore,
            max_concurrent_executions=self.max_concurrent_executions,
            pause_timeout=self.pause_timeout,
            stop_timeout=self.stop_timeout,
            instruction_schema=self.instruction_schema,
            instruction_presets=list(self.instruction_presets),
            progress_schema=self.progress_schema,
            success_result_schema=self.success_result_schema,
            failure_result_schema=self.failure_result_schema,
            view_route=self.view_route,
        )


_definitions: dict[tuple[str, str, int], SkillDeclaration] = {}
_lock = RLock()


def skill(
    skill_id: str,
    *,
    version: int = 1,
    display_name: str | None = None,
    description: str | None = None,
    tags: set[str] | frozenset[str] | None = None,
    workflow_selectable: bool = False,
    supports_pause: bool = False,
    supports_restore: bool = False,
    max_concurrent_executions: int = 1,
    pause_timeout: Duration | None = None,
    stop_timeout: Duration | None = None,
    instruction_schema: JsonSchemaDocument | None = None,
    instruction_presets: Sequence[SkillInstructionPreset] | None = None,
    progress_schema: JsonSchemaDocument | None = None,
    success_result_schema: JsonSchemaDocument | None = None,
    failure_result_schema: JsonSchemaDocument | None = None,
    view_route: str | None = None,
    failure_factory: Callable[[BaseException], str] | None = None,
) -> Callable[[_SkillClass], _SkillClass]:
    """Declare and collect a Skill class for its package's Python SkillHost.

    A decorated class must implement ``SkillLifecycle`` (or
    ``PythonSkillLifecycle``) and accept a ``SkillContext`` in its constructor.
    Its module must be imported before the SkillHost process is created so the
    declaration is collected.
    """
    resolved_display_name = skill_id if display_name is None else display_name
    presets = () if instruction_presets is None else tuple(instruction_presets)
    normalized_tags = frozenset() if tags is None else frozenset(tags)

    candidate_metadata = SkillMetadata(
        skill_ref=SkillRef(
            package_id="_",
            skill_id=skill_id,
            version=version,
        ),
        display_name=resolved_display_name,
        description=description,
        tags=set(normalized_tags),
        workflow_selectable=workflow_selectable,
        supports_pause=supports_pause,
        supports_restore=supports_restore,
        max_concurrent_executions=max_concurrent_executions,
        pause_timeout=pause_timeout,
        stop_timeout=stop_timeout,
        instruction_schema=instruction_schema,
        instruction_presets=list(presets),
        progress_schema=progress_schema,
        success_result_schema=success_result_schema,
        failure_result_schema=failure_result_schema,
        view_route=view_route,
    )
    metadata_error = validate_skill_metadata(candidate_metadata)
    if metadata_error is not None:
        raise ValueError(metadata_error)

    def decorate(skill_class: _SkillClass) -> _SkillClass:
        hook_error = validate_skill_lifecycle_hooks(
            skill_class,
            supports_pause=supports_pause,
            supports_restore=supports_restore,
            skill_id=skill_id,
        )
        if hook_error is not None:
            raise ValueError(hook_error)
        key = (skill_class.__module__, skill_id, version)
        declaration = SkillDeclaration(
            skill_id=skill_id,
            version=version,
            display_name=resolved_display_name,
            description=description,
            tags=normalized_tags,
            workflow_selectable=workflow_selectable,
            supports_pause=supports_pause,
            supports_restore=supports_restore,
            max_concurrent_executions=max_concurrent_executions,
            pause_timeout=pause_timeout,
            stop_timeout=stop_timeout,
            instruction_schema=instruction_schema,
            instruction_presets=presets,
            progress_schema=progress_schema,
            success_result_schema=success_result_schema,
            failure_result_schema=failure_result_schema,
            view_route=view_route,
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
