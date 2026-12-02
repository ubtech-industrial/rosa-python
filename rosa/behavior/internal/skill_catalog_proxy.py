# ts2x-generated: DO NOT EDIT.
from __future__ import annotations
import builtins as _ts2x_builtins
import grpc
import math
import asyncio
from types import TracebackType
from typing import TYPE_CHECKING, AsyncIterator, Optional, Protocol, cast
from google.protobuf.message import Message
from rosa.behavior.grpc import behavior_pb2_grpc
from . import behavior_codec as codec
from rosa import DateTime, Uptime, Event, EventStream, Failure, Issue, NoIssue, Result, Snapshot, StateView, StreamScope, TransportError

if TYPE_CHECKING:
    import cruzry1.thing_model_sample
    import rosa.behavior
    import rosa.behavior.system
    import rosa.data
    import rosa.geometry
    import rosa.hardware
    import rosa.service

def _transport(error: grpc.aio.AioRpcError) -> TransportError:
    name = getattr(error.code(), 'name', '')
    return TransportError[name] if name in TransportError.__members__ else TransportError.UNKNOWN

def _status_code(error: grpc.aio.AioRpcError) -> int:
    return int(error.code().value[0])

class _Stub(Protocol):
    GetSkill: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ListSkillVersions: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ListSkills: grpc.aio.UnaryUnaryMultiCallable[Message, Message]

class _ClientState:
    def __init__(self, channel: grpc.aio.Channel, unary_timeout: float | None, max_unary: int) -> None:
        if unary_timeout is not None and (not math.isfinite(unary_timeout) or unary_timeout <= 0):
            raise ValueError('unary_timeout must be finite and positive, or None')
        if type(max_unary) is not int or max_unary <= 0:
            raise ValueError('max_unary must be a positive integer')
        self._max_unary = max_unary
        self._unary_timeout = unary_timeout
        self._stub = cast(_Stub, getattr(behavior_pb2_grpc, "SkillCatalogStub")(channel))
        self._handles: dict[str, object] = {}
        self._scope = StreamScope()
        self._calls: set[grpc.aio.UnaryUnaryCall[Message, Message]] = set()
        self._closed = False

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError('client is closed')

    async def close(self) -> None:
        self._closed = True
        calls = tuple(self._calls)
        for call in calls:
            call.cancel()
        if calls:
            await asyncio.gather(*calls, return_exceptions=True)
        self._calls.clear()
        await self._scope.aclose()


class SkillCatalogProxy:
    """Read-only discovery of the skills currently registered on the robot."""
    def __init__(self, state: _ClientState) -> None:
        self.__state = state

    async def get_skill(self, skill_ref: rosa.behavior.SkillRef) -> Result[Optional[rosa.behavior.QualifiedSkillMetadata], TransportError]:
        """Gets one registered skill version.
        
        Args:
            skill_ref: The exact skill version; a `none` version matches only the unversioned
                skill.
        
        Returns:
            The skill, or `none` when it is not registered.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_catalog_get_skill_request(skill_ref)
        call = self.__state._stub.GetSkill(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_catalog_get_skill_response(response)

    async def list_skill_versions(self, skill_key: rosa.behavior.SkillKey) -> Result[_ts2x_builtins.list[rosa.behavior.QualifiedSkillMetadata], TransportError]:
        """Lists all registered versions of one skill in a package.
        
        Results are ordered by version, with the unversioned skill (`none`) before its versioned
        skills. Returns an empty array when the package or skill is not registered.
        
        Args:
            skill_key: Package and skill identity.
        
        Returns:
            All registered versions of the skill.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_catalog_list_skill_versions_request(skill_key)
        call = self.__state._stub.ListSkillVersions(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_catalog_list_skill_versions_response(response)

    async def list_skills(self, tags: Optional[_ts2x_builtins.set[_ts2x_builtins.str]]) -> Result[_ts2x_builtins.list[rosa.behavior.QualifiedSkillMetadata], TransportError]:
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
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_catalog_list_skills_request(tags)
        call = self.__state._stub.ListSkills(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_catalog_list_skills_response(response)

class SkillCatalogClient:
    "Owns this client's RPCs and subscriptions; the caller owns the channel."
    def __init__(self, channel: grpc.aio.Channel, *, unary_timeout: float | None = None, max_unary: int = 256) -> None:
        self._state = _ClientState(channel, unary_timeout, max_unary)
        self.proxy = SkillCatalogProxy(self._state)

    async def __aenter__(self) -> SkillCatalogProxy:
        self._state._ensure_open()
        return self.proxy

    async def __aexit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None) -> None:
        await self.close()

    async def close(self) -> None:
        "Cancel this client's RPCs and streams without closing the shared channel."
        await self._state.close()

