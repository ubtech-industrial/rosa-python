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
    RegisterSkills: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    ResumeSession: grpc.aio.UnaryUnaryMultiCallable[Message, Message]
    UnregisterSkills: grpc.aio.UnaryUnaryMultiCallable[Message, Message]

class _ClientState:
    def __init__(self, channel: grpc.aio.Channel, unary_timeout: float | None, max_unary: int) -> None:
        if unary_timeout is not None and (not math.isfinite(unary_timeout) or unary_timeout <= 0):
            raise ValueError('unary_timeout must be finite and positive, or None')
        if type(max_unary) is not int or max_unary <= 0:
            raise ValueError('max_unary must be a positive integer')
        self._max_unary = max_unary
        self._unary_timeout = unary_timeout
        self._stub = cast(_Stub, getattr(behavior_pb2_grpc, "SkillRegistryStub")(channel))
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


class SkillRegistryProxy:
    """Control-plane registry through which skill host processes provide skills.
    
    Each host process belongs to one skill package and holds one session. Different skills of a
    package may be provided by different hosts, and a skill may be provided by several hosts.
    Implicit transport binding associates the session with the caller's rosa.behavior.internal.skill_host.SkillHost and
    rosa.behavior.internal.skill_execution_gateway.SkillExecutionGateway channels. When a session loses its transport, its skills
    immediately become unavailable for new executions, while executions bound to it survive a
    reconnection grace period and then fail with the system failure reason rosa.behavior.SkillSystemFailureReason.skill_host_unavailable.
    """
    def __init__(self, state: _ClientState) -> None:
        self.__state = state

    async def register_skills(self, skills: _ts2x_builtins.list[rosa.behavior.QualifiedSkillMetadata]) -> Result[_ts2x_builtins.str, rosa.behavior.RegisterSkillsError | TransportError]:
        """Registers one host and the skills it can execute.
        
        Package identity is supplied explicitly by the caller and must be authenticated by the registry.
        Registration is atomic; when any metadata is rejected no skill
        is registered.
        
        Args:
            skills: Metadata of every skill the host can execute.
        
        Returns:
            Identifier of the opened session.
        
        Raises:
            rosa.behavior.internal.skill_registry.RegisterSkillsError.skills_already_registered: The host process already holds a
                session.
            rosa.behavior.internal.skill_registry.RegisterSkillsError.duplicate_skill_metadata: Two entries share the same skill ID
                and version.
            rosa.behavior.internal.skill_registry.RegisterSkillsError.invalid_skill_schema: A declared schema is not a valid JSON
                schema.
            rosa.behavior.internal.skill_registry.RegisterSkillsError.invalid_maximum_instances: A maximum instance count is zero.
            rosa.behavior.internal.skill_registry.RegisterSkillsError.conflicting_skill_metadata: Another host already registered
                the same skill version with different metadata.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_registry_register_skills_request(skills)
        call = self.__state._stub.RegisterSkills(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_registry_register_skills_response(response)

    async def resume_session(self, session_id: rosa.behavior.SkillHostSessionId) -> Result[_ts2x_builtins.str, rosa.behavior.ResumeSkillHostSessionError | TransportError]:
        """Rebinds an existing session to a replacement transport capability for the same process.
        
        A successful resume increments the session generation and fences the previous generation of
        that session. Executions bound to the session continue unchanged. A new process instance
        cannot resume the session of a previous one.
        
        Args:
            session_id: Identifier of the session to resume.
        
        Returns:
            Identifier of the resumed session, which stays the same.
        
        Raises:
            rosa.behavior.internal.skill_registry.ResumeSkillHostSessionError.skill_host_session_not_found: The session is unknown or
                its grace period has expired.
            rosa.behavior.internal.skill_registry.ResumeSkillHostSessionError.skill_host_session_already_active: The session is
                still bound to a live transport.
            rosa.behavior.internal.skill_registry.ResumeSkillHostSessionError.invalid_control_plane_epoch: The session belongs to a
                previous control-plane epoch.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_registry_resume_session_request(session_id)
        call = self.__state._stub.ResumeSession(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_registry_resume_session_response(response)

    async def unregister_skills(self, session_id: rosa.behavior.SkillHostSessionId) -> Result[None, rosa.behavior.UnregisterSkillsError | TransportError]:
        """Unregisters a host and ends its session.
        
        In-flight executions bound to the session fail immediately with the system failure reason
        rosa.behavior.SkillSystemFailureReason.skill_package_unavailable, without a reconnection grace period.
        
        Args:
            session_id: Identifier of the session to end.
        
        Raises:
            rosa.behavior.internal.skill_registry.UnregisterSkillsError.skill_host_session_not_found: The session is unknown.
            rosa.behavior.internal.skill_registry.UnregisterSkillsError.invalid_control_plane_epoch: The session belongs to a
                previous control-plane epoch.
        """
        self.__state._ensure_open()
        if len(self.__state._calls) >= self.__state._max_unary:
            return Result(error=Failure(TransportError.RESOURCE_EXHAUSTED, 8, 'client unary capacity exceeded'))
        wire_request = codec.encode_skill_registry_unregister_skills_request(session_id)
        call = self.__state._stub.UnregisterSkills(wire_request, timeout=self.__state._unary_timeout)
        self.__state._calls.add(call)
        try:
            response = await call
        except grpc.aio.AioRpcError as error:
            return Result(error=Failure(_transport(error), _status_code(error), error.details() or ''))
        finally:
            self.__state._calls.discard(call)
        return codec.decode_skill_registry_unregister_skills_response(response)

class SkillRegistryClient:
    "Owns this client's RPCs and subscriptions; the caller owns the channel."
    def __init__(self, channel: grpc.aio.Channel, *, unary_timeout: float | None = None, max_unary: int = 256) -> None:
        self._state = _ClientState(channel, unary_timeout, max_unary)
        self.proxy = SkillRegistryProxy(self._state)

    async def __aenter__(self) -> SkillRegistryProxy:
        self._state._ensure_open()
        return self.proxy

    async def __aexit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None) -> None:
        await self.close()

    async def close(self) -> None:
        "Cancel this client's RPCs and streams without closing the shared channel."
        await self._state.close()

