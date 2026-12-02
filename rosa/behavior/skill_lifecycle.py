# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar


if TYPE_CHECKING:
    from rosa.behavior.skill_types import JsonDocument as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument
    from rosa.behavior.skill_types import SkillExecution as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecution
    from rosa.behavior.skill_types import SkillExecutionId as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId
    from rosa.behavior.skill_types import SkillRef as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillRef


import enum

class SkillLifecycle(Protocol):
    """Lifecycle hooks implemented by a skill and invoked by its host on behalf of the scheduler.
    
    Each skill instance serves exactly one execution. Hooks are synchronous and only accept the
    requested transition; completion and results are reported through rosa.behavior.SkillContext.
    A hook that throws an uncaught exception terminates the execution as failed with the system
    failure reason rosa.behavior.SkillSystemFailureReason.protocol_violation. Skills never modify the scheduler-owned
    rosa.behavior.SkillState directly.
    """
    def on_start(self, instruction: Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument])-> None:
        """Starts the execution.
        
        Invoked when rosa.behavior.SkillExecution.checkpoint is `none`. The execution becomes
        rosa.behavior.SkillState.running after this hook returns.
        
        Args:
            instruction: The validated instruction snapshot, or `none` when the skill declares
                no instruction schema.
        """
        ...
    def on_restore(self, instruction: Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument], checkpoint: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument)-> None:
        """Restores the execution's own in-memory state from a previously reported checkpoint into a
        paused state.
        
        Invoked only for skills that declare rosa.behavior.SkillMetadata.supports_restore when
        rosa.behavior.SkillExecution.checkpoint is present. The execution moves from
        rosa.behavior.SkillState.pending to rosa.behavior.SkillState.paused after this hook returns, and only
        begins active execution when rosa.behavior.SkillLifecycle.on_resume is subsequently invoked.
        Child executions cannot be started or restored during rosa.behavior.SkillLifecycle.on_restore or
        while rosa.behavior.SkillState.paused; any child restoration must be initiated after
        rosa.behavior.SkillLifecycle.on_resume is invoked.
        If human intervention is required before resuming, the skill may call
        rosa.behavior.SkillContext.report_resume_intervention during this hook or while paused.
        
        Args:
            instruction: The validated initial instruction snapshot, or `none` when the skill
                declares no instruction schema.
            checkpoint: The checkpoint snapshot reported by a previous execution.
        """
        ...
    def on_pause(self, )-> _ts2x_builtins.int:
        """Requests the running execution to pause.
        
        Invoked only for skills that declare rosa.behavior.SkillMetadata.supports_pause. The execution
        stays rosa.behavior.SkillState.pausing until the skill calls rosa.behavior.SkillContext.report_paused.
        The effective deadline is the smaller of the returned duration and the system maximum;
        missing it terminates the execution as failed with the system failure reason
        rosa.behavior.SkillSystemFailureReason.pause_timeout.
        If human intervention is required before resuming, the skill should call
        rosa.behavior.SkillContext.report_resume_intervention before rosa.behavior.SkillContext.report_paused.
        
        Returns:
            The time the skill needs to complete pausing.
        """
        ...
    def on_resume(self, )-> None:
        """Resumes the paused execution.
        
        Invoked only for skills that declare rosa.behavior.SkillMetadata.supports_pause. The
        execution moves from rosa.behavior.SkillState.resuming to rosa.behavior.SkillState.running after this
        hook returns.
        """
        ...
    def on_stop(self, )-> _ts2x_builtins.int:
        """Requests the execution to perform a controlled stop.
        
        Stopping preempts every non-terminal state. The execution stays
        rosa.behavior.SkillState.stopping until the skill calls rosa.behavior.SkillContext.report_stopped.
        The effective deadline is the smaller of the returned duration and the system maximum;
        missing it terminates the execution as failed with the system failure reason
        rosa.behavior.SkillSystemFailureReason.stop_timeout.
        
        Returns:
            The time the skill needs to complete stopping.
        """
        ...
    def on_e_stop(self, action: EStopAction)-> None:
        """Notifies the skill of an emergency stop.
        
        The scheduler has already moved the execution to rosa.behavior.SkillState.paused or
        rosa.behavior.SkillState.stopped before invoking this hook, without invoking
        rosa.behavior.SkillLifecycle.on_pause or rosa.behavior.SkillLifecycle.on_stop. The skill must not report
        the transition.
        When `action` is rosa.behavior.EStopAction.paused, the skill may still call
        rosa.behavior.SkillContext.report_resume_intervention if human intervention is required before
        resuming.
        
        Args:
            action: Whether the execution was paused or stopped.
        """
        ...


class EStopAction(enum.IntEnum):
    """Action taken by the scheduler on an execution when an emergency stop occurs."""
    paused = 0
    stopped = 1


class SkillSystemFailureReason(enum.IntEnum):
    """System-level reasons for failing a skill execution."""
    protocol_violation = 0
    pause_timeout = 1
    stop_timeout = 2
    skill_host_unavailable = 3
    skill_package_unavailable = 4


class SkillFailureKind(enum.IntEnum):
    """Discriminant for the mutually exclusive failure payloads."""
    system = 0
    skill = 1


@dataclass(frozen=True, kw_only=True)
class SkillFailure:
    """Failure details of a failed skill execution.
    
    Exactly one of rosa.behavior.SkillFailure.system_reason or rosa.behavior.SkillFailure.skill_failure is
    present (`some`), and the other is `none`.
    """
    #: Present when the execution was terminated by the system.
    kind: SkillFailureKind
    system_reason: Optional[SkillSystemFailureReason]
    #: Present when the execution terminated itself through rosa.behavior.SkillContext.report_failed.
    skill_failure: Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument]


@dataclass(frozen=True, kw_only=True)
class SkillStatus:
    """Observable status of one skill execution."""
    execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId
    #: The exact skill version being executed.
    skill_ref: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillRef
    #: Current lifecycle state of the execution.
    state: SkillState
    #: Latest progress reported by the skill; `none` when nothing has been reported.
    progress: Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument]
    #: Present when the execution entered its current rosa.behavior.SkillState.paused or
    #: rosa.behavior.SkillState.stopped state due to an emergency stop; reset to `none` when a paused
    #: execution is resumed.
    e_stop_action: Optional[EStopAction]
    #: Present when rosa.behavior.SkillStatus.state is rosa.behavior.SkillState.succeeded and a result was reported.
    success_result: Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument]
    #: Present when rosa.behavior.SkillStatus.state is rosa.behavior.SkillState.failed.
    failure: Optional[SkillFailure]
    #: Whether this execution currently requires human intervention before resuming.
    #: 
    #: Always `false` outside rosa.behavior.SkillState.restoring, rosa.behavior.SkillState.pausing,
    #: and rosa.behavior.SkillState.paused.
    resume_intervention_required: _ts2x_builtins.bool


class SkillState(enum.IntEnum):
    """All observable lifecycle states of a skill execution."""
    pending = 0
    restoring = 1
    running = 2
    pausing = 3
    paused = 4
    resuming = 5
    stopping = 6
    succeeded = 7
    failed = 8
    stopped = 9



