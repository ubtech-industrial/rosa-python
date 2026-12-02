# ts2x-generated: DO NOT EDIT.
from __future__ import annotations
import builtins as _ts2x_builtins
import grpc
from typing import TYPE_CHECKING, AsyncIterator, Callable, cast
from google.protobuf.message import Message
from rosa.behavior.grpc import behavior_pb2_grpc
from . import behavior_codec as codec
from rosa import DateTime, Uptime, EventStream, NoIssue, Result, StateView, TransportError

if TYPE_CHECKING:
    import cruzry1.thing_model_sample
    import rosa.behavior
    import rosa.behavior.system
    import rosa.data
    import rosa.geometry
    import rosa.hardware
    import rosa.service

class SkillRegistryServicer:
    """Control-plane registry through which skill host processes provide skills.
    
    Each host process belongs to one skill package and holds one session. Different skills of a
    package may be provided by different hosts, and a skill may be provided by several hosts.
    Implicit transport binding associates the session with the caller's rosa.behavior.internal.skill_host.SkillHost and
    rosa.behavior.internal.skill_execution_gateway.SkillExecutionGateway channels. When a session loses its transport, its skills
    immediately become unavailable for new executions, while executions bound to it survive a
    reconnection grace period and then fail with the system failure reason rosa.behavior.SkillSystemFailureReason.skill_host_unavailable.
    """
    def __init__(self, servant: rosa.behavior.SkillRegistry) -> None:
        self._servant = servant

    async def RegisterSkills(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_registry_register_skills_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.register_skills(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_registry_register_skills_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ResumeSession(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_registry_resume_session_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.resume_session(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_registry_resume_session_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def UnregisterSkills(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_registry_unregister_skills_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.unregister_skills(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_registry_unregister_skills_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

def add_skill_registry_to_server(servicer: SkillRegistryServicer, server: grpc.aio.Server) -> None:
    register = cast(Callable[[object, grpc.aio.Server], None], getattr(behavior_pb2_grpc, "add_SkillRegistryServicer_to_server"))
    register(servicer, server)
