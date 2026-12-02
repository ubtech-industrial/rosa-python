# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar


if TYPE_CHECKING:
    from rosa.behavior.skill_lifecycle import EStopAction as _ts2x_726f73612e6265686176696f722e736b696c6c5f6c6966656379636c65_EStopAction
    from rosa.behavior.skill_types import SkillExecution as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecution
    from rosa.behavior.skill_types import SkillExecutionId as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId
    from rosa.behavior.skill_types import SkillHostSessionId as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId


from rosa import TransportError, Result

import enum

class SkillHost(Protocol):
    """Lifecycle commands sent by the control plane to a skill host process.
    
    The host invokes the matching rosa.behavior.SkillLifecycle hook of the local skill instance and
    returns once the hook returns. Completion of pausing and stopping is reported separately
    through rosa.behavior.internal.skill_execution_gateway.SkillExecutionGateway. An execution stays bound to the host it was assigned to
    and is never migrated.
    """
    async def start_execution(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, execution: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecution)-> Result[None, SkillHostSessionError | StartSkillExecutionError | TransportError]:
        """Starts a pending execution by invoking rosa.behavior.SkillLifecycle.on_start.
        
        Args:
            session_id: Identifier of the host session the command targets.
            execution: The execution created by the scheduler.
        
        Raises:
            rosa.behavior.internal.skill_host.SkillHostSessionError: The session is not valid for the command.
            rosa.behavior.internal.skill_host.StartSkillExecutionError.skill_not_hosted: The host does not provide the skill.
            rosa.behavior.internal.skill_host.StartSkillExecutionError.skill_execution_already_exists: The execution has
                already been started on this host; the hook is not invoked again.
            rosa.behavior.internal.skill_host.StartSkillExecutionError.skill_execution_start_failed: The start hook threw.
        """
        ...
    async def restore_execution(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, execution: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecution)-> Result[None, RestoreSkillExecutionError | SkillHostSessionError | TransportError]:
        """Restores a pending execution into rosa.behavior.SkillState.paused by invoking
        rosa.behavior.SkillLifecycle.on_restore.
        
        Args:
            session_id: Identifier of the host session the command targets.
            execution: The execution created by the scheduler with a checkpoint.
        
        Raises:
            rosa.behavior.internal.skill_host.SkillHostSessionError: The session is not valid for the command.
            rosa.behavior.internal.skill_host.RestoreSkillExecutionError.skill_not_hosted: The host does not provide the skill.
            rosa.behavior.internal.skill_host.RestoreSkillExecutionError.skill_execution_already_exists: The execution has
                already been started or restored on this host; the hook is not invoked again.
            rosa.behavior.internal.skill_host.RestoreSkillExecutionError.skill_execution_restore_failed: The restore hook threw.
        """
        ...
    async def pause_execution(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[_ts2x_builtins.int, ControlSkillExecutionError | SkillHostSessionError | TransportError]:
        """Requests an execution to pause by invoking rosa.behavior.SkillLifecycle.on_pause.
        
        Args:
            session_id: Identifier of the host session the command targets.
            execution_id: Identifier of the execution.
        
        Returns:
            The time the skill needs to complete pausing.
        
        Raises:
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_not_found: The execution is not
                running on this host.
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.invalid_skill_execution_state: The execution is not
                running.
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_control_failed: The pause hook threw.
            rosa.behavior.internal.skill_host.SkillHostSessionError: The session is not valid for the command.
        """
        ...
    async def resume_execution(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[None, ControlSkillExecutionError | SkillHostSessionError | TransportError]:
        """Resumes a paused execution by invoking rosa.behavior.SkillLifecycle.on_resume.
        
        Args:
            session_id: Identifier of the host session the command targets.
            execution_id: Identifier of the execution.
        
        Raises:
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_not_found: The execution is not
                running on this host.
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.invalid_skill_execution_state: The execution is not
                paused.
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_control_failed: The resume hook threw.
            rosa.behavior.internal.skill_host.SkillHostSessionError: The session is not valid for the command.
        """
        ...
    async def stop_execution(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId)-> Result[_ts2x_builtins.int, ControlSkillExecutionError | SkillHostSessionError | TransportError]:
        """Requests an execution to stop by invoking rosa.behavior.SkillLifecycle.on_stop.
        
        Idempotent: when the execution is already rosa.behavior.SkillState.stopping on this host, returns
        the remaining stop deadline without invoking rosa.behavior.SkillLifecycle.on_stop again.
        
        Args:
            session_id: Identifier of the host session the command targets.
            execution_id: Identifier of the execution.
        
        Returns:
            The time the skill needs to complete stopping.
        
        Raises:
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_not_found: The execution is not
                active on this host.
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_control_failed: The stop hook threw.
            rosa.behavior.internal.skill_host.SkillHostSessionError: The session is not valid for the command.
        """
        ...
    async def notify_e_stop(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId, execution_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillExecutionId, action: _ts2x_726f73612e6265686176696f722e736b696c6c5f6c6966656379636c65_EStopAction)-> Result[None, ControlSkillExecutionError | SkillHostSessionError | TransportError]:
        """Notifies an execution of an emergency stop by invoking rosa.behavior.SkillLifecycle.on_e_stop.
        
        Args:
            session_id: Identifier of the host session the command targets.
            execution_id: Identifier of the execution.
            action: Whether the scheduler paused or stopped the execution.
        
        Raises:
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_not_found: The execution is not
                present on this host.
            rosa.behavior.internal.skill_host.ControlSkillExecutionError.skill_execution_control_failed: The E-Stop hook threw.
            rosa.behavior.internal.skill_host.SkillHostSessionError: The session is not valid for the command.
        """
        ...


class SkillHostSessionError(enum.IntEnum):
    """Errors of validating the host session that a message targets or comes from."""
    skill_host_session_not_found = 0
    stale_skill_host_session = 1
    invalid_control_plane_epoch = 2


class StartSkillExecutionError(enum.IntEnum):
    """Errors of rosa.behavior.internal.skill_host.SkillHost.start_execution."""
    skill_not_hosted = 0
    skill_execution_already_exists = 1
    skill_execution_start_failed = 2


class RestoreSkillExecutionError(enum.IntEnum):
    """Errors of rosa.behavior.internal.skill_host.SkillHost.restore_execution."""
    skill_not_hosted = 0
    skill_execution_already_exists = 1
    skill_execution_restore_failed = 2


class ControlSkillExecutionError(enum.IntEnum):
    """Errors of controlling an execution through rosa.behavior.internal.skill_host.SkillHost."""
    skill_execution_not_found = 0
    invalid_skill_execution_state = 1
    skill_execution_control_failed = 2



