# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar



from rosa import Uptime, TransportError, Result, StateView

import enum

class JointGroupController(Protocol):
    """A named group of joints controlled together, such as `left_arm`.
    
    Positions, velocities and efforts are in rad, rad/s and N·m for revolute joints, and in m, m/s
    and N for prismatic joints. Status and state groups list joints in the order of
    rosa.hardware.JointGroupController.joint_ids.
    """
    @property
    def name(self) -> _ts2x_builtins.str:
        """Name of the group."""
        ...
    @property
    def joint_ids(self) -> _ts2x_builtins.list[_ts2x_builtins.str]:
        """Identifiers of the joints in the group, in reporting order."""
        ...
    async def enable(self, )-> Result[None, EnableJointError | TransportError]:
        """Powers the drives of all joints in the group, holding their current positions.
        
        Atomic; when any joint cannot be enabled, none is enabled.
        
        Raises:
            rosa.hardware.EnableJointError.joint_not_found: A joint does not exist.
            rosa.hardware.EnableJointError.e_stopped: An emergency stop is engaged on a joint.
            rosa.hardware.EnableJointError.faulted: A joint drive is faulted.
        """
        ...
    async def disable(self, )-> Result[None, TransportError]:
        """Cuts the drive output of all joints in the group.
        
        Idempotent. Whether a brake engages is product-specific.
        """
        ...
    def observe_statuses(self, )-> StateView[JointStatusGroup, TransportError]:
        """Observes the drive status of the joints in the group."""
        ...
    def observe_states(self, )-> StateView[JointStateGroup, TransportError]:
        """Observes the measured motion state of the joints in the group."""
        ...
    async def set_targets(self, targets: _ts2x_builtins.list[JointTarget])-> Result[None, SetJointTargetError | TransportError]:
        """Commands new targets for joints in the group.
        
        Atomic; all targets are validated before any is applied. A target holds until it is replaced.
        With a position the joint is position-controlled, with velocity and effort as feed-forward.
        Without a position but with a velocity the joint is velocity-controlled, with effort as
        feed-forward. With only an effort the joint is effort-controlled. Out-of-limit targets are
        rejected, never clamped.
        
        Args:
            targets: At most one target per joint; an empty list has no effect.
        
        Raises:
            rosa.hardware.SetJointTargetError.invalid_target: A target sets no field, or a joint appears
                more than once.
            rosa.hardware.SetJointTargetError.joint_not_found: A joint is not in the group.
            rosa.hardware.SetJointTargetError.target_out_of_limit: A value exceeds the limits of its joint.
            rosa.hardware.SetJointTargetError.disabled: A joint is not enabled.
            rosa.hardware.SetJointTargetError.faulted: A joint drive is faulted.
            rosa.hardware.SetJointTargetError.e_stopped: An emergency stop is engaged on a joint.
        """
        ...


class EnableJointError(enum.IntEnum):
    """Errors of enabling joints."""
    joint_not_found = 0
    e_stopped = 1
    faulted = 2


@dataclass(frozen=True, kw_only=True)
class JointStatusGroup:
    """Drive status of several joints sampled at the same moment."""
    #: Sample counter of the observation, incremented by one per sample; gaps mean lost samples.
    sequence: _ts2x_builtins.int
    #: Status of each observed joint, in the requested order.
    statuses: _ts2x_builtins.list[JointStatus]
    #: Time at which the sample was taken.
    timestamp: Uptime


@dataclass(frozen=True, kw_only=True)
class JointStatus:
    """Drive status of one joint."""
    #: Identifier of the joint.
    joint_id: _ts2x_builtins.str
    #: Whether the joint drive is powered.
    enabled: _ts2x_builtins.bool
    #: Whether the joint is moving.
    moving: _ts2x_builtins.bool
    #: Whether an emergency stop is engaged on the joint.
    estop: _ts2x_builtins.bool
    #: Whether the joint drive is faulted.
    fault: _ts2x_builtins.bool


@dataclass(frozen=True, kw_only=True)
class JointStateGroup:
    """Measured motion state of several joints sampled at the same moment."""
    #: Sample counter of the observation, incremented by one per sample; gaps mean lost samples.
    sequence: _ts2x_builtins.int
    #: State of each observed joint, in the requested order.
    states: _ts2x_builtins.list[JointState]
    #: Time at which the sample was taken.
    timestamp: Uptime


@dataclass(frozen=True, kw_only=True)
class JointState:
    """Measured motion state of one joint."""
    #: Identifier of the joint.
    joint_id: _ts2x_builtins.str
    #: Position in rad or m.
    position: _ts2x_builtins.float
    #: Velocity in rad/s or m/s; `none` when not measured.
    velocity: Optional[_ts2x_builtins.float]
    #: Effort in N·m or N; `none` when not measured.
    effort: Optional[_ts2x_builtins.float]


@dataclass(frozen=True, kw_only=True)
class JointTarget:
    """Commanded target of one joint; at least one field must be set."""
    #: Identifier of the joint.
    joint_id: _ts2x_builtins.str
    #: Target position in rad or m; selects position control when set.
    position: Optional[_ts2x_builtins.float]
    #: Target or feed-forward velocity in rad/s or m/s.
    velocity: Optional[_ts2x_builtins.float]
    #: Target or feed-forward effort in N·m or N.
    effort: Optional[_ts2x_builtins.float]


class SetJointTargetError(enum.IntEnum):
    """Errors of commanding joint targets."""
    invalid_target = 0
    joint_not_found = 1
    target_out_of_limit = 2
    disabled = 3
    faulted = 4
    e_stopped = 5


class JointControlService(Protocol):
    """Remote control of arbitrary joints of the robot.
    
    Each operation behaves as the rosa.hardware.JointGroupController method of the same name for
    the given joints. Unknown joints fail enabling and commanding with `JointNotFound`, are ignored
    by disabling, and make observations unavailable.
    """
    async def get_joint_ids(self, )-> Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]:
        """Lists all joints of the robot.
        
        Returns:
            The identifiers of every joint.
        """
        ...
    async def enable(self, joint_ids: _ts2x_builtins.list[_ts2x_builtins.str])-> Result[None, EnableJointError | TransportError]:
        """Powers joint drives atomically; see rosa.hardware.JointGroupController.enable.
        
        Args:
            joint_ids: Identifiers of the joints; an empty list has no effect.
        
        Raises:
            rosa.hardware.EnableJointError.joint_not_found: A joint does not exist.
            rosa.hardware.EnableJointError.e_stopped: An emergency stop is engaged on a joint.
            rosa.hardware.EnableJointError.faulted: A joint drive is faulted.
        """
        ...
    async def disable(self, joint_ids: _ts2x_builtins.list[_ts2x_builtins.str])-> Result[None, TransportError]:
        """Cuts joint drive output; see rosa.hardware.JointGroupController.disable.
        
        Args:
            joint_ids: Identifiers of the joints; an empty list has no effect.
        """
        ...
    def observe_statuses(self, joint_ids: _ts2x_builtins.list[_ts2x_builtins.str])-> StateView[JointStatusGroup, TransportError]:
        """Observes the drive status of joints; see rosa.hardware.JointGroupController.observe_statuses.
        
        Args:
            joint_ids: Identifiers of the joints, in reporting order.
        
        Returns:
            The status view of the joints.
        """
        ...
    def observe_states(self, joint_ids: _ts2x_builtins.list[_ts2x_builtins.str])-> StateView[JointStateGroup, TransportError]:
        """Observes the measured motion state of joints; see rosa.hardware.JointGroupController.observe_states.
        
        Args:
            joint_ids: Identifiers of the joints, in reporting order.
        
        Returns:
            The state view of the joints.
        """
        ...
    async def set_targets(self, targets: _ts2x_builtins.list[JointTarget])-> Result[None, SetJointTargetError | TransportError]:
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
        ...



