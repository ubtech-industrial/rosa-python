# ts2x-generated: DO NOT EDIT.
from __future__ import annotations
import builtins as _ts2x_builtins
import grpc
from typing import TYPE_CHECKING, AsyncIterator, Callable, cast
from google.protobuf.message import Message
from rosa.behavior.grpc import behavior_pb2_grpc
from . import behavior_codec as codec
from rosa import DateTime, Uptime, EventStream, NoIssue, Result, StateView, TransportError

if TYPE_CHECKING:
    import cruzry1.thing_model_sample
    import rosa.behavior
    import rosa.behavior.system
    import rosa.data
    import rosa.geometry
    import rosa.hardware
    import rosa.service

class SkillCatalogServicer:
    """Read-only discovery of the skills currently registered on the robot."""
    def __init__(self, servant: rosa.behavior.SkillCatalog) -> None:
        self._servant = servant

    async def GetSkill(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Gets one registered skill version.
        
        Args:
            skill_ref: The exact skill version; a `none` version matches only the unversioned
                skill.
        
        Returns:
            The skill, or `none` when it is not registered.
        """
        try:
            arguments = codec.decode_skill_catalog_get_skill_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.get_skill(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_catalog_get_skill_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ListSkillVersions(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
        """Lists all registered versions of one skill in a package.
        
        Results are ordered by version, with the unversioned skill (`none`) before its versioned
        skills. Returns an empty array when the package or skill is not registered.
        
        Args:
            skill_key: Package and skill identity.
        
        Returns:
            All registered versions of the skill.
        """
        try:
            arguments = codec.decode_skill_catalog_list_skill_versions_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.list_skill_versions(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_catalog_list_skill_versions_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

    async def ListSkills(self, request: Message, context: grpc.aio.ServicerContext[Message, Message]) -> Message:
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
        try:
            arguments = codec.decode_skill_catalog_list_skills_request(request)
        except codec.CodecInvariantError:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, 'malformed request')
        try:
            value = await self._servant.list_skills(*arguments)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'servant invocation failed')
        try:
            return codec.encode_skill_catalog_list_skills_response(value)
        except Exception:
            await context.abort(grpc.StatusCode.INTERNAL, 'response encoding failed')

def add_skill_catalog_to_server(servicer: SkillCatalogServicer, server: grpc.aio.Server) -> None:
    register = cast(Callable[[object, grpc.aio.Server], None], getattr(behavior_pb2_grpc, "add_SkillCatalogServicer_to_server"))
    register(servicer, server)
