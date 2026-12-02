# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar



import enum

@dataclass(frozen=True, kw_only=True)
class SkillMetadata:
    """Static metadata declared by a skill developer, without package identity.
    
    The package identity is supplied by the registry from the authenticated runtime context.
    Any change to the instruction, progress or result structure must be published as a new
    version (rosa.behavior.SkillMetadata.version); the previous version stays available.
    """
    #: Identifier of the skill, unique within its package.
    skill_id: SkillId
    #: Version of the skill; `none` denotes the initial, unversioned skill.
    version: Optional[_ts2x_builtins.int]
    #: Unordered, de-duplicated labels used for discovery.
    #: 
    #: Tags carry no execution semantics.
    tags: _ts2x_builtins.set[_ts2x_builtins.str]
    #: Whether executions of this skill accept pause and resume requests.
    #: 
    #: A skill that declares pause support must implement
    #: rosa.behavior.SkillLifecycle.on_pause and rosa.behavior.SkillLifecycle.on_resume.
    supports_pause: _ts2x_builtins.bool
    #: Whether executions of this skill can report checkpoints and be restored into a paused state.
    #: 
    #: A skill that declares restore support must also declare
    #: rosa.behavior.SkillMetadata.supports_pause and implement rosa.behavior.SkillLifecycle.on_restore,
    #: rosa.behavior.SkillLifecycle.on_pause and rosa.behavior.SkillLifecycle.on_resume.
    supports_restore: _ts2x_builtins.bool
    #: Maximum number of concurrent in-flight executions across all hosts and all versions of this
    #: skill (`packageId` and `skillId`).
    #: 
    #: Must be greater than zero; `none` means at most one in-flight execution across all versions.
    #: When multiple versions of the same skill declare different limits, starting or restoring a
    #: version is allowed only when the resulting total in-flight count across all versions does not
    #: exceed the limit of the requested version or the limit of any currently in-flight version.
    maximum_instances: Optional[_ts2x_builtins.int]
    #: Schema of the start instruction.
    #: 
    #: When `none`, the skill starts without an instruction and any supplied instruction
    #: is ignored. When declared, an instruction is required and must conform to it.
    instruction_schema: Optional[JsonSchemaDocument]
    #: Schema of progress reports; when `none`, the skill must not report progress.
    progress_schema: Optional[JsonSchemaDocument]
    #: Schema of the success result; when `none`, the skill must succeed without a result.
    success_result_schema: Optional[JsonSchemaDocument]
    #: Schema of the failure result.
    #: 
    #: When `none`, failures use the fixed structure
    #: `{"code": <integer>, "message": <string>}`.
    failure_result_schema: Optional[JsonSchemaDocument]
    #: UI route of the view dedicated to this skill; `none` when the skill has no view.
    view_route: Optional[_ts2x_builtins.str]


@dataclass(frozen=True, kw_only=True)
class SkillKey:
    """Package and skill identity used by catalog queries."""
    package_id: SkillPackageId
    skill_id: SkillId


@dataclass(frozen=True, kw_only=True)
class QualifiedSkillMetadata:
    """Skill metadata qualified by the identity of the package that provides it."""
    #: Identifier of the package that provides the skill.
    package_id: SkillPackageId
    #: Metadata declared by the skill developer.
    metadata: SkillMetadata


@dataclass(frozen=True, kw_only=True)
class SkillRef:
    """A reference to exactly one skill version.
    
    Unversioned and versioned skills with the same `skillId` may coexist; a `none`
    version (rosa.behavior.SkillRef.version) refers to the unversioned skill only.
    """
    #: Identifier of the package that provides the skill.
    package_id: SkillPackageId
    #: Identifier of the skill within its package.
    skill_id: SkillId
    #: Version of the skill; `none` refers to the initial, unversioned skill.
    version: Optional[_ts2x_builtins.int]


class SkillStarterKind(enum.IntEnum):
    """Category of the actor that initiated a skill execution."""
    system = 0
    workflow = 1
    parent_skill = 2


@dataclass(frozen=True, kw_only=True)
class SkillExecutionStarter:
    """Structured identity of the direct actor that started or restored a skill execution."""
    kind: SkillStarterKind
    actor_id: Optional[_ts2x_builtins.str]


@dataclass(frozen=True, kw_only=True)
class SkillExecution:
    """One invocation of a skill with immutable instruction and checkpoint snapshots."""
    #: Identifier assigned by the scheduler, unique among executions.
    id: SkillExecutionId
    #: The exact skill version being executed.
    skill_ref: SkillRef
    #: Instruction snapshot fixed at start; later edits to its source do not affect it.
    instruction: Optional[JsonDocument]
    #: Checkpoint snapshot from a previous execution when restored; `none` when started from the
    #: beginning.
    checkpoint: Optional[JsonDocument]
    #: The direct actor that started this execution.
    #: 
    #: Set by the scheduler and never supplied by the caller. One of
    #: - `system` (`actorId` is `none`) for a root execution started by the system scheduler;
    #: - `workflow` (`actorId` is `some(workflowId)`) for a root execution started from a workflow;
    #: - `parentSkill` (`actorId` is `some(parentExecutionId)`) for a child execution.
    starter: SkillExecutionStarter
    #: Time at which the scheduler accepted the start or restore request.
    started_at: _ts2x_builtins.int



#: A JSON Schema document that declares its draft through its `$schema` member.
JsonSchemaDocument = _ts2x_builtins.str


#: A UTF-8 encoded JSON document.
JsonDocument = _ts2x_builtins.str


#: Transparent identifier aliases; use rosa.behavior.SkillKey and request records for positional safety.
SkillPackageId = _ts2x_builtins.str


SkillId = _ts2x_builtins.str


SkillExecutionId = _ts2x_builtins.str


SkillHostSessionId = _ts2x_builtins.str


WorkflowId = _ts2x_builtins.str


