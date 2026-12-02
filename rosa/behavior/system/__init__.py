# ts2x-generated package
from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .skill_scheduler import RestoreSkillError as RestoreSkillError
    from .skill_scheduler import SkillObservationError as SkillObservationError
    from .skill_scheduler import SkillScheduler as SkillScheduler
    from .skill_scheduler import SkillSchedulingError as SkillSchedulingError
    from .skill_scheduler import StartSkillError as StartSkillError

_EXPORTS = {
    "RestoreSkillError": ".skill_scheduler",
    "SkillObservationError": ".skill_scheduler",
    "SkillScheduler": ".skill_scheduler",
    "SkillSchedulingError": ".skill_scheduler",
    "StartSkillError": ".skill_scheduler",
}
__all__ = list(_EXPORTS)


def __getattr__(name: str) -> Any:
    if name not in _EXPORTS:
        raise AttributeError(name)
    value = getattr(import_module(_EXPORTS[name], __name__), name)
    globals()[name] = value
    return value
