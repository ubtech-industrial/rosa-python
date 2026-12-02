# ts2x-generated: DO NOT EDIT.
from __future__ import annotations
import builtins as _ts2x_builtins
import grpc
import math
import asyncio
from types import TracebackType
from typing import TYPE_CHECKING, AsyncIterator, Optional, Protocol, cast
from google.protobuf.message import Message
from rosa.behavior.grpc import behavior_pb2_grpc
from . import behavior_codec as codec
from rosa import DateTime, Uptime, Event, EventStream, Failure, Issue, NoIssue, Result, Snapshot, StateView, StreamScope, TransportError

if TYPE_CHECKING:
    import cruzry1.thing_model_sample
    import rosa.behavior
    import rosa.behavior.system
    import rosa.data
    import rosa.geometry
    import rosa.hardware
    import rosa.service

def _transport(error: grpc.aio.AioRpcError) -> TransportError:
    name = getattr(error.code(), 'name', '')
    return TransportError[name] if name in TransportError.__members__ else TransportError.UNKNOWN

def _status_code(error: grpc.aio.AioRpcError) -> int:
    return int(error.code().value[0])

class _Stub(Protocol):
    ChangeEvents: grpc.aio.UnaryStreamMultiCallable[Message, Message]
    CreateWorkflow: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    DeleteWorkflows: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    GetWorkflow: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ListWorkflows: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    UpdateWorkflow: grpc.aio.UnaryUnaryMultiCallable[Message, Message]

class _ClientState:
    def __init__(self, channel: grpc.aio.Channel, unary_timeout: float | None, max_unary: int) -> None:
        if unary_timeout is not None and (not math.isfinite(unary_timeout) or unary_timeout <= 0):
            raise ValueError('unary_timeout must be finite and positive, or None')
        if type(max_unary) is not int or max_unary <= 0:
            raise ValueError('max_unary must be a positive integer')
        self._max_unary = max_unary
        self._unary_timeout = unary_timeout
        self._stub = cast(_Stub, getattr(behavior_pb2_grpc, "WorkflowStoreStub")(channel))
        self._handles: dict[str, object] = {}
        self._scope = StreamScope()
        self._calls: set[grpc.aio.UnaryUnaryCall[Message, Message]] = set()
        self._closed = False

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError('client is closed')

    async def close(self) -> None:
        self._closed = True
        calls = tuple(self._calls)
        for call in calls:
            call.cancel()
        if calls:
            await asyncio.gather(*calls, return_exceptions=True)
        self._calls.clear()
        await self._scope.aclose()


    async def stream_change_events(self) -> AsyncIterator[Event[rosa.behavior.WorkflowChangeEvent, TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_workflow_store_change_events_request()
        call = self._stub.ChangeEvents(wire_request)
        last: rosa.behavior.WorkflowChangeEvent | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_workflow_store_change_events_notification(response)
                except codec.CodecInvariantError:
                    yield Event('discontinuity')
                    continue
                if frame.kind == 'value':
                    delivered = True
                if frame.kind in ('current', 'stale'):
                    last = frame.value
                    has_last = True
                elif frame.kind == 'unavailable':
                    last = None
                    has_last = False
                yield frame
        except grpc.aio.AioRpcError as error:
            issue: Issue[TransportError] = Issue(_transport(error), _status_code(error), error.details() or '')
            failed: Event[rosa.behavior.WorkflowChangeEvent, TransportError] = Event('issue', issue=issue)
            yield failed
            if delivered:
                yield Event('discontinuity')
        finally:
            call.cancel()

class WorkflowStoreProxy:
    """Persistent store of user-defined workflows.
    
    A workflow is orchestrated from skills, with binding a single skill version as its simplest
    form. Workflows stay readable while their referenced skills are unavailable. Changes never
    affect executions that have already started, which keep their own snapshot.
    """
    def __init__(self, state: _ClientState) -> None:
        self.__state = state

    @property
    def change_events(self) -> EventStream[rosa.behavior.WorkflowChangeEvent, TransportError]:
        """Changes made to workflows after subscription."""
        self.__state._ensure_open()
        if "change_events" not in self.__state._handles:
            handle: EventStream[rosa.behavior.WorkflowChangeEvent, TransportError] = EventStream(lambda: self.__state.stream_change_events(), remote=True)
            self.__state._handles["change_events"] = self.__state._scope.track(handle)
        return cast("EventStream[rosa.behavior.WorkflowChangeEvent, TransportError]", self.__state._handles["change_events"])

    async def create_workflow(self, input: rosa.behavior.CreateWorkflowInput) -> Result[rosa.behavior.Workflow, rosa.behavior.CreateWorkflowError | TransportError]:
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
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_workflow_store_create_workflow_request(input)
        call = self.__state._stub.CreateWorkflow(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_workflow_store_create_workflow_response(response)

    async def delete_workflows(self, workflow_ids: _ts2x_builtins.set[_ts2x_builtins.str]) -> Result[None, rosa.behavior.DeleteWorkflowError | TransportError]:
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
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_workflow_store_delete_workflows_request(workflow_ids)
        call = self.__state._stub.DeleteWorkflows(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_workflow_store_delete_workflows_response(response)

    async def get_workflow(self, workflow_id: rosa.behavior.WorkflowId) -> Result[Optional[rosa.behavior.Workflow], TransportError]:
        """Finds one workflow.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Returns:
            The workflow, or `none` when it does not exist.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_workflow_store_get_workflow_request(workflow_id)
        call = self.__state._stub.GetWorkflow(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_workflow_store_get_workflow_response(response)

    async def list_workflows(self) -> Result[_ts2x_builtins.list[rosa.behavior.Workflow], TransportError]:
        """Lists all workflows.
        
        Returns:
            All workflows in ascending order of creation time; updates do not change the order.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_workflow_store_list_workflows_request()
        call = self.__state._stub.ListWorkflows(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_workflow_store_list_workflows_response(response)

    async def update_workflow(self, workflow_id: rosa.behavior.WorkflowId, input: rosa.behavior.UpdateWorkflowInput) -> Result[rosa.behavior.Workflow, rosa.behavior.UpdateWorkflowError | TransportError]:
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
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_workflow_store_update_workflow_request(workflow_id, input)
        call = self.__state._stub.UpdateWorkflow(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_workflow_store_update_workflow_response(response)

class WorkflowStoreClient:
    "Owns this client's RPCs and subscriptions; the caller owns the channel."
    def __init__(self, channel: grpc.aio.Channel, *, unary_timeout: float | None = None, max_unary: int = 256) -> None:
        self._state = _ClientState(channel, unary_timeout, max_unary)
        self.proxy = WorkflowStoreProxy(self._state)

    async def __aenter__(self) -> WorkflowStoreProxy:
        self._state._ensure_open()
        return self.proxy

    async def __aexit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None) -> None:
        await self.close()

    async def close(self) -> None:
        "Cancel this client's RPCs and streams without closing the shared channel."
        await self._state.close()

