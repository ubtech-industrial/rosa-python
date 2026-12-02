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

class SkillContext(Protocol):
    """A scheduler-owned port scoped to the current execution of one skill instance.
    
    Skills report lifecycle completion, progress, checkpoints and results, and orchestrate direct
    child executions, only through this port. Once the execution has terminated every operation
    returns `SkillExecutionAlreadyTerminated`. A report that violates the skill metadata or
    lifecycle protocol returns rosa.behavior.SkillReportingError and terminates the execution as failed
    with rosa.behavior.SkillSystemFailureReason.protocol_violation.
    """
    @property
    def execution(self) -> _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecution:
        """Immutable snapshot of the execution served by this context."""
        ...
    async def report_progress(self, progress: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument)-> Result[None, SkillReportingError | TransportError]:
        """Reports intermediate progress of the execution.
        
        Allowed while the execution is starting (rosa.behavior.SkillState.pending during
        rosa.behavior.SkillLifecycle.on_start), rosa.behavior.SkillState.running or rosa.behavior.SkillState.resuming.
        The skill must declare rosa.behavior.SkillMetadata.progress_schema and the progress must conform to
        it.
        
        Args:
            progress: The progress document.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has
                terminated.
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is paused,
                pausing, stopping or restoring.
            rosa.behavior.SkillReportingError.protocol_violation: The skill declares no progress schema
                or the document does not conform to it.
            rosa.behavior.SkillReportingError.internal_system_error: The scheduler failed to record the
                report.
        """
        ...
    async def report_checkpoint(self, checkpoint: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument)-> Result[None, SkillReportingError | TransportError]:
        """Reports a checkpoint of the execution for later restoration through
        rosa.behavior.SkillLifecycle.on_restore.
        
        Allowed while the execution is starting (rosa.behavior.SkillState.pending during
        rosa.behavior.SkillLifecycle.on_start), rosa.behavior.SkillState.running, rosa.behavior.SkillState.pausing or
        rosa.behavior.SkillState.resuming. The skill must declare rosa.behavior.SkillMetadata.supports_restore.
        Each report overwrites the previous checkpoint of this execution. The checkpoint document is
        opaque to the scheduler and consumed only by rosa.behavior.SkillLifecycle.on_restore of the same
        rosa.behavior.SkillRef. When the execution is orchestrated by a workflow, the workflow scheduler
        persists the latest checkpoint across restarts.
        
        Args:
            checkpoint: The checkpoint document produced by the skill.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has
                terminated.
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is paused,
                stopping or restoring.
            rosa.behavior.SkillReportingError.protocol_violation: The skill does not declare
                rosa.behavior.SkillMetadata.supports_restore.
            rosa.behavior.SkillReportingError.internal_system_error: The scheduler failed to record the
                report.
        """
        ...
    async def report_paused(self, )-> Result[None, SkillReportingError | TransportError]:
        """Reports that pausing requested through rosa.behavior.SkillLifecycle.on_pause has completed.
        
        The execution must be rosa.behavior.SkillState.pausing and all its descendants must already be
        rosa.behavior.SkillState.paused or in a terminal state. The execution moves from
        rosa.behavior.SkillState.pausing to rosa.behavior.SkillState.paused.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has
                terminated.
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not
                rosa.behavior.SkillState.pausing.
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: One or more descendants are
                still actively running, pausing, resuming or stopping.
            rosa.behavior.SkillReportingError.internal_system_error: The scheduler failed to record the
                report.
        """
        ...
    async def report_resume_intervention(self, )-> Result[None, SkillReportingError | TransportError]:
        """Marks this execution as requiring human intervention before resuming.
        
        Allowed while the execution is rosa.behavior.SkillState.restoring (during
        rosa.behavior.SkillLifecycle.on_restore), rosa.behavior.SkillState.pausing, or rosa.behavior.SkillState.paused
        (including during rosa.behavior.SkillLifecycle.on_e_stop with rosa.behavior.EStopAction.paused).
        Idempotent: repeated calls keep the requirement active. When calling during
        rosa.behavior.SkillState.pausing, await this report before calling rosa.behavior.SkillContext.report_paused.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has
                terminated.
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not restoring,
                pausing, or paused.
            rosa.behavior.SkillReportingError.protocol_violation: The skill does not declare
                rosa.behavior.SkillMetadata.supports_pause.
            rosa.behavior.SkillReportingError.internal_system_error: The scheduler failed to record the
                report.
        """
        ...
    async def clear_resume_intervention(self, )-> Result[None, SkillReportingError | TransportError]:
        """Clears the resume intervention requirement previously reported by this execution.
        
        Allowed while the execution is rosa.behavior.SkillState.restoring, rosa.behavior.SkillState.pausing, or
        rosa.behavior.SkillState.paused. Idempotent: returns `ok` when no requirement is active.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has
                terminated.
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not restoring,
                pausing, or paused.
            rosa.behavior.SkillReportingError.protocol_violation: The skill does not declare
                rosa.behavior.SkillMetadata.supports_pause.
            rosa.behavior.SkillReportingError.internal_system_error: The scheduler failed to clear the
                report.
        """
        ...
    async def report_succeeded(self, result: Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument])-> Result[None, SkillReportingError | TransportError]:
        """Terminates the execution as succeeded.
        
        The execution must have no in-flight descendants. The result must be `none` when the skill
        declares no rosa.behavior.SkillMetadata.success_result_schema, and must conform to it otherwise.
        
        Args:
            result: The success result.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has
                terminated.
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is paused or
                restoring.
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: The execution still has
                in-flight descendants (including paused descendants).
            rosa.behavior.SkillReportingError.protocol_violation: The result violates
                rosa.behavior.SkillMetadata.success_result_schema.
            rosa.behavior.SkillReportingError.internal_system_error: The scheduler failed to record the
                report.
        """
        ...
    async def report_failed(self, failure: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument)-> Result[None, SkillReportingError | TransportError]:
        """Terminates the execution as failed with a skill-declared failure.
        
        The execution must have no in-flight descendants. The failure must conform to
        rosa.behavior.SkillMetadata.failure_result_schema, or to the fixed failure structure when none is
        declared.
        
        Args:
            failure: The failure result.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has
                terminated.
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: The execution still has
                in-flight descendants (including paused descendants).
            rosa.behavior.SkillReportingError.protocol_violation: The failure document violates
                rosa.behavior.SkillMetadata.failure_result_schema.
            rosa.behavior.SkillReportingError.internal_system_error: The scheduler failed to record the
                report.
        """
        ...
    async def report_stopped(self, )-> Result[None, SkillReportingError | TransportError]:
        """Reports that stopping requested through rosa.behavior.SkillLifecycle.on_stop has completed.
        
        The execution must be rosa.behavior.SkillState.stopping and have no in-flight descendants. The
        execution terminates as rosa.behavior.SkillState.stopped. A report arriving after the stop deadline
        does not change the terminal state.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has
                terminated.
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not
                rosa.behavior.SkillState.stopping.
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: The execution still has
                in-flight descendants.
            rosa.behavior.SkillReportingError.internal_system_error: The scheduler failed to record the
                report.
        """
        ...
    async def start_child(self, skill_ref: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillRef, instruction: Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument])-> Result[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecution, StartChildSkillError | TransportError]:
        """Starts a direct child execution of this execution.
        
        The scheduler sets the parent relationship; the skill cannot specify or alter it. Allowed
        only while this execution is starting (rosa.behavior.SkillState.pending during
        rosa.behavior.SkillLifecycle.on_start), rosa.behavior.SkillState.running or rosa.behavior.SkillState.resuming.
        
        Args:
            skill_ref: The exact skill version to start.
            instruction: The instruction for the child execution.
        
        Returns:
            The created child execution.
        
        Raises:
            rosa.behavior.StartChildSkillError.skill_execution_already_terminated: This execution has
                terminated.
            rosa.behavior.StartChildSkillError.invalid_parent_skill_execution_state: This execution is
                restoring, paused, pausing or stopping.
            rosa.behavior.StartChildSkillError.skill_call_cycle_detected: The skill, in any version,
                already appears in the call chain of this execution.
            rosa.behavior.StartChildSkillError.skill_not_available: The skill is not registered or has
                no available host.
            rosa.behavior.StartChildSkillError.instruction_validation_failed: The instruction is missing
                or does not conform to the instruction schema.
            rosa.behavior.StartChildSkillError.skill_concurrency_conflict: The skill has reached its
                cross-version in-flight execution limit.
        """
        ...
    async def pause_child(self, child_execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[None, ChildSkillSchedulingError | TransportError]:
        """Requests a direct child execution to pause.
        
        Allowed while this execution is starting (rosa.behavior.SkillState.pending during
        rosa.behavior.SkillLifecycle.on_start), rosa.behavior.SkillState.running, rosa.behavior.SkillState.resuming or
        rosa.behavior.SkillState.pausing.
        
        Args:
            child_execution_id: Identifier of a direct child execution.
        
        Raises:
            rosa.behavior.ChildSkillSchedulingError.skill_execution_already_terminated: This execution has
                terminated.
            rosa.behavior.ChildSkillSchedulingError.invalid_parent_skill_execution_state: This execution is
                restoring, paused or stopping.
            rosa.behavior.ChildSkillSchedulingError.child_skill_not_found: The target is not a direct child
                of this execution.
            rosa.behavior.ChildSkillSchedulingError.child_skill_execution_already_terminated: The child
                execution has terminated.
            rosa.behavior.ChildSkillSchedulingError.pause_not_supported: The child skill does not support
                pausing.
            rosa.behavior.ChildSkillSchedulingError.invalid_child_skill_execution_state: The child execution
                is not rosa.behavior.SkillState.running.
        """
        ...
    async def resume_child(self, child_execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[None, ChildSkillSchedulingError | TransportError]:
        """Requests a paused direct child execution to resume.
        
        Allowed while this execution is starting (rosa.behavior.SkillState.pending during
        rosa.behavior.SkillLifecycle.on_start), rosa.behavior.SkillState.running or rosa.behavior.SkillState.resuming.
        Not blocked by a child's resume intervention requirement; resuming the child clears its
        active resume intervention requirement.
        
        Args:
            child_execution_id: Identifier of a direct child execution.
        
        Raises:
            rosa.behavior.ChildSkillSchedulingError.skill_execution_already_terminated: This execution has
                terminated.
            rosa.behavior.ChildSkillSchedulingError.invalid_parent_skill_execution_state: This execution is
                restoring, paused, pausing or stopping.
            rosa.behavior.ChildSkillSchedulingError.child_skill_not_found: The target is not a direct child
                of this execution.
            rosa.behavior.ChildSkillSchedulingError.child_skill_execution_already_terminated: The child
                execution has terminated.
            rosa.behavior.ChildSkillSchedulingError.pause_not_supported: The child skill does not support
                pausing.
            rosa.behavior.ChildSkillSchedulingError.invalid_child_skill_execution_state: The child execution
                is not rosa.behavior.SkillState.paused.
        """
        ...
    async def stop_child(self, child_execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[None, ChildSkillSchedulingError | TransportError]:
        """Requests a direct child execution and all its descendants to stop.
        
        Allowed while this execution is starting (rosa.behavior.SkillState.pending during
        rosa.behavior.SkillLifecycle.on_start), rosa.behavior.SkillState.running, rosa.behavior.SkillState.resuming,
        rosa.behavior.SkillState.pausing or rosa.behavior.SkillState.stopping. Idempotent: returns `ok` when the
        direct child is already rosa.behavior.SkillState.stopping or has already reached a terminal state.
        
        Args:
            child_execution_id: Identifier of a direct child execution.
        
        Raises:
            rosa.behavior.ChildSkillSchedulingError.skill_execution_already_terminated: This execution has
                terminated.
            rosa.behavior.ChildSkillSchedulingError.invalid_parent_skill_execution_state: This execution is
                restoring or paused.
            rosa.behavior.ChildSkillSchedulingError.child_skill_not_found: The target is not a direct child
                of this execution.
        """
        ...
    def observe_child_status(self, child_execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> StateView[_ts2x_726f73612e6265686176696f722e736b696c6c5f6c6966656379636c65_SkillStatus, ChildSkillObservationError | TransportError]:
        ...


class SkillReportingError(enum.IntEnum):
    """Errors of reports made through rosa.behavior.SkillContext."""
    skill_execution_already_terminated = 0
    invalid_skill_execution_state = 1
    in_flight_descendants_remaining = 2
    protocol_violation = 3
    internal_system_error = 4


class StartChildSkillError(enum.IntEnum):
    """Errors of rosa.behavior.SkillContext.start_child."""
    skill_execution_already_terminated = 0
    invalid_parent_skill_execution_state = 1
    skill_call_cycle_detected = 2
    skill_not_available = 3
    instruction_validation_failed = 4
    skill_concurrency_conflict = 5


class ChildSkillSchedulingError(enum.IntEnum):
    """Errors of controlling a direct child execution through rosa.behavior.SkillContext."""
    skill_execution_already_terminated = 0
    invalid_parent_skill_execution_state = 1
    child_skill_not_found = 2
    child_skill_execution_already_terminated = 3
    pause_not_supported = 4
    invalid_child_skill_execution_state = 5


class ChildSkillObservationError(enum.IntEnum):
    """Errors of rosa.behavior.SkillContext.observe_child_status."""
    child_skill_execution_not_found = 0



