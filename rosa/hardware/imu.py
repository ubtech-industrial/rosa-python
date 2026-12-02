# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar


if TYPE_CHECKING:
    from rosa.geometry.geometry_types import Quaternion as _ts2x_726f73612e67656f6d657472792e67656f6d657472795f7479706573_Quaternion
    from rosa.geometry.geometry_types import Vector3 as _ts2x_726f73612e67656f6d657472792e67656f6d657472795f7479706573_Vector3


from rosa import TransportError, Result, EventStream, StateView

import enum

class ImuSensor(Protocol):
    """One physical Inertial Measurement Unit (IMU).
    
    A pure passive sensing unit measuring linear acceleration (m/s²) and angular velocity (rad/s),
    with optional on-board attitude fusion (quaternion) and magnetic field estimation.
    Follows ROS 2 `sensor_msgs/Imu` and REP 103 (right-handed frame: X forward, Y left, Z up).
    """
    @property
    def sensor_id(self) -> _ts2x_builtins.str:
        """Stable logical identifier configured for the IMU, e.g. `imu_center`."""
        ...
    @property
    def measurements(self) -> EventStream[ImuMeasurement, TransportError]:
        """Continuous high-frequency stream of inertial measurements.
        
        Emitted continuously at the sensor's native sampling rate (typically 100 Hz - 1 kHz).
        Intended for high-bandwidth consumers such as EKF state estimators and SLAM pipelines.
        """
        ...
    async def get_device_info(self, )-> Result[ImuDeviceInfo, TransportError]:
        """Gets hardware metadata, nominal sampling rates, and available modalities."""
        ...
    async def get_latest_measurement(self, )-> Result[Optional[ImuMeasurement], TransportError]:
        """Gets the most recent inertial measurement sample, if available.
        
        Returns:
            The latest sample, or `none` if no sample has arrived yet.
        """
        ...
    def observe_status(self, )-> StateView[ImuSensorStatus, TransportError]:
        """Observes device health, calibration state, and hardware status."""
        ...
    async def calibrate_zero_bias(self, duration: _ts2x_builtins.int)-> Result[None, ImuCalibrationError | TransportError]:
        """Performs an on-board zero-bias calibration on gyroscopes and accelerometers.
        
        The robot platform must remain strictly stationary throughout the calibration window.
        
        Args:
            duration: Accumulation duration for zero-motion sampling.
        
        Raises:
            rosa.hardware.ImuCalibrationError.motion_detected: Disturbance or motion detected during calibration.
            rosa.hardware.ImuCalibrationError.device_busy: Sensor is busy or calibration in progress.
            rosa.hardware.ImuCalibrationError.hardware_fault: Calibration routine failed.
            rosa.hardware.ImuCalibrationError.timeout: Calibration operation timed out.
        """
        ...


class ImuSensorService(Protocol):
    """Remote access to all IMU sensors on the robot."""
    async def list_sensors(self, )-> Result[_ts2x_builtins.list[ImuDeviceInfo], TransportError]:
        """Lists specifications of all registered IMUs."""
        ...
    async def list_sensor_ids(self, )-> Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]:
        """Lists logical identifiers of all registered IMUs."""
        ...
    async def get_device_info(self, sensor_id: _ts2x_builtins.str)-> Result[Optional[ImuDeviceInfo], TransportError]:
        """Gets specifications of a specific IMU."""
        ...
    def subscribe_measurements(self, sensor_id: _ts2x_builtins.str)-> EventStream[ImuMeasurement, TransportError]:
        """Subscribes to the continuous high-frequency measurement stream of an IMU."""
        ...
    async def get_latest_measurement(self, sensor_id: _ts2x_builtins.str)-> Result[Optional[ImuMeasurement], TransportError]:
        """Gets latest sample snapshot; see rosa.hardware.ImuSensor.get_latest_measurement."""
        ...
    def observe_status(self, sensor_id: _ts2x_builtins.str)-> StateView[ImuSensorStatus, TransportError]:
        """Observes health and calibration status; see rosa.hardware.ImuSensor.observe_status."""
        ...
    async def calibrate_zero_bias(self, sensor_id: _ts2x_builtins.str, duration: _ts2x_builtins.int)-> Result[None, ImuCalibrationError | TransportError]:
        """Runs zero-bias calibration; see rosa.hardware.ImuSensor.calibrate_zero_bias."""
        ...


@dataclass(frozen=True, kw_only=True)
class ImuMeasurement:
    """Inertial measurement sample, following ROS 2 `sensor_msgs/Imu` and `sensor_msgs/MagneticField`."""
    #: Identifier of the producing IMU sensor.
    sensor_id: _ts2x_builtins.str
    #: Coordinate frame ID of the IMU center (REP 103).
    frame_id: _ts2x_builtins.str
    #: Acquisition timestamp of this measurement.
    timestamp: _ts2x_builtins.int
    #: Linear acceleration in m/s² (includes gravity component).
    linear_acceleration: _ts2x_726f73612e67656f6d657472792e67656f6d657472795f7479706573_Vector3
    #: 3x3 covariance matrix (row-major order, 9 elements) for linear acceleration.
    linear_acceleration_covariance: Optional[_ts2x_builtins.list[_ts2x_builtins.float]]
    #: Angular velocity around sensor axes in rad/s.
    angular_velocity: _ts2x_726f73612e67656f6d657472792e67656f6d657472795f7479706573_Vector3
    #: 3x3 covariance matrix (row-major order, 9 elements) for angular velocity.
    angular_velocity_covariance: Optional[_ts2x_builtins.list[_ts2x_builtins.float]]
    #: Fused absolute orientation quaternion, if supported by on-board AHRS/EKF.
    orientation: Optional[_ts2x_726f73612e67656f6d657472792e67656f6d657472795f7479706573_Quaternion]
    #: 3x3 covariance matrix (row-major order, 9 elements) for orientation.
    orientation_covariance: Optional[_ts2x_builtins.list[_ts2x_builtins.float]]
    #: Ambient magnetic field vector in Tesla, if magnetometer is present.
    magnetic_field: Optional[_ts2x_726f73612e67656f6d657472792e67656f6d657472795f7479706573_Vector3]
    #: 3x3 covariance matrix (row-major order, 9 elements) for magnetic field.
    magnetic_field_covariance: Optional[_ts2x_builtins.list[_ts2x_builtins.float]]
    #: Internal sensor die temperature in degrees Celsius, if available.
    temperature: Optional[_ts2x_builtins.float]


@dataclass(frozen=True, kw_only=True)
class ImuDeviceInfo:
    """Static hardware specifications of an IMU."""
    #: Logical identifier of the sensor.
    sensor_id: _ts2x_builtins.str
    #: Device manufacturer name, if available.
    vendor: Optional[_ts2x_builtins.str]
    #: Device model, if available.
    model: Optional[_ts2x_builtins.str]
    #: Output sampling frequency in Hertz under normal operation.
    nominal_rate_hz: _ts2x_builtins.float
    #: Whether on-board attitude fusion (quaternion) is supported.
    supports_orientation: _ts2x_builtins.bool
    #: Whether a 3-axis magnetometer is integrated.
    supports_magnetometer: _ts2x_builtins.bool
    #: Whether internal temperature sensing is available.
    supports_temperature: _ts2x_builtins.bool


@dataclass(frozen=True, kw_only=True)
class ImuSensorStatus:
    """Operational health and calibration status of an IMU."""
    #: Identifier of the sensor.
    sensor_id: _ts2x_builtins.str
    #: Timestamp of status sampling.
    timestamp: _ts2x_builtins.int
    #: Current state of the IMU.
    state: ImuSensorState


class ImuSensorState(enum.IntEnum):
    """Operating state of an IMU sensor."""
    healthy = 0
    calibrating = 1
    faulted = 2


class ImuCalibrationError(enum.IntEnum):
    """Errors of performing zero-bias calibration."""
    motion_detected = 0
    device_busy = 1
    hardware_fault = 2
    timeout = 3



