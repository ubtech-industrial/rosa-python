# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar



import enum

@dataclass(frozen=True, kw_only=True)
class Point:
    """3D spatial position point in meters (following ROS convention REP 103: X forward, Y left, Z up)."""
    x: _ts2x_builtins.float
    y: _ts2x_builtins.float
    z: _ts2x_builtins.float


@dataclass(frozen=True, kw_only=True)
class Vector3:
    """3D directional vector in Euclidean space."""
    x: _ts2x_builtins.float
    y: _ts2x_builtins.float
    z: _ts2x_builtins.float


@dataclass(frozen=True, kw_only=True)
class Quaternion:
    """Orientation quaternion following ROS convention (x, y, z, w)."""
    x: _ts2x_builtins.float
    y: _ts2x_builtins.float
    z: _ts2x_builtins.float
    w: _ts2x_builtins.float


@dataclass(frozen=True, kw_only=True)
class Pose:
    """3D rigid body pose composed of position and orientation."""
    position: Point
    orientation: Quaternion


@dataclass(frozen=True, kw_only=True)
class Twist:
    """3D spatial twist composed of linear and angular velocities."""
    linear: Vector3
    angular: Vector3


@dataclass(frozen=True, kw_only=True)
class PoseWithCovariance:
    """Pose estimate paired with a 6x6 covariance matrix (36 elements in row-major order: x, y, z, roll, pitch, yaw)."""
    pose: Pose
    covariance: Optional[_ts2x_builtins.list[_ts2x_builtins.float]]


@dataclass(frozen=True, kw_only=True)
class TwistWithCovariance:
    """Twist estimate paired with a 6x6 covariance matrix (36 elements in row-major order: vx, vy, vz, wx, wy, wz)."""
    twist: Twist
    covariance: Optional[_ts2x_builtins.list[_ts2x_builtins.float]]



