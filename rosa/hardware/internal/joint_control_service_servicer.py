# ts2x-generated: DO NOT EDIT.
from __future__ import annotations
import builtins as _ts2x_builtins
import grpc
from typing import TYPE_CHECKING, AsyncIterator, Callable, cast
from google.protobuf.message import Message
from rosa.hardware.grpc import hardware_pb2_grpc
from . import hardware_codec as codec
from rosa import DateTime, Uptime, EventStream, NoIssue, Result, StateView, TransportError

if TYPE_CHECKING:
    import cruzry1.thing_model_sample
    import rosa.behavior
    import rosa.behavior.system
    import rosa.data
    import rosa.geometry
    import rosa.hardware
    import rosa.service

class JointControlServiceServicer:
    """Remote control of arbitrary joints of the robot.
    
    Each operation behaves as the rosa.hardware.JointGroupController method of the same name for
    the given joints. Unknown joints fail enabling and commanding with `JointNotFound`, are ignored
    by disabling, and make observations unavailable.
    """
    def __init__(self, servant: rosa.hardware.JointControlService) -> None:
        self._servant = servant

    async def Disable(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Cuts joint drive output; see rosa.hardware.JointGroupController.disable.
        
        Args:
            joint_ids: Identifiers of the joints; an empty list has no effect.
        """
        try:
            arguments = codec.decode_joint_control_service_disable_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.disable(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_joint_control_service_disable_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def Enable(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Powers joint drives atomically; see rosa.hardware.JointGroupController.enable.
        
        Args:
            joint_ids: Identifiers of the joints; an empty list has no effect.
        
        Raises:
            rosa.hardware.EnableJointError.joint_not_found: A joint does not exist.
            rosa.hardware.EnableJointError.e_stopped: An emergency stop is engaged on a joint.
            rosa.hardware.EnableJointError.faulted: A joint drive is faulted.
        """
        try:
            arguments = codec.decode_joint_control_service_enable_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.enable(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_joint_control_service_enable_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def GetJointIds(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Lists all joints of the robot.
        
        Returns:
            The identifiers of every joint.
        """
        try:
            arguments = codec.decode_joint_control_service_get_joint_ids_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.get_joint_ids(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_joint_control_service_get_joint_ids_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ObserveStates(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Observes the measured motion state of joints; see rosa.hardware.JointGroupController.observe_states.
        
        Args:
            joint_ids: Identifiers of the joints, in reporting order.
        
        Returns:
            The state view of the joints.
        """
        try:
            arguments = codec.decode_joint_control_service_observe_states_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.observe_states(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_joint_control_service_observe_states_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

    async def ObserveStatuses(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Observes the drive status of joints; see rosa.hardware.JointGroupController.observe_statuses.
        
        Args:
            joint_ids: Identifiers of the joints, in reporting order.
        
        Returns:
            The status view of the joints.
        """
        try:
            arguments = codec.decode_joint_control_service_observe_statuses_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.observe_statuses(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_joint_control_service_observe_statuses_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

    async def SetTargets(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Commands new joint targets atomically; see rosa.hardware.JointGroupController.set_targets.
        
        Args:
            targets: At most one target per joint; an empty list has no effect.
        
        Raises:
            rosa.hardware.SetJointTargetError.invalid_target: A target sets no field, or a joint appears
                more than once.
            rosa.hardware.SetJointTargetError.joint_not_found: A joint does not exist.
            rosa.hardware.SetJointTargetError.target_out_of_limit: A value exceeds the limits of its joint.
            rosa.hardware.SetJointTargetError.disabled: A joint is not enabled.
            rosa.hardware.SetJointTargetError.faulted: A joint drive is faulted.
            rosa.hardware.SetJointTargetError.e_stopped: An emergency stop is engaged on a joint.
        """
        try:
            arguments = codec.decode_joint_control_service_set_targets_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.set_targets(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_joint_control_service_set_targets_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

def add_joint_control_service_to_server(servicer: JointControlServiceServicer, server: grpc.aio.Server) -> None:
    register = cast(Callable[[object, grpc.aio.Server], None], getattr(hardware_pb2_grpc, "add_JointControlServiceServicer_to_server"))
    register(servicer, server)
