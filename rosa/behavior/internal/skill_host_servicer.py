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

class SkillHostServicer:
    """Lifecycle commands sent by the control plane to a skill host process.
    
    The host invokes the matching rosa.behavior.SkillLifecycle hook of the local skill instance and
    returns once the hook returns. Completion of pausing and stopping is reported separately
    through rosa.behavior.internal.skill_execution_gateway.SkillExecutionGateway. An execution stays bound to the host it was assigned to
    and is never migrated.
    """
    def __init__(self, servant: rosa.behavior.SkillHost) -> None:
        self._servant = servant

    async def NotifyEStop(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_host_notify_e_stop_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.notify_e_stop(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_host_notify_e_stop_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def PauseExecution(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_host_pause_execution_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.pause_execution(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_host_pause_execution_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def RestoreExecution(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_host_restore_execution_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.restore_execution(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_host_restore_execution_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ResumeExecution(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_host_resume_execution_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.resume_execution(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_host_resume_execution_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def StartExecution(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_host_start_execution_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.start_execution(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_host_start_execution_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def StopExecution(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_host_stop_execution_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.stop_execution(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_host_stop_execution_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

def add_skill_host_to_server(servicer: SkillHostServicer, server: grpc.aio.Server) -> None:
    register = cast(Callable[[object, grpc.aio.Server], None], getattr(behavior_pb2_grpc, "add_SkillHostServicer_to_server"))
    register(servicer, server)
