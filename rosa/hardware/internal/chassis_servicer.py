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

class ChassisServicer:
    """The single mobile base / chassis of the robot.
    
    Controls robot planar locomotion, parking brakes, human push mode, and dead-reckoning odometry.
    As a singular robot subsystem, this interface is exposed directly across process boundaries.
    """
    def __init__(self, servant: rosa.hardware.Chassis) -> None:
        self._servant = servant

    async def Drive(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Commands target planar velocities with a safety watchdog timeout.
        
        Automatically switches the chassis from `Parked` to `Autonomous` if drives are ready.
        If no subsequent motion command arrives within `watchdogTimeout`, the chassis smoothly stops.
        When `watchdogTimeout` is `none`, the system default timeout applies.
        
        Args:
            velocity: Commanded velocity (x forward, y strafe, z yaw rate).
            watchdog_timeout: Valid duration before stopping automatically.
        
        Raises:
            rosa.hardware.DriveError.e_stopped: Emergency stop is engaged.
            rosa.hardware.DriveError.faulted: Powertrain or motor drive faulted.
            rosa.hardware.DriveError.velocity_out_of_limit: Commanded speed exceeds limits.
            rosa.hardware.DriveError.non_holonomic_constraint_violation: Lateral speed commanded on a non-holonomic base.
        """
        try:
            arguments = codec.decode_chassis_drive_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.drive(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_chassis_drive_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def EnterFreeDrive(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Enters manual push / free-drive mode.
        
        Disengages mechanical brakes and puts wheel drives into zero-torque / free-wheeling state,
        enabling humans to push the robot smoothly by hand.
        Wheel encoders and dead-reckoning odometry continue accumulating and publishing.
        
        Raises:
            rosa.hardware.FreeDriveError.e_stopped: Cannot release brakes while emergency stop is active.
            rosa.hardware.FreeDriveError.faulted: Hardware fault prevents releasing brakes.
        """
        try:
            arguments = codec.decode_chassis_enter_free_drive_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.enter_free_drive(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_chassis_enter_free_drive_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def Estop(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Triggers an immediate emergency stop, engaging maximum braking."""
        try:
            arguments = codec.decode_chassis_estop_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.estop(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_chassis_estop_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def GetDeviceInfo(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Gets mechanical kinematics specifications and velocity constraints."""
        try:
            arguments = codec.decode_chassis_get_device_info_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.get_device_info(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_chassis_get_device_info_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ObserveOdometry(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Observes estimated odometric position, orientation, and spatial twist."""
        try:
            arguments = codec.decode_chassis_observe_odometry_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.observe_odometry(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_chassis_observe_odometry_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

    async def ObserveStatus(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> AsyncIterator[Message]:
        """Observes operational mode, brake status, and safety state."""
        try:
            arguments = codec.decode_chassis_observe_status_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            stream = self._servant.observe_status(*arguments)
            async with stream.subscribe() as subscription:
                async for value in subscription:
                    if value.kind == 'completed':
                        break
                    yield codec.encode_chassis_observe_status_notification(value)
        except grpc.aio.AbortError:
            raise
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant stream failed')

    async def Park(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Engages mechanical parking brakes to prevent slippage and unintended motion.
        
        Shuts down active driving and enters `Parked` mode.
        
        Raises:
            rosa.hardware.ParkError.moving: Cannot engage parking brakes while chassis is in motion.
            rosa.hardware.ParkError.faulted: Brake engagement failed.
        """
        try:
            arguments = codec.decode_chassis_park_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.park(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_chassis_park_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ResetEstop(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Clears the emergency stop latch.
        
        Raises:
            rosa.hardware.ResetEstopError.estop_physical_active: Physical emergency button remains depressed.
            rosa.hardware.ResetEstopError.faulted: Hardware fault prevents clearing emergency stop.
        """
        try:
            arguments = codec.decode_chassis_reset_estop_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.reset_estop(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_chassis_reset_estop_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ResetOdometry(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Resets the dead-reckoning odometry accumulator.
        
        Args:
            new_pose: Target reference pose. When `none`, resets odometry origin to zero.
        
        Raises:
            rosa.hardware.ResetOdometryError.faulted: Failed to reset state estimators.
        """
        try:
            arguments = codec.decode_chassis_reset_odometry_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.reset_odometry(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_chassis_reset_odometry_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def Stop(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Smoothly decelerates the chassis to a complete stop and maintains zero velocity.
        
        Keeps servo drives active and holding zero speed without locking mechanical brakes.
        """
        try:
            arguments = codec.decode_chassis_stop_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.stop(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_chassis_stop_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

def add_chassis_to_server(servicer: ChassisServicer, server: grpc.aio.Server) -> None:
    register = cast(Callable[[object, grpc.aio.Server], None], getattr(hardware_pb2_grpc, "add_ChassisServicer_to_server"))
    register(servicer, server)
