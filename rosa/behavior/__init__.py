# ts2x-generated package
from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .skill_context import ChildSkillObservationError as ChildSkillObservationError
    from .skill_context import ChildSkillSchedulingError as ChildSkillSchedulingError
    from .workflow_store import CreateWorkflowError as CreateWorkflowError
    from .workflow_store import CreateWorkflowInput as CreateWorkflowInput
    from .workflow_store import DeleteWorkflowError as DeleteWorkflowError
    from .skill_lifecycle import EStopAction as EStopAction
    from .skill_types import JsonDocument as JsonDocument
    from .skill_types import JsonSchemaDocument as JsonSchemaDocument
    from .workflow_store import OrchestratedWorkflowSpec as OrchestratedWorkflowSpec
    from .skill_types import QualifiedSkillMetadata as QualifiedSkillMetadata
    from .workflow_store import SingleSkillWorkflowSpec as SingleSkillWorkflowSpec
    from .skill_catalog import SkillCatalog as SkillCatalog
    from .skill_context import SkillContext as SkillContext
    from .skill_types import SkillExecution as SkillExecution
    from .skill_types import SkillExecutionId as SkillExecutionId
    from .skill_types import SkillExecutionStarter as SkillExecutionStarter
    from .skill_lifecycle import SkillFailure as SkillFailure
    from .skill_lifecycle import SkillFailureKind as SkillFailureKind
    from .skill_types import SkillHostSessionId as SkillHostSessionId
    from .skill_types import SkillId as SkillId
    from .skill_types import SkillKey as SkillKey
    from .skill_lifecycle import SkillLifecycle as SkillLifecycle
    from .skill_types import SkillMetadata as SkillMetadata
    from .skill_types import SkillPackageId as SkillPackageId
    from .skill_types import SkillRef as SkillRef
    from .skill_context import SkillReportingError as SkillReportingError
    from .skill_types import SkillStarterKind as SkillStarterKind
    from .skill_lifecycle import SkillState as SkillState
    from .skill_lifecycle import SkillStatus as SkillStatus
    from .skill_lifecycle import SkillSystemFailureReason as SkillSystemFailureReason
    from .skill_context import StartChildSkillError as StartChildSkillError
    from .workflow_scheduler import StartWorkflowError as StartWorkflowError
    from .workflow_store import UpdateWorkflowError as UpdateWorkflowError
    from .workflow_store import UpdateWorkflowInput as UpdateWorkflowInput
    from .workflow_store import UpdateWorkflowSpec as UpdateWorkflowSpec
    from .workflow_store import Workflow as Workflow
    from .workflow_store import WorkflowChangeEvent as WorkflowChangeEvent
    from .workflow_store import WorkflowChangeKind as WorkflowChangeKind
    from .skill_types import WorkflowId as WorkflowId
    from .workflow_store import WorkflowMode as WorkflowMode
    from .workflow_scheduler import WorkflowObservationError as WorkflowObservationError
    from .workflow_scheduler import WorkflowScheduler as WorkflowScheduler
    from .workflow_scheduler import WorkflowSchedulingError as WorkflowSchedulingError
    from .workflow_store import WorkflowSpec as WorkflowSpec
    from .workflow_scheduler import WorkflowState as WorkflowState
    from .workflow_scheduler import WorkflowStatus as WorkflowStatus
    from .workflow_store import WorkflowStore as WorkflowStore

_EXPORTS = {
    "ChildSkillObservationError": ".skill_context",
    "ChildSkillSchedulingError": ".skill_context",
    "CreateWorkflowError": ".workflow_store",
    "CreateWorkflowInput": ".workflow_store",
    "DeleteWorkflowError": ".workflow_store",
    "EStopAction": ".skill_lifecycle",
    "JsonDocument": ".skill_types",
    "JsonSchemaDocument": ".skill_types",
    "OrchestratedWorkflowSpec": ".workflow_store",
    "QualifiedSkillMetadata": ".skill_types",
    "SingleSkillWorkflowSpec": ".workflow_store",
    "SkillCatalog": ".skill_catalog",
    "SkillContext": ".skill_context",
    "SkillExecution": ".skill_types",
    "SkillExecutionId": ".skill_types",
    "SkillExecutionStarter": ".skill_types",
    "SkillFailure": ".skill_lifecycle",
    "SkillFailureKind": ".skill_lifecycle",
    "SkillHostSessionId": ".skill_types",
    "SkillId": ".skill_types",
    "SkillKey": ".skill_types",
    "SkillLifecycle": ".skill_lifecycle",
    "SkillMetadata": ".skill_types",
    "SkillPackageId": ".skill_types",
    "SkillRef": ".skill_types",
    "SkillReportingError": ".skill_context",
    "SkillStarterKind": ".skill_types",
    "SkillState": ".skill_lifecycle",
    "SkillStatus": ".skill_lifecycle",
    "SkillSystemFailureReason": ".skill_lifecycle",
    "StartChildSkillError": ".skill_context",
    "StartWorkflowError": ".workflow_scheduler",
    "UpdateWorkflowError": ".workflow_store",
    "UpdateWorkflowInput": ".workflow_store",
    "UpdateWorkflowSpec": ".workflow_store",
    "Workflow": ".workflow_store",
    "WorkflowChangeEvent": ".workflow_store",
    "WorkflowChangeKind": ".workflow_store",
    "WorkflowId": ".skill_types",
    "WorkflowMode": ".workflow_store",
    "WorkflowObservationError": ".workflow_scheduler",
    "WorkflowScheduler": ".workflow_scheduler",
    "WorkflowSchedulingError": ".workflow_scheduler",
    "WorkflowSpec": ".workflow_store",
    "WorkflowState": ".workflow_scheduler",
    "WorkflowStatus": ".workflow_scheduler",
    "WorkflowStore": ".workflow_store",
}
__all__ = list(_EXPORTS)


def __getattr__(name: str) -> Any:
    if name not in _EXPORTS:
        raise AttributeError(name)
    value = getattr(import_module(_EXPORTS[name], __name__), name)
    globals()[name] = value
    return value
