# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar


if TYPE_CHECKING:
    from rosa.service.service_types import ServiceDescriptor as _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceDescriptor
    from rosa.service.service_types import ServiceKey as _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceKey


from rosa import TransportError, Result

import enum

class ServiceResolver(Protocol):
    async def resolve_services(self, key: _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceKey)-> Result[_ts2x_builtins.list[_ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceDescriptor], ResolveError | TransportError]:
        ...


class ResolveError(enum.IntEnum):
    invalid_request = 0
    unavailable = 1



