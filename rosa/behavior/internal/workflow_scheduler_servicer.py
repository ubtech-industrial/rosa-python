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

class WorkflowSchedulerServicer:
    """Executes workflows on behalf of users and persists workflow checkpoints across restarts.
    
    Starting a workflow initiates execution from an immutable snapshot of its rosa.behavior.WorkflowSpec.
    At most one workflow execution is in flight on the robot at a time; a
    rosa.behavior.WorkflowState.paused or rosa.behavior.WorkflowState.interrupted execution is still in flight.
    Lifecycle operations propagate to all descendants.
    
    While a workflow is executing, the latest checkpoint reported by its active root skill execution
    through rosa.behavior.SkillContext.report_checkpoint is persisted by the workflow scheduler. When the
    control plane or robot restarts:
    - An in-flight workflow with a persisted checkpoint survives the restart as
      rosa.behavior.WorkflowState.interrupted (no active in-memory skill execution yet). It can be
      restored into rosa.behavior.WorkflowState.paused via rosa.behavior.WorkflowScheduler.restore_workflow, or
      restored and resumed in one step via rosa.behavior.WorkflowScheduler.resume_workflow.
    - An in-flight workflow without a persisted checkpoint retains no state across the restart and
      returns to its initial unstarted state.
    
    Any persisted checkpoint is cleared when the workflow reaches a terminal state
    (rosa.behavior.WorkflowState.succeeded, rosa.behavior.WorkflowState.failed or
    rosa.behavior.WorkflowState.stopped).
    """
    def __init__(self, servant: rosa.behavior.WorkflowScheduler) -> None:
        self._servant = servant

    async def ClearWorkflowResumeIntervention(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Clears resume intervention requirements across the execution tree of a paused workflow after
        the operator confirms manual intervention has been completed.
        
        Lifting this scheduler gate relies on caller confirmation and does not independently verify
        physical safety. Keeps the workflow in rosa.behavior.WorkflowState.paused; callers subsequently
        invoke rosa.behavior.WorkflowScheduler.resume_workflow to resume execution. Not allowed in
        rosa.behavior.WorkflowState.interrupted (restore the workflow first). Idempotent when no
        intervention is currently required.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Raises:
            rosa.behavior.WorkflowSchedulingError.workflow_execution_not_found: The workflow has no
                in-flight execution.
            rosa.behavior.WorkflowSchedulingError.operation_not_supported: The active skill does not
                support pausing.
            rosa.behavior.WorkflowSchedulingError.invalid_workflow_execution_state: The workflow is not
                rosa.behavior.WorkflowState.paused.
        """
        try:
            arguments = codec.decode_workflow_scheduler_clear_workflow_resume_intervention_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.clear_workflow_resume_intervention(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_workflow_scheduler_clear_workflow_resume_intervention_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def InFlightWorkflowStatus(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Status of the workflow whose execution is currently in flight (including
        rosa.behavior.WorkflowState.paused and rosa.behavior.WorkflowState.interrupted); `none` when there is
        none.
        """
        try:
            arguments = codec.decode_workflow_scheduler_in_flight_workflow_status_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.in_flight_workflow_status
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_workflow_scheduler_in_flight_workflow_status_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

    async def ObserveWorkflowStatus(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Observes the status of the latest execution of a workflow.
        
        The view keeps the terminal status after the execution ends. It is unavailable
        before the workflow is first started (or after a restart when the workflow had no persisted
        checkpoint) and completes when the workflow is deleted.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Returns:
            The status view of the workflow.
        """
        try:
            arguments = codec.decode_workflow_scheduler_observe_workflow_status_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.observe_workflow_status(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_workflow_scheduler_observe_workflow_status_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

    async def PauseWorkflow(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Pauses the in-flight execution of a workflow.
        
        The active root skill execution becomes pausing; descendants whose ancestor chain
        supports pausing are paused, and descendants that do not support pausing are stopped.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Raises:
            rosa.behavior.WorkflowSchedulingError.workflow_execution_not_found: The workflow has no
                in-flight execution.
            rosa.behavior.WorkflowSchedulingError.operation_not_supported: The active skill does not
                support pausing.
            rosa.behavior.WorkflowSchedulingError.invalid_workflow_execution_state: The workflow is not
                rosa.behavior.WorkflowState.running.
        """
        try:
            arguments = codec.decode_workflow_scheduler_pause_workflow_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.pause_workflow(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_workflow_scheduler_pause_workflow_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def RestoreWorkflow(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Restores an rosa.behavior.WorkflowState.interrupted workflow from its persisted checkpoint into
        rosa.behavior.WorkflowState.paused.
        
        Creates a new skill execution carrying the initial instruction snapshot and the persisted
        checkpoint, and invokes rosa.behavior.SkillLifecycle.on_restore. Once restoration completes, both the
        workflow and its root skill execution are in rosa.behavior.WorkflowState.paused /
        rosa.behavior.SkillState.paused in memory, waiting for rosa.behavior.WorkflowScheduler.resume_workflow or
        rosa.behavior.WorkflowScheduler.stop_workflow.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Raises:
            rosa.behavior.WorkflowSchedulingError.workflow_execution_not_found: The workflow has no
                in-flight execution.
            rosa.behavior.WorkflowSchedulingError.operation_not_supported: The workflow or skill does not
                support restore.
            rosa.behavior.WorkflowSchedulingError.invalid_workflow_execution_state: The workflow is not
                rosa.behavior.WorkflowState.interrupted.
            rosa.behavior.WorkflowSchedulingError.skill_not_available: A skill required to restore the
                workflow is not registered or has no available host.
            rosa.behavior.WorkflowSchedulingError.skill_concurrency_conflict: A skill required to restore
                the workflow has reached its cross-version in-flight execution limit.
        """
        try:
            arguments = codec.decode_workflow_scheduler_restore_workflow_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.restore_workflow(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_workflow_scheduler_restore_workflow_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ResumeWorkflow(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Resumes a rosa.behavior.WorkflowState.paused or rosa.behavior.WorkflowState.interrupted workflow into
        rosa.behavior.WorkflowState.running.
        
        When the workflow is already rosa.behavior.WorkflowState.paused in memory, the paused skill
        execution is resumed directly through rosa.behavior.SkillLifecycle.on_resume. When the workflow is
        rosa.behavior.WorkflowState.interrupted (not yet restored into memory after a restart), this method
        automatically restores the root skill's state into rosa.behavior.WorkflowState.paused through
        rosa.behavior.SkillLifecycle.on_restore and immediately resumes it through
        rosa.behavior.SkillLifecycle.on_resume.
        If any execution in the workflow tree requires human intervention before resuming (including
        a requirement reported during rosa.behavior.SkillLifecycle.on_restore when resuming from
        rosa.behavior.WorkflowState.interrupted), the workflow remains in rosa.behavior.WorkflowState.paused and
        returns rosa.behavior.WorkflowSchedulingError.resume_intervention_required without invoking
        rosa.behavior.SkillLifecycle.on_resume.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Raises:
            rosa.behavior.WorkflowSchedulingError.workflow_execution_not_found: The workflow has no
                in-flight execution.
            rosa.behavior.WorkflowSchedulingError.operation_not_supported: The workflow or skill does not
                support the operation.
            rosa.behavior.WorkflowSchedulingError.invalid_workflow_execution_state: The workflow is neither
                rosa.behavior.WorkflowState.paused nor rosa.behavior.WorkflowState.interrupted.
            rosa.behavior.WorkflowSchedulingError.skill_not_available: A skill required to restore and
                resume the workflow is not registered or has no available host.
            rosa.behavior.WorkflowSchedulingError.skill_concurrency_conflict: A skill required to restore
                and resume the workflow has reached its cross-version in-flight execution limit.
            rosa.behavior.WorkflowSchedulingError.resume_intervention_required: Human intervention is
                required before resuming; clear it via
                rosa.behavior.WorkflowScheduler.clear_workflow_resume_intervention and call resume again.
        """
        try:
            arguments = codec.decode_workflow_scheduler_resume_workflow_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.resume_workflow(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_workflow_scheduler_resume_workflow_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def StartWorkflow(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Starts a workflow from its initial specification.
        
        Root skill executions started by the workflow carry `workflow` as their starter kind,
        `some(workflowId)` as their starter `actorId`, and `none` as their
        rosa.behavior.SkillExecution.checkpoint.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Raises:
            rosa.behavior.StartWorkflowError.workflow_not_found: The workflow does not exist.
            rosa.behavior.StartWorkflowError.workflow_execution_concurrency_conflict: A workflow execution
                is already in flight.
            rosa.behavior.StartWorkflowError.skill_not_available: A required skill is not registered or
                has no available host.
            rosa.behavior.StartWorkflowError.instruction_validation_failed: An initial instruction is
                missing or does not conform to the instruction schema.
            rosa.behavior.StartWorkflowError.skill_concurrency_conflict: A required skill has reached its
                cross-version in-flight execution limit.
        """
        try:
            arguments = codec.decode_workflow_scheduler_start_workflow_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.start_workflow(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_workflow_scheduler_start_workflow_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def StopWorkflow(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Stops the in-flight execution of a workflow, stops all in-flight descendants, and clears any
        persisted checkpoint.
        
        Root executions started by other actors cannot be stopped through this method. When the
        workflow is rosa.behavior.WorkflowState.interrupted with no active in-memory skill execution, it
        transitions immediately to rosa.behavior.WorkflowState.stopped. Idempotent: returns `ok` when the
        workflow is already rosa.behavior.WorkflowState.stopping or has already reached a terminal state.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Raises:
            rosa.behavior.WorkflowSchedulingError.workflow_execution_not_found: The workflow does not exist
                or has never been started.
        """
        try:
            arguments = codec.decode_workflow_scheduler_stop_workflow_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.stop_workflow(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_workflow_scheduler_stop_workflow_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

def add_workflow_scheduler_to_server(servicer: WorkflowSchedulerServicer, server: grpc.aio.Server) -> None:
    register = cast(Callable[[object, grpc.aio.Server], None], getattr(behavior_pb2_grpc, "add_WorkflowSchedulerServicer_to_server"))
    register(servicer, server)
