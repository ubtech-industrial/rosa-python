# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar


if TYPE_CHECKING:
    from rosa.service.registration import RegisterServiceError as _ts2x_726f73612e736572766963652e726567697374726174696f6e_RegisterServiceError
    from rosa.service.registration import ServiceStateReportingError as _ts2x_726f73612e736572766963652e726567697374726174696f6e_ServiceStateReportingError
    from rosa.service.service_types import ServiceDescriptor as _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceDescriptor
    from rosa.service.service_types import ServiceKey as _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceKey
    from rosa.service.service_types import ServiceState as _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceState


from rosa import TransportError, Result

import enum

@dataclass(frozen=True, kw_only=True)
class SessionInfo:
    session_id: _ts2x_builtins.str
    heartbeat_interval: _ts2x_builtins.int


class RegistrationService(Protocol):
    async def open_session(self, )-> Result[SessionInfo, TransportError]:
        ...
    async def register_service(self, session_id: _ts2x_builtins.str, key: _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceKey, service_descriptor: _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceDescriptor)-> Result[_ts2x_builtins.str, _ts2x_726f73612e736572766963652e726567697374726174696f6e_RegisterServiceError | TransportError]:
        ...
    async def report_service_state(self, session_id: _ts2x_builtins.str, key: _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceKey, state: _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceState)-> Result[None, _ts2x_726f73612e736572766963652e726567697374726174696f6e_ServiceStateReportingError | TransportError]:
        ...
    async def unregister_service(self, session_id: _ts2x_builtins.str, key: _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceKey)-> Result[None, TransportError]:
        ...
    async def keep_alive(self, session_id: _ts2x_builtins.str)-> Result[None, TransportError]:
        ...
    async def close_session(self, session_id: _ts2x_builtins.str)-> Result[None, TransportError]:
        ...



