# ts2x-generated package
from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .camera import CalibrationError as CalibrationError
    from .camera import Camera as Camera
    from .camera import CameraCalibration as CameraCalibration
    from .camera import CameraControlError as CameraControlError
    from .camera import CameraDeviceInfo as CameraDeviceInfo
    from .camera import CameraFrame as CameraFrame
    from .camera import CameraService as CameraService
    from .camera import CameraState as CameraState
    from .camera import CameraStatus as CameraStatus
    from .camera import CameraType as CameraType
    from .camera import CaptureError as CaptureError
    from .chassis import Chassis as Chassis
    from .chassis import ChassisDeviceInfo as ChassisDeviceInfo
    from .chassis import ChassisKinematicType as ChassisKinematicType
    from .chassis import ChassisMode as ChassisMode
    from .chassis import ChassisStatus as ChassisStatus
    from .chassis import ChassisVelocity as ChassisVelocity
    from .chassis import DriveError as DriveError
    from .joint import EnableJointError as EnableJointError
    from .chassis import FreeDriveError as FreeDriveError
    from .imu import ImuCalibrationError as ImuCalibrationError
    from .imu import ImuDeviceInfo as ImuDeviceInfo
    from .imu import ImuMeasurement as ImuMeasurement
    from .imu import ImuSensor as ImuSensor
    from .imu import ImuSensorService as ImuSensorService
    from .imu import ImuSensorState as ImuSensorState
    from .imu import ImuSensorStatus as ImuSensorStatus
    from .joint import JointControlService as JointControlService
    from .joint import JointGroupController as JointGroupController
    from .joint import JointState as JointState
    from .joint import JointStateGroup as JointStateGroup
    from .joint import JointStatus as JointStatus
    from .joint import JointStatusGroup as JointStatusGroup
    from .joint import JointTarget as JointTarget
    from .lidar_2d import LaserScan as LaserScan
    from .lidar_2d import Lidar2DDeviceInfo as Lidar2DDeviceInfo
    from .lidar_2d import Lidar2DSensor as Lidar2DSensor
    from .lidar_2d import Lidar2DSensorService as Lidar2DSensorService
    from .lidar_2d import Lidar2DState as Lidar2DState
    from .lidar_2d import Lidar2DStatus as Lidar2DStatus
    from .chassis import Odometry as Odometry
    from .chassis import ParkError as ParkError
    from .camera import RegionOfInterest as RegionOfInterest
    from .chassis import ResetEstopError as ResetEstopError
    from .chassis import ResetOdometryError as ResetOdometryError
    from .lidar_2d import ScanControlError as ScanControlError
    from .lidar_2d import ScanFrequencyError as ScanFrequencyError
    from .joint import SetJointTargetError as SetJointTargetError
    from .camera import StreamControlError as StreamControlError
    from .camera import StreamDescriptor as StreamDescriptor
    from .camera import StreamProfile as StreamProfile
    from .camera import StreamProfileError as StreamProfileError
    from .camera import StreamSettings as StreamSettings
    from .camera import StreamSettingsError as StreamSettingsError
    from .camera import StreamType as StreamType
    from .camera import Viewpoint as Viewpoint

_EXPORTS = {
    "CalibrationError": ".camera",
    "Camera": ".camera",
    "CameraCalibration": ".camera",
    "CameraControlError": ".camera",
    "CameraDeviceInfo": ".camera",
    "CameraFrame": ".camera",
    "CameraService": ".camera",
    "CameraState": ".camera",
    "CameraStatus": ".camera",
    "CameraType": ".camera",
    "CaptureError": ".camera",
    "Chassis": ".chassis",
    "ChassisDeviceInfo": ".chassis",
    "ChassisKinematicType": ".chassis",
    "ChassisMode": ".chassis",
    "ChassisStatus": ".chassis",
    "ChassisVelocity": ".chassis",
    "DriveError": ".chassis",
    "EnableJointError": ".joint",
    "FreeDriveError": ".chassis",
    "ImuCalibrationError": ".imu",
    "ImuDeviceInfo": ".imu",
    "ImuMeasurement": ".imu",
    "ImuSensor": ".imu",
    "ImuSensorService": ".imu",
    "ImuSensorState": ".imu",
    "ImuSensorStatus": ".imu",
    "JointControlService": ".joint",
    "JointGroupController": ".joint",
    "JointState": ".joint",
    "JointStateGroup": ".joint",
    "JointStatus": ".joint",
    "JointStatusGroup": ".joint",
    "JointTarget": ".joint",
    "LaserScan": ".lidar_2d",
    "Lidar2DDeviceInfo": ".lidar_2d",
    "Lidar2DSensor": ".lidar_2d",
    "Lidar2DSensorService": ".lidar_2d",
    "Lidar2DState": ".lidar_2d",
    "Lidar2DStatus": ".lidar_2d",
    "Odometry": ".chassis",
    "ParkError": ".chassis",
    "RegionOfInterest": ".camera",
    "ResetEstopError": ".chassis",
    "ResetOdometryError": ".chassis",
    "ScanControlError": ".lidar_2d",
    "ScanFrequencyError": ".lidar_2d",
    "SetJointTargetError": ".joint",
    "StreamControlError": ".camera",
    "StreamDescriptor": ".camera",
    "StreamProfile": ".camera",
    "StreamProfileError": ".camera",
    "StreamSettings": ".camera",
    "StreamSettingsError": ".camera",
    "StreamType": ".camera",
    "Viewpoint": ".camera",
}
__all__ = list(_EXPORTS)

def __getattr__(name: str) -> Any:
    if name not in _EXPORTS:
        raise AttributeError(name)
    value = getattr(import_module(_EXPORTS[name], __name__), name)
    globals()[name] = value
    return value
