# ts2x-generated: DO NOT EDIT.
from __future__ import annotations
from rosa.hardware.grpc import hardware_pb2 as _pb2
from rosa import DateTime, Uptime, Event, EventStream, Failure, Result, Issue, NoIssue, Snapshot, StateView, TransportError
from typing import TYPE_CHECKING, AsyncIterator

# Static schema for the reflective wire boundary; business wrappers remain concrete.
from typing import Any, Literal, NamedTuple, Optional, TypeAlias, TypeVar, cast, overload
from google.protobuf.message import Message
from google.protobuf.descriptor import Descriptor, FieldDescriptor

TypeSpec: TypeAlias = (
    tuple[Literal['bool', 'str', 'bytes', 'float', 'empty', 'datetime', 'uptime', 'generic']]
    | tuple[Literal['int'], int, int]
    | tuple[Literal['named'], str]
    | tuple[Literal['list', 'set', 'option'], 'TypeSpec']
    | tuple[Literal['map'], 'TypeSpec', 'TypeSpec']
)
FieldSpec: TypeAlias = tuple[str, TypeSpec]
CaseSpec: TypeAlias = tuple[str, TypeSpec, tuple[str, str]]
DeclSpec: TypeAlias = (
    tuple[Literal['enum']]
    | tuple[Literal['alias'], TypeSpec]
    | tuple[Literal['data'], list[FieldSpec]]
    | tuple[Literal['union'], str, dict[str, CaseSpec]]
)
DeclarationSpec: TypeAlias = tuple[str, str, DeclSpec]

class MethodSpec(NamedTuple):
    request: str
    response: str
    parameters: tuple[FieldSpec, ...]
    success: FieldSpec | None
    is_result: bool
    frame: tuple[Literal['event', 'state'], TypeSpec] | None

V = TypeVar('V')

if TYPE_CHECKING:
    import cruzry1.thing_model_sample
    import rosa.behavior
    import rosa.behavior.system
    import rosa.data
    import rosa.geometry
    import rosa.hardware
    import rosa.service

_DECLS: dict[str, DeclarationSpec] = {
    "cruzry1.thing_model_sample.ThingModelSample": ("cruzry1.thing_model_sample.sample", "ThingModelSample", ('data', [])),
    "rosa.behavior.SkillExecutionGateway": ("rosa.behavior.internal.skill_execution_gateway", "SkillExecutionGateway", ('data', [])),
    "rosa.behavior.SkillHost": ("rosa.behavior.internal.skill_host", "SkillHost", ('data', [])),
    "rosa.behavior.SkillHostSessionError": ("rosa.behavior.internal.skill_host", "SkillHostSessionError", ('enum',)),
    "rosa.behavior.StartSkillExecutionError": ("rosa.behavior.internal.skill_host", "StartSkillExecutionError", ('enum',)),
    "rosa.behavior.RestoreSkillExecutionError": ("rosa.behavior.internal.skill_host", "RestoreSkillExecutionError", ('enum',)),
    "rosa.behavior.ControlSkillExecutionError": ("rosa.behavior.internal.skill_host", "ControlSkillExecutionError", ('enum',)),
    "rosa.behavior.SkillRegistry": ("rosa.behavior.internal.skill_registry", "SkillRegistry", ('data', [])),
    "rosa.behavior.RegisterSkillsError": ("rosa.behavior.internal.skill_registry", "RegisterSkillsError", ('enum',)),
    "rosa.behavior.ResumeSkillHostSessionError": ("rosa.behavior.internal.skill_registry", "ResumeSkillHostSessionError", ('enum',)),
    "rosa.behavior.UnregisterSkillsError": ("rosa.behavior.internal.skill_registry", "UnregisterSkillsError", ('enum',)),
    "rosa.behavior.SkillCatalog": ("rosa.behavior.skill_catalog", "SkillCatalog", ('data', [])),
    "rosa.behavior.SkillContext": ("rosa.behavior.skill_context", "SkillContext", ('data', [("execution", ('named', "rosa.behavior.SkillExecution"))])),
    "rosa.behavior.SkillReportingError": ("rosa.behavior.skill_context", "SkillReportingError", ('enum',)),
    "rosa.behavior.StartChildSkillError": ("rosa.behavior.skill_context", "StartChildSkillError", ('enum',)),
    "rosa.behavior.ChildSkillSchedulingError": ("rosa.behavior.skill_context", "ChildSkillSchedulingError", ('enum',)),
    "rosa.behavior.ChildSkillObservationError": ("rosa.behavior.skill_context", "ChildSkillObservationError", ('enum',)),
    "rosa.behavior.SkillLifecycle": ("rosa.behavior.skill_lifecycle", "SkillLifecycle", ('data', [])),
    "rosa.behavior.EStopAction": ("rosa.behavior.skill_lifecycle", "EStopAction", ('enum',)),
    "rosa.behavior.SkillSystemFailureReason": ("rosa.behavior.skill_lifecycle", "SkillSystemFailureReason", ('enum',)),
    "rosa.behavior.SkillFailureKind": ("rosa.behavior.skill_lifecycle", "SkillFailureKind", ('enum',)),
    "rosa.behavior.SkillFailure": ("rosa.behavior.skill_lifecycle", "SkillFailure", ('data', [("kind", ('named', "rosa.behavior.SkillFailureKind")), ("system_reason", ('option', ('named', "rosa.behavior.SkillSystemFailureReason"))), ("skill_failure", ('option', ('named', "rosa.behavior.JsonDocument")))])),
    "rosa.behavior.SkillStatus": ("rosa.behavior.skill_lifecycle", "SkillStatus", ('data', [("execution_id", ('named', "rosa.behavior.SkillExecutionId")), ("skill_ref", ('named', "rosa.behavior.SkillRef")), ("state", ('named', "rosa.behavior.SkillState")), ("progress", ('option', ('named', "rosa.behavior.JsonDocument"))), ("e_stop_action", ('option', ('named', "rosa.behavior.EStopAction"))), ("success_result", ('option', ('named', "rosa.behavior.JsonDocument"))), ("failure", ('option', ('named', "rosa.behavior.SkillFailure")))])),
    "rosa.behavior.SkillState": ("rosa.behavior.skill_lifecycle", "SkillState", ('enum',)),
    "rosa.behavior.SkillMetadata": ("rosa.behavior.skill_types", "SkillMetadata", ('data', [("skill_id", ('named', "rosa.behavior.SkillId")), ("version", ('option', ('int', 0, 4294967295))), ("tags", ('set', ('str',))), ("supports_pause", ('bool',)), ("supports_restore", ('bool',)), ("maximum_instances", ('option', ('int', 0, 4294967295))), ("instruction_schema", ('option', ('named', "rosa.behavior.JsonSchemaDocument"))), ("progress_schema", ('option', ('named', "rosa.behavior.JsonSchemaDocument"))), ("success_result_schema", ('option', ('named', "rosa.behavior.JsonSchemaDocument"))), ("failure_result_schema", ('option', ('named', "rosa.behavior.JsonSchemaDocument"))), ("view_route", ('option', ('str',)))])),
    "rosa.behavior.JsonSchemaDocument": ("rosa.behavior.skill_types", "JsonSchemaDocument", ('alias', ('str',))),
    "rosa.behavior.JsonDocument": ("rosa.behavior.skill_types", "JsonDocument", ('alias', ('str',))),
    "rosa.behavior.SkillPackageId": ("rosa.behavior.skill_types", "SkillPackageId", ('alias', ('str',))),
    "rosa.behavior.SkillId": ("rosa.behavior.skill_types", "SkillId", ('alias', ('str',))),
    "rosa.behavior.SkillExecutionId": ("rosa.behavior.skill_types", "SkillExecutionId", ('alias', ('str',))),
    "rosa.behavior.SkillHostSessionId": ("rosa.behavior.skill_types", "SkillHostSessionId", ('alias', ('str',))),
    "rosa.behavior.WorkflowId": ("rosa.behavior.skill_types", "WorkflowId", ('alias', ('str',))),
    "rosa.behavior.SkillKey": ("rosa.behavior.skill_types", "SkillKey", ('data', [("package_id", ('named', "rosa.behavior.SkillPackageId")), ("skill_id", ('named', "rosa.behavior.SkillId"))])),
    "rosa.behavior.QualifiedSkillMetadata": ("rosa.behavior.skill_types", "QualifiedSkillMetadata", ('data', [("package_id", ('named', "rosa.behavior.SkillPackageId")), ("metadata", ('named', "rosa.behavior.SkillMetadata"))])),
    "rosa.behavior.SkillRef": ("rosa.behavior.skill_types", "SkillRef", ('data', [("package_id", ('named', "rosa.behavior.SkillPackageId")), ("skill_id", ('named', "rosa.behavior.SkillId")), ("version", ('option', ('int', 0, 4294967295)))])),
    "rosa.behavior.SkillStarterKind": ("rosa.behavior.skill_types", "SkillStarterKind", ('enum',)),
    "rosa.behavior.SkillExecutionStarter": ("rosa.behavior.skill_types", "SkillExecutionStarter", ('data', [("kind", ('named', "rosa.behavior.SkillStarterKind")), ("actor_id", ('option', ('str',)))])),
    "rosa.behavior.SkillExecution": ("rosa.behavior.skill_types", "SkillExecution", ('data', [("id", ('named', "rosa.behavior.SkillExecutionId")), ("skill_ref", ('named', "rosa.behavior.SkillRef")), ("instruction", ('option', ('named', "rosa.behavior.JsonDocument"))), ("checkpoint", ('option', ('named', "rosa.behavior.JsonDocument"))), ("starter", ('named', "rosa.behavior.SkillExecutionStarter")), ("started_at", ('int', -9223372036854775808, 9223372036854775807))])),
    "rosa.behavior.system.SkillScheduler": ("rosa.behavior.system.skill_scheduler", "SkillScheduler", ('data', [])),
    "rosa.behavior.system.SkillObservationError": ("rosa.behavior.system.skill_scheduler", "SkillObservationError", ('enum',)),
    "rosa.behavior.system.StartSkillError": ("rosa.behavior.system.skill_scheduler", "StartSkillError", ('enum',)),
    "rosa.behavior.system.RestoreSkillError": ("rosa.behavior.system.skill_scheduler", "RestoreSkillError", ('enum',)),
    "rosa.behavior.system.SkillSchedulingError": ("rosa.behavior.system.skill_scheduler", "SkillSchedulingError", ('enum',)),
    "rosa.behavior.WorkflowScheduler": ("rosa.behavior.workflow_scheduler", "WorkflowScheduler", ('data', [])),
    "rosa.behavior.WorkflowObservationError": ("rosa.behavior.workflow_scheduler", "WorkflowObservationError", ('enum',)),
    "rosa.behavior.StartWorkflowError": ("rosa.behavior.workflow_scheduler", "StartWorkflowError", ('enum',)),
    "rosa.behavior.WorkflowSchedulingError": ("rosa.behavior.workflow_scheduler", "WorkflowSchedulingError", ('enum',)),
    "rosa.behavior.WorkflowStatus": ("rosa.behavior.workflow_scheduler", "WorkflowStatus", ('data', [("workflow_id", ('named', "rosa.behavior.WorkflowId")), ("state", ('named', "rosa.behavior.WorkflowState")), ("active_skill_status", ('option', ('named', "rosa.behavior.SkillStatus"))), ("failure", ('option', ('named', "rosa.behavior.SkillFailure")))])),
    "rosa.behavior.WorkflowState": ("rosa.behavior.workflow_scheduler", "WorkflowState", ('enum',)),
    "rosa.behavior.WorkflowStore": ("rosa.behavior.workflow_store", "WorkflowStore", ('data', [])),
    "rosa.behavior.CreateWorkflowInput": ("rosa.behavior.workflow_store", "CreateWorkflowInput", ('data', [("name", ('str',)), ("description", ('option', ('str',))), ("icon", ('option', ('str',))), ("spec", ('named', "rosa.behavior.WorkflowSpec"))])),
    "rosa.behavior.UpdateWorkflowInput": ("rosa.behavior.workflow_store", "UpdateWorkflowInput", ('data', [("name", ('str',)), ("description", ('option', ('str',))), ("icon", ('option', ('str',))), ("spec", ('named', "rosa.behavior.UpdateWorkflowSpec"))])),
    "rosa.behavior.UpdateWorkflowSpec": ("rosa.behavior.workflow_store", "UpdateWorkflowSpec", ('data', [("single_skill_preset_instruction", ('option', ('named', "rosa.behavior.JsonDocument"))), ("orchestrated", ('option', ('named', "rosa.behavior.OrchestratedWorkflowSpec")))])),
    "rosa.behavior.Workflow": ("rosa.behavior.workflow_store", "Workflow", ('data', [("id", ('named', "rosa.behavior.WorkflowId")), ("remote_id", ('option', ('str',))), ("name", ('str',)), ("description", ('option', ('str',))), ("icon", ('option', ('str',))), ("spec", ('named', "rosa.behavior.WorkflowSpec")), ("created_at", ('int', -9223372036854775808, 9223372036854775807)), ("updated_at", ('int', -9223372036854775808, 9223372036854775807))])),
    "rosa.behavior.WorkflowSpec": ("rosa.behavior.workflow_store", "WorkflowSpec", ('data', [("mode", ('named', "rosa.behavior.WorkflowMode")), ("single_skill", ('option', ('named', "rosa.behavior.SingleSkillWorkflowSpec"))), ("orchestrated", ('option', ('named', "rosa.behavior.OrchestratedWorkflowSpec")))])),
    "rosa.behavior.WorkflowMode": ("rosa.behavior.workflow_store", "WorkflowMode", ('enum',)),
    "rosa.behavior.SingleSkillWorkflowSpec": ("rosa.behavior.workflow_store", "SingleSkillWorkflowSpec", ('data', [("skill_ref", ('named', "rosa.behavior.SkillRef")), ("preset_instruction", ('option', ('named', "rosa.behavior.JsonDocument")))])),
    "rosa.behavior.OrchestratedWorkflowSpec": ("rosa.behavior.workflow_store", "OrchestratedWorkflowSpec", ('data', [("definition", ('named', "rosa.behavior.JsonDocument"))])),
    "rosa.behavior.CreateWorkflowError": ("rosa.behavior.workflow_store", "CreateWorkflowError", ('enum',)),
    "rosa.behavior.UpdateWorkflowError": ("rosa.behavior.workflow_store", "UpdateWorkflowError", ('enum',)),
    "rosa.behavior.DeleteWorkflowError": ("rosa.behavior.workflow_store", "DeleteWorkflowError", ('enum',)),
    "rosa.behavior.WorkflowChangeEvent": ("rosa.behavior.workflow_store", "WorkflowChangeEvent", ('data', [("kind", ('named', "rosa.behavior.WorkflowChangeKind")), ("workflow_ids", ('list', ('named', "rosa.behavior.WorkflowId"))), ("occurred_at", ('int', -9223372036854775808, 9223372036854775807))])),
    "rosa.behavior.WorkflowChangeKind": ("rosa.behavior.workflow_store", "WorkflowChangeKind", ('enum',)),
    "rosa.data.Inbox": ("rosa.data.inbox", "Inbox", ('data', [("id", ('str',)), ("type_", ('str',))])),
    "rosa.data.InboxItem": ("rosa.data.inbox", "InboxItem", ('data', [("id", ('str',)), ("type_", ('str',)), ("sequence", ('named', "rosa.data.SequenceNumber")), ("revision", ('int', 0, 4294967295))])),
    "rosa.data.PendingInboxItem": ("rosa.data.inbox", "PendingInboxItem", ('data', [("item", ('named', "rosa.data.InboxItem")), ("changed_at", ('int', -9223372036854775808, 9223372036854775807)), ("deleted", ('bool',))])),
    "rosa.data.SequenceNumber": ("rosa.data.inbox", "SequenceNumber", ('alias', ('int', 0, 18446744073709551615))),
    "rosa.data.ItemPayload": ("rosa.data.inbox", "ItemPayload", ('data', [("sequence", ('named', "rosa.data.SequenceNumber")), ("payload", ('bytes',))])),
    "rosa.data.InboxService": ("rosa.data.inbox", "InboxService", ('data', [])),
    "rosa.data.TransferTask": ("rosa.data.transfer", "TransferTask", ('data', [("label", ('str',)), ("type_", ('named', "rosa.data.TransferType")), ("config", ('named', "rosa.data.TransferConfig"))])),
    "rosa.data.TransferType": ("rosa.data.transfer", "TransferType", ('enum',)),
    "rosa.data.TransferConfig": ("rosa.data.transfer", "TransferConfig", ('data', [("source", ('str',)), ("destination", ('str',)), ("checksum", ('option', ('named', "rosa.data.TransferChecksum"))), ("overwrite", ('option', ('bool',)))])),
    "rosa.data.TransferChecksum": ("rosa.data.transfer", "TransferChecksum", ('data', [("algorithm", ('named', "rosa.data.TransferChecksumAlgorithm")), ("value", ('str',))])),
    "rosa.data.TransferChecksumAlgorithm": ("rosa.data.transfer", "TransferChecksumAlgorithm", ('enum',)),
    "rosa.data.TransferState": ("rosa.data.transfer", "TransferState", ('enum',)),
    "rosa.data.TransferProgress": ("rosa.data.transfer", "TransferProgress", ('data', [("transferred_bytes", ('int', 0, 18446744073709551615)), ("total_bytes", ('option', ('int', 0, 18446744073709551615)))])),
    "rosa.data.TransferStatus": ("rosa.data.transfer", "TransferStatus", ('data', [("state", ('named', "rosa.data.TransferState")), ("progress", ('named', "rosa.data.TransferProgress")), ("speed_bytes_per_second", ('option', ('int', 0, 18446744073709551615))), ("aborted_cause", ('option', ('named', "rosa.data.AbortedCause")))])),
    "rosa.data.AbortedCause": ("rosa.data.transfer", "AbortedCause", ('enum',)),
    "rosa.geometry.Point": ("rosa.geometry.geometry_types", "Point", ('data', [("x", ('float',)), ("y", ('float',)), ("z", ('float',))])),
    "rosa.geometry.Vector3": ("rosa.geometry.geometry_types", "Vector3", ('data', [("x", ('float',)), ("y", ('float',)), ("z", ('float',))])),
    "rosa.geometry.Quaternion": ("rosa.geometry.geometry_types", "Quaternion", ('data', [("x", ('float',)), ("y", ('float',)), ("z", ('float',)), ("w", ('float',))])),
    "rosa.geometry.Pose": ("rosa.geometry.geometry_types", "Pose", ('data', [("position", ('named', "rosa.geometry.Point")), ("orientation", ('named', "rosa.geometry.Quaternion"))])),
    "rosa.geometry.Twist": ("rosa.geometry.geometry_types", "Twist", ('data', [("linear", ('named', "rosa.geometry.Vector3")), ("angular", ('named', "rosa.geometry.Vector3"))])),
    "rosa.geometry.PoseWithCovariance": ("rosa.geometry.geometry_types", "PoseWithCovariance", ('data', [("pose", ('named', "rosa.geometry.Pose")), ("covariance", ('option', ('list', ('float',))))])),
    "rosa.geometry.TwistWithCovariance": ("rosa.geometry.geometry_types", "TwistWithCovariance", ('data', [("twist", ('named', "rosa.geometry.Twist")), ("covariance", ('option', ('list', ('float',))))])),
    "rosa.hardware.Camera": ("rosa.hardware.camera", "Camera", ('data', [("camera_id", ('str',))])),
    "rosa.hardware.CameraService": ("rosa.hardware.camera", "CameraService", ('data', [])),
    "rosa.hardware.CameraDeviceInfo": ("rosa.hardware.camera", "CameraDeviceInfo", ('data', [("camera_id", ('str',)), ("type_", ('named', "rosa.hardware.CameraType")), ("vendor", ('option', ('str',))), ("model", ('option', ('str',))), ("supported_streams", ('list', ('named', "rosa.hardware.StreamDescriptor")))])),
    "rosa.hardware.CameraType": ("rosa.hardware.camera", "CameraType", ('enum',)),
    "rosa.hardware.StreamDescriptor": ("rosa.hardware.camera", "StreamDescriptor", ('data', [("stream_id", ('str',)), ("type_", ('named', "rosa.hardware.StreamType")), ("viewpoint", ('named', "rosa.hardware.Viewpoint"))])),
    "rosa.hardware.StreamType": ("rosa.hardware.camera", "StreamType", ('enum',)),
    "rosa.hardware.Viewpoint": ("rosa.hardware.camera", "Viewpoint", ('enum',)),
    "rosa.hardware.CameraControlError": ("rosa.hardware.camera", "CameraControlError", ('enum',)),
    "rosa.hardware.CameraStatus": ("rosa.hardware.camera", "CameraStatus", ('data', [("camera_id", ('str',)), ("timestamp", ('int', -9223372036854775808, 9223372036854775807)), ("state", ('named', "rosa.hardware.CameraState")), ("active_streams", ('list', ('str',)))])),
    "rosa.hardware.CameraState": ("rosa.hardware.camera", "CameraState", ('enum',)),
    "rosa.hardware.StreamControlError": ("rosa.hardware.camera", "StreamControlError", ('enum',)),
    "rosa.hardware.CameraFrame": ("rosa.hardware.camera", "CameraFrame", ('data', [("stream_id", ('str',)), ("frame_id", ('str',)), ("timestamp", ('int', -9223372036854775808, 9223372036854775807)), ("height", ('int', 0, 4294967295)), ("width", ('int', 0, 4294967295)), ("encoding", ('str',)), ("is_big_endian", ('bool',)), ("step", ('int', 0, 4294967295)), ("data", ('bytes',))])),
    "rosa.hardware.CaptureError": ("rosa.hardware.camera", "CaptureError", ('enum',)),
    "rosa.hardware.StreamProfile": ("rosa.hardware.camera", "StreamProfile", ('data', [("stream_id", ('str',)), ("type_", ('named', "rosa.hardware.StreamType")), ("viewpoint", ('named', "rosa.hardware.Viewpoint")), ("width", ('int', 0, 4294967295)), ("height", ('int', 0, 4294967295)), ("frame_rate", ('int', 0, 4294967295)), ("encoding", ('str',))])),
    "rosa.hardware.StreamProfileError": ("rosa.hardware.camera", "StreamProfileError", ('enum',)),
    "rosa.hardware.StreamSettings": ("rosa.hardware.camera", "StreamSettings", ('data', [("stream_id", ('str',)), ("auto_exposure", ('option', ('bool',))), ("exposure_time_us", ('option', ('int', 0, 4294967295))), ("gain", ('option', ('float',))), ("auto_white_balance", ('option', ('bool',))), ("white_balance_temperature", ('option', ('int', 0, 4294967295)))])),
    "rosa.hardware.StreamSettingsError": ("rosa.hardware.camera", "StreamSettingsError", ('enum',)),
    "rosa.hardware.CameraCalibration": ("rosa.hardware.camera", "CameraCalibration", ('data', [("stream_id", ('str',)), ("frame_id", ('str',)), ("timestamp", ('int', -9223372036854775808, 9223372036854775807)), ("height", ('int', 0, 4294967295)), ("width", ('int', 0, 4294967295)), ("distortion_model", ('str',)), ("d", ('list', ('float',))), ("k", ('list', ('float',))), ("r", ('list', ('float',))), ("p", ('list', ('float',))), ("binning_x", ('int', 0, 4294967295)), ("binning_y", ('int', 0, 4294967295)), ("roi", ('named', "rosa.hardware.RegionOfInterest"))])),
    "rosa.hardware.RegionOfInterest": ("rosa.hardware.camera", "RegionOfInterest", ('data', [("x_offset", ('int', 0, 4294967295)), ("y_offset", ('int', 0, 4294967295)), ("height", ('int', 0, 4294967295)), ("width", ('int', 0, 4294967295)), ("do_rectify", ('bool',))])),
    "rosa.hardware.CalibrationError": ("rosa.hardware.camera", "CalibrationError", ('enum',)),
    "rosa.hardware.Chassis": ("rosa.hardware.chassis", "Chassis", ('data', [])),
    "rosa.hardware.ChassisVelocity": ("rosa.hardware.chassis", "ChassisVelocity", ('data', [("linear_x", ('float',)), ("linear_y", ('float',)), ("angular_z", ('float',))])),
    "rosa.hardware.ChassisDeviceInfo": ("rosa.hardware.chassis", "ChassisDeviceInfo", ('data', [("chassis_id", ('str',)), ("kinematic_type", ('named', "rosa.hardware.ChassisKinematicType")), ("max_linear_speed_x", ('float',)), ("max_linear_speed_y", ('float',)), ("max_angular_speed_z", ('float',)), ("wheel_base", ('option', ('float',))), ("track_width", ('option', ('float',)))])),
    "rosa.hardware.ChassisKinematicType": ("rosa.hardware.chassis", "ChassisKinematicType", ('enum',)),
    "rosa.hardware.ChassisStatus": ("rosa.hardware.chassis", "ChassisStatus", ('data', [("timestamp", ('int', -9223372036854775808, 9223372036854775807)), ("mode", ('named', "rosa.hardware.ChassisMode")), ("moving", ('bool',)), ("estop", ('bool',)), ("fault", ('bool',))])),
    "rosa.hardware.ChassisMode": ("rosa.hardware.chassis", "ChassisMode", ('enum',)),
    "rosa.hardware.Odometry": ("rosa.hardware.chassis", "Odometry", ('data', [("timestamp", ('int', -9223372036854775808, 9223372036854775807)), ("frame_id", ('str',)), ("child_frame_id", ('str',)), ("pose", ('named', "rosa.geometry.PoseWithCovariance")), ("twist", ('named', "rosa.geometry.TwistWithCovariance"))])),
    "rosa.hardware.DriveError": ("rosa.hardware.chassis", "DriveError", ('enum',)),
    "rosa.hardware.FreeDriveError": ("rosa.hardware.chassis", "FreeDriveError", ('enum',)),
    "rosa.hardware.ParkError": ("rosa.hardware.chassis", "ParkError", ('enum',)),
    "rosa.hardware.ResetEstopError": ("rosa.hardware.chassis", "ResetEstopError", ('enum',)),
    "rosa.hardware.ResetOdometryError": ("rosa.hardware.chassis", "ResetOdometryError", ('enum',)),
    "rosa.hardware.ImuSensor": ("rosa.hardware.imu", "ImuSensor", ('data', [("sensor_id", ('str',))])),
    "rosa.hardware.ImuSensorService": ("rosa.hardware.imu", "ImuSensorService", ('data', [])),
    "rosa.hardware.ImuMeasurement": ("rosa.hardware.imu", "ImuMeasurement", ('data', [("sensor_id", ('str',)), ("frame_id", ('str',)), ("timestamp", ('int', -9223372036854775808, 9223372036854775807)), ("linear_acceleration", ('named', "rosa.geometry.Vector3")), ("linear_acceleration_covariance", ('option', ('list', ('float',)))), ("angular_velocity", ('named', "rosa.geometry.Vector3")), ("angular_velocity_covariance", ('option', ('list', ('float',)))), ("orientation", ('option', ('named', "rosa.geometry.Quaternion"))), ("orientation_covariance", ('option', ('list', ('float',)))), ("magnetic_field", ('option', ('named', "rosa.geometry.Vector3"))), ("magnetic_field_covariance", ('option', ('list', ('float',)))), ("temperature", ('option', ('float',)))])),
    "rosa.hardware.ImuDeviceInfo": ("rosa.hardware.imu", "ImuDeviceInfo", ('data', [("sensor_id", ('str',)), ("vendor", ('option', ('str',))), ("model", ('option', ('str',))), ("nominal_rate_hz", ('float',)), ("supports_orientation", ('bool',)), ("supports_magnetometer", ('bool',)), ("supports_temperature", ('bool',))])),
    "rosa.hardware.ImuSensorStatus": ("rosa.hardware.imu", "ImuSensorStatus", ('data', [("sensor_id", ('str',)), ("timestamp", ('int', -9223372036854775808, 9223372036854775807)), ("state", ('named', "rosa.hardware.ImuSensorState"))])),
    "rosa.hardware.ImuSensorState": ("rosa.hardware.imu", "ImuSensorState", ('enum',)),
    "rosa.hardware.ImuCalibrationError": ("rosa.hardware.imu", "ImuCalibrationError", ('enum',)),
    "rosa.hardware.JointGroupController": ("rosa.hardware.joint", "JointGroupController", ('data', [("name", ('str',)), ("joint_ids", ('list', ('str',)))])),
    "rosa.hardware.EnableJointError": ("rosa.hardware.joint", "EnableJointError", ('enum',)),
    "rosa.hardware.JointStatusGroup": ("rosa.hardware.joint", "JointStatusGroup", ('data', [("sequence", ('int', 0, 18446744073709551615)), ("statuses", ('list', ('named', "rosa.hardware.JointStatus"))), ("timestamp", ('uptime',))])),
    "rosa.hardware.JointStatus": ("rosa.hardware.joint", "JointStatus", ('data', [("joint_id", ('str',)), ("enabled", ('bool',)), ("moving", ('bool',)), ("estop", ('bool',)), ("fault", ('bool',))])),
    "rosa.hardware.JointStateGroup": ("rosa.hardware.joint", "JointStateGroup", ('data', [("sequence", ('int', 0, 18446744073709551615)), ("states", ('list', ('named', "rosa.hardware.JointState"))), ("timestamp", ('uptime',))])),
    "rosa.hardware.JointState": ("rosa.hardware.joint", "JointState", ('data', [("joint_id", ('str',)), ("position", ('float',)), ("velocity", ('option', ('float',))), ("effort", ('option', ('float',)))])),
    "rosa.hardware.JointTarget": ("rosa.hardware.joint", "JointTarget", ('data', [("joint_id", ('str',)), ("position", ('option', ('float',))), ("velocity", ('option', ('float',))), ("effort", ('option', ('float',)))])),
    "rosa.hardware.SetJointTargetError": ("rosa.hardware.joint", "SetJointTargetError", ('enum',)),
    "rosa.hardware.JointControlService": ("rosa.hardware.joint", "JointControlService", ('data', [])),
    "rosa.hardware.Lidar2DSensor": ("rosa.hardware.lidar_2d", "Lidar2DSensor", ('data', [("sensor_id", ('str',))])),
    "rosa.hardware.Lidar2DSensorService": ("rosa.hardware.lidar_2d", "Lidar2DSensorService", ('data', [])),
    "rosa.hardware.Lidar2DDeviceInfo": ("rosa.hardware.lidar_2d", "Lidar2DDeviceInfo", ('data', [("sensor_id", ('str',)), ("vendor", ('option', ('str',))), ("model", ('option', ('str',))), ("min_frequency", ('float',)), ("max_frequency", ('float',)), ("min_range", ('float',)), ("max_range", ('float',)), ("supports_intensity", ('bool',))])),
    "rosa.hardware.Lidar2DStatus": ("rosa.hardware.lidar_2d", "Lidar2DStatus", ('data', [("sensor_id", ('str',)), ("timestamp", ('int', -9223372036854775808, 9223372036854775807)), ("state", ('named', "rosa.hardware.Lidar2DState")), ("current_frequency", ('float',)), ("motor_rpm", ('option', ('float',)))])),
    "rosa.hardware.Lidar2DState": ("rosa.hardware.lidar_2d", "Lidar2DState", ('enum',)),
    "rosa.hardware.LaserScan": ("rosa.hardware.lidar_2d", "LaserScan", ('data', [("sensor_id", ('str',)), ("frame_id", ('str',)), ("timestamp", ('int', -9223372036854775808, 9223372036854775807)), ("angle_min", ('float',)), ("angle_max", ('float',)), ("angle_increment", ('float',)), ("time_increment", ('float',)), ("scan_time", ('float',)), ("range_min", ('float',)), ("range_max", ('float',)), ("ranges", ('list', ('float',))), ("intensities", ('list', ('float',)))])),
    "rosa.hardware.ScanControlError": ("rosa.hardware.lidar_2d", "ScanControlError", ('enum',)),
    "rosa.hardware.ScanFrequencyError": ("rosa.hardware.lidar_2d", "ScanFrequencyError", ('enum',)),
    "rosa.motion.MotionExecutor": ("rosa.motion.motion", "MotionExecutor", ('data', [])),
    "rosa.motion.ExecutionId": ("rosa.motion.motion", "ExecutionId", ('alias', ('str',))),
    "rosa.motion.ExecutionOptions": ("rosa.motion.motion", "ExecutionOptions", ('data', [("max_velocity_scaling_factor", ('option', ('float',))), ("max_acceleration_scaling_factor", ('option', ('float',))), ("blend_radius_m", ('option', ('float',))), ("planning_group", ('option', ('str',))), ("allow_replanning", ('option', ('bool',))), ("position_tolerance_m", ('option', ('float',))), ("orientation_tolerance_rad", ('option', ('float',))), ("extensions", ('map', ('str',), ('str',)))])),
    "rosa.motion.ExecutionStatus": ("rosa.motion.motion", "ExecutionStatus", ('data', [("state", ('named', "rosa.motion.ExecutionState")), ("execution_id", ('option', ('named', "rosa.motion.ExecutionId"))), ("action_name", ('option', ('str',))), ("execution_options", ('option', ('named', "rosa.motion.ExecutionOptions"))), ("failure_reason", ('option', ('named', "rosa.motion.ExecutionFailureReason")))])),
    "rosa.motion.ExecutionState": ("rosa.motion.motion", "ExecutionState", ('enum',)),
    "rosa.motion.ExecutionFailureReason": ("rosa.motion.motion", "ExecutionFailureReason", ('enum',)),
    "rosa.motion.ActionStartError": ("rosa.motion.motion", "ActionStartError", ('enum',)),
    "rosa.motion.ExecutionControlError": ("rosa.motion.motion", "ExecutionControlError", ('enum',)),
    "rosa.service.SessionInfo": ("rosa.service.internal.registration_service", "SessionInfo", ('data', [("session_id", ('str',)), ("heartbeat_interval", ('int', -9223372036854775808, 9223372036854775807))])),
    "rosa.service.RegistrationService": ("rosa.service.internal.registration_service", "RegistrationService", ('data', [])),
    "rosa.service.ServiceResolver": ("rosa.service.discovery", "ServiceResolver", ('data', [])),
    "rosa.service.ResolveError": ("rosa.service.discovery", "ResolveError", ('enum',)),
    "rosa.service.ServiceRegistrar": ("rosa.service.registration", "ServiceRegistrar", ('data', [])),
    "rosa.service.RegisterServiceError": ("rosa.service.registration", "RegisterServiceError", ('enum',)),
    "rosa.service.ServiceStateReportingError": ("rosa.service.registration", "ServiceStateReportingError", ('enum',)),
    "rosa.service.ServiceContext": ("rosa.service.service_context", "ServiceContext", ('data', [])),
    "rosa.service.ServiceKey": ("rosa.service.service_types", "ServiceKey", ('data', [("ns", ('str',)), ("name", ('str',)), ("instance", ('str',))])),
    "rosa.service.EndpointScope": ("rosa.service.service_types", "EndpointScope", ('enum',)),
    "rosa.service.EndpointKind": ("rosa.service.service_types", "EndpointKind", ('enum',)),
    "rosa.service.GrpcLocator": ("rosa.service.service_types", "GrpcLocator", ('data', [("host", ('str',)), ("port", ('int', 0, 4294967295)), ("service_fqn", ('str',))])),
    "rosa.service.Iceoryx2Locator": ("rosa.service.service_types", "Iceoryx2Locator", ('data', [("domain", ('str',)), ("service_name", ('str',))])),
    "rosa.service.Endpoint": ("rosa.service.service_types", "Endpoint", ('data', [("id", ('str',)), ("scope", ('named', "rosa.service.EndpointScope")), ("kind", ('named', "rosa.service.EndpointKind")), ("grpc", ('option', ('named', "rosa.service.GrpcLocator"))), ("iceoryx2", ('option', ('named', "rosa.service.Iceoryx2Locator")))])),
    "rosa.service.ServiceDescriptor": ("rosa.service.service_types", "ServiceDescriptor", ('data', [("endpoints", ('list', ('named', "rosa.service.Endpoint"))), ("attributes", ('map', ('str',), ('str',)))])),
    "rosa.service.ServiceState": ("rosa.service.service_types", "ServiceState", ('enum',)),
    "rosa.service.JsonSchemaDocument": ("rosa.service.service_types", "JsonSchemaDocument", ('alias', ('str',))),
    "rosa.service.JsonDocument": ("rosa.service.service_types", "JsonDocument", ('alias', ('str',))),
    "rosa.service.ServiceMetadata": ("rosa.service.service_types", "ServiceMetadata", ('data', [("name", ('str',)), ("version", ('option', ('int', 0, 4294967295))), ("config_schema", ('option', ('named', "rosa.service.JsonSchemaDocument")))])),
    "rosa.vision.Classifier": ("rosa.vision.classifier", "Classifier", ('data', [])),
    "rosa.vision.Classification": ("rosa.vision.classifier", "Classification", ('data', [("header", ('named', "rosa.vision.Header")), ("results", ('list', ('named', "rosa.vision.ObjectHypothesis")))])),
    "rosa.vision.ClassificationOptions": ("rosa.vision.classifier", "ClassificationOptions", ('data', [("min_score_threshold", ('option', ('float',))), ("top_k", ('option', ('int', 0, 4294967295))), ("target_classes", ('option', ('list', ('str',)))), ("extensions", ('map', ('str',), ('str',)))])),
    "rosa.vision.ObjectDetector": ("rosa.vision.object_detector", "ObjectDetector", ('data', [])),
    "rosa.vision.Detection2D": ("rosa.vision.object_detector", "Detection2D", ('data', [("header", ('named', "rosa.vision.Header")), ("results", ('list', ('named', "rosa.vision.ObjectHypothesisWithPose"))), ("bbox", ('named', "rosa.vision.BoundingBox2D")), ("id", ('option', ('str',)))])),
    "rosa.vision.Detection2DArray": ("rosa.vision.object_detector", "Detection2DArray", ('data', [("header", ('named', "rosa.vision.Header")), ("detections", ('list', ('named', "rosa.vision.Detection2D")))])),
    "rosa.vision.Detection3D": ("rosa.vision.object_detector", "Detection3D", ('data', [("header", ('named', "rosa.vision.Header")), ("results", ('list', ('named', "rosa.vision.ObjectHypothesisWithPose"))), ("bbox", ('named', "rosa.vision.BoundingBox3D")), ("id", ('option', ('str',)))])),
    "rosa.vision.Detection3DArray": ("rosa.vision.object_detector", "Detection3DArray", ('data', [("header", ('named', "rosa.vision.Header")), ("detections", ('list', ('named', "rosa.vision.Detection3D")))])),
    "rosa.vision.DetectionOptions": ("rosa.vision.object_detector", "DetectionOptions", ('data', [("min_score_threshold", ('option', ('float',))), ("nms_iou_threshold", ('option', ('float',))), ("max_detections", ('option', ('int', 0, 4294967295))), ("target_classes", ('option', ('list', ('str',)))), ("roi2_d", ('option', ('named', "rosa.vision.BoundingBox2D"))), ("roi3_d", ('option', ('named', "rosa.vision.BoundingBox3D"))), ("target_frame_id", ('option', ('str',))), ("sort_order", ('option', ('named', "rosa.vision.DetectionSortOrder"))), ("extensions", ('map', ('str',), ('str',)))])),
    "rosa.vision.SemanticSegmenter": ("rosa.vision.semantic_segmenter", "SemanticSegmenter", ('data', [])),
    "rosa.vision.VisionClass": ("rosa.vision.semantic_segmenter", "VisionClass", ('data', [("class_id", ('int', 0, 65535)), ("class_name", ('str',))])),
    "rosa.vision.LabelInfo": ("rosa.vision.semantic_segmenter", "LabelInfo", ('data', [("header", ('named', "rosa.vision.Header")), ("class_map", ('list', ('named', "rosa.vision.VisionClass"))), ("threshold", ('float',))])),
    "rosa.vision.SegmentationMask": ("rosa.vision.semantic_segmenter", "SegmentationMask", ('data', [("header", ('named', "rosa.vision.Header")), ("height", ('int', 0, 4294967295)), ("width", ('int', 0, 4294967295)), ("encoding", ('str',)), ("step", ('int', 0, 4294967295)), ("data", ('list', ('int', 0, 255)))])),
    "rosa.vision.SegmentationOptions": ("rosa.vision.semantic_segmenter", "SegmentationOptions", ('data', [("min_confidence_threshold", ('option', ('float',))), ("target_classes", ('option', ('list', ('str',)))), ("roi2_d", ('option', ('named', "rosa.vision.BoundingBox2D"))), ("extensions", ('map', ('str',), ('str',)))])),
    "rosa.vision.Header": ("rosa.vision.vision_types", "Header", ('data', [("stamp_nanoseconds", ('int', -2147483648, 2147483647)), ("frame_id", ('str',))])),
    "rosa.vision.ObjectHypothesis": ("rosa.vision.vision_types", "ObjectHypothesis", ('data', [("class_id", ('str',)), ("score", ('float',))])),
    "rosa.vision.ObjectHypothesisWithPose": ("rosa.vision.vision_types", "ObjectHypothesisWithPose", ('data', [("hypothesis", ('named', "rosa.vision.ObjectHypothesis")), ("pose", ('named', "rosa.geometry.PoseWithCovariance"))])),
    "rosa.vision.Point2D": ("rosa.vision.vision_types", "Point2D", ('data', [("x", ('float',)), ("y", ('float',))])),
    "rosa.vision.Pose2D": ("rosa.vision.vision_types", "Pose2D", ('data', [("position", ('named', "rosa.vision.Point2D")), ("theta", ('float',))])),
    "rosa.vision.BoundingBox2D": ("rosa.vision.vision_types", "BoundingBox2D", ('data', [("center", ('named', "rosa.vision.Pose2D")), ("size_x", ('float',)), ("size_y", ('float',))])),
    "rosa.vision.BoundingBox3D": ("rosa.vision.vision_types", "BoundingBox3D", ('data', [("center", ('named', "rosa.geometry.Pose")), ("size", ('named', "rosa.geometry.Vector3"))])),
    "rosa.vision.VisionProfile": ("rosa.vision.vision_types", "VisionProfile", ('data', [("name", ('str',)), ("description", ('option', ('str',))), ("supported_classes", ('list', ('str',))), ("acquisition", ('named', "rosa.vision.AcquisitionPreset")), ("preprocessing", ('named', "rosa.vision.PreprocessingPreset")), ("default_min_score_threshold", ('float',)), ("default_max_results", ('option', ('int', 0, 4294967295))), ("default_target_frame_id", ('option', ('str',))), ("default_sort_order", ('named', "rosa.vision.DetectionSortOrder")), ("extensions", ('map', ('str',), ('str',)))])),
    "rosa.vision.AcquisitionPreset": ("rosa.vision.vision_types", "AcquisitionPreset", ('data', [("exposure_mode", ('named', "rosa.vision.ExposureMode")), ("exposure_times_us", ('list', ('float',))), ("gain_db", ('option', ('float',))), ("projector_intensity", ('option', ('float',)))])),
    "rosa.vision.ExposureMode": ("rosa.vision.vision_types", "ExposureMode", ('enum',)),
    "rosa.vision.PreprocessingPreset": ("rosa.vision.vision_types", "PreprocessingPreset", ('data', [("default_roi2_d", ('option', ('named', "rosa.vision.BoundingBox2D"))), ("default_roi3_d", ('option', ('named', "rosa.vision.BoundingBox3D"))), ("voxel_size_m", ('option', ('float',))), ("remove_background_plane", ('bool',))])),
    "rosa.vision.DetectionSortOrder": ("rosa.vision.vision_types", "DetectionSortOrder", ('enum',)),
    "rosa.vision.VisionStatus": ("rosa.vision.vision_types", "VisionStatus", ('data', [("state", ('named', "rosa.vision.VisionState")), ("sensor_name", ('option', ('str',))), ("sensor_frame_id", ('option', ('str',))), ("active_profile_name", ('option', ('str',))), ("frame_rate_hz", ('option', ('float',))), ("last_inference_latency_ms", ('option', ('float',))), ("failure_reason", ('option', ('named', "rosa.vision.VisionFailureReason")))])),
    "rosa.vision.VisionState": ("rosa.vision.vision_types", "VisionState", ('enum',)),
    "rosa.vision.VisionFailureReason": ("rosa.vision.vision_types", "VisionFailureReason", ('enum',)),
    "rosa.vision.VisionError": ("rosa.vision.vision_types", "VisionError", ('enum',)),
}

_FIELDS: dict[str, dict[str, FieldSpec]] = {
    "AcquisitionPreset": {
        "exposure_mode": ("exposure_mode", ('named', "rosa.vision.ExposureMode")),
        "exposure_times_us": ("exposure_times_us", ('list', ('float',))),
        "gain_db": ("gain_db", ('option', ('float',))),
        "projector_intensity": ("projector_intensity", ('option', ('float',))),
    },
    "BoundingBox2D": {
        "center": ("center", ('named', "rosa.vision.Pose2D")),
        "size_x": ("size_x", ('float',)),
        "size_y": ("size_y", ('float',)),
    },
    "BoundingBox3D": {
        "center": ("center", ('named', "rosa.geometry.Pose")),
        "size": ("size", ('named', "rosa.geometry.Vector3")),
    },
    "CameraCalibration": {
        "binning_x": ("binning_x", ('int', 0, 4294967295)),
        "binning_y": ("binning_y", ('int', 0, 4294967295)),
        "d": ("d", ('list', ('float',))),
        "distortion_model": ("distortion_model", ('str',)),
        "frame_id": ("frame_id", ('str',)),
        "height": ("height", ('int', 0, 4294967295)),
        "k": ("k", ('list', ('float',))),
        "p": ("p", ('list', ('float',))),
        "r": ("r", ('list', ('float',))),
        "roi": ("roi", ('named', "rosa.hardware.RegionOfInterest")),
        "stream_id": ("stream_id", ('str',)),
        "timestamp": ("timestamp", ('int', -9223372036854775808, 9223372036854775807)),
        "width": ("width", ('int', 0, 4294967295)),
    },
    "CameraDeviceInfo": {
        "camera_id": ("camera_id", ('str',)),
        "model": ("model", ('option', ('str',))),
        "supported_streams": ("supported_streams", ('list', ('named', "rosa.hardware.StreamDescriptor"))),
        "type": ("type_", ('named', "rosa.hardware.CameraType")),
        "vendor": ("vendor", ('option', ('str',))),
    },
    "CameraFrame": {
        "data": ("data", ('bytes',)),
        "encoding": ("encoding", ('str',)),
        "frame_id": ("frame_id", ('str',)),
        "height": ("height", ('int', 0, 4294967295)),
        "is_big_endian": ("is_big_endian", ('bool',)),
        "step": ("step", ('int', 0, 4294967295)),
        "stream_id": ("stream_id", ('str',)),
        "timestamp": ("timestamp", ('int', -9223372036854775808, 9223372036854775807)),
        "width": ("width", ('int', 0, 4294967295)),
    },
    "CameraStatus": {
        "active_streams": ("active_streams", ('list', ('str',))),
        "camera_id": ("camera_id", ('str',)),
        "state": ("state", ('named', "rosa.hardware.CameraState")),
        "timestamp": ("timestamp", ('int', -9223372036854775808, 9223372036854775807)),
    },
    "ChassisDeviceInfo": {
        "chassis_id": ("chassis_id", ('str',)),
        "kinematic_type": ("kinematic_type", ('named', "rosa.hardware.ChassisKinematicType")),
        "max_angular_speed_z": ("max_angular_speed_z", ('float',)),
        "max_linear_speed_x": ("max_linear_speed_x", ('float',)),
        "max_linear_speed_y": ("max_linear_speed_y", ('float',)),
        "track_width": ("track_width", ('option', ('float',))),
        "wheel_base": ("wheel_base", ('option', ('float',))),
    },
    "ChassisStatus": {
        "estop": ("estop", ('bool',)),
        "fault": ("fault", ('bool',)),
        "mode": ("mode", ('named', "rosa.hardware.ChassisMode")),
        "moving": ("moving", ('bool',)),
        "timestamp": ("timestamp", ('int', -9223372036854775808, 9223372036854775807)),
    },
    "ChassisVelocity": {
        "angular_z": ("angular_z", ('float',)),
        "linear_x": ("linear_x", ('float',)),
        "linear_y": ("linear_y", ('float',)),
    },
    "Classification": {
        "header": ("header", ('named', "rosa.vision.Header")),
        "results": ("results", ('list', ('named', "rosa.vision.ObjectHypothesis"))),
    },
    "ClassificationOptions": {
        "extensions": ("extensions", ('map', ('str',), ('str',))),
        "min_score_threshold": ("min_score_threshold", ('option', ('float',))),
        "target_classes": ("target_classes", ('option', ('list', ('str',)))),
        "top_k": ("top_k", ('option', ('int', 0, 4294967295))),
    },
    "CreateWorkflowInput": {
        "description": ("description", ('option', ('str',))),
        "icon": ("icon", ('option', ('str',))),
        "name": ("name", ('str',)),
        "spec": ("spec", ('named', "rosa.behavior.WorkflowSpec")),
    },
    "Detection2D": {
        "bbox": ("bbox", ('named', "rosa.vision.BoundingBox2D")),
        "header": ("header", ('named', "rosa.vision.Header")),
        "id": ("id", ('option', ('str',))),
        "results": ("results", ('list', ('named', "rosa.vision.ObjectHypothesisWithPose"))),
    },
    "Detection2DArray": {
        "detections": ("detections", ('list', ('named', "rosa.vision.Detection2D"))),
        "header": ("header", ('named', "rosa.vision.Header")),
    },
    "Detection3D": {
        "bbox": ("bbox", ('named', "rosa.vision.BoundingBox3D")),
        "header": ("header", ('named', "rosa.vision.Header")),
        "id": ("id", ('option', ('str',))),
        "results": ("results", ('list', ('named', "rosa.vision.ObjectHypothesisWithPose"))),
    },
    "Detection3DArray": {
        "detections": ("detections", ('list', ('named', "rosa.vision.Detection3D"))),
        "header": ("header", ('named', "rosa.vision.Header")),
    },
    "DetectionOptions": {
        "extensions": ("extensions", ('map', ('str',), ('str',))),
        "max_detections": ("max_detections", ('option', ('int', 0, 4294967295))),
        "min_score_threshold": ("min_score_threshold", ('option', ('float',))),
        "nms_iou_threshold": ("nms_iou_threshold", ('option', ('float',))),
        "roi2_d": ("roi2_d", ('option', ('named', "rosa.vision.BoundingBox2D"))),
        "roi3_d": ("roi3_d", ('option', ('named', "rosa.vision.BoundingBox3D"))),
        "sort_order": ("sort_order", ('option', ('named', "rosa.vision.DetectionSortOrder"))),
        "target_classes": ("target_classes", ('option', ('list', ('str',)))),
        "target_frame_id": ("target_frame_id", ('option', ('str',))),
    },
    "Endpoint": {
        "grpc": ("grpc", ('option', ('named', "rosa.service.GrpcLocator"))),
        "iceoryx2": ("iceoryx2", ('option', ('named', "rosa.service.Iceoryx2Locator"))),
        "id": ("id", ('str',)),
        "kind": ("kind", ('named', "rosa.service.EndpointKind")),
        "scope": ("scope", ('named', "rosa.service.EndpointScope")),
    },
    "ExecutionOptions": {
        "allow_replanning": ("allow_replanning", ('option', ('bool',))),
        "blend_radius_m": ("blend_radius_m", ('option', ('float',))),
        "extensions": ("extensions", ('map', ('str',), ('str',))),
        "max_acceleration_scaling_factor": ("max_acceleration_scaling_factor", ('option', ('float',))),
        "max_velocity_scaling_factor": ("max_velocity_scaling_factor", ('option', ('float',))),
        "orientation_tolerance_rad": ("orientation_tolerance_rad", ('option', ('float',))),
        "planning_group": ("planning_group", ('option', ('str',))),
        "position_tolerance_m": ("position_tolerance_m", ('option', ('float',))),
    },
    "ExecutionStatus": {
        "action_name": ("action_name", ('option', ('str',))),
        "execution_id": ("execution_id", ('option', ('named', "rosa.motion.ExecutionId"))),
        "execution_options": ("execution_options", ('option', ('named', "rosa.motion.ExecutionOptions"))),
        "failure_reason": ("failure_reason", ('option', ('named', "rosa.motion.ExecutionFailureReason"))),
        "state": ("state", ('named', "rosa.motion.ExecutionState")),
    },
    "GrpcLocator": {
        "host": ("host", ('str',)),
        "port": ("port", ('int', 0, 4294967295)),
        "service_fqn": ("service_fqn", ('str',)),
    },
    "Header": {
        "frame_id": ("frame_id", ('str',)),
        "stamp_nanoseconds": ("stamp_nanoseconds", ('int', -2147483648, 2147483647)),
    },
    "Iceoryx2Locator": {
        "domain": ("domain", ('str',)),
        "service_name": ("service_name", ('str',)),
    },
    "ImuDeviceInfo": {
        "model": ("model", ('option', ('str',))),
        "nominal_rate_hz": ("nominal_rate_hz", ('float',)),
        "sensor_id": ("sensor_id", ('str',)),
        "supports_magnetometer": ("supports_magnetometer", ('bool',)),
        "supports_orientation": ("supports_orientation", ('bool',)),
        "supports_temperature": ("supports_temperature", ('bool',)),
        "vendor": ("vendor", ('option', ('str',))),
    },
    "ImuMeasurement": {
        "angular_velocity": ("angular_velocity", ('named', "rosa.geometry.Vector3")),
        "angular_velocity_covariance": ("angular_velocity_covariance", ('option', ('list', ('float',)))),
        "frame_id": ("frame_id", ('str',)),
        "linear_acceleration": ("linear_acceleration", ('named', "rosa.geometry.Vector3")),
        "linear_acceleration_covariance": ("linear_acceleration_covariance", ('option', ('list', ('float',)))),
        "magnetic_field": ("magnetic_field", ('option', ('named', "rosa.geometry.Vector3"))),
        "magnetic_field_covariance": ("magnetic_field_covariance", ('option', ('list', ('float',)))),
        "orientation": ("orientation", ('option', ('named', "rosa.geometry.Quaternion"))),
        "orientation_covariance": ("orientation_covariance", ('option', ('list', ('float',)))),
        "sensor_id": ("sensor_id", ('str',)),
        "temperature": ("temperature", ('option', ('float',))),
        "timestamp": ("timestamp", ('int', -9223372036854775808, 9223372036854775807)),
    },
    "ImuSensorStatus": {
        "sensor_id": ("sensor_id", ('str',)),
        "state": ("state", ('named', "rosa.hardware.ImuSensorState")),
        "timestamp": ("timestamp", ('int', -9223372036854775808, 9223372036854775807)),
    },
    "InboxItem": {
        "id": ("id", ('str',)),
        "revision": ("revision", ('int', 0, 4294967295)),
        "sequence": ("sequence", ('named', "rosa.data.SequenceNumber")),
        "type": ("type_", ('str',)),
    },
    "ItemPayload": {
        "payload": ("payload", ('bytes',)),
        "sequence": ("sequence", ('named', "rosa.data.SequenceNumber")),
    },
    "JointState": {
        "effort": ("effort", ('option', ('float',))),
        "joint_id": ("joint_id", ('str',)),
        "position": ("position", ('float',)),
        "velocity": ("velocity", ('option', ('float',))),
    },
    "JointStateGroup": {
        "sequence": ("sequence", ('int', 0, 18446744073709551615)),
        "states": ("states", ('list', ('named', "rosa.hardware.JointState"))),
        "timestamp": ("timestamp", ('uptime',)),
    },
    "JointStatus": {
        "enabled": ("enabled", ('bool',)),
        "estop": ("estop", ('bool',)),
        "fault": ("fault", ('bool',)),
        "joint_id": ("joint_id", ('str',)),
        "moving": ("moving", ('bool',)),
    },
    "JointStatusGroup": {
        "sequence": ("sequence", ('int', 0, 18446744073709551615)),
        "statuses": ("statuses", ('list', ('named', "rosa.hardware.JointStatus"))),
        "timestamp": ("timestamp", ('uptime',)),
    },
    "JointTarget": {
        "effort": ("effort", ('option', ('float',))),
        "joint_id": ("joint_id", ('str',)),
        "position": ("position", ('option', ('float',))),
        "velocity": ("velocity", ('option', ('float',))),
    },
    "LabelInfo": {
        "class_map": ("class_map", ('list', ('named', "rosa.vision.VisionClass"))),
        "header": ("header", ('named', "rosa.vision.Header")),
        "threshold": ("threshold", ('float',)),
    },
    "LaserScan": {
        "angle_increment": ("angle_increment", ('float',)),
        "angle_max": ("angle_max", ('float',)),
        "angle_min": ("angle_min", ('float',)),
        "frame_id": ("frame_id", ('str',)),
        "intensities": ("intensities", ('list', ('float',))),
        "range_max": ("range_max", ('float',)),
        "range_min": ("range_min", ('float',)),
        "ranges": ("ranges", ('list', ('float',))),
        "scan_time": ("scan_time", ('float',)),
        "sensor_id": ("sensor_id", ('str',)),
        "time_increment": ("time_increment", ('float',)),
        "timestamp": ("timestamp", ('int', -9223372036854775808, 9223372036854775807)),
    },
    "Lidar2DDeviceInfo": {
        "max_frequency": ("max_frequency", ('float',)),
        "max_range": ("max_range", ('float',)),
        "min_frequency": ("min_frequency", ('float',)),
        "min_range": ("min_range", ('float',)),
        "model": ("model", ('option', ('str',))),
        "sensor_id": ("sensor_id", ('str',)),
        "supports_intensity": ("supports_intensity", ('bool',)),
        "vendor": ("vendor", ('option', ('str',))),
    },
    "Lidar2DStatus": {
        "current_frequency": ("current_frequency", ('float',)),
        "motor_rpm": ("motor_rpm", ('option', ('float',))),
        "sensor_id": ("sensor_id", ('str',)),
        "state": ("state", ('named', "rosa.hardware.Lidar2DState")),
        "timestamp": ("timestamp", ('int', -9223372036854775808, 9223372036854775807)),
    },
    "ObjectHypothesis": {
        "class_id": ("class_id", ('str',)),
        "score": ("score", ('float',)),
    },
    "ObjectHypothesisWithPose": {
        "hypothesis": ("hypothesis", ('named', "rosa.vision.ObjectHypothesis")),
        "pose": ("pose", ('named', "rosa.geometry.PoseWithCovariance")),
    },
    "Odometry": {
        "child_frame_id": ("child_frame_id", ('str',)),
        "frame_id": ("frame_id", ('str',)),
        "pose": ("pose", ('named', "rosa.geometry.PoseWithCovariance")),
        "timestamp": ("timestamp", ('int', -9223372036854775808, 9223372036854775807)),
        "twist": ("twist", ('named', "rosa.geometry.TwistWithCovariance")),
    },
    "OrchestratedWorkflowSpec": {
        "definition": ("definition", ('named', "rosa.behavior.JsonDocument")),
    },
    "PendingInboxItem": {
        "changed_at": ("changed_at", ('int', -9223372036854775808, 9223372036854775807)),
        "deleted": ("deleted", ('bool',)),
        "item": ("item", ('named', "rosa.data.InboxItem")),
    },
    "Point": {
        "x": ("x", ('float',)),
        "y": ("y", ('float',)),
        "z": ("z", ('float',)),
    },
    "Point2D": {
        "x": ("x", ('float',)),
        "y": ("y", ('float',)),
    },
    "Pose": {
        "orientation": ("orientation", ('named', "rosa.geometry.Quaternion")),
        "position": ("position", ('named', "rosa.geometry.Point")),
    },
    "Pose2D": {
        "position": ("position", ('named', "rosa.vision.Point2D")),
        "theta": ("theta", ('float',)),
    },
    "PoseWithCovariance": {
        "covariance": ("covariance", ('option', ('list', ('float',)))),
        "pose": ("pose", ('named', "rosa.geometry.Pose")),
    },
    "PreprocessingPreset": {
        "default_roi2_d": ("default_roi2_d", ('option', ('named', "rosa.vision.BoundingBox2D"))),
        "default_roi3_d": ("default_roi3_d", ('option', ('named', "rosa.vision.BoundingBox3D"))),
        "remove_background_plane": ("remove_background_plane", ('bool',)),
        "voxel_size_m": ("voxel_size_m", ('option', ('float',))),
    },
    "QualifiedSkillMetadata": {
        "metadata": ("metadata", ('named', "rosa.behavior.SkillMetadata")),
        "package_id": ("package_id", ('named', "rosa.behavior.SkillPackageId")),
    },
    "Quaternion": {
        "w": ("w", ('float',)),
        "x": ("x", ('float',)),
        "y": ("y", ('float',)),
        "z": ("z", ('float',)),
    },
    "RegionOfInterest": {
        "do_rectify": ("do_rectify", ('bool',)),
        "height": ("height", ('int', 0, 4294967295)),
        "width": ("width", ('int', 0, 4294967295)),
        "x_offset": ("x_offset", ('int', 0, 4294967295)),
        "y_offset": ("y_offset", ('int', 0, 4294967295)),
    },
    "SegmentationMask": {
        "data": ("data", ('list', ('int', 0, 255))),
        "encoding": ("encoding", ('str',)),
        "header": ("header", ('named', "rosa.vision.Header")),
        "height": ("height", ('int', 0, 4294967295)),
        "step": ("step", ('int', 0, 4294967295)),
        "width": ("width", ('int', 0, 4294967295)),
    },
    "SegmentationOptions": {
        "extensions": ("extensions", ('map', ('str',), ('str',))),
        "min_confidence_threshold": ("min_confidence_threshold", ('option', ('float',))),
        "roi2_d": ("roi2_d", ('option', ('named', "rosa.vision.BoundingBox2D"))),
        "target_classes": ("target_classes", ('option', ('list', ('str',)))),
    },
    "ServiceDescriptor": {
        "attributes": ("attributes", ('map', ('str',), ('str',))),
        "endpoints": ("endpoints", ('list', ('named', "rosa.service.Endpoint"))),
    },
    "ServiceKey": {
        "instance": ("instance", ('str',)),
        "name": ("name", ('str',)),
        "ns": ("ns", ('str',)),
    },
    "SessionInfo": {
        "heartbeat_interval": ("heartbeat_interval", ('int', -9223372036854775808, 9223372036854775807)),
        "session_id": ("session_id", ('str',)),
    },
    "SingleSkillWorkflowSpec": {
        "preset_instruction": ("preset_instruction", ('option', ('named', "rosa.behavior.JsonDocument"))),
        "skill_ref": ("skill_ref", ('named', "rosa.behavior.SkillRef")),
    },
    "SkillExecution": {
        "checkpoint": ("checkpoint", ('option', ('named', "rosa.behavior.JsonDocument"))),
        "id": ("id", ('named', "rosa.behavior.SkillExecutionId")),
        "instruction": ("instruction", ('option', ('named', "rosa.behavior.JsonDocument"))),
        "skill_ref": ("skill_ref", ('named', "rosa.behavior.SkillRef")),
        "started_at": ("started_at", ('int', -9223372036854775808, 9223372036854775807)),
        "starter": ("starter", ('named', "rosa.behavior.SkillExecutionStarter")),
    },
    "SkillExecutionStarter": {
        "actor_id": ("actor_id", ('option', ('str',))),
        "kind": ("kind", ('named', "rosa.behavior.SkillStarterKind")),
    },
    "SkillFailure": {
        "kind": ("kind", ('named', "rosa.behavior.SkillFailureKind")),
        "skill_failure": ("skill_failure", ('option', ('named', "rosa.behavior.JsonDocument"))),
        "system_reason": ("system_reason", ('option', ('named', "rosa.behavior.SkillSystemFailureReason"))),
    },
    "SkillKey": {
        "package_id": ("package_id", ('named', "rosa.behavior.SkillPackageId")),
        "skill_id": ("skill_id", ('named', "rosa.behavior.SkillId")),
    },
    "SkillMetadata": {
        "failure_result_schema": ("failure_result_schema", ('option', ('named', "rosa.behavior.JsonSchemaDocument"))),
        "instruction_schema": ("instruction_schema", ('option', ('named', "rosa.behavior.JsonSchemaDocument"))),
        "maximum_instances": ("maximum_instances", ('option', ('int', 0, 4294967295))),
        "progress_schema": ("progress_schema", ('option', ('named', "rosa.behavior.JsonSchemaDocument"))),
        "skill_id": ("skill_id", ('named', "rosa.behavior.SkillId")),
        "success_result_schema": ("success_result_schema", ('option', ('named', "rosa.behavior.JsonSchemaDocument"))),
        "supports_pause": ("supports_pause", ('bool',)),
        "supports_restore": ("supports_restore", ('bool',)),
        "tags": ("tags", ('set', ('str',))),
        "version": ("version", ('option', ('int', 0, 4294967295))),
        "view_route": ("view_route", ('option', ('str',))),
    },
    "SkillRef": {
        "package_id": ("package_id", ('named', "rosa.behavior.SkillPackageId")),
        "skill_id": ("skill_id", ('named', "rosa.behavior.SkillId")),
        "version": ("version", ('option', ('int', 0, 4294967295))),
    },
    "SkillStatus": {
        "e_stop_action": ("e_stop_action", ('option', ('named', "rosa.behavior.EStopAction"))),
        "execution_id": ("execution_id", ('named', "rosa.behavior.SkillExecutionId")),
        "failure": ("failure", ('option', ('named', "rosa.behavior.SkillFailure"))),
        "progress": ("progress", ('option', ('named', "rosa.behavior.JsonDocument"))),
        "skill_ref": ("skill_ref", ('named', "rosa.behavior.SkillRef")),
        "state": ("state", ('named', "rosa.behavior.SkillState")),
        "success_result": ("success_result", ('option', ('named', "rosa.behavior.JsonDocument"))),
    },
    "StreamDescriptor": {
        "stream_id": ("stream_id", ('str',)),
        "type": ("type_", ('named', "rosa.hardware.StreamType")),
        "viewpoint": ("viewpoint", ('named', "rosa.hardware.Viewpoint")),
    },
    "StreamProfile": {
        "encoding": ("encoding", ('str',)),
        "frame_rate": ("frame_rate", ('int', 0, 4294967295)),
        "height": ("height", ('int', 0, 4294967295)),
        "stream_id": ("stream_id", ('str',)),
        "type": ("type_", ('named', "rosa.hardware.StreamType")),
        "viewpoint": ("viewpoint", ('named', "rosa.hardware.Viewpoint")),
        "width": ("width", ('int', 0, 4294967295)),
    },
    "StreamSettings": {
        "auto_exposure": ("auto_exposure", ('option', ('bool',))),
        "auto_white_balance": ("auto_white_balance", ('option', ('bool',))),
        "exposure_time_us": ("exposure_time_us", ('option', ('int', 0, 4294967295))),
        "gain": ("gain", ('option', ('float',))),
        "stream_id": ("stream_id", ('str',)),
        "white_balance_temperature": ("white_balance_temperature", ('option', ('int', 0, 4294967295))),
    },
    "Twist": {
        "angular": ("angular", ('named', "rosa.geometry.Vector3")),
        "linear": ("linear", ('named', "rosa.geometry.Vector3")),
    },
    "TwistWithCovariance": {
        "covariance": ("covariance", ('option', ('list', ('float',)))),
        "twist": ("twist", ('named', "rosa.geometry.Twist")),
    },
    "UpdateWorkflowInput": {
        "description": ("description", ('option', ('str',))),
        "icon": ("icon", ('option', ('str',))),
        "name": ("name", ('str',)),
        "spec": ("spec", ('named', "rosa.behavior.UpdateWorkflowSpec")),
    },
    "UpdateWorkflowSpec": {
        "orchestrated": ("orchestrated", ('option', ('named', "rosa.behavior.OrchestratedWorkflowSpec"))),
        "single_skill_preset_instruction": ("single_skill_preset_instruction", ('option', ('named', "rosa.behavior.JsonDocument"))),
    },
    "Vector3": {
        "x": ("x", ('float',)),
        "y": ("y", ('float',)),
        "z": ("z", ('float',)),
    },
    "VisionClass": {
        "class_id": ("class_id", ('int', 0, 65535)),
        "class_name": ("class_name", ('str',)),
    },
    "VisionProfile": {
        "acquisition": ("acquisition", ('named', "rosa.vision.AcquisitionPreset")),
        "default_max_results": ("default_max_results", ('option', ('int', 0, 4294967295))),
        "default_min_score_threshold": ("default_min_score_threshold", ('float',)),
        "default_sort_order": ("default_sort_order", ('named', "rosa.vision.DetectionSortOrder")),
        "default_target_frame_id": ("default_target_frame_id", ('option', ('str',))),
        "description": ("description", ('option', ('str',))),
        "extensions": ("extensions", ('map', ('str',), ('str',))),
        "name": ("name", ('str',)),
        "preprocessing": ("preprocessing", ('named', "rosa.vision.PreprocessingPreset")),
        "supported_classes": ("supported_classes", ('list', ('str',))),
    },
    "VisionStatus": {
        "active_profile_name": ("active_profile_name", ('option', ('str',))),
        "failure_reason": ("failure_reason", ('option', ('named', "rosa.vision.VisionFailureReason"))),
        "frame_rate_hz": ("frame_rate_hz", ('option', ('float',))),
        "last_inference_latency_ms": ("last_inference_latency_ms", ('option', ('float',))),
        "sensor_frame_id": ("sensor_frame_id", ('option', ('str',))),
        "sensor_name": ("sensor_name", ('option', ('str',))),
        "state": ("state", ('named', "rosa.vision.VisionState")),
    },
    "Workflow": {
        "created_at": ("created_at", ('int', -9223372036854775808, 9223372036854775807)),
        "description": ("description", ('option', ('str',))),
        "icon": ("icon", ('option', ('str',))),
        "id": ("id", ('named', "rosa.behavior.WorkflowId")),
        "name": ("name", ('str',)),
        "remote_id": ("remote_id", ('option', ('str',))),
        "spec": ("spec", ('named', "rosa.behavior.WorkflowSpec")),
        "updated_at": ("updated_at", ('int', -9223372036854775808, 9223372036854775807)),
    },
    "WorkflowChangeEvent": {
        "kind": ("kind", ('named', "rosa.behavior.WorkflowChangeKind")),
        "occurred_at": ("occurred_at", ('int', -9223372036854775808, 9223372036854775807)),
        "workflow_ids": ("workflow_ids", ('list', ('named', "rosa.behavior.WorkflowId"))),
    },
    "WorkflowSpec": {
        "mode": ("mode", ('named', "rosa.behavior.WorkflowMode")),
        "orchestrated": ("orchestrated", ('option', ('named', "rosa.behavior.OrchestratedWorkflowSpec"))),
        "single_skill": ("single_skill", ('option', ('named', "rosa.behavior.SingleSkillWorkflowSpec"))),
    },
    "WorkflowStatus": {
        "active_skill_status": ("active_skill_status", ('option', ('named', "rosa.behavior.SkillStatus"))),
        "failure": ("failure", ('option', ('named', "rosa.behavior.SkillFailure"))),
        "state": ("state", ('named', "rosa.behavior.WorkflowState")),
        "workflow_id": ("workflow_id", ('named', "rosa.behavior.WorkflowId")),
    },
}

_REASONS: dict[str, dict[str, str]] = {
    "CameraServiceCaptureFrameError": {
        "capture_error": "rosa.hardware.CaptureError",
        "transport_error": "TransportError",
    },
    "CameraServiceCaptureFramesError": {
        "capture_error": "rosa.hardware.CaptureError",
        "transport_error": "TransportError",
    },
    "CameraServiceCloseError": {
        "transport_error": "TransportError",
    },
    "CameraServiceGetDeviceInfoError": {
        "transport_error": "TransportError",
    },
    "CameraServiceGetStreamProfileError": {
        "transport_error": "TransportError",
    },
    "CameraServiceListCalibrationsError": {
        "transport_error": "TransportError",
    },
    "CameraServiceListCameraIdsError": {
        "transport_error": "TransportError",
    },
    "CameraServiceListCamerasError": {
        "transport_error": "TransportError",
    },
    "CameraServiceListSupportedStreamProfilesError": {
        "transport_error": "TransportError",
    },
    "CameraServiceObserveCalibrationIssue": {
        "transport_error": "TransportError",
    },
    "CameraServiceObserveStatusIssue": {
        "transport_error": "TransportError",
    },
    "CameraServiceObserveStreamSettingsIssue": {
        "transport_error": "TransportError",
    },
    "CameraServiceOpenError": {
        "camera_control_error": "rosa.hardware.CameraControlError",
        "transport_error": "TransportError",
    },
    "CameraServiceSetCalibrationError": {
        "calibration_error": "rosa.hardware.CalibrationError",
        "transport_error": "TransportError",
    },
    "CameraServiceSetStreamProfileError": {
        "stream_profile_error": "rosa.hardware.StreamProfileError",
        "transport_error": "TransportError",
    },
    "CameraServiceSetStreamSettingsError": {
        "stream_settings_error": "rosa.hardware.StreamSettingsError",
        "transport_error": "TransportError",
    },
    "CameraServiceStartStreamsError": {
        "stream_control_error": "rosa.hardware.StreamControlError",
        "transport_error": "TransportError",
    },
    "CameraServiceStopAllStreamsError": {
        "transport_error": "TransportError",
    },
    "CameraServiceStopStreamsError": {
        "transport_error": "TransportError",
    },
    "CameraServiceStreamFramesIssue": {
        "transport_error": "TransportError",
    },
    "ChassisDriveError": {
        "drive_error": "rosa.hardware.DriveError",
        "transport_error": "TransportError",
    },
    "ChassisEnterFreeDriveError": {
        "free_drive_error": "rosa.hardware.FreeDriveError",
        "transport_error": "TransportError",
    },
    "ChassisEstopError": {
        "transport_error": "TransportError",
    },
    "ChassisGetDeviceInfoError": {
        "transport_error": "TransportError",
    },
    "ChassisObserveOdometryIssue": {
        "transport_error": "TransportError",
    },
    "ChassisObserveStatusIssue": {
        "transport_error": "TransportError",
    },
    "ChassisParkError": {
        "park_error": "rosa.hardware.ParkError",
        "transport_error": "TransportError",
    },
    "ChassisResetEstopError": {
        "reset_estop_error": "rosa.hardware.ResetEstopError",
        "transport_error": "TransportError",
    },
    "ChassisResetOdometryError": {
        "reset_odometry_error": "rosa.hardware.ResetOdometryError",
        "transport_error": "TransportError",
    },
    "ChassisStopError": {
        "transport_error": "TransportError",
    },
    "ClassifierClassifyError": {
        "transport_error": "TransportError",
        "vision_error": "rosa.vision.VisionError",
    },
    "ClassifierGetProfileError": {
        "transport_error": "TransportError",
        "vision_error": "rosa.vision.VisionError",
    },
    "ClassifierListProfilesError": {
        "transport_error": "TransportError",
    },
    "ClassifierObserveClassificationIssue": {
        "transport_error": "TransportError",
        "vision_error": "rosa.vision.VisionError",
    },
    "ClassifierStatusIssue": {
        "transport_error": "TransportError",
    },
    "ImuSensorServiceCalibrateZeroBiasError": {
        "imu_calibration_error": "rosa.hardware.ImuCalibrationError",
        "transport_error": "TransportError",
    },
    "ImuSensorServiceGetDeviceInfoError": {
        "transport_error": "TransportError",
    },
    "ImuSensorServiceGetLatestMeasurementError": {
        "transport_error": "TransportError",
    },
    "ImuSensorServiceListSensorIdsError": {
        "transport_error": "TransportError",
    },
    "ImuSensorServiceListSensorsError": {
        "transport_error": "TransportError",
    },
    "ImuSensorServiceObserveStatusIssue": {
        "transport_error": "TransportError",
    },
    "ImuSensorServiceSubscribeMeasurementsIssue": {
        "transport_error": "TransportError",
    },
    "InboxServiceAcknowledgeError": {
        "transport_error": "TransportError",
    },
    "InboxServiceGetLatestSnapshotError": {
        "transport_error": "TransportError",
    },
    "InboxServiceGetPayloadsError": {
        "transport_error": "TransportError",
    },
    "InboxServiceGetPendingItemsError": {
        "transport_error": "TransportError",
    },
    "InboxServiceObservePendingAvailableIssue": {
        "transport_error": "TransportError",
    },
    "JointControlServiceDisableError": {
        "transport_error": "TransportError",
    },
    "JointControlServiceEnableError": {
        "enable_joint_error": "rosa.hardware.EnableJointError",
        "transport_error": "TransportError",
    },
    "JointControlServiceGetJointIdsError": {
        "transport_error": "TransportError",
    },
    "JointControlServiceObserveStatesIssue": {
        "transport_error": "TransportError",
    },
    "JointControlServiceObserveStatusesIssue": {
        "transport_error": "TransportError",
    },
    "JointControlServiceSetTargetsError": {
        "set_joint_target_error": "rosa.hardware.SetJointTargetError",
        "transport_error": "TransportError",
    },
    "Lidar2DSensorServiceGetDeviceInfoError": {
        "transport_error": "TransportError",
    },
    "Lidar2DSensorServiceGetLatestScanError": {
        "transport_error": "TransportError",
    },
    "Lidar2DSensorServiceListSensorIdsError": {
        "transport_error": "TransportError",
    },
    "Lidar2DSensorServiceListSensorsError": {
        "transport_error": "TransportError",
    },
    "Lidar2DSensorServiceObserveStatusIssue": {
        "transport_error": "TransportError",
    },
    "Lidar2DSensorServiceSetScanFrequencyError": {
        "scan_frequency_error": "rosa.hardware.ScanFrequencyError",
        "transport_error": "TransportError",
    },
    "Lidar2DSensorServiceStartScanningError": {
        "scan_control_error": "rosa.hardware.ScanControlError",
        "transport_error": "TransportError",
    },
    "Lidar2DSensorServiceStopScanningError": {
        "transport_error": "TransportError",
    },
    "Lidar2DSensorServiceSubscribeScansIssue": {
        "transport_error": "TransportError",
    },
    "MotionExecutorFindMatchingNamedPoseError": {
        "transport_error": "TransportError",
    },
    "MotionExecutorListActionNamesError": {
        "transport_error": "TransportError",
    },
    "MotionExecutorListNamedPoseNamesError": {
        "transport_error": "TransportError",
    },
    "MotionExecutorPauseExecutionError": {
        "execution_control_error": "rosa.motion.ExecutionControlError",
        "transport_error": "TransportError",
    },
    "MotionExecutorResumeExecutionError": {
        "execution_control_error": "rosa.motion.ExecutionControlError",
        "transport_error": "TransportError",
    },
    "MotionExecutorStartActionError": {
        "action_start_error": "rosa.motion.ActionStartError",
        "transport_error": "TransportError",
    },
    "MotionExecutorStatusIssue": {
        "transport_error": "TransportError",
    },
    "MotionExecutorStopExecutionError": {
        "transport_error": "TransportError",
    },
    "ObjectDetectorDetect2DError": {
        "transport_error": "TransportError",
        "vision_error": "rosa.vision.VisionError",
    },
    "ObjectDetectorDetect3DError": {
        "transport_error": "TransportError",
        "vision_error": "rosa.vision.VisionError",
    },
    "ObjectDetectorGetProfileError": {
        "transport_error": "TransportError",
        "vision_error": "rosa.vision.VisionError",
    },
    "ObjectDetectorListProfilesError": {
        "transport_error": "TransportError",
    },
    "ObjectDetectorObserveDetections2DIssue": {
        "transport_error": "TransportError",
        "vision_error": "rosa.vision.VisionError",
    },
    "ObjectDetectorObserveDetections3DIssue": {
        "transport_error": "TransportError",
        "vision_error": "rosa.vision.VisionError",
    },
    "ObjectDetectorStatusIssue": {
        "transport_error": "TransportError",
    },
    "RegistrationServiceCloseSessionError": {
        "transport_error": "TransportError",
    },
    "RegistrationServiceKeepAliveError": {
        "transport_error": "TransportError",
    },
    "RegistrationServiceOpenSessionError": {
        "transport_error": "TransportError",
    },
    "RegistrationServiceRegisterServiceError": {
        "register_service_error": "rosa.service.RegisterServiceError",
        "transport_error": "TransportError",
    },
    "RegistrationServiceReportServiceStateError": {
        "service_state_reporting_error": "rosa.service.ServiceStateReportingError",
        "transport_error": "TransportError",
    },
    "RegistrationServiceUnregisterServiceError": {
        "transport_error": "TransportError",
    },
    "SemanticSegmenterGetLabelInfoError": {
        "transport_error": "TransportError",
        "vision_error": "rosa.vision.VisionError",
    },
    "SemanticSegmenterGetProfileError": {
        "transport_error": "TransportError",
        "vision_error": "rosa.vision.VisionError",
    },
    "SemanticSegmenterListProfilesError": {
        "transport_error": "TransportError",
    },
    "SemanticSegmenterObserveSegmentationIssue": {
        "transport_error": "TransportError",
        "vision_error": "rosa.vision.VisionError",
    },
    "SemanticSegmenterSegmentError": {
        "transport_error": "TransportError",
        "vision_error": "rosa.vision.VisionError",
    },
    "SemanticSegmenterStatusIssue": {
        "transport_error": "TransportError",
    },
    "ServiceResolverResolveServicesError": {
        "resolve_error": "rosa.service.ResolveError",
        "transport_error": "TransportError",
    },
    "SkillCatalogGetSkillError": {
        "transport_error": "TransportError",
    },
    "SkillCatalogListSkillVersionsError": {
        "transport_error": "TransportError",
    },
    "SkillCatalogListSkillsError": {
        "transport_error": "TransportError",
    },
    "SkillExecutionGatewayObserveChildStatusIssue": {
        "child_skill_observation_error": "rosa.behavior.ChildSkillObservationError",
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "transport_error": "TransportError",
    },
    "SkillExecutionGatewayPauseChildError": {
        "child_skill_scheduling_error": "rosa.behavior.ChildSkillSchedulingError",
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "transport_error": "TransportError",
    },
    "SkillExecutionGatewayReportCheckpointError": {
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "skill_reporting_error": "rosa.behavior.SkillReportingError",
        "transport_error": "TransportError",
    },
    "SkillExecutionGatewayReportFailedError": {
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "skill_reporting_error": "rosa.behavior.SkillReportingError",
        "transport_error": "TransportError",
    },
    "SkillExecutionGatewayReportPausedError": {
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "skill_reporting_error": "rosa.behavior.SkillReportingError",
        "transport_error": "TransportError",
    },
    "SkillExecutionGatewayReportProgressError": {
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "skill_reporting_error": "rosa.behavior.SkillReportingError",
        "transport_error": "TransportError",
    },
    "SkillExecutionGatewayReportStoppedError": {
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "skill_reporting_error": "rosa.behavior.SkillReportingError",
        "transport_error": "TransportError",
    },
    "SkillExecutionGatewayReportSucceededError": {
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "skill_reporting_error": "rosa.behavior.SkillReportingError",
        "transport_error": "TransportError",
    },
    "SkillExecutionGatewayResumeChildError": {
        "child_skill_scheduling_error": "rosa.behavior.ChildSkillSchedulingError",
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "transport_error": "TransportError",
    },
    "SkillExecutionGatewayStartChildError": {
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "start_child_skill_error": "rosa.behavior.StartChildSkillError",
        "transport_error": "TransportError",
    },
    "SkillExecutionGatewayStopChildError": {
        "child_skill_scheduling_error": "rosa.behavior.ChildSkillSchedulingError",
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "transport_error": "TransportError",
    },
    "SkillHostNotifyEStopError": {
        "control_skill_execution_error": "rosa.behavior.ControlSkillExecutionError",
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "transport_error": "TransportError",
    },
    "SkillHostPauseExecutionError": {
        "control_skill_execution_error": "rosa.behavior.ControlSkillExecutionError",
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "transport_error": "TransportError",
    },
    "SkillHostRestoreExecutionError": {
        "restore_skill_execution_error": "rosa.behavior.RestoreSkillExecutionError",
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "transport_error": "TransportError",
    },
    "SkillHostResumeExecutionError": {
        "control_skill_execution_error": "rosa.behavior.ControlSkillExecutionError",
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "transport_error": "TransportError",
    },
    "SkillHostStartExecutionError": {
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "start_skill_execution_error": "rosa.behavior.StartSkillExecutionError",
        "transport_error": "TransportError",
    },
    "SkillHostStopExecutionError": {
        "control_skill_execution_error": "rosa.behavior.ControlSkillExecutionError",
        "skill_host_session_error": "rosa.behavior.SkillHostSessionError",
        "transport_error": "TransportError",
    },
    "SkillRegistryRegisterSkillsError": {
        "register_skills_error": "rosa.behavior.RegisterSkillsError",
        "transport_error": "TransportError",
    },
    "SkillRegistryResumeSessionError": {
        "resume_skill_host_session_error": "rosa.behavior.ResumeSkillHostSessionError",
        "transport_error": "TransportError",
    },
    "SkillRegistryUnregisterSkillsError": {
        "transport_error": "TransportError",
        "unregister_skills_error": "rosa.behavior.UnregisterSkillsError",
    },
    "SkillSchedulerGetInFlightSkillExecutionError": {
        "transport_error": "TransportError",
    },
    "SkillSchedulerListInFlightSkillExecutionsError": {
        "transport_error": "TransportError",
    },
    "SkillSchedulerObserveSkillStatusIssue": {
        "skill_observation_error": "rosa.behavior.system.SkillObservationError",
        "transport_error": "TransportError",
    },
    "SkillSchedulerPauseSkillError": {
        "skill_scheduling_error": "rosa.behavior.system.SkillSchedulingError",
        "transport_error": "TransportError",
    },
    "SkillSchedulerRestoreSkillError": {
        "restore_skill_error": "rosa.behavior.system.RestoreSkillError",
        "transport_error": "TransportError",
    },
    "SkillSchedulerResumeSkillError": {
        "skill_scheduling_error": "rosa.behavior.system.SkillSchedulingError",
        "transport_error": "TransportError",
    },
    "SkillSchedulerStartSkillError": {
        "start_skill_error": "rosa.behavior.system.StartSkillError",
        "transport_error": "TransportError",
    },
    "SkillSchedulerStopSkillError": {
        "skill_scheduling_error": "rosa.behavior.system.SkillSchedulingError",
        "transport_error": "TransportError",
    },
    "ThingModelSampleResetError": {
        "transport_error": "TransportError",
    },
    "ThingModelSampleStateIssue": {
        "transport_error": "TransportError",
    },
    "WorkflowSchedulerInFlightWorkflowStatusIssue": {
        "transport_error": "TransportError",
    },
    "WorkflowSchedulerObserveWorkflowStatusIssue": {
        "transport_error": "TransportError",
        "workflow_observation_error": "rosa.behavior.WorkflowObservationError",
    },
    "WorkflowSchedulerPauseWorkflowError": {
        "transport_error": "TransportError",
        "workflow_scheduling_error": "rosa.behavior.WorkflowSchedulingError",
    },
    "WorkflowSchedulerRestoreWorkflowError": {
        "transport_error": "TransportError",
        "workflow_scheduling_error": "rosa.behavior.WorkflowSchedulingError",
    },
    "WorkflowSchedulerResumeWorkflowError": {
        "transport_error": "TransportError",
        "workflow_scheduling_error": "rosa.behavior.WorkflowSchedulingError",
    },
    "WorkflowSchedulerStartWorkflowError": {
        "start_workflow_error": "rosa.behavior.StartWorkflowError",
        "transport_error": "TransportError",
    },
    "WorkflowSchedulerStopWorkflowError": {
        "transport_error": "TransportError",
        "workflow_scheduling_error": "rosa.behavior.WorkflowSchedulingError",
    },
    "WorkflowStoreChangeEventsIssue": {
        "transport_error": "TransportError",
    },
    "WorkflowStoreCreateWorkflowError": {
        "create_workflow_error": "rosa.behavior.CreateWorkflowError",
        "transport_error": "TransportError",
    },
    "WorkflowStoreDeleteWorkflowsError": {
        "delete_workflow_error": "rosa.behavior.DeleteWorkflowError",
        "transport_error": "TransportError",
    },
    "WorkflowStoreGetWorkflowError": {
        "transport_error": "TransportError",
    },
    "WorkflowStoreListWorkflowsError": {
        "transport_error": "TransportError",
    },
    "WorkflowStoreUpdateWorkflowError": {
        "transport_error": "TransportError",
        "update_workflow_error": "rosa.behavior.UpdateWorkflowError",
    },
}

_METHODS: dict[str, MethodSpec] = {
    "camera_service_capture_frame": MethodSpec("CameraServiceCaptureFrameRequest", "CameraServiceCaptureFrameResponse", (("camera_id", ('str',)), ("stream_id", ('str',)),), ("ok", ('named', "rosa.hardware.CameraFrame")), True, None),
    "camera_service_capture_frames": MethodSpec("CameraServiceCaptureFramesRequest", "CameraServiceCaptureFramesResponse", (("camera_id", ('str',)), ("stream_ids", ('list', ('str',))),), ("ok", ('list', ('named', "rosa.hardware.CameraFrame"))), True, None),
    "camera_service_close": MethodSpec("CameraServiceCloseRequest", "CameraServiceCloseResponse", (("camera_id", ('str',)),), None, True, None),
    "camera_service_get_device_info": MethodSpec("CameraServiceGetDeviceInfoRequest", "CameraServiceGetDeviceInfoResponse", (("camera_id", ('str',)),), ("ok", ('option', ('named', "rosa.hardware.CameraDeviceInfo"))), True, None),
    "camera_service_get_stream_profile": MethodSpec("CameraServiceGetStreamProfileRequest", "CameraServiceGetStreamProfileResponse", (("camera_id", ('str',)), ("stream_id", ('str',)),), ("ok", ('option', ('named', "rosa.hardware.StreamProfile"))), True, None),
    "camera_service_list_calibrations": MethodSpec("CameraServiceListCalibrationsRequest", "CameraServiceListCalibrationsResponse", (("camera_id", ('str',)),), ("ok", ('list', ('named', "rosa.hardware.CameraCalibration"))), True, None),
    "camera_service_list_camera_ids": MethodSpec("CameraServiceListCameraIdsRequest", "CameraServiceListCameraIdsResponse", (), ("ok", ('list', ('str',))), True, None),
    "camera_service_list_cameras": MethodSpec("CameraServiceListCamerasRequest", "CameraServiceListCamerasResponse", (), ("ok", ('list', ('named', "rosa.hardware.CameraDeviceInfo"))), True, None),
    "camera_service_list_supported_stream_profiles": MethodSpec("CameraServiceListSupportedStreamProfilesRequest", "CameraServiceListSupportedStreamProfilesResponse", (("camera_id", ('str',)),), ("ok", ('list', ('named', "rosa.hardware.StreamProfile"))), True, None),
    "camera_service_observe_calibration": MethodSpec("CameraServiceObserveCalibrationRequest", "CameraServiceObserveCalibrationNotification", (("camera_id", ('str',)), ("stream_id", ('str',)),), None, False, ("state", ('named', "rosa.hardware.CameraCalibration"))),
    "camera_service_observe_status": MethodSpec("CameraServiceObserveStatusRequest", "CameraServiceObserveStatusNotification", (("camera_id", ('str',)),), None, False, ("state", ('named', "rosa.hardware.CameraStatus"))),
    "camera_service_observe_stream_settings": MethodSpec("CameraServiceObserveStreamSettingsRequest", "CameraServiceObserveStreamSettingsNotification", (("camera_id", ('str',)), ("stream_id", ('str',)),), None, False, ("state", ('named', "rosa.hardware.StreamSettings"))),
    "camera_service_open": MethodSpec("CameraServiceOpenRequest", "CameraServiceOpenResponse", (("camera_id", ('str',)),), None, True, None),
    "camera_service_set_calibration": MethodSpec("CameraServiceSetCalibrationRequest", "CameraServiceSetCalibrationResponse", (("camera_id", ('str',)), ("calibration", ('named', "rosa.hardware.CameraCalibration")),), None, True, None),
    "camera_service_set_stream_profile": MethodSpec("CameraServiceSetStreamProfileRequest", "CameraServiceSetStreamProfileResponse", (("camera_id", ('str',)), ("profile", ('named', "rosa.hardware.StreamProfile")),), None, True, None),
    "camera_service_set_stream_settings": MethodSpec("CameraServiceSetStreamSettingsRequest", "CameraServiceSetStreamSettingsResponse", (("camera_id", ('str',)), ("settings", ('named', "rosa.hardware.StreamSettings")),), None, True, None),
    "camera_service_start_streams": MethodSpec("CameraServiceStartStreamsRequest", "CameraServiceStartStreamsResponse", (("camera_id", ('str',)), ("stream_ids", ('list', ('str',))),), None, True, None),
    "camera_service_stop_all_streams": MethodSpec("CameraServiceStopAllStreamsRequest", "CameraServiceStopAllStreamsResponse", (("camera_id", ('str',)),), None, True, None),
    "camera_service_stop_streams": MethodSpec("CameraServiceStopStreamsRequest", "CameraServiceStopStreamsResponse", (("camera_id", ('str',)), ("stream_ids", ('list', ('str',))),), None, True, None),
    "camera_service_stream_frames": MethodSpec("CameraServiceStreamFramesRequest", "CameraServiceStreamFramesNotification", (("camera_id", ('str',)), ("stream_id", ('str',)),), None, False, ("event", ('named', "rosa.hardware.CameraFrame"))),
    "chassis_drive": MethodSpec("ChassisDriveRequest", "ChassisDriveResponse", (("velocity", ('named', "rosa.hardware.ChassisVelocity")), ("watchdog_timeout", ('option', ('int', -9223372036854775808, 9223372036854775807))),), None, True, None),
    "chassis_enter_free_drive": MethodSpec("ChassisEnterFreeDriveRequest", "ChassisEnterFreeDriveResponse", (), None, True, None),
    "chassis_estop": MethodSpec("ChassisEstopRequest", "ChassisEstopResponse", (), None, True, None),
    "chassis_get_device_info": MethodSpec("ChassisGetDeviceInfoRequest", "ChassisGetDeviceInfoResponse", (), ("ok", ('named', "rosa.hardware.ChassisDeviceInfo")), True, None),
    "chassis_observe_odometry": MethodSpec("ChassisObserveOdometryRequest", "ChassisObserveOdometryNotification", (), None, False, ("state", ('named', "rosa.hardware.Odometry"))),
    "chassis_observe_status": MethodSpec("ChassisObserveStatusRequest", "ChassisObserveStatusNotification", (), None, False, ("state", ('named', "rosa.hardware.ChassisStatus"))),
    "chassis_park": MethodSpec("ChassisParkRequest", "ChassisParkResponse", (), None, True, None),
    "chassis_reset_estop": MethodSpec("ChassisResetEstopRequest", "ChassisResetEstopResponse", (), None, True, None),
    "chassis_reset_odometry": MethodSpec("ChassisResetOdometryRequest", "ChassisResetOdometryResponse", (("new_pose", ('option', ('named', "rosa.geometry.Pose"))),), None, True, None),
    "chassis_stop": MethodSpec("ChassisStopRequest", "ChassisStopResponse", (), None, True, None),
    "imu_sensor_service_calibrate_zero_bias": MethodSpec("ImuSensorServiceCalibrateZeroBiasRequest", "ImuSensorServiceCalibrateZeroBiasResponse", (("sensor_id", ('str',)), ("duration", ('int', -9223372036854775808, 9223372036854775807)),), None, True, None),
    "imu_sensor_service_get_device_info": MethodSpec("ImuSensorServiceGetDeviceInfoRequest", "ImuSensorServiceGetDeviceInfoResponse", (("sensor_id", ('str',)),), ("ok", ('option', ('named', "rosa.hardware.ImuDeviceInfo"))), True, None),
    "imu_sensor_service_get_latest_measurement": MethodSpec("ImuSensorServiceGetLatestMeasurementRequest", "ImuSensorServiceGetLatestMeasurementResponse", (("sensor_id", ('str',)),), ("ok", ('option', ('named', "rosa.hardware.ImuMeasurement"))), True, None),
    "imu_sensor_service_list_sensor_ids": MethodSpec("ImuSensorServiceListSensorIdsRequest", "ImuSensorServiceListSensorIdsResponse", (), ("ok", ('list', ('str',))), True, None),
    "imu_sensor_service_list_sensors": MethodSpec("ImuSensorServiceListSensorsRequest", "ImuSensorServiceListSensorsResponse", (), ("ok", ('list', ('named', "rosa.hardware.ImuDeviceInfo"))), True, None),
    "imu_sensor_service_observe_status": MethodSpec("ImuSensorServiceObserveStatusRequest", "ImuSensorServiceObserveStatusNotification", (("sensor_id", ('str',)),), None, False, ("state", ('named', "rosa.hardware.ImuSensorStatus"))),
    "imu_sensor_service_subscribe_measurements": MethodSpec("ImuSensorServiceSubscribeMeasurementsRequest", "ImuSensorServiceSubscribeMeasurementsNotification", (("sensor_id", ('str',)),), None, False, ("event", ('named', "rosa.hardware.ImuMeasurement"))),
    "joint_control_service_disable": MethodSpec("JointControlServiceDisableRequest", "JointControlServiceDisableResponse", (("joint_ids", ('list', ('str',))),), None, True, None),
    "joint_control_service_enable": MethodSpec("JointControlServiceEnableRequest", "JointControlServiceEnableResponse", (("joint_ids", ('list', ('str',))),), None, True, None),
    "joint_control_service_get_joint_ids": MethodSpec("JointControlServiceGetJointIdsRequest", "JointControlServiceGetJointIdsResponse", (), ("ok", ('list', ('str',))), True, None),
    "joint_control_service_observe_states": MethodSpec("JointControlServiceObserveStatesRequest", "JointControlServiceObserveStatesNotification", (("joint_ids", ('list', ('str',))),), None, False, ("state", ('named', "rosa.hardware.JointStateGroup"))),
    "joint_control_service_observe_statuses": MethodSpec("JointControlServiceObserveStatusesRequest", "JointControlServiceObserveStatusesNotification", (("joint_ids", ('list', ('str',))),), None, False, ("state", ('named', "rosa.hardware.JointStatusGroup"))),
    "joint_control_service_set_targets": MethodSpec("JointControlServiceSetTargetsRequest", "JointControlServiceSetTargetsResponse", (("targets", ('list', ('named', "rosa.hardware.JointTarget"))),), None, True, None),
    "lidar2_d_sensor_service_get_device_info": MethodSpec("Lidar2DSensorServiceGetDeviceInfoRequest", "Lidar2DSensorServiceGetDeviceInfoResponse", (("sensor_id", ('str',)),), ("ok", ('option', ('named', "rosa.hardware.Lidar2DDeviceInfo"))), True, None),
    "lidar2_d_sensor_service_get_latest_scan": MethodSpec("Lidar2DSensorServiceGetLatestScanRequest", "Lidar2DSensorServiceGetLatestScanResponse", (("sensor_id", ('str',)),), ("ok", ('option', ('named', "rosa.hardware.LaserScan"))), True, None),
    "lidar2_d_sensor_service_list_sensor_ids": MethodSpec("Lidar2DSensorServiceListSensorIdsRequest", "Lidar2DSensorServiceListSensorIdsResponse", (), ("ok", ('list', ('str',))), True, None),
    "lidar2_d_sensor_service_list_sensors": MethodSpec("Lidar2DSensorServiceListSensorsRequest", "Lidar2DSensorServiceListSensorsResponse", (), ("ok", ('list', ('named', "rosa.hardware.Lidar2DDeviceInfo"))), True, None),
    "lidar2_d_sensor_service_observe_status": MethodSpec("Lidar2DSensorServiceObserveStatusRequest", "Lidar2DSensorServiceObserveStatusNotification", (("sensor_id", ('str',)),), None, False, ("state", ('named', "rosa.hardware.Lidar2DStatus"))),
    "lidar2_d_sensor_service_set_scan_frequency": MethodSpec("Lidar2DSensorServiceSetScanFrequencyRequest", "Lidar2DSensorServiceSetScanFrequencyResponse", (("sensor_id", ('str',)), ("frequency_hz", ('float',)),), None, True, None),
    "lidar2_d_sensor_service_start_scanning": MethodSpec("Lidar2DSensorServiceStartScanningRequest", "Lidar2DSensorServiceStartScanningResponse", (("sensor_id", ('str',)),), None, True, None),
    "lidar2_d_sensor_service_stop_scanning": MethodSpec("Lidar2DSensorServiceStopScanningRequest", "Lidar2DSensorServiceStopScanningResponse", (("sensor_id", ('str',)),), None, True, None),
    "lidar2_d_sensor_service_subscribe_scans": MethodSpec("Lidar2DSensorServiceSubscribeScansRequest", "Lidar2DSensorServiceSubscribeScansNotification", (("sensor_id", ('str',)),), None, False, ("event", ('named', "rosa.hardware.LaserScan"))),
}

# Helpers embedded into generated codec modules. No protobuf value escapes to Domain.
import importlib
import builtins as _ts2x_builtins
import math
from enum import IntEnum
from collections.abc import Iterable, Mapping
from google.protobuf.message_factory import GetMessageClass


def _is_repeated(descriptor: FieldDescriptor) -> bool:
    """Support protobuf runtimes before and after FieldDescriptor.is_repeated."""
    is_repeated = getattr(descriptor, 'is_repeated', None)
    if is_repeated is not None:
        return is_repeated
    return descriptor.label == FieldDescriptor.LABEL_REPEATED


class CodecInvariantError(ValueError):
    """Raised when a generated wire/domain invariant is violated."""


def _canonical_set_key(value: Any, ty: TypeSpec) -> tuple[Any, ...]:
    """Return a deterministic key without requiring Domain values to be ordered."""
    ty = _resolve(ty)
    if ty[0] == 'named':
        spec = _declaration(ty[1])[2]
        if spec[0] == 'enum':
            return ('enum', int(value))
        if spec[0] == 'data':
            return ('data', ty[1], tuple(_canonical_set_key(getattr(value, name), field_ty) for name, field_ty in spec[1]))
        if spec[0] == 'union':
            _, payload_ty, _ = spec[2][value.case]
            return ('union', ty[1], value.case, _canonical_set_key(getattr(value, 'payload', None), payload_ty))
    if ty[0] == 'option':
        return ('option', 0) if value is None else ('option', 1, _canonical_set_key(value, ty[1]))
    if (ty[0] == 'list' or ty[0] == 'set'):
        element = ty[1]
        values = [_canonical_set_key(item, element) for item in value]
        return (ty[0], tuple(sorted(values) if ty[0] == 'set' else values))
    if ty[0] == 'map':
        return ('map', tuple(sorted((_canonical_set_key(key, ty[1]), _canonical_set_key(item, ty[2])) for key, item in value.items())))
    if ty[0] == 'datetime':
        return ('datetime', value.value)
    if ty[0] == 'empty':
        return ('empty',)
    if ty[0] in ('bool', 'str', 'bytes', 'int', 'float'):
        return (ty[0], _checked(value, ty))
    raise ValueError(f'no canonical set key for {ty!r}')


def _class(identity: str) -> type[Any]:
    module, name, _ = _declaration(identity)
    return getattr(importlib.import_module(module), name)


def _case_class(reference: tuple[str, str]) -> type[Any]:
    module, name = reference
    return getattr(importlib.import_module(module), name)


def _resolve(ty: TypeSpec) -> TypeSpec:
    visited: set[str] = set()
    while ty[0] == 'named':
        if ty[1] in visited:
            raise CodecInvariantError(f'alias cycle: {ty[1]}')
        visited.add(ty[1])
        spec = _declaration(ty[1])[2]
        if spec[0] != 'alias':
            break
        ty = spec[1]
    return ty


def _message(descriptor: Descriptor | None) -> Message:
    if descriptor is None:
        raise CodecInvariantError('expected message descriptor')
    return GetMessageClass(descriptor)()


def _allows_nonfinite_float(ty: TypeSpec, descriptor: FieldDescriptor) -> bool:
    return ty[0] == 'float' and descriptor.full_name in (
        'rosa.hardware.grpc.LaserScan.ranges',
        'rosa.hardware.grpc.LaserScan.intensities',
    )


def _checked(value: V, ty: TypeSpec, *, allow_nonfinite: bool = False) -> V:
    if ty[0] == 'int':
        if type(value) is not int or not ty[1] <= value <= ty[2]:
            raise ValueError(f'integer outside [{ty[1]}, {ty[2]}]: {value!r}')
    elif ty[0] == 'bool' and type(value) is not bool:
        raise TypeError('expected bool')
    elif ty[0] == 'str' and not isinstance(value, str):
        raise TypeError('expected str')
    elif ty[0] == 'bytes' and not isinstance(value, bytes):
        raise TypeError('expected bytes')
    elif ty[0] == 'float' and (
        isinstance(value, bool)
        or not isinstance(value, (float, int))
        or (not allow_nonfinite and not math.isfinite(value))
    ):
        raise ValueError('expected finite float')
    return value


def _encode_atom(value: Any, ty: TypeSpec, descriptor: FieldDescriptor) -> Any:
    ty = _resolve(ty)
    if ty[0] == 'option':
        return _encode_atom(value, ty[1], descriptor)
    if ty[0] in ('list', 'set', 'map'):
        wrapper = _message(descriptor.message_type)
        _write(wrapper, 'value', value, ty)
        return wrapper
    if ty[0] == 'named':
        spec = _declaration(ty[1])[2]
        if spec[0] == 'enum':
            if type(value) is not _class(ty[1]):
                raise TypeError(f'expected {ty[1]}')
            return int(value)
        if spec[0] == 'union':
            case = spec[2].get(value.case)
            if case is None:
                raise ValueError(f'unknown union case: {value.case!r}')
            field_name, payload_ty, case_class = case
            if type(value) is not _case_class(case_class):
                raise TypeError(f'payload does not match union case: {value.case!r}')
            message = _message(descriptor.message_type)
            if payload_ty[0] == 'empty':
                getattr(message, field_name).SetInParent()
            else:
                _write(message, field_name, value.payload, payload_ty)
            return message
        if not isinstance(value, _class(ty[1])):
            raise TypeError(f'expected {ty[1]}')
        message = _message(descriptor.message_type)
        for field in _descriptor(message).fields:
            domain_name, field_type = _fields(message)[field.name]
            _write(message, field.name, getattr(value, domain_name), field_type)
        return message
    if ty[0] == 'empty':
        if value is not None:
            raise TypeError('expected None for Empty')
        return _message(descriptor.message_type)
    if ty[0] == 'datetime':
        if not isinstance(value, DateTime):
            raise TypeError('expected DateTime')
        return value.to_wire()
    if ty[0] == 'uptime':
        if not isinstance(value, Uptime):
            raise TypeError('expected Uptime')
        return value.ticks
    return _checked(value, ty, allow_nonfinite=_allows_nonfinite_float(ty, descriptor))


def _write(message: Message, name: str, value: object, ty: TypeSpec) -> None:
    ty = _resolve(ty)
    if ty[0] == 'option':
        if value is None:
            return
        ty = _resolve(ty[1])
    descriptor = _field(message, name)
    if _is_repeated(descriptor):
        container = getattr(message, name)
        if ty[0] == 'map':
            if not isinstance(value, Mapping):
                raise TypeError('expected mapping')
            for key, item in value.items():
                entry = container.add()
                _write(entry, 'key', key, ty[1])
                _write(entry, 'value', item, ty[2])
        elif (ty[0] == 'list' or ty[0] == 'set'):
            if ty[0] == 'list' and not isinstance(value, list):
                raise TypeError('expected list')
            if ty[0] == 'set' and not isinstance(value, (set, frozenset)):
                raise TypeError('expected set')
            items = cast(Iterable[object], value)
            element = ty[1]
            values = sorted(items, key=lambda item: _canonical_set_key(item, element)) if ty[0] == 'set' else items
            for item in values:
                encoded = _encode_atom(item, ty[1], descriptor)
                if descriptor.message_type is not None:
                    container.add().CopyFrom(encoded)
                else:
                    container.append(encoded)
        else:
            raise TypeError(f'expected collection for {name}')
        return
    encoded = _encode_atom(value, ty, descriptor)
    if (
        descriptor.type == FieldDescriptor.TYPE_FLOAT
        and math.isfinite(encoded)
        and abs(encoded) > 3.4028234663852886e38
    ):
        raise ValueError(f'float32 outside finite range: {value!r}')
    if descriptor.message_type is not None:
        getattr(message, name).CopyFrom(encoded)
    else:
        setattr(message, name, encoded)


def _decode_atom(value: Any, ty: TypeSpec, descriptor: FieldDescriptor) -> Any:
    ty = _resolve(ty)
    if ty[0] == 'option':
        return _decode_atom(value, ty[1], descriptor)
    if ty[0] in ('list', 'set', 'map'):
        return _read(value, 'value', ty)
    if ty[0] == 'named':
        spec = _declaration(ty[1])[2]
        if spec[0] == 'enum':
            cls = _class(ty[1])
            try:
                return cls(value)
            except (TypeError, ValueError) as error:
                raise CodecInvariantError(f'unknown enum value for {ty[1]}: {value!r}') from error
        if spec[0] == 'union':
            selected = value.WhichOneof(spec[1])
            if selected is None:
                raise CodecInvariantError(f'missing union case for {ty[1]}')
            for case, (wire_name, payload_ty, case_class) in spec[2].items():
                if wire_name == selected:
                    cls = _case_class(case_class)
                    if payload_ty[0] == 'empty':
                        return cls()
                    return cls(payload=_read(value, wire_name, payload_ty))
            raise CodecInvariantError(f'unknown union field: {selected!r}')
        cls = _class(ty[1])
        fields = _fields(value)
        return cls(**{domain_name: _read(value, wire_name, field_type)
                      for wire_name, (domain_name, field_type) in fields.items()})
    if ty[0] == 'empty':
        return None
    if ty[0] == 'datetime':
        try:
            return DateTime.from_wire(value)
        except (TypeError, ValueError) as error:
            raise CodecInvariantError('malformed UTC DateTime') from error
    if ty[0] == 'uptime':
        try:
            return Uptime(value)
        except (TypeError, ValueError) as error:
            raise CodecInvariantError('invalid Uptime') from error
    return _checked(value, ty, allow_nonfinite=_allows_nonfinite_float(ty, descriptor))


def _read(message: Message, name: str, ty: TypeSpec) -> Any:
    try:
        return _read_field(message, name, ty)
    except (TypeError, ValueError) as error:
        raise CodecInvariantError(f'{_descriptor(message).full_name}.{name}: {error}') from error


def _read_field(message: Message, name: str, ty: TypeSpec) -> Any:
    ty = _resolve(ty)
    descriptor = _field(message, name)
    if ty[0] == 'option':
        if not message.HasField(name):
            return None
        ty = _resolve(ty[1])
    value = getattr(message, name)
    if _is_repeated(descriptor):
        if ty[0] == 'map':
            result = {}
            for index, entry in enumerate(value):
                try:
                    key = _read(entry, 'key', ty[1])
                    if key in result:
                        raise CodecInvariantError('duplicate map key')
                    result[key] = _read(entry, 'value', ty[2])
                except (TypeError, ValueError) as error:
                    raise CodecInvariantError(f'[{index}]: {error}') from error
            return result
        if (ty[0] != 'list' and ty[0] != 'set'):
            raise CodecInvariantError(f'noncollection metadata for repeated field {name}')
        element = ty[1]
        values = []
        for index, item in enumerate(value):
            try:
                values.append(_decode_atom(item, element, descriptor))
            except (TypeError, ValueError) as error:
                raise CodecInvariantError(f'[{index}]: {error}') from error
        if ty[0] == 'set':
            keys = [_canonical_set_key(item, ty[1]) for item in values]
            if len(set(keys)) != len(values):
                raise CodecInvariantError('duplicate set value')
            try:
                return set(values)
            except TypeError as error:
                raise CodecInvariantError('set element is not hashable in the Python Domain projection') from error
        return values
    if descriptor.message_type is not None and not message.HasField(name):
        raise CodecInvariantError(f'missing message field {name}')
    return _decode_atom(value, ty, descriptor)


def _reason_class(domain: str) -> type[IntEnum]:
    return TransportError if domain == 'TransportError' else _class(domain)


def _encode_failure(failure: Failure[Any] | Issue[Any], descriptor: Descriptor | None) -> Message:
    message = _message(descriptor)
    for field, domain in _reason_fields(descriptor).items():
        if type(failure.reason) is _reason_class(domain):
            setattr(message, field, int(failure.reason))
            setattr(message, 'code', _checked(failure.code, ('int', -2147483648, 2147483647)))
            setattr(message, 'message', _checked(failure.message, ('str',)))
            return message
    raise TypeError('undeclared failure reason')


@overload
def _decode_failure(message: Message, issue: Literal[False] = False) -> Failure[IntEnum]: ...

@overload
def _decode_failure(message: Message, issue: Literal[True]) -> Issue[IntEnum]: ...

def _decode_failure(message: Message, issue: bool = False) -> Failure[IntEnum] | Issue[IntEnum]:
    selected = message.WhichOneof('reason')
    if selected is None:
        raise CodecInvariantError('missing failure reason')
    domain = _reason_fields(_descriptor(message)).get(selected)
    if domain is None:
        raise CodecInvariantError(f'unknown failure reason: {selected}')
    reason = _reason_class(domain)(getattr(message, selected))
    return (Issue if issue else Failure)(reason, getattr(message, 'code'), getattr(message, 'message'))


def _encode_request(name: str, values: tuple[object, ...]) -> Message:
    request, _, params, _, _, _ = _method(name)
    if len(values) != len(params):
        raise TypeError(f'{name} expects {len(params)} arguments')
    message = _new_message(request)
    for (field, ty), value in zip(params, values):
        _write(message, field, value, ty)
    return message


def _decode_request(name: str, message: Message) -> tuple[object, ...]:
    method = _method(name)
    _expect_message(message, method.request, name)
    return tuple(_read(message, field, ty) for field, ty in method.parameters)


def _encode_response(name: str, value: object) -> Message:
    _, response, _, success, is_result, _ = _method(name)
    message = _new_message(response)
    if is_result:
        if not isinstance(value, Result):
            raise TypeError('servant must return Result')
        if value.error is not None:
            descriptor = _field(message, 'error').message_type
            getattr(message, 'error').CopyFrom(_encode_failure(value.error, descriptor))
            return message
        value = value.value
    if success is not None:
        field, ty = success
        _write(message, field, value, ty)
    return message


def _decode_response(name: str, message: Message) -> object:
    method = _method(name)
    _expect_message(message, method.response, name)
    _, _, _, success, is_result, _ = method
    if is_result and message.WhichOneof('result') == 'error':
        return Result(error=_decode_failure(getattr(message, 'error')))
    if success is None:
        value = None
    else:
        field, ty = success
        if is_result and message.WhichOneof('result') is None and _resolve(ty)[0] != 'option':
            raise CodecInvariantError('missing response result')
        value = _read(message, field, ty)
    return Result(value=value) if is_result else value


def _encode_notification(name: str, frame: Event[Any, Any] | Snapshot[Any, Any]) -> Message:
    method = _method(name)
    if method.frame is None:
        raise CodecInvariantError(f'{name} is not a streaming method')
    response = method.response
    kind, ty = method.frame
    message = _new_message(response)
    if kind == 'event':
        if frame.kind == 'value':
            _write(message, 'event', frame.value, ty)
        elif frame.kind == 'discontinuity':
            getattr(message, 'discontinuity').SetInParent()
        elif frame.kind == 'issue':
            if frame.issue is None:
                raise CodecInvariantError('missing event issue')
            descriptor = _field(message, 'issue').message_type
            getattr(message, 'issue').CopyFrom(_encode_failure(frame.issue, descriptor))
        else:
            raise ValueError('invalid Event frame')
    elif frame.kind == 'current':
        if _resolve(ty)[0] == 'option' and frame.value is None:
            _field(message, 'current_none')
            getattr(message, 'current_none').SetInParent()
        else:
            _write(message, 'current', frame.value, ty)
    elif frame.kind in ('stale', 'unavailable'):
        if frame.issue is None:
            raise CodecInvariantError('missing state issue')
        if frame.kind == 'unavailable' and frame.value is not None:
            raise ValueError('unavailable state carries a value')
        getattr(message, 'stale').SetInParent()
        if frame.kind == 'stale':
            if _resolve(ty)[0] == 'option' and frame.value is None:
                _field(getattr(message, 'stale'), 'last_none')
                getattr(message, 'stale').last_none.SetInParent()
            elif frame.value is not None:
                _write(getattr(message, 'stale'), 'last', frame.value, ty)
            else:
                raise ValueError('non-Option stale state requires a last value')
        if frame.issue is not None:
            descriptor = _field(getattr(message, 'stale'), 'issue').message_type
            getattr(message, 'stale').issue.CopyFrom(_encode_failure(frame.issue, descriptor))
    else:
        raise ValueError('invalid Snapshot frame')
    return message


def _none_marker(message: Message, name: str, option_value: bool) -> bool:
    field = _descriptor(message).fields_by_name.get(name)
    if field is None:
        if option_value:
            raise CodecInvariantError(f'missing Option-state marker: {name}')
        return False
    if field.message_type is None or field.message_type.fields or not field.has_presence:
        raise CodecInvariantError(f'invalid Option-state marker: {name}')
    present = message.HasField(name)
    if present and not option_value:
        raise CodecInvariantError('None marker on non-Option state')
    return present


def _decode_notification(name: str, message: Message) -> Event[Any, Any] | Snapshot[Any, Any]:
    frame = _method(name).frame
    if frame is None:
        raise CodecInvariantError(f'{name} is not a streaming method')
    _expect_message(message, _method(name).response, name)
    kind, ty = frame
    selected = message.WhichOneof('notification' if kind == 'event' else 'snapshot')
    if selected is None:
        raise CodecInvariantError('missing notification')
    if kind == 'event':
        if selected == 'discontinuity':
            return Event('discontinuity')
        if selected == 'issue':
            return Event('issue', issue=_decode_failure(getattr(message, 'issue'), True))
        return Event('value', value=_read(message, selected, ty))
    option_value = _resolve(ty)[0] == 'option'
    _none_marker(message, 'current_none', option_value)
    stale = getattr(message, 'stale')
    has_none = _none_marker(stale, 'last_none', option_value)
    if selected == 'current':
        return Snapshot('current', value=_read(message, selected, ty))
    if selected == 'current_none':
        return Snapshot('current', value=None)
    if selected != 'stale':
        raise CodecInvariantError(f'unknown state arm: {selected}')
    has_last = stale.HasField('last')
    if has_last and has_none:
        raise CodecInvariantError('state carries both last and last_none')
    last = _read(stale, 'last', ty) if has_last else None
    issue = _decode_failure(stale.issue, True) if 'issue' in stale.DESCRIPTOR.fields_by_name and stale.HasField('issue') else None
    if issue is None:
        raise CodecInvariantError('missing state issue')
    return Snapshot('stale' if has_last or has_none else 'unavailable', value=last, issue=issue)


def _declaration(identity: str) -> DeclarationSpec:
    declaration = _DECLS.get(identity)
    if declaration is None:
        raise CodecInvariantError(f'missing declaration metadata: {identity}')
    return declaration


def _method(name: str) -> MethodSpec:
    method = _METHODS.get(name)
    if method is None:
        raise CodecInvariantError(f'missing method metadata: {name}')
    return method


def _field(message: Message, name: str) -> FieldDescriptor:
    field = _descriptor(message).fields_by_name.get(name)
    if field is None:
        raise CodecInvariantError(f'missing field {_descriptor(message).full_name}.{name}')
    return field


def _fields(message: Message) -> dict[str, FieldSpec]:
    fields = _FIELDS.get(_descriptor(message).name)
    if fields is None or set(fields) != set(_descriptor(message).fields_by_name):
        raise CodecInvariantError(f'field metadata mismatch: {_descriptor(message).full_name}')
    return fields


def _reason_fields(descriptor: Descriptor | None) -> dict[str, str]:
    if descriptor is None or descriptor.name not in _REASONS:
        raise CodecInvariantError(f'missing failure metadata: {descriptor}')
    return _REASONS[descriptor.name]


def _new_message(name: str) -> Message:
    factory = getattr(_pb2, name, None)
    if factory is None:
        raise CodecInvariantError(f'missing protobuf message: {name}')
    return cast(Message, factory())


def _descriptor(message: Message) -> Descriptor:
    descriptor = message.DESCRIPTOR
    if descriptor is None:
        raise CodecInvariantError('protobuf message has no descriptor')
    return cast(Descriptor, descriptor)


def _expect_message(message: Message, expected: str, method: str) -> None:
    reference = _new_message(expected)
    if _descriptor(message).full_name != _descriptor(reference).full_name:
        raise CodecInvariantError(f'{method}: expected {_descriptor(reference).full_name}, got {_descriptor(message).full_name}')

def encode_camera_service_capture_frame_request(camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str) -> Message:
    return _encode_request("camera_service_capture_frame", (camera_id, stream_id,))

def decode_camera_service_capture_frame_request(message: Message) -> tuple[_ts2x_builtins.str, _ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str, _ts2x_builtins.str]", _decode_request("camera_service_capture_frame", message))

def encode_camera_service_capture_frame_response(value: Result[rosa.hardware.CameraFrame, rosa.hardware.CaptureError | TransportError]) -> Message:
    return _encode_response("camera_service_capture_frame", value)

def decode_camera_service_capture_frame_response(message: Message) -> Result[rosa.hardware.CameraFrame, rosa.hardware.CaptureError | TransportError]:
    return cast("Result[rosa.hardware.CameraFrame, rosa.hardware.CaptureError | TransportError]", _decode_response("camera_service_capture_frame", message))

def encode_camera_service_capture_frames_request(camera_id: _ts2x_builtins.str, stream_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> Message:
    return _encode_request("camera_service_capture_frames", (camera_id, stream_ids,))

def decode_camera_service_capture_frames_request(message: Message) -> tuple[_ts2x_builtins.str, _ts2x_builtins.list[_ts2x_builtins.str]]:
    return cast("tuple[_ts2x_builtins.str, _ts2x_builtins.list[_ts2x_builtins.str]]", _decode_request("camera_service_capture_frames", message))

def encode_camera_service_capture_frames_response(value: Result[_ts2x_builtins.list[rosa.hardware.CameraFrame], rosa.hardware.CaptureError | TransportError]) -> Message:
    return _encode_response("camera_service_capture_frames", value)

def decode_camera_service_capture_frames_response(message: Message) -> Result[_ts2x_builtins.list[rosa.hardware.CameraFrame], rosa.hardware.CaptureError | TransportError]:
    return cast("Result[_ts2x_builtins.list[rosa.hardware.CameraFrame], rosa.hardware.CaptureError | TransportError]", _decode_response("camera_service_capture_frames", message))

def encode_camera_service_close_request(camera_id: _ts2x_builtins.str) -> Message:
    return _encode_request("camera_service_close", (camera_id,))

def decode_camera_service_close_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("camera_service_close", message))

def encode_camera_service_close_response(value: Result[None, TransportError]) -> Message:
    return _encode_response("camera_service_close", value)

def decode_camera_service_close_response(message: Message) -> Result[None, TransportError]:
    return cast("Result[None, TransportError]", _decode_response("camera_service_close", message))

def encode_camera_service_get_device_info_request(camera_id: _ts2x_builtins.str) -> Message:
    return _encode_request("camera_service_get_device_info", (camera_id,))

def decode_camera_service_get_device_info_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("camera_service_get_device_info", message))

def encode_camera_service_get_device_info_response(value: Result[Optional[rosa.hardware.CameraDeviceInfo], TransportError]) -> Message:
    return _encode_response("camera_service_get_device_info", value)

def decode_camera_service_get_device_info_response(message: Message) -> Result[Optional[rosa.hardware.CameraDeviceInfo], TransportError]:
    return cast("Result[Optional[rosa.hardware.CameraDeviceInfo], TransportError]", _decode_response("camera_service_get_device_info", message))

def encode_camera_service_get_stream_profile_request(camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str) -> Message:
    return _encode_request("camera_service_get_stream_profile", (camera_id, stream_id,))

def decode_camera_service_get_stream_profile_request(message: Message) -> tuple[_ts2x_builtins.str, _ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str, _ts2x_builtins.str]", _decode_request("camera_service_get_stream_profile", message))

def encode_camera_service_get_stream_profile_response(value: Result[Optional[rosa.hardware.StreamProfile], TransportError]) -> Message:
    return _encode_response("camera_service_get_stream_profile", value)

def decode_camera_service_get_stream_profile_response(message: Message) -> Result[Optional[rosa.hardware.StreamProfile], TransportError]:
    return cast("Result[Optional[rosa.hardware.StreamProfile], TransportError]", _decode_response("camera_service_get_stream_profile", message))

def encode_camera_service_list_calibrations_request(camera_id: _ts2x_builtins.str) -> Message:
    return _encode_request("camera_service_list_calibrations", (camera_id,))

def decode_camera_service_list_calibrations_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("camera_service_list_calibrations", message))

def encode_camera_service_list_calibrations_response(value: Result[_ts2x_builtins.list[rosa.hardware.CameraCalibration], TransportError]) -> Message:
    return _encode_response("camera_service_list_calibrations", value)

def decode_camera_service_list_calibrations_response(message: Message) -> Result[_ts2x_builtins.list[rosa.hardware.CameraCalibration], TransportError]:
    return cast("Result[_ts2x_builtins.list[rosa.hardware.CameraCalibration], TransportError]", _decode_response("camera_service_list_calibrations", message))

def encode_camera_service_list_camera_ids_request() -> Message:
    return _encode_request("camera_service_list_camera_ids", ())

def decode_camera_service_list_camera_ids_request(message: Message) -> tuple[()]:
    return cast("tuple[()]", _decode_request("camera_service_list_camera_ids", message))

def encode_camera_service_list_camera_ids_response(value: Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]) -> Message:
    return _encode_response("camera_service_list_camera_ids", value)

def decode_camera_service_list_camera_ids_response(message: Message) -> Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]:
    return cast("Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]", _decode_response("camera_service_list_camera_ids", message))

def encode_camera_service_list_cameras_request() -> Message:
    return _encode_request("camera_service_list_cameras", ())

def decode_camera_service_list_cameras_request(message: Message) -> tuple[()]:
    return cast("tuple[()]", _decode_request("camera_service_list_cameras", message))

def encode_camera_service_list_cameras_response(value: Result[_ts2x_builtins.list[rosa.hardware.CameraDeviceInfo], TransportError]) -> Message:
    return _encode_response("camera_service_list_cameras", value)

def decode_camera_service_list_cameras_response(message: Message) -> Result[_ts2x_builtins.list[rosa.hardware.CameraDeviceInfo], TransportError]:
    return cast("Result[_ts2x_builtins.list[rosa.hardware.CameraDeviceInfo], TransportError]", _decode_response("camera_service_list_cameras", message))

def encode_camera_service_list_supported_stream_profiles_request(camera_id: _ts2x_builtins.str) -> Message:
    return _encode_request("camera_service_list_supported_stream_profiles", (camera_id,))

def decode_camera_service_list_supported_stream_profiles_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("camera_service_list_supported_stream_profiles", message))

def encode_camera_service_list_supported_stream_profiles_response(value: Result[_ts2x_builtins.list[rosa.hardware.StreamProfile], TransportError]) -> Message:
    return _encode_response("camera_service_list_supported_stream_profiles", value)

def decode_camera_service_list_supported_stream_profiles_response(message: Message) -> Result[_ts2x_builtins.list[rosa.hardware.StreamProfile], TransportError]:
    return cast("Result[_ts2x_builtins.list[rosa.hardware.StreamProfile], TransportError]", _decode_response("camera_service_list_supported_stream_profiles", message))

def encode_camera_service_observe_calibration_request(camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str) -> Message:
    return _encode_request("camera_service_observe_calibration", (camera_id, stream_id,))

def decode_camera_service_observe_calibration_request(message: Message) -> tuple[_ts2x_builtins.str, _ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str, _ts2x_builtins.str]", _decode_request("camera_service_observe_calibration", message))

def encode_camera_service_observe_calibration_notification(value: Snapshot[rosa.hardware.CameraCalibration, TransportError]) -> Message:
    return _encode_notification("camera_service_observe_calibration", value)

def decode_camera_service_observe_calibration_notification(message: Message) -> Snapshot[rosa.hardware.CameraCalibration, TransportError]:
    return cast("Snapshot[rosa.hardware.CameraCalibration, TransportError]", _decode_notification("camera_service_observe_calibration", message))

def encode_camera_service_observe_status_request(camera_id: _ts2x_builtins.str) -> Message:
    return _encode_request("camera_service_observe_status", (camera_id,))

def decode_camera_service_observe_status_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("camera_service_observe_status", message))

def encode_camera_service_observe_status_notification(value: Snapshot[rosa.hardware.CameraStatus, TransportError]) -> Message:
    return _encode_notification("camera_service_observe_status", value)

def decode_camera_service_observe_status_notification(message: Message) -> Snapshot[rosa.hardware.CameraStatus, TransportError]:
    return cast("Snapshot[rosa.hardware.CameraStatus, TransportError]", _decode_notification("camera_service_observe_status", message))

def encode_camera_service_observe_stream_settings_request(camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str) -> Message:
    return _encode_request("camera_service_observe_stream_settings", (camera_id, stream_id,))

def decode_camera_service_observe_stream_settings_request(message: Message) -> tuple[_ts2x_builtins.str, _ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str, _ts2x_builtins.str]", _decode_request("camera_service_observe_stream_settings", message))

def encode_camera_service_observe_stream_settings_notification(value: Snapshot[rosa.hardware.StreamSettings, TransportError]) -> Message:
    return _encode_notification("camera_service_observe_stream_settings", value)

def decode_camera_service_observe_stream_settings_notification(message: Message) -> Snapshot[rosa.hardware.StreamSettings, TransportError]:
    return cast("Snapshot[rosa.hardware.StreamSettings, TransportError]", _decode_notification("camera_service_observe_stream_settings", message))

def encode_camera_service_open_request(camera_id: _ts2x_builtins.str) -> Message:
    return _encode_request("camera_service_open", (camera_id,))

def decode_camera_service_open_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("camera_service_open", message))

def encode_camera_service_open_response(value: Result[None, rosa.hardware.CameraControlError | TransportError]) -> Message:
    return _encode_response("camera_service_open", value)

def decode_camera_service_open_response(message: Message) -> Result[None, rosa.hardware.CameraControlError | TransportError]:
    return cast("Result[None, rosa.hardware.CameraControlError | TransportError]", _decode_response("camera_service_open", message))

def encode_camera_service_set_calibration_request(camera_id: _ts2x_builtins.str, calibration: rosa.hardware.CameraCalibration) -> Message:
    return _encode_request("camera_service_set_calibration", (camera_id, calibration,))

def decode_camera_service_set_calibration_request(message: Message) -> tuple[_ts2x_builtins.str, rosa.hardware.CameraCalibration]:
    return cast("tuple[_ts2x_builtins.str, rosa.hardware.CameraCalibration]", _decode_request("camera_service_set_calibration", message))

def encode_camera_service_set_calibration_response(value: Result[None, rosa.hardware.CalibrationError | TransportError]) -> Message:
    return _encode_response("camera_service_set_calibration", value)

def decode_camera_service_set_calibration_response(message: Message) -> Result[None, rosa.hardware.CalibrationError | TransportError]:
    return cast("Result[None, rosa.hardware.CalibrationError | TransportError]", _decode_response("camera_service_set_calibration", message))

def encode_camera_service_set_stream_profile_request(camera_id: _ts2x_builtins.str, profile: rosa.hardware.StreamProfile) -> Message:
    return _encode_request("camera_service_set_stream_profile", (camera_id, profile,))

def decode_camera_service_set_stream_profile_request(message: Message) -> tuple[_ts2x_builtins.str, rosa.hardware.StreamProfile]:
    return cast("tuple[_ts2x_builtins.str, rosa.hardware.StreamProfile]", _decode_request("camera_service_set_stream_profile", message))

def encode_camera_service_set_stream_profile_response(value: Result[None, rosa.hardware.StreamProfileError | TransportError]) -> Message:
    return _encode_response("camera_service_set_stream_profile", value)

def decode_camera_service_set_stream_profile_response(message: Message) -> Result[None, rosa.hardware.StreamProfileError | TransportError]:
    return cast("Result[None, rosa.hardware.StreamProfileError | TransportError]", _decode_response("camera_service_set_stream_profile", message))

def encode_camera_service_set_stream_settings_request(camera_id: _ts2x_builtins.str, settings: rosa.hardware.StreamSettings) -> Message:
    return _encode_request("camera_service_set_stream_settings", (camera_id, settings,))

def decode_camera_service_set_stream_settings_request(message: Message) -> tuple[_ts2x_builtins.str, rosa.hardware.StreamSettings]:
    return cast("tuple[_ts2x_builtins.str, rosa.hardware.StreamSettings]", _decode_request("camera_service_set_stream_settings", message))

def encode_camera_service_set_stream_settings_response(value: Result[None, rosa.hardware.StreamSettingsError | TransportError]) -> Message:
    return _encode_response("camera_service_set_stream_settings", value)

def decode_camera_service_set_stream_settings_response(message: Message) -> Result[None, rosa.hardware.StreamSettingsError | TransportError]:
    return cast("Result[None, rosa.hardware.StreamSettingsError | TransportError]", _decode_response("camera_service_set_stream_settings", message))

def encode_camera_service_start_streams_request(camera_id: _ts2x_builtins.str, stream_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> Message:
    return _encode_request("camera_service_start_streams", (camera_id, stream_ids,))

def decode_camera_service_start_streams_request(message: Message) -> tuple[_ts2x_builtins.str, _ts2x_builtins.list[_ts2x_builtins.str]]:
    return cast("tuple[_ts2x_builtins.str, _ts2x_builtins.list[_ts2x_builtins.str]]", _decode_request("camera_service_start_streams", message))

def encode_camera_service_start_streams_response(value: Result[None, rosa.hardware.StreamControlError | TransportError]) -> Message:
    return _encode_response("camera_service_start_streams", value)

def decode_camera_service_start_streams_response(message: Message) -> Result[None, rosa.hardware.StreamControlError | TransportError]:
    return cast("Result[None, rosa.hardware.StreamControlError | TransportError]", _decode_response("camera_service_start_streams", message))

def encode_camera_service_stop_all_streams_request(camera_id: _ts2x_builtins.str) -> Message:
    return _encode_request("camera_service_stop_all_streams", (camera_id,))

def decode_camera_service_stop_all_streams_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("camera_service_stop_all_streams", message))

def encode_camera_service_stop_all_streams_response(value: Result[None, TransportError]) -> Message:
    return _encode_response("camera_service_stop_all_streams", value)

def decode_camera_service_stop_all_streams_response(message: Message) -> Result[None, TransportError]:
    return cast("Result[None, TransportError]", _decode_response("camera_service_stop_all_streams", message))

def encode_camera_service_stop_streams_request(camera_id: _ts2x_builtins.str, stream_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> Message:
    return _encode_request("camera_service_stop_streams", (camera_id, stream_ids,))

def decode_camera_service_stop_streams_request(message: Message) -> tuple[_ts2x_builtins.str, _ts2x_builtins.list[_ts2x_builtins.str]]:
    return cast("tuple[_ts2x_builtins.str, _ts2x_builtins.list[_ts2x_builtins.str]]", _decode_request("camera_service_stop_streams", message))

def encode_camera_service_stop_streams_response(value: Result[None, TransportError]) -> Message:
    return _encode_response("camera_service_stop_streams", value)

def decode_camera_service_stop_streams_response(message: Message) -> Result[None, TransportError]:
    return cast("Result[None, TransportError]", _decode_response("camera_service_stop_streams", message))

def encode_camera_service_stream_frames_request(camera_id: _ts2x_builtins.str, stream_id: _ts2x_builtins.str) -> Message:
    return _encode_request("camera_service_stream_frames", (camera_id, stream_id,))

def decode_camera_service_stream_frames_request(message: Message) -> tuple[_ts2x_builtins.str, _ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str, _ts2x_builtins.str]", _decode_request("camera_service_stream_frames", message))

def encode_camera_service_stream_frames_notification(value: Event[rosa.hardware.CameraFrame, TransportError]) -> Message:
    return _encode_notification("camera_service_stream_frames", value)

def decode_camera_service_stream_frames_notification(message: Message) -> Event[rosa.hardware.CameraFrame, TransportError]:
    return cast("Event[rosa.hardware.CameraFrame, TransportError]", _decode_notification("camera_service_stream_frames", message))

def encode_chassis_drive_request(velocity: rosa.hardware.ChassisVelocity, watchdog_timeout: Optional[_ts2x_builtins.int]) -> Message:
    return _encode_request("chassis_drive", (velocity, watchdog_timeout,))

def decode_chassis_drive_request(message: Message) -> tuple[rosa.hardware.ChassisVelocity, Optional[_ts2x_builtins.int]]:
    return cast("tuple[rosa.hardware.ChassisVelocity, Optional[_ts2x_builtins.int]]", _decode_request("chassis_drive", message))

def encode_chassis_drive_response(value: Result[None, rosa.hardware.DriveError | TransportError]) -> Message:
    return _encode_response("chassis_drive", value)

def decode_chassis_drive_response(message: Message) -> Result[None, rosa.hardware.DriveError | TransportError]:
    return cast("Result[None, rosa.hardware.DriveError | TransportError]", _decode_response("chassis_drive", message))

def encode_chassis_enter_free_drive_request() -> Message:
    return _encode_request("chassis_enter_free_drive", ())

def decode_chassis_enter_free_drive_request(message: Message) -> tuple[()]:
    return cast("tuple[()]", _decode_request("chassis_enter_free_drive", message))

def encode_chassis_enter_free_drive_response(value: Result[None, rosa.hardware.FreeDriveError | TransportError]) -> Message:
    return _encode_response("chassis_enter_free_drive", value)

def decode_chassis_enter_free_drive_response(message: Message) -> Result[None, rosa.hardware.FreeDriveError | TransportError]:
    return cast("Result[None, rosa.hardware.FreeDriveError | TransportError]", _decode_response("chassis_enter_free_drive", message))

def encode_chassis_estop_request() -> Message:
    return _encode_request("chassis_estop", ())

def decode_chassis_estop_request(message: Message) -> tuple[()]:
    return cast("tuple[()]", _decode_request("chassis_estop", message))

def encode_chassis_estop_response(value: Result[None, TransportError]) -> Message:
    return _encode_response("chassis_estop", value)

def decode_chassis_estop_response(message: Message) -> Result[None, TransportError]:
    return cast("Result[None, TransportError]", _decode_response("chassis_estop", message))

def encode_chassis_get_device_info_request() -> Message:
    return _encode_request("chassis_get_device_info", ())

def decode_chassis_get_device_info_request(message: Message) -> tuple[()]:
    return cast("tuple[()]", _decode_request("chassis_get_device_info", message))

def encode_chassis_get_device_info_response(value: Result[rosa.hardware.ChassisDeviceInfo, TransportError]) -> Message:
    return _encode_response("chassis_get_device_info", value)

def decode_chassis_get_device_info_response(message: Message) -> Result[rosa.hardware.ChassisDeviceInfo, TransportError]:
    return cast("Result[rosa.hardware.ChassisDeviceInfo, TransportError]", _decode_response("chassis_get_device_info", message))

def encode_chassis_observe_odometry_request() -> Message:
    return _encode_request("chassis_observe_odometry", ())

def decode_chassis_observe_odometry_request(message: Message) -> tuple[()]:
    return cast("tuple[()]", _decode_request("chassis_observe_odometry", message))

def encode_chassis_observe_odometry_notification(value: Snapshot[rosa.hardware.Odometry, TransportError]) -> Message:
    return _encode_notification("chassis_observe_odometry", value)

def decode_chassis_observe_odometry_notification(message: Message) -> Snapshot[rosa.hardware.Odometry, TransportError]:
    return cast("Snapshot[rosa.hardware.Odometry, TransportError]", _decode_notification("chassis_observe_odometry", message))

def encode_chassis_observe_status_request() -> Message:
    return _encode_request("chassis_observe_status", ())

def decode_chassis_observe_status_request(message: Message) -> tuple[()]:
    return cast("tuple[()]", _decode_request("chassis_observe_status", message))

def encode_chassis_observe_status_notification(value: Snapshot[rosa.hardware.ChassisStatus, TransportError]) -> Message:
    return _encode_notification("chassis_observe_status", value)

def decode_chassis_observe_status_notification(message: Message) -> Snapshot[rosa.hardware.ChassisStatus, TransportError]:
    return cast("Snapshot[rosa.hardware.ChassisStatus, TransportError]", _decode_notification("chassis_observe_status", message))

def encode_chassis_park_request() -> Message:
    return _encode_request("chassis_park", ())

def decode_chassis_park_request(message: Message) -> tuple[()]:
    return cast("tuple[()]", _decode_request("chassis_park", message))

def encode_chassis_park_response(value: Result[None, rosa.hardware.ParkError | TransportError]) -> Message:
    return _encode_response("chassis_park", value)

def decode_chassis_park_response(message: Message) -> Result[None, rosa.hardware.ParkError | TransportError]:
    return cast("Result[None, rosa.hardware.ParkError | TransportError]", _decode_response("chassis_park", message))

def encode_chassis_reset_estop_request() -> Message:
    return _encode_request("chassis_reset_estop", ())

def decode_chassis_reset_estop_request(message: Message) -> tuple[()]:
    return cast("tuple[()]", _decode_request("chassis_reset_estop", message))

def encode_chassis_reset_estop_response(value: Result[None, rosa.hardware.ResetEstopError | TransportError]) -> Message:
    return _encode_response("chassis_reset_estop", value)

def decode_chassis_reset_estop_response(message: Message) -> Result[None, rosa.hardware.ResetEstopError | TransportError]:
    return cast("Result[None, rosa.hardware.ResetEstopError | TransportError]", _decode_response("chassis_reset_estop", message))

def encode_chassis_reset_odometry_request(new_pose: Optional[rosa.geometry.Pose]) -> Message:
    return _encode_request("chassis_reset_odometry", (new_pose,))

def decode_chassis_reset_odometry_request(message: Message) -> tuple[Optional[rosa.geometry.Pose]]:
    return cast("tuple[Optional[rosa.geometry.Pose]]", _decode_request("chassis_reset_odometry", message))

def encode_chassis_reset_odometry_response(value: Result[None, rosa.hardware.ResetOdometryError | TransportError]) -> Message:
    return _encode_response("chassis_reset_odometry", value)

def decode_chassis_reset_odometry_response(message: Message) -> Result[None, rosa.hardware.ResetOdometryError | TransportError]:
    return cast("Result[None, rosa.hardware.ResetOdometryError | TransportError]", _decode_response("chassis_reset_odometry", message))

def encode_chassis_stop_request() -> Message:
    return _encode_request("chassis_stop", ())

def decode_chassis_stop_request(message: Message) -> tuple[()]:
    return cast("tuple[()]", _decode_request("chassis_stop", message))

def encode_chassis_stop_response(value: Result[None, TransportError]) -> Message:
    return _encode_response("chassis_stop", value)

def decode_chassis_stop_response(message: Message) -> Result[None, TransportError]:
    return cast("Result[None, TransportError]", _decode_response("chassis_stop", message))

def encode_imu_sensor_service_calibrate_zero_bias_request(sensor_id: _ts2x_builtins.str, duration: _ts2x_builtins.int) -> Message:
    return _encode_request("imu_sensor_service_calibrate_zero_bias", (sensor_id, duration,))

def decode_imu_sensor_service_calibrate_zero_bias_request(message: Message) -> tuple[_ts2x_builtins.str, _ts2x_builtins.int]:
    return cast("tuple[_ts2x_builtins.str, _ts2x_builtins.int]", _decode_request("imu_sensor_service_calibrate_zero_bias", message))

def encode_imu_sensor_service_calibrate_zero_bias_response(value: Result[None, rosa.hardware.ImuCalibrationError | TransportError]) -> Message:
    return _encode_response("imu_sensor_service_calibrate_zero_bias", value)

def decode_imu_sensor_service_calibrate_zero_bias_response(message: Message) -> Result[None, rosa.hardware.ImuCalibrationError | TransportError]:
    return cast("Result[None, rosa.hardware.ImuCalibrationError | TransportError]", _decode_response("imu_sensor_service_calibrate_zero_bias", message))

def encode_imu_sensor_service_get_device_info_request(sensor_id: _ts2x_builtins.str) -> Message:
    return _encode_request("imu_sensor_service_get_device_info", (sensor_id,))

def decode_imu_sensor_service_get_device_info_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("imu_sensor_service_get_device_info", message))

def encode_imu_sensor_service_get_device_info_response(value: Result[Optional[rosa.hardware.ImuDeviceInfo], TransportError]) -> Message:
    return _encode_response("imu_sensor_service_get_device_info", value)

def decode_imu_sensor_service_get_device_info_response(message: Message) -> Result[Optional[rosa.hardware.ImuDeviceInfo], TransportError]:
    return cast("Result[Optional[rosa.hardware.ImuDeviceInfo], TransportError]", _decode_response("imu_sensor_service_get_device_info", message))

def encode_imu_sensor_service_get_latest_measurement_request(sensor_id: _ts2x_builtins.str) -> Message:
    return _encode_request("imu_sensor_service_get_latest_measurement", (sensor_id,))

def decode_imu_sensor_service_get_latest_measurement_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("imu_sensor_service_get_latest_measurement", message))

def encode_imu_sensor_service_get_latest_measurement_response(value: Result[Optional[rosa.hardware.ImuMeasurement], TransportError]) -> Message:
    return _encode_response("imu_sensor_service_get_latest_measurement", value)

def decode_imu_sensor_service_get_latest_measurement_response(message: Message) -> Result[Optional[rosa.hardware.ImuMeasurement], TransportError]:
    return cast("Result[Optional[rosa.hardware.ImuMeasurement], TransportError]", _decode_response("imu_sensor_service_get_latest_measurement", message))

def encode_imu_sensor_service_list_sensor_ids_request() -> Message:
    return _encode_request("imu_sensor_service_list_sensor_ids", ())

def decode_imu_sensor_service_list_sensor_ids_request(message: Message) -> tuple[()]:
    return cast("tuple[()]", _decode_request("imu_sensor_service_list_sensor_ids", message))

def encode_imu_sensor_service_list_sensor_ids_response(value: Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]) -> Message:
    return _encode_response("imu_sensor_service_list_sensor_ids", value)

def decode_imu_sensor_service_list_sensor_ids_response(message: Message) -> Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]:
    return cast("Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]", _decode_response("imu_sensor_service_list_sensor_ids", message))

def encode_imu_sensor_service_list_sensors_request() -> Message:
    return _encode_request("imu_sensor_service_list_sensors", ())

def decode_imu_sensor_service_list_sensors_request(message: Message) -> tuple[()]:
    return cast("tuple[()]", _decode_request("imu_sensor_service_list_sensors", message))

def encode_imu_sensor_service_list_sensors_response(value: Result[_ts2x_builtins.list[rosa.hardware.ImuDeviceInfo], TransportError]) -> Message:
    return _encode_response("imu_sensor_service_list_sensors", value)

def decode_imu_sensor_service_list_sensors_response(message: Message) -> Result[_ts2x_builtins.list[rosa.hardware.ImuDeviceInfo], TransportError]:
    return cast("Result[_ts2x_builtins.list[rosa.hardware.ImuDeviceInfo], TransportError]", _decode_response("imu_sensor_service_list_sensors", message))

def encode_imu_sensor_service_observe_status_request(sensor_id: _ts2x_builtins.str) -> Message:
    return _encode_request("imu_sensor_service_observe_status", (sensor_id,))

def decode_imu_sensor_service_observe_status_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("imu_sensor_service_observe_status", message))

def encode_imu_sensor_service_observe_status_notification(value: Snapshot[rosa.hardware.ImuSensorStatus, TransportError]) -> Message:
    return _encode_notification("imu_sensor_service_observe_status", value)

def decode_imu_sensor_service_observe_status_notification(message: Message) -> Snapshot[rosa.hardware.ImuSensorStatus, TransportError]:
    return cast("Snapshot[rosa.hardware.ImuSensorStatus, TransportError]", _decode_notification("imu_sensor_service_observe_status", message))

def encode_imu_sensor_service_subscribe_measurements_request(sensor_id: _ts2x_builtins.str) -> Message:
    return _encode_request("imu_sensor_service_subscribe_measurements", (sensor_id,))

def decode_imu_sensor_service_subscribe_measurements_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("imu_sensor_service_subscribe_measurements", message))

def encode_imu_sensor_service_subscribe_measurements_notification(value: Event[rosa.hardware.ImuMeasurement, TransportError]) -> Message:
    return _encode_notification("imu_sensor_service_subscribe_measurements", value)

def decode_imu_sensor_service_subscribe_measurements_notification(message: Message) -> Event[rosa.hardware.ImuMeasurement, TransportError]:
    return cast("Event[rosa.hardware.ImuMeasurement, TransportError]", _decode_notification("imu_sensor_service_subscribe_measurements", message))

def encode_joint_control_service_disable_request(joint_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> Message:
    return _encode_request("joint_control_service_disable", (joint_ids,))

def decode_joint_control_service_disable_request(message: Message) -> tuple[_ts2x_builtins.list[_ts2x_builtins.str]]:
    return cast("tuple[_ts2x_builtins.list[_ts2x_builtins.str]]", _decode_request("joint_control_service_disable", message))

def encode_joint_control_service_disable_response(value: Result[None, TransportError]) -> Message:
    return _encode_response("joint_control_service_disable", value)

def decode_joint_control_service_disable_response(message: Message) -> Result[None, TransportError]:
    return cast("Result[None, TransportError]", _decode_response("joint_control_service_disable", message))

def encode_joint_control_service_enable_request(joint_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> Message:
    return _encode_request("joint_control_service_enable", (joint_ids,))

def decode_joint_control_service_enable_request(message: Message) -> tuple[_ts2x_builtins.list[_ts2x_builtins.str]]:
    return cast("tuple[_ts2x_builtins.list[_ts2x_builtins.str]]", _decode_request("joint_control_service_enable", message))

def encode_joint_control_service_enable_response(value: Result[None, rosa.hardware.EnableJointError | TransportError]) -> Message:
    return _encode_response("joint_control_service_enable", value)

def decode_joint_control_service_enable_response(message: Message) -> Result[None, rosa.hardware.EnableJointError | TransportError]:
    return cast("Result[None, rosa.hardware.EnableJointError | TransportError]", _decode_response("joint_control_service_enable", message))

def encode_joint_control_service_get_joint_ids_request() -> Message:
    return _encode_request("joint_control_service_get_joint_ids", ())

def decode_joint_control_service_get_joint_ids_request(message: Message) -> tuple[()]:
    return cast("tuple[()]", _decode_request("joint_control_service_get_joint_ids", message))

def encode_joint_control_service_get_joint_ids_response(value: Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]) -> Message:
    return _encode_response("joint_control_service_get_joint_ids", value)

def decode_joint_control_service_get_joint_ids_response(message: Message) -> Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]:
    return cast("Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]", _decode_response("joint_control_service_get_joint_ids", message))

def encode_joint_control_service_observe_states_request(joint_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> Message:
    return _encode_request("joint_control_service_observe_states", (joint_ids,))

def decode_joint_control_service_observe_states_request(message: Message) -> tuple[_ts2x_builtins.list[_ts2x_builtins.str]]:
    return cast("tuple[_ts2x_builtins.list[_ts2x_builtins.str]]", _decode_request("joint_control_service_observe_states", message))

def encode_joint_control_service_observe_states_notification(value: Snapshot[rosa.hardware.JointStateGroup, TransportError]) -> Message:
    return _encode_notification("joint_control_service_observe_states", value)

def decode_joint_control_service_observe_states_notification(message: Message) -> Snapshot[rosa.hardware.JointStateGroup, TransportError]:
    return cast("Snapshot[rosa.hardware.JointStateGroup, TransportError]", _decode_notification("joint_control_service_observe_states", message))

def encode_joint_control_service_observe_statuses_request(joint_ids: _ts2x_builtins.list[_ts2x_builtins.str]) -> Message:
    return _encode_request("joint_control_service_observe_statuses", (joint_ids,))

def decode_joint_control_service_observe_statuses_request(message: Message) -> tuple[_ts2x_builtins.list[_ts2x_builtins.str]]:
    return cast("tuple[_ts2x_builtins.list[_ts2x_builtins.str]]", _decode_request("joint_control_service_observe_statuses", message))

def encode_joint_control_service_observe_statuses_notification(value: Snapshot[rosa.hardware.JointStatusGroup, TransportError]) -> Message:
    return _encode_notification("joint_control_service_observe_statuses", value)

def decode_joint_control_service_observe_statuses_notification(message: Message) -> Snapshot[rosa.hardware.JointStatusGroup, TransportError]:
    return cast("Snapshot[rosa.hardware.JointStatusGroup, TransportError]", _decode_notification("joint_control_service_observe_statuses", message))

def encode_joint_control_service_set_targets_request(targets: _ts2x_builtins.list[rosa.hardware.JointTarget]) -> Message:
    return _encode_request("joint_control_service_set_targets", (targets,))

def decode_joint_control_service_set_targets_request(message: Message) -> tuple[_ts2x_builtins.list[rosa.hardware.JointTarget]]:
    return cast("tuple[_ts2x_builtins.list[rosa.hardware.JointTarget]]", _decode_request("joint_control_service_set_targets", message))

def encode_joint_control_service_set_targets_response(value: Result[None, rosa.hardware.SetJointTargetError | TransportError]) -> Message:
    return _encode_response("joint_control_service_set_targets", value)

def decode_joint_control_service_set_targets_response(message: Message) -> Result[None, rosa.hardware.SetJointTargetError | TransportError]:
    return cast("Result[None, rosa.hardware.SetJointTargetError | TransportError]", _decode_response("joint_control_service_set_targets", message))

def encode_lidar2_d_sensor_service_get_device_info_request(sensor_id: _ts2x_builtins.str) -> Message:
    return _encode_request("lidar2_d_sensor_service_get_device_info", (sensor_id,))

def decode_lidar2_d_sensor_service_get_device_info_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("lidar2_d_sensor_service_get_device_info", message))

def encode_lidar2_d_sensor_service_get_device_info_response(value: Result[Optional[rosa.hardware.Lidar2DDeviceInfo], TransportError]) -> Message:
    return _encode_response("lidar2_d_sensor_service_get_device_info", value)

def decode_lidar2_d_sensor_service_get_device_info_response(message: Message) -> Result[Optional[rosa.hardware.Lidar2DDeviceInfo], TransportError]:
    return cast("Result[Optional[rosa.hardware.Lidar2DDeviceInfo], TransportError]", _decode_response("lidar2_d_sensor_service_get_device_info", message))

def encode_lidar2_d_sensor_service_get_latest_scan_request(sensor_id: _ts2x_builtins.str) -> Message:
    return _encode_request("lidar2_d_sensor_service_get_latest_scan", (sensor_id,))

def decode_lidar2_d_sensor_service_get_latest_scan_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("lidar2_d_sensor_service_get_latest_scan", message))

def encode_lidar2_d_sensor_service_get_latest_scan_response(value: Result[Optional[rosa.hardware.LaserScan], TransportError]) -> Message:
    return _encode_response("lidar2_d_sensor_service_get_latest_scan", value)

def decode_lidar2_d_sensor_service_get_latest_scan_response(message: Message) -> Result[Optional[rosa.hardware.LaserScan], TransportError]:
    return cast("Result[Optional[rosa.hardware.LaserScan], TransportError]", _decode_response("lidar2_d_sensor_service_get_latest_scan", message))

def encode_lidar2_d_sensor_service_list_sensor_ids_request() -> Message:
    return _encode_request("lidar2_d_sensor_service_list_sensor_ids", ())

def decode_lidar2_d_sensor_service_list_sensor_ids_request(message: Message) -> tuple[()]:
    return cast("tuple[()]", _decode_request("lidar2_d_sensor_service_list_sensor_ids", message))

def encode_lidar2_d_sensor_service_list_sensor_ids_response(value: Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]) -> Message:
    return _encode_response("lidar2_d_sensor_service_list_sensor_ids", value)

def decode_lidar2_d_sensor_service_list_sensor_ids_response(message: Message) -> Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]:
    return cast("Result[_ts2x_builtins.list[_ts2x_builtins.str], TransportError]", _decode_response("lidar2_d_sensor_service_list_sensor_ids", message))

def encode_lidar2_d_sensor_service_list_sensors_request() -> Message:
    return _encode_request("lidar2_d_sensor_service_list_sensors", ())

def decode_lidar2_d_sensor_service_list_sensors_request(message: Message) -> tuple[()]:
    return cast("tuple[()]", _decode_request("lidar2_d_sensor_service_list_sensors", message))

def encode_lidar2_d_sensor_service_list_sensors_response(value: Result[_ts2x_builtins.list[rosa.hardware.Lidar2DDeviceInfo], TransportError]) -> Message:
    return _encode_response("lidar2_d_sensor_service_list_sensors", value)

def decode_lidar2_d_sensor_service_list_sensors_response(message: Message) -> Result[_ts2x_builtins.list[rosa.hardware.Lidar2DDeviceInfo], TransportError]:
    return cast("Result[_ts2x_builtins.list[rosa.hardware.Lidar2DDeviceInfo], TransportError]", _decode_response("lidar2_d_sensor_service_list_sensors", message))

def encode_lidar2_d_sensor_service_observe_status_request(sensor_id: _ts2x_builtins.str) -> Message:
    return _encode_request("lidar2_d_sensor_service_observe_status", (sensor_id,))

def decode_lidar2_d_sensor_service_observe_status_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("lidar2_d_sensor_service_observe_status", message))

def encode_lidar2_d_sensor_service_observe_status_notification(value: Snapshot[rosa.hardware.Lidar2DStatus, TransportError]) -> Message:
    return _encode_notification("lidar2_d_sensor_service_observe_status", value)

def decode_lidar2_d_sensor_service_observe_status_notification(message: Message) -> Snapshot[rosa.hardware.Lidar2DStatus, TransportError]:
    return cast("Snapshot[rosa.hardware.Lidar2DStatus, TransportError]", _decode_notification("lidar2_d_sensor_service_observe_status", message))

def encode_lidar2_d_sensor_service_set_scan_frequency_request(sensor_id: _ts2x_builtins.str, frequency_hz: _ts2x_builtins.float) -> Message:
    return _encode_request("lidar2_d_sensor_service_set_scan_frequency", (sensor_id, frequency_hz,))

def decode_lidar2_d_sensor_service_set_scan_frequency_request(message: Message) -> tuple[_ts2x_builtins.str, _ts2x_builtins.float]:
    return cast("tuple[_ts2x_builtins.str, _ts2x_builtins.float]", _decode_request("lidar2_d_sensor_service_set_scan_frequency", message))

def encode_lidar2_d_sensor_service_set_scan_frequency_response(value: Result[None, rosa.hardware.ScanFrequencyError | TransportError]) -> Message:
    return _encode_response("lidar2_d_sensor_service_set_scan_frequency", value)

def decode_lidar2_d_sensor_service_set_scan_frequency_response(message: Message) -> Result[None, rosa.hardware.ScanFrequencyError | TransportError]:
    return cast("Result[None, rosa.hardware.ScanFrequencyError | TransportError]", _decode_response("lidar2_d_sensor_service_set_scan_frequency", message))

def encode_lidar2_d_sensor_service_start_scanning_request(sensor_id: _ts2x_builtins.str) -> Message:
    return _encode_request("lidar2_d_sensor_service_start_scanning", (sensor_id,))

def decode_lidar2_d_sensor_service_start_scanning_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("lidar2_d_sensor_service_start_scanning", message))

def encode_lidar2_d_sensor_service_start_scanning_response(value: Result[None, rosa.hardware.ScanControlError | TransportError]) -> Message:
    return _encode_response("lidar2_d_sensor_service_start_scanning", value)

def decode_lidar2_d_sensor_service_start_scanning_response(message: Message) -> Result[None, rosa.hardware.ScanControlError | TransportError]:
    return cast("Result[None, rosa.hardware.ScanControlError | TransportError]", _decode_response("lidar2_d_sensor_service_start_scanning", message))

def encode_lidar2_d_sensor_service_stop_scanning_request(sensor_id: _ts2x_builtins.str) -> Message:
    return _encode_request("lidar2_d_sensor_service_stop_scanning", (sensor_id,))

def decode_lidar2_d_sensor_service_stop_scanning_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("lidar2_d_sensor_service_stop_scanning", message))

def encode_lidar2_d_sensor_service_stop_scanning_response(value: Result[None, TransportError]) -> Message:
    return _encode_response("lidar2_d_sensor_service_stop_scanning", value)

def decode_lidar2_d_sensor_service_stop_scanning_response(message: Message) -> Result[None, TransportError]:
    return cast("Result[None, TransportError]", _decode_response("lidar2_d_sensor_service_stop_scanning", message))

def encode_lidar2_d_sensor_service_subscribe_scans_request(sensor_id: _ts2x_builtins.str) -> Message:
    return _encode_request("lidar2_d_sensor_service_subscribe_scans", (sensor_id,))

def decode_lidar2_d_sensor_service_subscribe_scans_request(message: Message) -> tuple[_ts2x_builtins.str]:
    return cast("tuple[_ts2x_builtins.str]", _decode_request("lidar2_d_sensor_service_subscribe_scans", message))

def encode_lidar2_d_sensor_service_subscribe_scans_notification(value: Event[rosa.hardware.LaserScan, TransportError]) -> Message:
    return _encode_notification("lidar2_d_sensor_service_subscribe_scans", value)

def decode_lidar2_d_sensor_service_subscribe_scans_notification(message: Message) -> Event[rosa.hardware.LaserScan, TransportError]:
    return cast("Event[rosa.hardware.LaserScan, TransportError]", _decode_notification("lidar2_d_sensor_service_subscribe_scans", message))
