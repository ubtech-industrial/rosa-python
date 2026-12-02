# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar


if TYPE_CHECKING:
    from rosa.behavior.skill_types import JsonDocument as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument
    from rosa.behavior.skill_types import SkillRef as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillRef
    from rosa.behavior.skill_types import WorkflowId as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_WorkflowId


from rosa import TransportError, Result, EventStream

import enum

class WorkflowStore(Protocol):
    """Persistent store of user-defined workflows.
    
    A workflow is orchestrated from skills, with binding a single skill version as its simplest
    form. Workflows stay readable while their referenced skills are unavailable. Changes never
    affect executions that have already started, which keep their own snapshot.
    """
    async def create_workflow(self, input: CreateWorkflowInput)-> Result[Workflow, CreateWorkflowError | TransportError]:
        """Creates a workflow.
        
        In rosa.behavior.CreateWorkflowInput.spec, the specification matching rosa.behavior.WorkflowSpec.mode
        must be provided and the other must be `none`. For a rosa.behavior.WorkflowMode.single_skill
        workflow, when the bound skill declares no instruction schema, the preset instruction is
        ignored and saved as `none`. Publishes a rosa.behavior.WorkflowChangeKind.created event.
        
        Args:
            input: The workflow definition.
        
        Returns:
            The created workflow with a new identifier.
        
        Raises:
            rosa.behavior.CreateWorkflowError.workflow_validation_failed: The name is empty, the
                specification does not match rosa.behavior.WorkflowSpec.mode, or the orchestration definition is
                invalid.
            rosa.behavior.CreateWorkflowError.skill_not_available: A referenced skill is not registered or
                not available.
            rosa.behavior.CreateWorkflowError.instruction_validation_failed: A preset instruction does not
                conform to the instruction schema of its skill.
        """
        ...
    async def list_workflows(self, )-> Result[_ts2x_builtins.list[Workflow], TransportError]:
        """Lists all workflows.
        
        Returns:
            All workflows in ascending order of creation time; updates do not change the order.
        """
        ...
    async def get_workflow(self, workflow_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_WorkflowId)-> Result[Optional[Workflow], TransportError]:
        """Finds one workflow.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Returns:
            The workflow, or `none` when it does not exist.
        """
        ...
    async def update_workflow(self, workflow_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_WorkflowId, input: UpdateWorkflowInput)-> Result[Workflow, UpdateWorkflowError | TransportError]:
        """Replaces the editable data of a workflow.
        
        This is a full update; `none` clears an optional field. rosa.behavior.WorkflowSpec.mode is fixed at
        creation; for a rosa.behavior.WorkflowMode.single_skill workflow,
        rosa.behavior.SingleSkillWorkflowSpec.skill_ref is also fixed at creation and only its preset
        instruction may be updated, whereas for an rosa.behavior.WorkflowMode.orchestrated workflow the
        orchestration definition may be replaced. Display data can be updated while referenced skills
        are unavailable as long as the specification is unchanged. Publishes a
        rosa.behavior.WorkflowChangeKind.updated event.
        
        Args:
            workflow_id: Identifier of the workflow.
            input: The complete new editable data.
        
        Returns:
            The updated workflow.
        
        Raises:
            rosa.behavior.UpdateWorkflowError.workflow_not_found: The workflow does not exist.
            rosa.behavior.UpdateWorkflowError.workflow_validation_failed: The name is empty, the mode or a
                fixed skill reference was changed, or the specification is invalid.
            rosa.behavior.UpdateWorkflowError.skill_not_available: A skill newly referenced by an updated
                orchestration specification is not registered or not available.
            rosa.behavior.UpdateWorkflowError.instruction_validation_failed: An instruction is changed and
                does not conform to the instruction schema, or cannot be validated because the skill is
                unavailable.
        """
        ...
    async def delete_workflows(self, workflow_ids: _ts2x_builtins.set[_ts2x_builtins.str])-> Result[None, DeleteWorkflowError | TransportError]:
        """Deletes workflows atomically.
        
        Unknown identifiers are ignored. If any target workflow is currently in
        rosa.behavior.WorkflowState.paused or rosa.behavior.WorkflowState.interrupted, its suspended execution and
        persisted checkpoint are automatically aborted and cleaned up before deletion. If any target
        workflow has an actively running or transitioning execution (rosa.behavior.WorkflowState.pending,
        rosa.behavior.WorkflowState.running, rosa.behavior.WorkflowState.pausing, rosa.behavior.WorkflowState.resuming
        or rosa.behavior.WorkflowState.stopping), no workflow is deleted and
        rosa.behavior.DeleteWorkflowError.workflow_execution_actively_running is returned. Publishes one
        rosa.behavior.WorkflowChangeKind.deleted event listing the deleted workflows.
        
        Args:
            workflow_ids: Identifiers of the workflows to delete.
        
        Raises:
            rosa.behavior.DeleteWorkflowError.workflow_execution_actively_running: A target workflow has an active
                execution that is not paused or interrupted.
        """
        ...
    @property
    def change_events(self) -> EventStream[WorkflowChangeEvent, TransportError]:
        """Changes made to workflows after subscription."""
        ...


@dataclass(frozen=True, kw_only=True)
class CreateWorkflowInput:
    """Data of a workflow to create."""
    #: Non-empty display name; uniqueness is not required.
    name: _ts2x_builtins.str
    #: Optional description.
    description: Optional[_ts2x_builtins.str]
    #: Optional icon.
    icon: Optional[_ts2x_builtins.str]
    #: Skill orchestration specification of the workflow.
    spec: WorkflowSpec


@dataclass(frozen=True, kw_only=True)
class UpdateWorkflowInput:
    """Complete editable data of a workflow, replacing the current data."""
    #: Non-empty display name; uniqueness is not required.
    name: _ts2x_builtins.str
    #: Optional description; `none` clears it.
    description: Optional[_ts2x_builtins.str]
    #: Optional icon; `none` clears it.
    icon: Optional[_ts2x_builtins.str]
    #: Updated skill orchestration specification of the workflow.
    spec: UpdateWorkflowSpec


@dataclass(frozen=True, kw_only=True)
class UpdateWorkflowSpec:
    """Mutable portion of a workflow specification; mode and single-skill binding are immutable."""
    single_skill_preset_instruction: Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument]
    orchestrated: Optional[OrchestratedWorkflowSpec]


@dataclass(frozen=True, kw_only=True)
class Workflow:
    """A saved, user-configurable task orchestrated from one or more skills."""
    #: Identifier assigned by the repository.
    id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_WorkflowId
    #: Identifier assigned by the cloud after synchronization; `none` until synchronized.
    remote_id: Optional[_ts2x_builtins.str]
    #: Display name.
    name: _ts2x_builtins.str
    #: Optional description.
    description: Optional[_ts2x_builtins.str]
    #: Optional icon.
    icon: Optional[_ts2x_builtins.str]
    #: Skill orchestration specification of the workflow.
    spec: WorkflowSpec
    #: Time of creation.
    created_at: _ts2x_builtins.int
    #: Time of the latest update.
    updated_at: _ts2x_builtins.int


@dataclass(frozen=True, kw_only=True)
class WorkflowSpec:
    """Specification of how a workflow orchestrates skills."""
    #: Execution mode of the workflow; fixed at creation.
    mode: WorkflowMode
    #: Single-skill specification; present when rosa.behavior.WorkflowSpec.mode is
    #: rosa.behavior.WorkflowMode.single_skill and `none` otherwise.
    single_skill: Optional[SingleSkillWorkflowSpec]
    #: Orchestrated specification; present when rosa.behavior.WorkflowSpec.mode is
    #: rosa.behavior.WorkflowMode.orchestrated and `none` otherwise.
    orchestrated: Optional[OrchestratedWorkflowSpec]


class WorkflowMode(enum.IntEnum):
    """Execution mode of a workflow."""
    single_skill = 0
    orchestrated = 1


@dataclass(frozen=True, kw_only=True)
class SingleSkillWorkflowSpec:
    """Specification of a workflow that directly binds a single skill version."""
    #: The exact skill version the workflow executes; fixed at creation.
    skill_ref: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillRef
    #: Instruction used when the workflow is started from its initial state.
    preset_instruction: Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument]


@dataclass(frozen=True, kw_only=True)
class OrchestratedWorkflowSpec:
    """Specification of a declaratively orchestrated workflow.
    
    Reserved for multi-skill orchestration definitions configured on the robot UI.
    """
    #: Declarative orchestration definition document.
    definition: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument


class CreateWorkflowError(enum.IntEnum):
    """Errors of rosa.behavior.WorkflowStore.create_workflow."""
    workflow_validation_failed = 0
    skill_not_available = 1
    instruction_validation_failed = 2


class UpdateWorkflowError(enum.IntEnum):
    """Errors of rosa.behavior.WorkflowStore.update_workflow."""
    workflow_not_found = 0
    workflow_validation_failed = 1
    skill_not_available = 2
    instruction_validation_failed = 3


class DeleteWorkflowError(enum.IntEnum):
    """Errors of rosa.behavior.WorkflowStore.delete_workflows."""
    workflow_execution_actively_running = 0


@dataclass(frozen=True, kw_only=True)
class WorkflowChangeEvent:
    """A change made to one or more workflows."""
    #: The kind of change.
    kind: WorkflowChangeKind
    #: Identifiers of the changed workflows.
    workflow_ids: _ts2x_builtins.list[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_WorkflowId]
    #: Time at which the change was made.
    occurred_at: _ts2x_builtins.int


class WorkflowChangeKind(enum.IntEnum):
    """Kinds of workflow changes."""
    created = 0
    updated = 1
    deleted = 2



