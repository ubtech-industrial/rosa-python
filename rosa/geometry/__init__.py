# ts2x-generated package
from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .geometry_types import Point as Point
    from .geometry_types import Pose as Pose
    from .geometry_types import PoseWithCovariance as PoseWithCovariance
    from .geometry_types import Quaternion as Quaternion
    from .geometry_types import Twist as Twist
    from .geometry_types import TwistWithCovariance as TwistWithCovariance
    from .geometry_types import Vector3 as Vector3

_EXPORTS = {
    "Point": ".geometry_types",
    "Pose": ".geometry_types",
    "PoseWithCovariance": ".geometry_types",
    "Quaternion": ".geometry_types",
    "Twist": ".geometry_types",
    "TwistWithCovariance": ".geometry_types",
    "Vector3": ".geometry_types",
}
__all__ = list(_EXPORTS)

def __getattr__(name: str) -> Any:
    if name not in _EXPORTS:
        raise AttributeError(name)
    value = getattr(import_module(_EXPORTS[name], __name__), name)
    globals()[name] = value
    return value
