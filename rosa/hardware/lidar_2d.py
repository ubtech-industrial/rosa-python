# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar



from rosa import TransportError, Result, EventStream, StateView

import enum

class Lidar2DSensor(Protocol):
    """One physical 2D planar laser range-finder (laser scanner).
    
    Produces periodic planar scans conforming to ROS 2 `sensor_msgs/LaserScan` and REP 103.
    The scanner features a motorized rotating mirror or head; scanning operations control
    the motor and laser emission.
    """
    @property
    def sensor_id(self) -> _ts2x_builtins.str:
        """Stable logical identifier configured by the robot platform, e.g. `laser_front`."""
        ...
    @property
    def scans(self) -> EventStream[LaserScan, TransportError]:
        """Continuous event stream emitting complete 2D laser scans upon every rotation cycle.
        
        Emits scan packets whenever the scanner is actively spinning and measuring.
        """
        ...
    async def get_device_info(self, )-> Result[Lidar2DDeviceInfo, TransportError]:
        """Gets static hardware metadata and capability parameters.
        
        Returns:
            Device specifications, scanning frequency range, and angular limits.
        """
        ...
    async def start_scanning(self, )-> Result[None, ScanControlError | TransportError]:
        """Starts rotation motor and begins periodic laser scan measurement.
        
        Raises:
            rosa.hardware.ScanControlError.already_scanning: Sensor is already actively scanning.
            rosa.hardware.ScanControlError.device_busy: Device cannot initiate scanning now.
            rosa.hardware.ScanControlError.hardware_fault: Sensor hardware fault reported.
        """
        ...
    async def stop_scanning(self, )-> Result[None, TransportError]:
        """Halts rotation motor and stops laser emission, entering low-power standby.
        
        Idempotent; has no effect if already in standby.
        """
        ...
    async def set_scan_frequency(self, frequency_hz: _ts2x_builtins.float)-> Result[None, ScanFrequencyError | TransportError]:
        """Configures the rotation/scanning frequency.
        
        Args:
            frequency_hz: Desired rotational frequency in Hertz.
        
        Raises:
            rosa.hardware.ScanFrequencyError.frequency_out_of_range: Requested frequency is outside supported limits.
            rosa.hardware.ScanFrequencyError.device_busy: Device cannot adjust frequency now.
            rosa.hardware.ScanFrequencyError.hardware_fault: Hardware fault reported.
        """
        ...
    async def get_latest_scan(self, )-> Result[Optional[LaserScan], TransportError]:
        """Gets the most recent laser scan sample, if available.
        
        Returns:
            The latest scan frame, or `none` if no scan has been recorded yet.
        """
        ...
    def observe_status(self, )-> StateView[Lidar2DStatus, TransportError]:
        """Observes the operational status and rotational state of the sensor."""
        ...


class Lidar2DSensorService(Protocol):
    """Remote access to all 2D laser range-finders on the robot."""
    async def list_sensors(self, )-> Result[_ts2x_builtins.list[Lidar2DDeviceInfo], TransportError]:
        """Lists device specifications for all registered 2D lidars."""
        ...
    async def list_sensor_ids(self, )-> Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]:
        """Lists logical identifiers of all registered 2D lidars."""
        ...
    async def get_device_info(self, sensor_id: _ts2x_builtins.str)-> Result[Optional[Lidar2DDeviceInfo], TransportError]:
        """Gets specifications of a specific 2D lidar."""
        ...
    async def start_scanning(self, sensor_id: _ts2x_builtins.str)-> Result[None, ScanControlError | TransportError]:
        """Starts scanning on a specific sensor; see rosa.hardware.Lidar2DSensor.start_scanning."""
        ...
    async def stop_scanning(self, sensor_id: _ts2x_builtins.str)-> Result[None, TransportError]:
        """Stops scanning on a specific sensor; see rosa.hardware.Lidar2DSensor.stop_scanning."""
        ...
    async def set_scan_frequency(self, sensor_id: _ts2x_builtins.str, frequency_hz: _ts2x_builtins.float)-> Result[None, ScanFrequencyError | TransportError]:
        """Configures scanning frequency; see rosa.hardware.Lidar2DSensor.set_scan_frequency."""
        ...
    async def get_latest_scan(self, sensor_id: _ts2x_builtins.str)-> Result[Optional[LaserScan], TransportError]:
        """Gets latest scan; see rosa.hardware.Lidar2DSensor.get_latest_scan."""
        ...
    def subscribe_scans(self, sensor_id: _ts2x_builtins.str)-> EventStream[LaserScan, TransportError]:
        """Subscribes to the continuous scan stream of a specific lidar."""
        ...
    def observe_status(self, sensor_id: _ts2x_builtins.str)-> StateView[Lidar2DStatus, TransportError]:
        """Observes operational status; see rosa.hardware.Lidar2DSensor.observe_status."""
        ...


@dataclass(frozen=True, kw_only=True)
class Lidar2DDeviceInfo:
    """Static hardware and operational characteristics of a 2D lidar."""
    #: Identifier of the sensor.
    sensor_id: _ts2x_builtins.str
    #: Device manufacturer name, if available.
    vendor: Optional[_ts2x_builtins.str]
    #: Device model, if available.
    model: Optional[_ts2x_builtins.str]
    #: Minimum configurable rotational frequency in Hz.
    min_frequency: _ts2x_builtins.float
    #: Maximum configurable rotational frequency in Hz.
    max_frequency: _ts2x_builtins.float
    #: Minimum detectable range distance in meters.
    min_range: _ts2x_builtins.float
    #: Maximum detectable range distance in meters.
    max_range: _ts2x_builtins.float
    #: Whether the sensor provides echo intensity/reflectance values.
    supports_intensity: _ts2x_builtins.bool


@dataclass(frozen=True, kw_only=True)
class Lidar2DStatus:
    """Operational status and motor health of the 2D lidar."""
    #: Identifier of the sensor.
    sensor_id: _ts2x_builtins.str
    #: Sampling timestamp of this status.
    timestamp: _ts2x_builtins.int
    #: Current state of the scanner.
    state: Lidar2DState
    #: Current actual scanning frequency in Hz.
    current_frequency: _ts2x_builtins.float
    #: Motor rotational speed in RPM, if available.
    motor_rpm: Optional[_ts2x_builtins.float]


class Lidar2DState(enum.IntEnum):
    """Operational states of a 2D lidar."""
    standby = 0
    scanning = 1
    faulted = 2


@dataclass(frozen=True, kw_only=True)
class LaserScan:
    """Single planar scan from a 2D laser range-finder, following ROS 2 `sensor_msgs/LaserScan`.
    
    Angles are in radians. Ranges are in meters.
    """
    #: Identifier of the producing sensor.
    sensor_id: _ts2x_builtins.str
    #: Coordinate frame of the laser optical center (REP 103).
    frame_id: _ts2x_builtins.str
    #: Time of the first ray measurement in this scan.
    timestamp: _ts2x_builtins.int
    #: Start angle of the scan in radians.
    angle_min: _ts2x_builtins.float
    #: End angle of the scan in radians.
    angle_max: _ts2x_builtins.float
    #: Angular distance between consecutive beams in radians.
    angle_increment: _ts2x_builtins.float
    #: Time interval between consecutive beam measurements in seconds.
    time_increment: _ts2x_builtins.float
    #: Total elapsed time for one full sweep in seconds.
    scan_time: _ts2x_builtins.float
    #: Minimum valid range distance in meters.
    range_min: _ts2x_builtins.float
    #: Maximum valid range distance in meters.
    range_max: _ts2x_builtins.float
    #: Range values in meters. Values outside [rangeMin, rangeMax] denote invalid/inf returns.
    ranges: _ts2x_builtins.list[_ts2x_builtins.float]
    #: Echo intensity/reflectivity values, matching the length of `ranges`.
    intensities: _ts2x_builtins.list[_ts2x_builtins.float]


class ScanControlError(enum.IntEnum):
    """Errors of starting scanning."""
    already_scanning = 0
    device_busy = 1
    hardware_fault = 2


class ScanFrequencyError(enum.IntEnum):
    """Errors of setting scanning frequency."""
    frequency_out_of_range = 0
    device_busy = 1
    hardware_fault = 2



