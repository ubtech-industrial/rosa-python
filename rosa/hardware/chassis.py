# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar


if TYPE_CHECKING:
    from rosa.geometry.geometry_types import Pose as _ts2x_726f73612e67656f6d657472792e67656f6d657472795f7479706573_Pose
    from rosa.geometry.geometry_types import PoseWithCovariance as _ts2x_726f73612e67656f6d657472792e67656f6d657472795f7479706573_PoseWithCovariance
    from rosa.geometry.geometry_types import Twist as _ts2x_726f73612e67656f6d657472792e67656f6d657472795f7479706573_Twist
    from rosa.geometry.geometry_types import TwistWithCovariance as _ts2x_726f73612e67656f6d657472792e67656f6d657472795f7479706573_TwistWithCovariance


from rosa import TransportError, Result, StateView

import enum

class Chassis(Protocol):
    """The single mobile base / chassis of the robot.
    
    Controls robot planar locomotion, parking brakes, human push mode, and dead-reckoning odometry.
    As a singular robot subsystem, this interface is exposed directly across process boundaries.
    """
    async def get_device_info(self, )-> Result[ChassisDeviceInfo, TransportError]:
        """Gets mechanical kinematics specifications and velocity constraints."""
        ...
    async def drive(self, velocity: ChassisVelocity, watchdog_timeout: Optional[_ts2x_builtins.int])-> Result[None, DriveError | TransportError]:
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
        ...
    async def stop(self, )-> Result[None, TransportError]:
        """Smoothly decelerates the chassis to a complete stop and maintains zero velocity.
        
        Keeps servo drives active and holding zero speed without locking mechanical brakes.
        """
        ...
    async def enter_free_drive(self, )-> Result[None, FreeDriveError | TransportError]:
        """Enters manual push / free-drive mode.
        
        Disengages mechanical brakes and puts wheel drives into zero-torque / free-wheeling state,
        enabling humans to push the robot smoothly by hand.
        Wheel encoders and dead-reckoning odometry continue accumulating and publishing.
        
        Raises:
            rosa.hardware.FreeDriveError.e_stopped: Cannot release brakes while emergency stop is active.
            rosa.hardware.FreeDriveError.faulted: Hardware fault prevents releasing brakes.
        """
        ...
    async def park(self, )-> Result[None, ParkError | TransportError]:
        """Engages mechanical parking brakes to prevent slippage and unintended motion.
        
        Shuts down active driving and enters `Parked` mode.
        
        Raises:
            rosa.hardware.ParkError.moving: Cannot engage parking brakes while chassis is in motion.
            rosa.hardware.ParkError.faulted: Brake engagement failed.
        """
        ...
    async def estop(self, )-> Result[None, TransportError]:
        """Triggers an immediate emergency stop, engaging maximum braking."""
        ...
    async def reset_estop(self, )-> Result[None, ResetEstopError | TransportError]:
        """Clears the emergency stop latch.
        
        Raises:
            rosa.hardware.ResetEstopError.estop_physical_active: Physical emergency button remains depressed.
            rosa.hardware.ResetEstopError.faulted: Hardware fault prevents clearing emergency stop.
        """
        ...
    async def reset_odometry(self, new_pose: Optional[_ts2x_726f73612e67656f6d657472792e67656f6d657472795f7479706573_Pose])-> Result[None, ResetOdometryError | TransportError]:
        """Resets the dead-reckoning odometry accumulator.
        
        Args:
            new_pose: Target reference pose. When `none`, resets odometry origin to zero.
        
        Raises:
            rosa.hardware.ResetOdometryError.faulted: Failed to reset state estimators.
        """
        ...
    def observe_status(self, )-> StateView[ChassisStatus, TransportError]:
        """Observes operational mode, brake status, and safety state."""
        ...
    def observe_odometry(self, )-> StateView[Odometry, TransportError]:
        """Observes estimated odometric position, orientation, and spatial twist."""
        ...


@dataclass(frozen=True, kw_only=True)
class ChassisVelocity:
    """Planar velocity vector commanding mobile base motion in the base frame (REP 103)."""
    #: Forward linear speed in meters per second (m/s). Positive is forward.
    linear_x: _ts2x_builtins.float
    #: Lateral strafing speed in meters per second (m/s). Positive is left. Zero for differential bases.
    linear_y: _ts2x_builtins.float
    #: Rotational yaw rate in radians per second (rad/s). Positive is counter-clockwise.
    angular_z: _ts2x_builtins.float


@dataclass(frozen=True, kw_only=True)
class ChassisDeviceInfo:
    """Mechanical and kinematic specifications of the chassis."""
    #: Logical chassis identifier.
    chassis_id: _ts2x_builtins.str
    #: Drive kinematics type.
    kinematic_type: ChassisKinematicType
    #: Maximum supported forward speed in m/s.
    max_linear_speed_x: _ts2x_builtins.float
    #: Maximum supported lateral strafing speed in m/s (0 for non-holonomic bases).
    max_linear_speed_y: _ts2x_builtins.float
    #: Maximum supported angular yaw rate in rad/s.
    max_angular_speed_z: _ts2x_builtins.float
    #: Distance between front and rear axle centers in meters, if applicable.
    wheel_base: Optional[_ts2x_builtins.float]
    #: Distance between left and right wheel contacts in meters, if applicable.
    track_width: Optional[_ts2x_builtins.float]


class ChassisKinematicType(enum.IntEnum):
    """Drive kinematics categories."""
    differential = 0
    omnidirectional = 1
    mecanum = 2
    ackermann = 3


@dataclass(frozen=True, kw_only=True)
class ChassisStatus:
    """Operational status and safety state of the chassis."""
    #: Timestamp of status sampling.
    timestamp: _ts2x_builtins.int
    #: Current operating mode.
    mode: ChassisMode
    #: Whether the robot base is actively in motion.
    moving: _ts2x_builtins.bool
    #: Whether emergency stop is currently engaged.
    estop: _ts2x_builtins.bool
    #: Whether any motor driver or hardware fault is present.
    fault: _ts2x_builtins.bool


class ChassisMode(enum.IntEnum):
    """High-level operational mode of the mobile base."""
    autonomous = 0
    free_drive = 1
    parked = 2
    e_stopped = 3


@dataclass(frozen=True, kw_only=True)
class Odometry:
    """Dead-reckoning odometry measurement, conforming to ROS 2 `nav_msgs/Odometry`."""
    #: Timestamp of the odometry measurement.
    timestamp: _ts2x_builtins.int
    #: World odometry reference frame ID (typically `odom`).
    frame_id: _ts2x_builtins.str
    #: Moving robot base frame ID (typically `base_link` or `base_footprint`).
    child_frame_id: _ts2x_builtins.str
    #: Estimated robot pose relative to `frameId`.
    pose: _ts2x_726f73612e67656f6d657472792e67656f6d657472795f7479706573_PoseWithCovariance
    #: Estimated robot spatial velocity relative to `childFrameId`.
    twist: _ts2x_726f73612e67656f6d657472792e67656f6d657472795f7479706573_TwistWithCovariance


class DriveError(enum.IntEnum):
    """Errors of driving the chassis."""
    e_stopped = 0
    faulted = 1
    velocity_out_of_limit = 2
    non_holonomic_constraint_violation = 3


class FreeDriveError(enum.IntEnum):
    """Errors of entering free-drive / human push mode."""
    e_stopped = 0
    faulted = 1


class ParkError(enum.IntEnum):
    """Errors of parking the chassis."""
    moving = 0
    faulted = 1


class ResetEstopError(enum.IntEnum):
    """Errors of resetting emergency stop."""
    estop_physical_active = 0
    faulted = 1


class ResetOdometryError(enum.IntEnum):
    """Errors of resetting odometry."""
    faulted = 0



