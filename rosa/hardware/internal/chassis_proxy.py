# ts2x-generated: DO NOT EDIT.
from __future__ import annotations
import builtins as _ts2x_builtins
import grpc
import math
import asyncio
from types import TracebackType
from typing import TYPE_CHECKING, AsyncIterator, Optional, Protocol, cast
from google.protobuf.message import Message
from rosa.hardware.grpc import hardware_pb2_grpc
from . import hardware_codec as codec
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
    Drive: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    EnterFreeDrive: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    Estop: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    GetDeviceInfo: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ObserveOdometry: grpc.aio.UnaryStreamMultiCallable[Message, Message]
    ObserveStatus: grpc.aio.UnaryStreamMultiCallable[Message, Message]
    Park: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ResetEstop: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ResetOdometry: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    Stop: grpc.aio.UnaryUnaryMultiCallable[Message, Message]

class _ClientState:
    def __init__(self, channel: grpc.aio.Channel, unary_timeout: float | None, max_unary: int) -> None:
        if unary_timeout is not None and (not math.isfinite(unary_timeout) or unary_timeout <= 0):
            raise ValueError('unary_timeout must be finite and positive, or None')
        if type(max_unary) is not int or max_unary <= 0:
            raise ValueError('max_unary must be a positive integer')
        self._max_unary = max_unary
        self._unary_timeout = unary_timeout
        self._stub = cast(_Stub, getattr(hardware_pb2_grpc, "ChassisStub")(channel))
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


    async def stream_observe_odometry(self) -> AsyncIterator[Snapshot[rosa.hardware.Odometry, TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_chassis_observe_odometry_request()
        call = self._stub.ObserveOdometry(wire_request)
        last: rosa.hardware.Odometry | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_chassis_observe_odometry_notification(response)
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
            failed: Snapshot[rosa.hardware.Odometry, TransportError] = Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
            yield failed
        finally:
            call.cancel()

    async def stream_observe_status(self) -> AsyncIterator[Snapshot[rosa.hardware.ChassisStatus, TransportError]]:
        self._ensure_open()
        wire_request = codec.encode_chassis_observe_status_request()
        call = self._stub.ObserveStatus(wire_request)
        last: rosa.hardware.ChassisStatus | None = None
        has_last = False
        delivered = False
        try:
            async for response in call:
                try:
                    frame = codec.decode_chassis_observe_status_notification(response)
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
            failed: Snapshot[rosa.hardware.ChassisStatus, TransportError] = Snapshot('stale', value=last, issue=issue) if has_last else Snapshot('unavailable', issue=issue)
            yield failed
        finally:
            call.cancel()

class ChassisProxy:
    """The single mobile base / chassis of the robot.
    
    Controls robot planar locomotion, parking brakes, human push mode, and dead-reckoning odometry.
    As a singular robot subsystem, this interface is exposed directly across process boundaries.
    """
    def __init__(self, state: _ClientState) -> None:
        self.__state = state

    async def drive(self, velocity: rosa.hardware.ChassisVelocity, watchdog_timeout: Optional[_ts2x_builtins.int]) -> Result[None, rosa.hardware.DriveError | TransportError]:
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
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_chassis_drive_request(velocity, watchdog_timeout)
        call = self.__state._stub.Drive(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_chassis_drive_response(response)

    async def enter_free_drive(self) -> Result[None, rosa.hardware.FreeDriveError | TransportError]:
        """Enters manual push / free-drive mode.
        
        Disengages mechanical brakes and puts wheel drives into zero-torque / free-wheeling state,
        enabling humans to push the robot smoothly by hand.
        Wheel encoders and dead-reckoning odometry continue accumulating and publishing.
        
        Raises:
            rosa.hardware.FreeDriveError.e_stopped: Cannot release brakes while emergency stop is active.
            rosa.hardware.FreeDriveError.faulted: Hardware fault prevents releasing brakes.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_chassis_enter_free_drive_request()
        call = self.__state._stub.EnterFreeDrive(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_chassis_enter_free_drive_response(response)

    async def estop(self) -> Result[None, TransportError]:
        """Triggers an immediate emergency stop, engaging maximum braking."""
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_chassis_estop_request()
        call = self.__state._stub.Estop(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_chassis_estop_response(response)

    async def get_device_info(self) -> Result[rosa.hardware.ChassisDeviceInfo, TransportError]:
        """Gets mechanical kinematics specifications and velocity constraints."""
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_chassis_get_device_info_request()
        call = self.__state._stub.GetDeviceInfo(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_chassis_get_device_info_response(response)

    def observe_odometry(self) -> StateView[rosa.hardware.Odometry, TransportError]:
        """Observes estimated odometric position, orientation, and spatial twist."""
        self.__state._ensure_open()
        handle: StateView[rosa.hardware.Odometry, TransportError] = StateView(lambda: self.__state.stream_observe_odometry(), remote=True)
        return self.__state._scope.track(handle)

    def observe_status(self) -> StateView[rosa.hardware.ChassisStatus, TransportError]:
        """Observes operational mode, brake status, and safety state."""
        self.__state._ensure_open()
        handle: StateView[rosa.hardware.ChassisStatus, TransportError] = StateView(lambda: self.__state.stream_observe_status(), remote=True)
        return self.__state._scope.track(handle)

    async def park(self) -> Result[None, rosa.hardware.ParkError | TransportError]:
        """Engages mechanical parking brakes to prevent slippage and unintended motion.
        
        Shuts down active driving and enters `Parked` mode.
        
        Raises:
            rosa.hardware.ParkError.moving: Cannot engage parking brakes while chassis is in motion.
            rosa.hardware.ParkError.faulted: Brake engagement failed.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_chassis_park_request()
        call = self.__state._stub.Park(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_chassis_park_response(response)

    async def reset_estop(self) -> Result[None, rosa.hardware.ResetEstopError | TransportError]:
        """Clears the emergency stop latch.
        
        Raises:
            rosa.hardware.ResetEstopError.estop_physical_active: Physical emergency button remains depressed.
            rosa.hardware.ResetEstopError.faulted: Hardware fault prevents clearing emergency stop.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_chassis_reset_estop_request()
        call = self.__state._stub.ResetEstop(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_chassis_reset_estop_response(response)

    async def reset_odometry(self, new_pose: Optional[rosa.geometry.Pose]) -> Result[None, rosa.hardware.ResetOdometryError | TransportError]:
        """Resets the dead-reckoning odometry accumulator.
        
        Args:
            new_pose: Target reference pose. When `none`, resets odometry origin to zero.
        
        Raises:
            rosa.hardware.ResetOdometryError.faulted: Failed to reset state estimators.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_chassis_reset_odometry_request(new_pose)
        call = self.__state._stub.ResetOdometry(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_chassis_reset_odometry_response(response)

    async def stop(self) -> Result[None, TransportError]:
        """Smoothly decelerates the chassis to a complete stop and maintains zero velocity.
        
        Keeps servo drives active and holding zero speed without locking mechanical brakes.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_chassis_stop_request()
        call = self.__state._stub.Stop(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_chassis_stop_response(response)

class ChassisClient:
    "Owns this client's RPCs and subscriptions; the caller owns the channel."
    def __init__(self, channel: grpc.aio.Channel, *, unary_timeout: float | None = None, max_unary: int = 256) -> None:
        self._state = _ClientState(channel, unary_timeout, max_unary)
        self.proxy = ChassisProxy(self._state)

    async def __aenter__(self) -> ChassisProxy:
        self._state._ensure_open()
        return self.proxy

    async def __aexit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None) -> None:
        await self.close()

    async def close(self) -> None:
        "Cancel this client's RPCs and streams without closing the shared channel."
        await self._state.close()

