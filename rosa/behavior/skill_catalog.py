# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar


if TYPE_CHECKING:
    from rosa.behavior.skill_types import QualifiedSkillMetadata as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_QualifiedSkillMetadata
    from rosa.behavior.skill_types import SkillKey as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillKey
    from rosa.behavior.skill_types import SkillRef as _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillRef


from rosa import TransportError, Result

import enum

class SkillCatalog(Protocol):
    """Read-only discovery of the skills currently registered on the robot."""
    async def list_skills(self, tags: Optional[_ts2x_builtins.set[_ts2x_builtins.str]])-> Result[_ts2x_builtins.list[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_QualifiedSkillMetadata], TransportError]:
        """Lists registered skills, optionally filtered by tags.
        
        Results are ordered by package ID, then by skill ID, then by version, with the unversioned
        skill before its versioned skills. Every declared and undeclared JSON schema is reported
        explicitly.
        
        Args:
            tags: `none` lists every skill; otherwise only skills carrying all given tags are
                listed.
        
        Returns:
            The matching skills with their package identity.
        """
        ...
    async def list_skill_versions(self, skill_key: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillKey)-> Result[_ts2x_builtins.list[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_QualifiedSkillMetadata], TransportError]:
        """Lists all registered versions of one skill in a package.
        
        Results are ordered by version, with the unversioned skill (`none`) before its versioned
        skills. Returns an empty array when the package or skill is not registered.
        
        Args:
            skill_key: Package and skill identity.
        
        Returns:
            All registered versions of the skill.
        """
        ...
    async def get_skill(self, skill_ref: _ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_SkillRef)-> Result[Optional[_ts2x_726f73612e6265686176696f722e736b696c6c5f7479706573_QualifiedSkillMetadata], TransportError]:
        """Gets one registered skill version.
        
        Args:
            skill_ref: The exact skill version; a `none` version matches only the unversioned
                skill.
        
        Returns:
            The skill, or `none` when it is not registered.
        """
        ...



