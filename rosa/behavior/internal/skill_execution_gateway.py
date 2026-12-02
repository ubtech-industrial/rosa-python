# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar


if TYPE_CHECKING:
    from rosa.behavior.internal.skill_host import SkillHost as _ts2x_726f73612e6265686176696f722e696e7465726e616c2e736b696c6c5f686f7374_SkillHost
    from rosa.behavior.internal.skill_host import SkillHostSessionError as _ts2x_726f73612e6265686176696f722e696e7465726e616c2e736b696c6c5f686f7374_SkillHostSessionError
    from rosa.behavior.skill_context import ChildSkillObservationError as _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_ChildSkillObservationError
    from rosa.behavior.skill_context import ChildSkillSchedulingError as _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_ChildSkillSchedulingError
    from rosa.behavior.skill_context import SkillReportingError as _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_SkillReportingError
    from rosa.behavior.skill_context import StartChildSkillError as _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_StartChildSkillError
    from rosa.behavior.skill_lifecycle import SkillStatus as _ts2x_726f73612e6265686176696f722e736b696c6c5f6c6966656379636c65_SkillStatus
    from rosa.behavior.skill_types import JsonDocument as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument
    from rosa.behavior.skill_types import SkillExecution as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecution
    from rosa.behavior.skill_types import SkillExecutionId as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId
    from rosa.behavior.skill_types import SkillHostSessionId as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId
    from rosa.behavior.skill_types import SkillRef as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillRef


from rosa import TransportError, Result, StateView

import enum

class SkillExecutionGateway(Protocol):
    """Control-plane gateway through which skill host processes report execution state and schedule
    child skills on behalf of rosa.behavior.SkillContext.
    """
    async def report_progress(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId, progress: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument)-> Result[None, _ts2x_726f73612e6265686176696f722e696e7465726e616c2e736b696c6c5f686f7374_SkillHostSessionError | _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_SkillReportingError | TransportError]:
        """Forwards an intermediate progress report from a hosted skill to the scheduler.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
            progress: Progress document.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has terminated.
            rosa.behavior.SkillReportingError.protocol_violation: The report violates skill metadata or schema.
        """
        ...
    async def report_checkpoint(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId, checkpoint: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument)-> Result[None, _ts2x_726f73612e6265686176696f722e696e7465726e616c2e736b696c6c5f686f7374_SkillHostSessionError | _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_SkillReportingError | TransportError]:
        """Stores the latest opaque checkpoint reported by a hosted skill.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
            checkpoint: Opaque checkpoint document.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has terminated.
            rosa.behavior.SkillReportingError.protocol_violation: The skill does not support restore.
        """
        ...
    async def report_paused(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[None, _ts2x_726f73612e6265686176696f722e696e7465726e616c2e736b696c6c5f686f7374_SkillHostSessionError | _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_SkillReportingError | TransportError]:
        """Reports completion of a pause request.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
        
        Raises:
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not pausing.
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: Descendants have not converged.
        """
        ...
    async def report_resume_intervention(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[None, _ts2x_726f73612e6265686176696f722e696e7465726e616c2e736b696c6c5f686f7374_SkillHostSessionError | _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_SkillReportingError | TransportError]:
        """Marks a hosted execution as requiring human intervention before resuming.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has terminated.
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not restoring, pausing, or paused.
            rosa.behavior.SkillReportingError.protocol_violation: The skill does not support pausing.
        """
        ...
    async def clear_resume_intervention(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[None, _ts2x_726f73612e6265686176696f722e696e7465726e616c2e736b696c6c5f686f7374_SkillHostSessionError | _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_SkillReportingError | TransportError]:
        """Clears a previously reported resume intervention requirement for a hosted execution.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has terminated.
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not restoring, pausing, or paused.
            rosa.behavior.SkillReportingError.protocol_violation: The skill does not support pausing.
        """
        ...
    async def report_succeeded(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId, result: Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument])-> Result[None, _ts2x_726f73612e6265686176696f722e696e7465726e616c2e736b696c6c5f686f7374_SkillHostSessionError | _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_SkillReportingError | TransportError]:
        """Reports successful termination of an execution.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
            result: Optional success result.
        
        Raises:
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution cannot succeed in its current state.
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: Descendants are still in flight.
        """
        ...
    async def report_failed(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId, failure: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument)-> Result[None, _ts2x_726f73612e6265686176696f722e696e7465726e616c2e736b696c6c5f686f7374_SkillHostSessionError | _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_SkillReportingError | TransportError]:
        """Reports skill-declared failure of an execution.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
            failure: Failure document.
        
        Raises:
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: Descendants are still in flight.
            rosa.behavior.SkillReportingError.protocol_violation: The failure document is invalid.
        """
        ...
    async def report_stopped(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[None, _ts2x_726f73612e6265686176696f722e696e7465726e616c2e736b696c6c5f686f7374_SkillHostSessionError | _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_SkillReportingError | TransportError]:
        """Reports completion of a stop request.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
        
        Raises:
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not stopping.
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: Descendants are still in flight.
        """
        ...
    async def start_child(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, parent_execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId, skill_ref: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillRef, instruction: Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_JsonDocument])-> Result[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecution, _ts2x_726f73612e6265686176696f722e696e7465726e616c2e736b696c6c5f686f7374_SkillHostSessionError | _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_StartChildSkillError | TransportError]:
        """Starts a direct child execution on behalf of the current skill context.
        
        The gateway derives and enforces the parent relationship from `parentExecutionId`.
        The child is created only after skill availability, call-cycle and instruction checks pass.
        
        Args:
            session_id: Host session identity.
            parent_execution_id: Current parent execution identity.
            skill_ref: Exact child skill version to start.
            instruction: Validated child instruction, or `none` when no instruction is needed.
        
        Returns:
            The created child execution.
        
        Raises:
            rosa.behavior.StartChildSkillError.skill_execution_already_terminated: The parent has terminated.
            rosa.behavior.StartChildSkillError.invalid_parent_skill_execution_state: The parent cannot start children in its current state.
            rosa.behavior.StartChildSkillError.skill_call_cycle_detected: The child would create a call cycle.
            rosa.behavior.StartChildSkillError.skill_not_available: The child skill has no available host.
            rosa.behavior.StartChildSkillError.instruction_validation_failed: The instruction is invalid.
            rosa.behavior.StartChildSkillError.skill_concurrency_conflict: The child skill limit is reached.
        """
        ...
    async def pause_child(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, parent_execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId, child_execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[None, _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_ChildSkillSchedulingError | _ts2x_726f73612e6265686176696f722e696e7465726e616c2e736b696c6c5f686f7374_SkillHostSessionError | TransportError]:
        """Requests a direct child execution to pause.
        
        Args:
            session_id: Host session identity.
            parent_execution_id: Current parent execution identity.
            child_execution_id: Direct child execution identity.
        
        Raises:
            rosa.behavior.ChildSkillSchedulingError.child_skill_not_found: The child is not directly owned by the parent.
            rosa.behavior.ChildSkillSchedulingError.pause_not_supported: The child does not support pausing.
            rosa.behavior.ChildSkillSchedulingError.invalid_child_skill_execution_state: The child is not running.
        """
        ...
    async def resume_child(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, parent_execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId, child_execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[None, _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_ChildSkillSchedulingError | _ts2x_726f73612e6265686176696f722e696e7465726e616c2e736b696c6c5f686f7374_SkillHostSessionError | TransportError]:
        """Resumes a direct child execution that is paused.
        
        Args:
            session_id: Host session identity.
            parent_execution_id: Current parent execution identity.
            child_execution_id: Direct child execution identity.
        
        Raises:
            rosa.behavior.ChildSkillSchedulingError.child_skill_not_found: The child is not directly owned by the parent.
            rosa.behavior.ChildSkillSchedulingError.pause_not_supported: The child does not support pausing.
            rosa.behavior.ChildSkillSchedulingError.invalid_child_skill_execution_state: The child is not paused.
        """
        ...
    async def stop_child(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, parent_execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId, child_execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[None, _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_ChildSkillSchedulingError | _ts2x_726f73612e6265686176696f722e696e7465726e616c2e736b696c6c5f686f7374_SkillHostSessionError | TransportError]:
        """Requests a direct child execution and its descendants to stop.
        
        Args:
            session_id: Host session identity.
            parent_execution_id: Current parent execution identity.
            child_execution_id: Direct child execution identity.
        
        Raises:
            rosa.behavior.ChildSkillSchedulingError.child_skill_not_found: The child is not directly owned by the parent.
        """
        ...
    def observe_child_status(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, parent_execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId, child_execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> StateView[_ts2x_726f73612e6265686176696f722e736b696c6c5f6c6966656379636c65_SkillStatus, _ts2x_726f73612e6265686176696f722e736b696c6c5f636f6e74657874_ChildSkillObservationError | _ts2x_726f73612e6265686176696f722e696e7465726e616c2e736b696c6c5f686f7374_SkillHostSessionError | TransportError]:
        """Observes the status of a direct child execution.
        
        Args:
            session_id: Host session identity.
            parent_execution_id: Current parent execution identity.
            child_execution_id: Direct child execution identity.
        
        Returns:
            A live status view for the direct child.
        """
        ...



