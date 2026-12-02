# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar


if TYPE_CHECKING:
    from rosa.behavior.skill_lifecycle import SkillStatus as _ts2x_726f73612e6265686176696f722e736b696c6c5f6c6966656379636c65_SkillStatus
    from rosa.behavior.skill_types import JsonDocument as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument
    from rosa.behavior.skill_types import SkillExecution as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecution
    from rosa.behavior.skill_types import SkillExecutionId as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId
    from rosa.behavior.skill_types import SkillRef as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillRef


from rosa import TransportError, Result, StateView

import enum

class SkillScheduler(Protocol):
    """The robot-wide scheduler through which the system directly starts, restores and controls skills.
    
    The scheduler owns every execution state and is the only creator of executions. Lifecycle
    operations propagate to all descendants:
    - Stopping is recursive across all descendants.
    - Pausing cascades down the execution tree: descendants whose ancestor chain supports pausing
      are requested to pause, and any descendant that does not support pausing (along with its
      subtree) is stopped.
    - Resuming a paused execution resumes only when explicitly requested; child skills are resumed
      by their parent skill as part of its own orchestration.
    - A system failure of an execution recursively stops its in-flight descendants.
    """
    async def start_skill(self, skill_ref: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillRef, instruction: Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument])-> Result[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecution, StartSkillError | TransportError]:
        """Starts a root execution of a skill.
        
        The execution is created as pending with `system` as its starter, a snapshot of the
        instruction and `none` as its checkpoint, and becomes running after
        rosa.behavior.SkillLifecycle.on_start returns. In-flight executions are counted across all versions
        of the same `(packageId, skillId)` against rosa.behavior.SkillMetadata.maximum_instances.
        
        Args:
            skill_ref: The exact skill version to start.
            instruction: The instruction; ignored when the skill declares no instruction schema.
        
        Returns:
            The created root execution.
        
        Raises:
            rosa.behavior.system.StartSkillError.skill_not_available: The skill is not registered or has no
                available host.
            rosa.behavior.system.StartSkillError.instruction_validation_failed: The instruction is missing or
                does not conform to the instruction schema.
            rosa.behavior.system.StartSkillError.skill_concurrency_conflict: The skill has reached its
                cross-version in-flight execution limit.
        """
        ...
    async def restore_skill(self, skill_ref: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillRef, instruction: Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument], checkpoint: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument)-> Result[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecution, RestoreSkillError | TransportError]:
        """Restores a root execution of a skill from a checkpoint into rosa.behavior.SkillState.paused.
        
        The execution is created as pending with `system` as its starter and snapshots of the
        instruction and checkpoint, and becomes rosa.behavior.SkillState.paused after
        rosa.behavior.SkillLifecycle.on_restore returns. Call rosa.behavior.system.SkillScheduler.resume_skill to transition
        the restored execution to rosa.behavior.SkillState.running.
        
        Args:
            skill_ref: The exact skill version to restore.
            instruction: The initial instruction; ignored when the skill declares no instruction schema.
            checkpoint: The checkpoint from which to restore the execution.
        
        Returns:
            The created root execution.
        
        Raises:
            rosa.behavior.system.RestoreSkillError.skill_not_available: The skill is not registered or has no
                available host.
            rosa.behavior.system.RestoreSkillError.restore_not_supported: The skill does not declare
                rosa.behavior.SkillMetadata.supports_restore.
            rosa.behavior.system.RestoreSkillError.instruction_validation_failed: The instruction is missing or
                does not conform to the instruction schema.
            rosa.behavior.system.RestoreSkillError.skill_concurrency_conflict: The skill has reached its
                cross-version in-flight execution limit.
        """
        ...
    async def pause_skill(self, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[None, SkillSchedulingError | TransportError]:
        """Requests an execution and its descendants to pause.
        
        Args:
            execution_id: Identifier of the execution.
        
        Raises:
            rosa.behavior.system.SkillSchedulingError.skill_execution_not_found: The execution is not in flight.
            rosa.behavior.system.SkillSchedulingError.pause_not_supported: The skill does not support pausing.
            rosa.behavior.system.SkillSchedulingError.invalid_skill_execution_state: The execution is not
                running.
        """
        ...
    async def resume_skill(self, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[None, SkillSchedulingError | TransportError]:
        """Requests a paused execution to resume.
        
        Fails with rosa.behavior.system.SkillSchedulingError.resume_intervention_required when this execution or any
        of its in-flight descendants requires human intervention before resuming. Clear the
        requirement first via rosa.behavior.system.SkillScheduler.clear_resume_intervention.
        
        Args:
            execution_id: Identifier of the execution.
        
        Raises:
            rosa.behavior.system.SkillSchedulingError.skill_execution_not_found: The execution is not in flight.
            rosa.behavior.system.SkillSchedulingError.pause_not_supported: The skill does not support pausing.
            rosa.behavior.system.SkillSchedulingError.invalid_skill_execution_state: The execution is not paused.
            rosa.behavior.system.SkillSchedulingError.resume_intervention_required: Human intervention is required
                before resuming this execution tree.
        """
        ...
    async def clear_resume_intervention(self, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[None, SkillSchedulingError | TransportError]:
        """Clears resume intervention requirements across a paused execution and all its in-flight
        descendants after the operator confirms manual intervention has been completed.
        
        Lifting this scheduler gate relies on caller confirmation and does not independently verify
        physical safety. Keeps the execution in rosa.behavior.SkillState.paused; callers subsequently
        invoke rosa.behavior.system.SkillScheduler.resume_skill to resume execution. Idempotent when no
        intervention is currently required.
        
        Args:
            execution_id: Identifier of the paused execution.
        
        Raises:
            rosa.behavior.system.SkillSchedulingError.skill_execution_not_found: The execution is not in flight.
            rosa.behavior.system.SkillSchedulingError.pause_not_supported: The skill does not support pausing.
            rosa.behavior.system.SkillSchedulingError.invalid_skill_execution_state: The execution is not paused.
        """
        ...
    async def stop_skill(self, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[None, SkillSchedulingError | TransportError]:
        """Requests an execution and all its descendants to stop.
        
        Stopping preempts every non-terminal state. Idempotent: returns `ok` when the execution is
        already rosa.behavior.SkillState.stopping or has already reached a terminal state.
        
        Args:
            execution_id: Identifier of the execution.
        
        Raises:
            rosa.behavior.system.SkillSchedulingError.skill_execution_not_found: The execution identifier is
                unknown.
        """
        ...
    async def list_in_flight_skill_executions(self, )-> Result[_ts2x_builtins.list[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecution], TransportError]:
        """Lists all currently in-flight skill executions (including root and descendant executions).
        
        Results are ordered by rosa.behavior.SkillExecution.started_at ascending. Callers can reconstruct the
        execution tree via rosa.behavior.SkillExecution.id and rosa.behavior.SkillExecution.starter.
        
        Returns:
            All in-flight executions.
        """
        ...
    async def get_in_flight_skill_execution(self, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecution], TransportError]:
        """Gets an in-flight execution.
        
        Args:
            execution_id: Identifier of the execution.
        
        Returns:
            The execution, or `none` when it is unknown or has terminated.
        """
        ...
    def observe_skill_status(self, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> StateView[_ts2x_726f73612e6265686176696f722e736b696c6c5f6c6966656379636c65_SkillStatus, SkillObservationError | TransportError]:
        """Observes the status of a skill execution.
        
        Keeps the terminal status after the execution ends.
        
        Args:
            execution_id: Identifier of the execution.
        
        Returns:
            The status view of the execution.
        """
        ...
    async def query_resume_intervention_required(self, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[_ts2x_builtins.bool, SkillObservationError | TransportError]:
        """Queries whether an execution or any of its in-flight descendants currently requires human
        intervention before resuming.
        
        Returns `false` once the execution has terminated.
        
        Args:
            execution_id: Identifier of the execution.
        
        Returns:
            `true` when this execution or any in-flight descendant has an active resume
            intervention requirement; `false` otherwise.
        
        Raises:
            rosa.behavior.system.SkillObservationError.skill_execution_not_found: The execution identifier is
                unknown.
        """
        ...


class SkillObservationError(enum.IntEnum):
    """Errors of observing or querying a skill execution through rosa.behavior.system.SkillScheduler."""
    skill_execution_not_found = 0


class StartSkillError(enum.IntEnum):
    """Errors of rosa.behavior.system.SkillScheduler.start_skill."""
    skill_not_available = 0
    instruction_validation_failed = 1
    skill_concurrency_conflict = 2


class RestoreSkillError(enum.IntEnum):
    """Errors of rosa.behavior.system.SkillScheduler.restore_skill."""
    skill_not_available = 0
    restore_not_supported = 1
    instruction_validation_failed = 2
    skill_concurrency_conflict = 3


class SkillSchedulingError(enum.IntEnum):
    """Errors of controlling an execution through rosa.behavior.system.SkillScheduler."""
    skill_execution_not_found = 0
    skill_execution_already_terminated = 1
    pause_not_supported = 2
    invalid_skill_execution_state = 3
    resume_intervention_required = 4



