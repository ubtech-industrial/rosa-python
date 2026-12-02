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

class SkillExecutionGatewayServicer:
    """Control-plane gateway through which skill host processes report execution state and schedule
    child skills on behalf of rosa.behavior.SkillContext.
    """
    def __init__(self, servant: rosa.behavior.SkillExecutionGateway) -> None:
        self._servant = servant

    async def ClearResumeIntervention(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Clears a previously reported resume intervention requirement for a hosted execution.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has terminated.
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not restoring, pausing, or paused.
            rosa.behavior.SkillReportingError.protocol_violation: The skill does not support pausing.
        """
        try:
            arguments = codec.decode_skill_execution_gateway_clear_resume_intervention_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.clear_resume_intervention(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_execution_gateway_clear_resume_intervention_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ObserveChildStatus(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Observes the status of a direct child execution.
        
        Args:
            session_id: Host session identity.
            parent_execution_id: Current parent execution identity.
            child_execution_id: Direct child execution identity.
        
        Returns:
            A live status view for the direct child.
        """
        try:
            arguments = codec.decode_skill_execution_gateway_observe_child_status_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.observe_child_status(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_skill_execution_gateway_observe_child_status_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

    async def PauseChild(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_execution_gateway_pause_child_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.pause_child(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_execution_gateway_pause_child_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ReportCheckpoint(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Stores the latest opaque checkpoint reported by a hosted skill.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
            checkpoint: Opaque checkpoint document.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has terminated.
            rosa.behavior.SkillReportingError.protocol_violation: The skill does not support restore.
        """
        try:
            arguments = codec.decode_skill_execution_gateway_report_checkpoint_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.report_checkpoint(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_execution_gateway_report_checkpoint_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ReportFailed(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Reports skill-declared failure of an execution.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
            failure: Failure document.
        
        Raises:
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: Descendants are still in flight.
            rosa.behavior.SkillReportingError.protocol_violation: The failure document is invalid.
        """
        try:
            arguments = codec.decode_skill_execution_gateway_report_failed_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.report_failed(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_execution_gateway_report_failed_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ReportPaused(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Reports completion of a pause request.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
        
        Raises:
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not pausing.
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: Descendants have not converged.
        """
        try:
            arguments = codec.decode_skill_execution_gateway_report_paused_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.report_paused(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_execution_gateway_report_paused_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ReportProgress(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Forwards an intermediate progress report from a hosted skill to the scheduler.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
            progress: Progress document.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has terminated.
            rosa.behavior.SkillReportingError.protocol_violation: The report violates skill metadata or schema.
        """
        try:
            arguments = codec.decode_skill_execution_gateway_report_progress_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.report_progress(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_execution_gateway_report_progress_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ReportResumeIntervention(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Marks a hosted execution as requiring human intervention before resuming.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
        
        Raises:
            rosa.behavior.SkillReportingError.skill_execution_already_terminated: The execution has terminated.
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not restoring, pausing, or paused.
            rosa.behavior.SkillReportingError.protocol_violation: The skill does not support pausing.
        """
        try:
            arguments = codec.decode_skill_execution_gateway_report_resume_intervention_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.report_resume_intervention(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_execution_gateway_report_resume_intervention_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ReportStopped(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Reports completion of a stop request.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
        
        Raises:
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution is not stopping.
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: Descendants are still in flight.
        """
        try:
            arguments = codec.decode_skill_execution_gateway_report_stopped_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.report_stopped(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_execution_gateway_report_stopped_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ReportSucceeded(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Reports successful termination of an execution.
        
        Args:
            session_id: Host session identity.
            execution_id: Execution identity.
            result: Optional success result.
        
        Raises:
            rosa.behavior.SkillReportingError.invalid_skill_execution_state: The execution cannot succeed in its current state.
            rosa.behavior.SkillReportingError.in_flight_descendants_remaining: Descendants are still in flight.
        """
        try:
            arguments = codec.decode_skill_execution_gateway_report_succeeded_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.report_succeeded(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_execution_gateway_report_succeeded_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ResumeChild(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_execution_gateway_resume_child_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.resume_child(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_execution_gateway_resume_child_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def StartChild(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_execution_gateway_start_child_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.start_child(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_execution_gateway_start_child_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def StopChild(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Requests a direct child execution and its descendants to stop.
        
        Args:
            session_id: Host session identity.
            parent_execution_id: Current parent execution identity.
            child_execution_id: Direct child execution identity.
        
        Raises:
            rosa.behavior.ChildSkillSchedulingError.child_skill_not_found: The child is not directly owned by the parent.
        """
        try:
            arguments = codec.decode_skill_execution_gateway_stop_child_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.stop_child(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_execution_gateway_stop_child_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

def add_skill_execution_gateway_to_server(servicer: SkillExecutionGatewayServicer, server: grpc.aio.Server) -> None:
    register = cast(Callable[[object, grpc.aio.Server], None], getattr(behavior_pb2_grpc, "add_SkillExecutionGatewayServicer_to_server"))
    register(servicer, server)
