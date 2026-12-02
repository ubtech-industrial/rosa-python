# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar


if TYPE_CHECKING:
    from rosa.behavior.skill_lifecycle import SkillFailure as _ts2x_726f73612e6265686176696f722e736b696c6c5f6c6966656379636c65_SkillFailure
    from rosa.behavior.skill_lifecycle import SkillStatus as _ts2x_726f73612e6265686176696f722e736b696c6c5f6c6966656379636c65_SkillStatus
    from rosa.behavior.skill_types import WorkflowId as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_WorkflowId


from rosa import TransportError, Result, StateView

import enum

class WorkflowScheduler(Protocol):
    """Executes workflows on behalf of users and persists workflow checkpoints across restarts.
    
    Starting a workflow initiates execution from an immutable snapshot of its rosa.behavior.WorkflowSpec.
    At most one workflow execution is in flight on the robot at a time; a
    rosa.behavior.WorkflowState.paused or rosa.behavior.WorkflowState.interrupted execution is still in flight.
    Lifecycle operations propagate to all descendants.
    
    While a workflow is executing, the latest checkpoint reported by its active root skill execution
    through rosa.behavior.SkillContext.report_checkpoint is persisted by the workflow scheduler. When the
    control plane or robot restarts:
    - An in-flight workflow with a persisted checkpoint survives the restart as
      rosa.behavior.WorkflowState.interrupted (no active in-memory skill execution yet). It can be
      restored into rosa.behavior.WorkflowState.paused via rosa.behavior.WorkflowScheduler.restore_workflow, or
      restored and resumed in one step via rosa.behavior.WorkflowScheduler.resume_workflow.
    - An in-flight workflow without a persisted checkpoint retains no state across the restart and
      returns to its initial unstarted state.
    
    Any persisted checkpoint is cleared when the workflow reaches a terminal state
    (rosa.behavior.WorkflowState.succeeded, rosa.behavior.WorkflowState.failed or
    rosa.behavior.WorkflowState.stopped).
    """
    async def start_workflow(self, workflow_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_WorkflowId)-> Result[None, StartWorkflowError | TransportError]:
        """Starts a workflow from its initial specification.
        
        Root skill executions started by the workflow carry `workflow` as their starter kind,
        `some(workflowId)` as their starter `actorId`, and `none` as their
        rosa.behavior.SkillExecution.checkpoint.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Raises:
            rosa.behavior.StartWorkflowError.workflow_not_found: The workflow does not exist.
            rosa.behavior.StartWorkflowError.workflow_execution_concurrency_conflict: A workflow execution
                is already in flight.
            rosa.behavior.StartWorkflowError.skill_not_available: A required skill is not registered or
                has no available host.
            rosa.behavior.StartWorkflowError.instruction_validation_failed: An initial instruction is
                missing or does not conform to the instruction schema.
            rosa.behavior.StartWorkflowError.skill_concurrency_conflict: A required skill has reached its
                cross-version in-flight execution limit.
        """
        ...
    async def pause_workflow(self, workflow_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_WorkflowId)-> Result[None, WorkflowSchedulingError | TransportError]:
        """Pauses the in-flight execution of a workflow.
        
        The active root skill execution becomes pausing; descendants whose ancestor chain
        supports pausing are paused, and descendants that do not support pausing are stopped.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Raises:
            rosa.behavior.WorkflowSchedulingError.workflow_execution_not_found: The workflow has no
                in-flight execution.
            rosa.behavior.WorkflowSchedulingError.operation_not_supported: The active skill does not
                support pausing.
            rosa.behavior.WorkflowSchedulingError.invalid_workflow_execution_state: The workflow is not
                rosa.behavior.WorkflowState.running.
        """
        ...
    async def restore_workflow(self, workflow_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_WorkflowId)-> Result[None, WorkflowSchedulingError | TransportError]:
        """Restores an rosa.behavior.WorkflowState.interrupted workflow from its persisted checkpoint into
        rosa.behavior.WorkflowState.paused.
        
        Creates a new skill execution carrying the initial instruction snapshot and the persisted
        checkpoint, and invokes rosa.behavior.SkillLifecycle.on_restore. Once restoration completes, both the
        workflow and its root skill execution are in rosa.behavior.WorkflowState.paused /
        rosa.behavior.SkillState.paused in memory, waiting for rosa.behavior.WorkflowScheduler.resume_workflow or
        rosa.behavior.WorkflowScheduler.stop_workflow.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Raises:
            rosa.behavior.WorkflowSchedulingError.workflow_execution_not_found: The workflow has no
                in-flight execution.
            rosa.behavior.WorkflowSchedulingError.operation_not_supported: The workflow or skill does not
                support restore.
            rosa.behavior.WorkflowSchedulingError.invalid_workflow_execution_state: The workflow is not
                rosa.behavior.WorkflowState.interrupted.
            rosa.behavior.WorkflowSchedulingError.skill_not_available: A skill required to restore the
                workflow is not registered or has no available host.
            rosa.behavior.WorkflowSchedulingError.skill_concurrency_conflict: A skill required to restore
                the workflow has reached its cross-version in-flight execution limit.
        """
        ...
    async def resume_workflow(self, workflow_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_WorkflowId)-> Result[None, WorkflowSchedulingError | TransportError]:
        """Resumes a rosa.behavior.WorkflowState.paused or rosa.behavior.WorkflowState.interrupted workflow into
        rosa.behavior.WorkflowState.running.
        
        When the workflow is already rosa.behavior.WorkflowState.paused in memory, the paused skill
        execution is resumed directly through rosa.behavior.SkillLifecycle.on_resume. When the workflow is
        rosa.behavior.WorkflowState.interrupted (not yet restored into memory after a restart), this method
        automatically restores the root skill's state into rosa.behavior.WorkflowState.paused through
        rosa.behavior.SkillLifecycle.on_restore and immediately resumes it through
        rosa.behavior.SkillLifecycle.on_resume.
        If any execution in the workflow tree requires human intervention before resuming (including
        a requirement reported during rosa.behavior.SkillLifecycle.on_restore when resuming from
        rosa.behavior.WorkflowState.interrupted), the workflow remains in rosa.behavior.WorkflowState.paused and
        returns rosa.behavior.WorkflowSchedulingError.resume_intervention_required without invoking
        rosa.behavior.SkillLifecycle.on_resume.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Raises:
            rosa.behavior.WorkflowSchedulingError.workflow_execution_not_found: The workflow has no
                in-flight execution.
            rosa.behavior.WorkflowSchedulingError.operation_not_supported: The workflow or skill does not
                support the operation.
            rosa.behavior.WorkflowSchedulingError.invalid_workflow_execution_state: The workflow is neither
                rosa.behavior.WorkflowState.paused nor rosa.behavior.WorkflowState.interrupted.
            rosa.behavior.WorkflowSchedulingError.skill_not_available: A skill required to restore and
                resume the workflow is not registered or has no available host.
            rosa.behavior.WorkflowSchedulingError.skill_concurrency_conflict: A skill required to restore
                and resume the workflow has reached its cross-version in-flight execution limit.
            rosa.behavior.WorkflowSchedulingError.resume_intervention_required: Human intervention is
                required before resuming; clear it via
                rosa.behavior.WorkflowScheduler.clear_workflow_resume_intervention and call resume again.
        """
        ...
    async def clear_workflow_resume_intervention(self, workflow_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_WorkflowId)-> Result[None, WorkflowSchedulingError | TransportError]:
        """Clears resume intervention requirements across the execution tree of a paused workflow after
        the operator confirms manual intervention has been completed.
        
        Lifting this scheduler gate relies on caller confirmation and does not independently verify
        physical safety. Keeps the workflow in rosa.behavior.WorkflowState.paused; callers subsequently
        invoke rosa.behavior.WorkflowScheduler.resume_workflow to resume execution. Not allowed in
        rosa.behavior.WorkflowState.interrupted (restore the workflow first). Idempotent when no
        intervention is currently required.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Raises:
            rosa.behavior.WorkflowSchedulingError.workflow_execution_not_found: The workflow has no
                in-flight execution.
            rosa.behavior.WorkflowSchedulingError.operation_not_supported: The active skill does not
                support pausing.
            rosa.behavior.WorkflowSchedulingError.invalid_workflow_execution_state: The workflow is not
                rosa.behavior.WorkflowState.paused.
        """
        ...
    async def stop_workflow(self, workflow_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_WorkflowId)-> Result[None, WorkflowSchedulingError | TransportError]:
        """Stops the in-flight execution of a workflow, stops all in-flight descendants, and clears any
        persisted checkpoint.
        
        Root executions started by other actors cannot be stopped through this method. When the
        workflow is rosa.behavior.WorkflowState.interrupted with no active in-memory skill execution, it
        transitions immediately to rosa.behavior.WorkflowState.stopped. Idempotent: returns `ok` when the
        workflow is already rosa.behavior.WorkflowState.stopping or has already reached a terminal state.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Raises:
            rosa.behavior.WorkflowSchedulingError.workflow_execution_not_found: The workflow does not exist
                or has never been started.
        """
        ...
    @property
    def in_flight_workflow_status(self) -> StateView[Optional[WorkflowStatus], TransportError]:
        """Status of the workflow whose execution is currently in flight (including
        rosa.behavior.WorkflowState.paused and rosa.behavior.WorkflowState.interrupted); `none` when there is
        none.
        """
        ...
    def observe_workflow_status(self, workflow_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_WorkflowId)-> StateView[WorkflowStatus, WorkflowObservationError | TransportError]:
        """Observes the status of the latest execution of a workflow.
        
        The view keeps the terminal status after the execution ends. It is unavailable
        before the workflow is first started (or after a restart when the workflow had no persisted
        checkpoint) and completes when the workflow is deleted.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Returns:
            The status view of the workflow.
        """
        ...


class WorkflowObservationError(enum.IntEnum):
    """Errors of rosa.behavior.WorkflowScheduler.observe_workflow_status."""
    workflow_not_found = 0


class StartWorkflowError(enum.IntEnum):
    """Errors of rosa.behavior.WorkflowScheduler.start_workflow."""
    workflow_not_found = 0
    workflow_execution_concurrency_conflict = 1
    skill_not_available = 2
    instruction_validation_failed = 3
    skill_concurrency_conflict = 4


class WorkflowSchedulingError(enum.IntEnum):
    """Errors of controlling the in-flight execution of a workflow."""
    workflow_execution_not_found = 0
    operation_not_supported = 1
    invalid_workflow_execution_state = 2
    skill_not_available = 3
    skill_concurrency_conflict = 4
    resume_intervention_required = 5


@dataclass(frozen=True, kw_only=True)
class WorkflowStatus:
    """Status of the latest execution of a workflow."""
    #: Identifier of the workflow.
    workflow_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_WorkflowId
    #: Current lifecycle state of the workflow execution.
    state: WorkflowState
    #: Status of the currently active skill execution in memory.
    #: 
    #: `none` when the workflow is rosa.behavior.WorkflowState.interrupted (before
    #: rosa.behavior.WorkflowScheduler.restore_workflow or rosa.behavior.WorkflowScheduler.resume_workflow has
    #: restored the execution into memory) or between orchestrated steps.
    active_skill_status: Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f6c6966656379636c65_SkillStatus]
    #: Present when rosa.behavior.WorkflowStatus.state is rosa.behavior.WorkflowState.failed.
    failure: Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f6c6966656379636c65_SkillFailure]
    #: Whether any execution in the workflow's execution tree currently requires human intervention
    #: before resuming.
    resume_intervention_required: _ts2x_builtins.bool


class WorkflowState(enum.IntEnum):
    """All observable lifecycle states of a workflow execution."""
    pending = 0
    running = 1
    pausing = 2
    paused = 3
    restoring = 4
    resuming = 5
    stopping = 6
    interrupted = 7
    succeeded = 8
    failed = 9
    stopped = 10



