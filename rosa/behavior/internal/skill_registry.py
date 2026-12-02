# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar


if TYPE_CHECKING:
    from rosa.behavior.skill_types import QualifiedSkillMetadata as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_QualifiedSkillMetadata
    from rosa.behavior.skill_types import SkillHostSessionId as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId


from rosa import TransportError, Result

import enum

class SkillRegistry(Protocol):
    """Control-plane registry through which skill host processes provide skills.
    
    Each host process belongs to one skill package and holds one session. Different skills of a
    package may be provided by different hosts, and a skill may be provided by several hosts.
    Implicit transport binding associates the session with the caller's rosa.behavior.internal.skill_host.SkillHost and
    rosa.behavior.internal.skill_execution_gateway.SkillExecutionGateway channels. When a session loses its transport, its skills
    immediately become unavailable for new executions, while executions bound to it survive a
    reconnection grace period and then fail with the system failure reason rosa.behavior.SkillSystemFailureReason.skill_host_unavailable.
    """
    async def register_skills(self, skills: _ts2x_builtins.list[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_QualifiedSkillMetadata])-> Result[_ts2x_builtins.str, RegisterSkillsError | TransportError]:
        """Registers one host and the skills it can execute.
        
        Package identity is supplied explicitly by the caller and must be authenticated by the registry.
        Registration is atomic; when any metadata is rejected no skill
        is registered.
        
        Args:
            skills: Metadata of every skill the host can execute.
        
        Returns:
            Identifier of the opened session.
        
        Raises:
            rosa.behavior.internal.skill_registry.RegisterSkillsError.skills_already_registered: The host process already holds a
                session.
            rosa.behavior.internal.skill_registry.RegisterSkillsError.duplicate_skill_metadata: Two entries share the same skill ID
                and version.
            rosa.behavior.internal.skill_registry.RegisterSkillsError.invalid_skill_schema: A declared schema is not a valid JSON
                schema.
            rosa.behavior.internal.skill_registry.RegisterSkillsError.invalid_maximum_instances: A maximum instance count is zero.
            rosa.behavior.internal.skill_registry.RegisterSkillsError.conflicting_skill_metadata: Another host already registered
                the same skill version with different metadata.
        """
        ...
    async def resume_session(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId)-> Result[_ts2x_builtins.str, ResumeSkillHostSessionError | TransportError]:
        """Rebinds an existing session to a replacement transport capability for the same process.
        
        A successful resume increments the session generation and fences the previous generation of
        that session. Executions bound to the session continue unchanged. A new process instance
        cannot resume the session of a previous one.
        
        Args:
            session_id: Identifier of the session to resume.
        
        Returns:
            Identifier of the resumed session, which stays the same.
        
        Raises:
            rosa.behavior.internal.skill_registry.ResumeSkillHostSessionError.skill_host_session_not_found: The session is unknown or
                its grace period has expired.
            rosa.behavior.internal.skill_registry.ResumeSkillHostSessionError.skill_host_session_already_active: The session is
                still bound to a live transport.
            rosa.behavior.internal.skill_registry.ResumeSkillHostSessionError.invalid_control_plane_epoch: The session belongs to a
                previous control-plane epoch.
        """
        ...
    async def unregister_skills(self, session_id: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillHostSessionId)-> Result[None, UnregisterSkillsError | TransportError]:
        """Unregisters a host and ends its session.
        
        In-flight executions bound to the session fail immediately with the system failure reason
        rosa.behavior.SkillSystemFailureReason.skill_package_unavailable, without a reconnection grace period.
        
        Args:
            session_id: Identifier of the session to end.
        
        Raises:
            rosa.behavior.internal.skill_registry.UnregisterSkillsError.skill_host_session_not_found: The session is unknown.
            rosa.behavior.internal.skill_registry.UnregisterSkillsError.invalid_control_plane_epoch: The session belongs to a
                previous control-plane epoch.
        """
        ...


class RegisterSkillsError(enum.IntEnum):
    """Errors of rosa.behavior.internal.skill_registry.SkillRegistry.register_skills."""
    skills_already_registered = 0
    duplicate_skill_metadata = 1
    invalid_skill_schema = 2
    invalid_maximum_instances = 3
    conflicting_skill_metadata = 4
    invalid_skill_metadata = 5


class ResumeSkillHostSessionError(enum.IntEnum):
    """Errors of rosa.behavior.internal.skill_registry.SkillRegistry.resume_session."""
    skill_host_session_not_found = 0
    skill_host_session_already_active = 1
    invalid_control_plane_epoch = 2


class UnregisterSkillsError(enum.IntEnum):
    """Errors of rosa.behavior.internal.skill_registry.SkillRegistry.unregister_skills."""
    skill_host_session_not_found = 0
    invalid_control_plane_epoch = 1



