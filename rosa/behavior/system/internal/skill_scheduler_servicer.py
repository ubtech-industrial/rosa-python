# ts2x-generated: DO NOT EDIT.
from __future__ import annotations
import builtins as _ts2x_builtins
import grpc
from typing import TYPE_CHECKING, AsyncIterator, Callable, cast
from google.protobuf.message import Message
from rosa.behavior.system.grpc import system_pb2_grpc
from . import system_codec as codec
from rosa import DateTime, Uptime, EventStream, NoIssue, Result, StateView, TransportError

if TYPE_CHECKING:
    import cruzry1.thing_model_sample
    import rosa.behavior
    import rosa.behavior.system
    import rosa.data
    import rosa.geometry
    import rosa.hardware
    import rosa.service

class SkillSchedulerServicer:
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
    def __init__(self, servant: rosa.behavior.system.SkillScheduler) -> None:
        self._servant = servant

    async def ClearResumeIntervention(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_scheduler_clear_resume_intervention_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.clear_resume_intervention(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_scheduler_clear_resume_intervention_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def GetInFlightSkillExecution(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Gets an in-flight execution.
        
        Args:
            execution_id: Identifier of the execution.
        
        Returns:
            The execution, or `none` when it is unknown or has terminated.
        """
        try:
            arguments = codec.decode_skill_scheduler_get_in_flight_skill_execution_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.get_in_flight_skill_execution(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_scheduler_get_in_flight_skill_execution_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ListInFlightSkillExecutions(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Lists all currently in-flight skill executions (including root and descendant executions).
        
        Results are ordered by rosa.behavior.SkillExecution.started_at ascending. Callers can reconstruct the
        execution tree via rosa.behavior.SkillExecution.id and rosa.behavior.SkillExecution.starter.
        
        Returns:
            All in-flight executions.
        """
        try:
            arguments = codec.decode_skill_scheduler_list_in_flight_skill_executions_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.list_in_flight_skill_executions(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_scheduler_list_in_flight_skill_executions_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ObserveSkillStatus(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Observes the status of a skill execution.
        
        Keeps the terminal status after the execution ends.
        
        Args:
            execution_id: Identifier of the execution.
        
        Returns:
            The status view of the execution.
        """
        try:
            arguments = codec.decode_skill_scheduler_observe_skill_status_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.observe_skill_status(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_skill_scheduler_observe_skill_status_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

    async def PauseSkill(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Requests an execution and its descendants to pause.
        
        Args:
            execution_id: Identifier of the execution.
        
        Raises:
            rosa.behavior.system.SkillSchedulingError.skill_execution_not_found: The execution is not in flight.
            rosa.behavior.system.SkillSchedulingError.pause_not_supported: The skill does not support pausing.
            rosa.behavior.system.SkillSchedulingError.invalid_skill_execution_state: The execution is not
                running.
        """
        try:
            arguments = codec.decode_skill_scheduler_pause_skill_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.pause_skill(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_scheduler_pause_skill_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def QueryResumeInterventionRequired(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_scheduler_query_resume_intervention_required_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.query_resume_intervention_required(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_scheduler_query_resume_intervention_required_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def RestoreSkill(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_scheduler_restore_skill_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.restore_skill(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_scheduler_restore_skill_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ResumeSkill(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_scheduler_resume_skill_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.resume_skill(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_scheduler_resume_skill_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def StartSkill(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_scheduler_start_skill_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.start_skill(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_scheduler_start_skill_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def StopSkill(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Requests an execution and all its descendants to stop.
        
        Stopping preempts every non-terminal state. Idempotent: returns `ok` when the execution is
        already rosa.behavior.SkillState.stopping or has already reached a terminal state.
        
        Args:
            execution_id: Identifier of the execution.
        
        Raises:
            rosa.behavior.system.SkillSchedulingError.skill_execution_not_found: The execution identifier is
                unknown.
        """
        try:
            arguments = codec.decode_skill_scheduler_stop_skill_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.stop_skill(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_scheduler_stop_skill_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

def add_skill_scheduler_to_server(servicer: SkillSchedulerServicer, server: grpc.aio.Server) -> None:
    register = cast(Callable[[object, grpc.aio.Server], None], getattr(system_pb2_grpc, "add_SkillSchedulerServicer_to_server"))
    register(servicer, server)
