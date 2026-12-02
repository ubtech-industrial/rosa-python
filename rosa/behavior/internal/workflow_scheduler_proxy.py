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
    ClearWorkflowResumeIntervention: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    InFlightWorkflowStatus: grpc.aio.UnaryStreamMultiCallable[Message, Message]
    ObserveWorkflowStatus: grpc.aio.UnaryStreamMultiCallable[Message, Message]
    PauseWorkflow: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    RestoreWorkflow: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ResumeWorkflow: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    StartWorkflow: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    StopWorkflow: grpc.aio.UnaryUnaryMultiCallable[Message, Message]

class _ClientState:
    def __init__(self, channel: grpc.aio.Channel, unary_timeout: float | None, max_unary: int) -> None:
        if unary_timeout is not None and (not math.isfinite(unary_timeout) or unary_timeout <= 0):
            raise ValueError('unary_timeout must be finite and positive, or None')
        if type(max_unary) is not int or max_unary <= 0:
            raise ValueError('max_unary must be a positive integer')
        self._max_unary = max_unary
        self._unary_timeout = unary_timeout
        self._stub = cast(_Stub, getattr(behavior_pb2_grpc, "WorkflowSchedulerStub")(channel))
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


    async def stream_in_flight_workflow_status(self) -> AsyncIterator[Snapshot[Optional[rosa.behavior.WorkflowStatus], TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_workflow_scheduler_in_flight_workflow_status_request()
        call = self._stub.InFlightWorkflowStatus(wire_request)
        last: Optional[rosa.behavior.WorkflowStatus] | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_workflow_scheduler_in_flight_workflow_status_notification(response)
                except codec.CodecInvariantError:
                    issue: Issue[TransportError] = Issue(TransportError.INTERNAL, 0, 'undecodable frame')
                    yield Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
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
            failed: Snapshot[Optional[rosa.behavior.WorkflowStatus], TransportError] = Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
            yield failed
        finally:
            call.cancel()

    async def stream_observe_workflow_status(self, workflow_id: rosa.behavior.WorkflowId) -> AsyncIterator[Snapshot[rosa.behavior.WorkflowStatus, rosa.behavior.WorkflowObservationError | TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_workflow_scheduler_observe_workflow_status_request(workflow_id)
        call = self._stub.ObserveWorkflowStatus(wire_request)
        last: rosa.behavior.WorkflowStatus | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_workflow_scheduler_observe_workflow_status_notification(response)
                except codec.CodecInvariantError:
                    issue: Issue[rosa.behavior.WorkflowObservationError | TransportError] = Issue(TransportError.INTERNAL, 0, 'undecodable frame')
                    yield Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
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
            issue: Issue[rosa.behavior.WorkflowObservationError | TransportError] = Issue(_transport(error), _status_code(error), error.details() or '')
            failed: Snapshot[rosa.behavior.WorkflowStatus, rosa.behavior.WorkflowObservationError | TransportError] = Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
            yield failed
        finally:
            call.cancel()

class WorkflowSchedulerProxy:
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
    def __init__(self, state: _ClientState) -> None:
        self.__state = state

    async def clear_workflow_resume_intervention(self, workflow_id: rosa.behavior.WorkflowId) -> Result[None, rosa.behavior.WorkflowSchedulingError | TransportError]:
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
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_workflow_scheduler_clear_workflow_resume_intervention_request(workflow_id)
        call = self.__state._stub.ClearWorkflowResumeIntervention(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_workflow_scheduler_clear_workflow_resume_intervention_response(response)

    @property
    def in_flight_workflow_status(self) -> StateView[Optional[rosa.behavior.WorkflowStatus], TransportError]:
        """Status of the workflow whose execution is currently in flight (including
        rosa.behavior.WorkflowState.paused and rosa.behavior.WorkflowState.interrupted); `none` when there is
        none.
        """
        self.__state._ensure_open()
        if "in_flight_workflow_status" not in self.__state._handles:
            handle: StateView[Optional[rosa.behavior.WorkflowStatus], TransportError] = StateView(lambda: self.__state.stream_in_flight_workflow_status(), remote=True)
            self.__state._handles["in_flight_workflow_status"] = self.__state._scope.track(handle)
        return cast("StateView[Optional[rosa.behavior.WorkflowStatus], TransportError]", self.__state._handles["in_flight_workflow_status"])

    def observe_workflow_status(self, workflow_id: rosa.behavior.WorkflowId) -> StateView[rosa.behavior.WorkflowStatus, rosa.behavior.WorkflowObservationError | TransportError]:
        """Observes the status of the latest execution of a workflow.
        
        The view keeps the terminal status after the execution ends. It is unavailable
        before the workflow is first started (or after a restart when the workflow had no persisted
        checkpoint) and completes when the workflow is deleted.
        
        Args:
            workflow_id: Identifier of the workflow.
        
        Returns:
            The status view of the workflow.
        """
        self.__state._ensure_open()
        handle: StateView[rosa.behavior.WorkflowStatus, rosa.behavior.WorkflowObservationError | TransportError] = StateView(lambda: self.__state.stream_observe_workflow_status(workflow_id), remote=True)
        return self.__state._scope.track(handle)

    async def pause_workflow(self, workflow_id: rosa.behavior.WorkflowId) -> Result[None, rosa.behavior.WorkflowSchedulingError | TransportError]:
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
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_workflow_scheduler_pause_workflow_request(workflow_id)
        call = self.__state._stub.PauseWorkflow(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_workflow_scheduler_pause_workflow_response(response)

    async def restore_workflow(self, workflow_id: rosa.behavior.WorkflowId) -> Result[None, rosa.behavior.WorkflowSchedulingError | TransportError]:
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
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_workflow_scheduler_restore_workflow_request(workflow_id)
        call = self.__state._stub.RestoreWorkflow(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_workflow_scheduler_restore_workflow_response(response)

    async def resume_workflow(self, workflow_id: rosa.behavior.WorkflowId) -> Result[None, rosa.behavior.WorkflowSchedulingError | TransportError]:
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
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_workflow_scheduler_resume_workflow_request(workflow_id)
        call = self.__state._stub.ResumeWorkflow(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_workflow_scheduler_resume_workflow_response(response)

    async def start_workflow(self, workflow_id: rosa.behavior.WorkflowId) -> Result[None, rosa.behavior.StartWorkflowError | TransportError]:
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
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_workflow_scheduler_start_workflow_request(workflow_id)
        call = self.__state._stub.StartWorkflow(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_workflow_scheduler_start_workflow_response(response)

    async def stop_workflow(self, workflow_id: rosa.behavior.WorkflowId) -> Result[None, rosa.behavior.WorkflowSchedulingError | TransportError]:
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
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_workflow_scheduler_stop_workflow_request(workflow_id)
        call = self.__state._stub.StopWorkflow(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_workflow_scheduler_stop_workflow_response(response)

class WorkflowSchedulerClient:
    "Owns this client's RPCs and subscriptions; the caller owns the channel."
    def __init__(self, channel: grpc.aio.Channel, *, unary_timeout: float | None = None, max_unary: int = 256) -> None:
        self._state = _ClientState(channel, unary_timeout, max_unary)
        self.proxy = WorkflowSchedulerProxy(self._state)

    async def __aenter__(self) -> WorkflowSchedulerProxy:
        self._state._ensure_open()
        return self.proxy

    async def __aexit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None) -> None:
        await self.close()

    async def close(self) -> None:
        "Cancel this client's RPCs and streams without closing the shared channel."
        await self._state.close()

