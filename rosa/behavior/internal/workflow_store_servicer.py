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

class WorkflowStoreServicer:
    """Persistent store of user-defined workflows.
    
    A workflow is orchestrated from skills, with binding a single skill version as its simplest
    form. Workflows stay readable while their referenced skills are unavailable. Changes never
    affect executions that have already started, which keep their own snapshot.
    """
    def __init__(self, servant: rosa.behavior.WorkflowStore) -> None:
        self._servant = servant

    async def ChangeEvents(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Changes made to workflows after subscription."""
        try:
            arguments = codec.decode_workflow_store_change_events_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.change_events
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_workflow_store_change_events_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

    async def CreateWorkflow(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Creates a workflow.
        
        In rosa.behavior.CreateWorkflowInput.spec, the specification matching rosa.behavior.WorkflowSpec.mode
        must be provided and the other must be `none`. For a rosa.behavior.WorkflowMode.single_skill
        workflow, when the bound skill declares no instruction schema, the preset instruction is
        ignored and saved as `none`. Publishes a rosa.behavior.WorkflowChangeKind.created event.
        
        Args:
            input: The workflow definition.
        
        Returns:
            The created workflow with a new identifier.
        
        Raises:
            rosa.behavior.CreateWorkflowError.workflow_validation_failed: The name is empty, the
                specification does not match rosa.behavior.WorkflowSpec.mode, or the orchestration definition is
                invalid.
            rosa.behavior.CreateWorkflowError.skill_not_available: A referenced skill is not registered or
                not available.
            rosa.behavior.CreateWorkflowError.instruction_validation_failed: A preset instruction does not
                conform to the instruction schema of its skill.
        """
        try:
            arguments = codec.decode_workflow_store_create_workflow_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.create_workflow(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_workflow_store_create_workflow_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def DeleteWorkflows(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Deletes workflows atomically.
        
        Unknown identifiers are ignored. If any target workflow is currently in
        rosa.behavior.WorkflowState.paused or rosa.behavior.WorkflowState.interrupted, its suspended execution and
        persisted checkpoint are automatically aborted and cleaned up before deletion. If any target
        workflow has an actively running or transitioning execution (rosa.behavior.WorkflowState.pending,
        rosa.behavior.WorkflowState.running, rosa.behavior.WorkflowState.pausing, rosa.behavior.WorkflowState.resuming
        or rosa.behavior.WorkflowState.stopping), no workflow is deleted and
        rosa.behavior.DeleteWorkflowError.workflow_execution_actively_running is returned. Publishes one
        rosa.behavior.WorkflowChangeKind.deleted event listing the deleted workflows.
        
        Args:
            workflow_ids: Identifiers of the workflows to delete.
        
        Raises:
            rosa.behavior.DeleteWorkflowError.workflow_execution_actively_running: A target workflow has an active
                execution that is not paused or interrupted.
        """
        try:
            arguments = codec.decode_workflow_store_delete_workflows_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.delete_workflows(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_workflow_store_delete_workflows_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def GetWorkflow(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Finds one workflow.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Returns:
            The workflow, or `none` when it does not exist.
        """
        try:
            arguments = codec.decode_workflow_store_get_workflow_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.get_workflow(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_workflow_store_get_workflow_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ListWorkflows(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Lists all workflows.
        
        Returns:
            All workflows in ascending order of creation time; updates do not change the order.
        """
        try:
            arguments = codec.decode_workflow_store_list_workflows_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.list_workflows(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_workflow_store_list_workflows_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def UpdateWorkflow(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Replaces the editable data of a workflow.
        
        This is a full update; `none` clears an optional field. rosa.behavior.WorkflowSpec.mode is fixed at
        creation; for a rosa.behavior.WorkflowMode.single_skill workflow,
        rosa.behavior.SingleSkillWorkflowSpec.skill_ref is also fixed at creation and only its preset
        instruction may be updated, whereas for an rosa.behavior.WorkflowMode.orchestrated workflow the
        orchestration definition may be replaced. Display data can be updated while referenced skills
        are unavailable as long as the specification is unchanged. Publishes a
        rosa.behavior.WorkflowChangeKind.updated event.
        
        Args:
            workflow_id: Identifier of the workflow.
            input: The complete new editable data.
        
        Returns:
            The updated workflow.
        
        Raises:
            rosa.behavior.UpdateWorkflowError.workflow_not_found: The workflow does not exist.
            rosa.behavior.UpdateWorkflowError.workflow_validation_failed: The name is empty, the mode or a
                fixed skill reference was changed, or the specification is invalid.
            rosa.behavior.UpdateWorkflowError.skill_not_available: A skill newly referenced by an updated
                orchestration specification is not registered or not available.
            rosa.behavior.UpdateWorkflowError.instruction_validation_failed: An instruction is changed and
                does not conform to the instruction schema, or cannot be validated because the skill is
                unavailable.
        """
        try:
            arguments = codec.decode_workflow_store_update_workflow_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.update_workflow(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_workflow_store_update_workflow_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

def add_workflow_store_to_server(servicer: WorkflowStoreServicer, server: grpc.aio.Server) -> None:
    register = cast(Callable[[object, grpc.aio.Server], None], getattr(behavior_pb2_grpc, "add_WorkflowStoreServicer_to_server"))
    register(servicer, server)
