# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar


if TYPE_CHECKING:
    from rosa.service.service_types import ServiceDescriptor as _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceDescriptor
    from rosa.service.service_types import ServiceKey as _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceKey
    from rosa.service.service_types import ServiceState as _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceState


from rosa import TransportError, Result

import enum

class ServiceRegistrar(Protocol):
    def register_service(self, key: _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceKey, service_descriptor: _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceDescriptor)-> Result[None, RegisterServiceError]:
        ...
    def report_service_state(self, key: _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceKey, state: _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceState)-> Result[None, ServiceStateReportingError]:
        ...
    def unregister_service(self, key: _ts2x_726f73612e736572766963652e736572766963655f7479706573_ServiceKey)-> Result[None, TransportError]:
        ...


class RegisterServiceError(enum.IntEnum):
    invalid_service_key = 0


class ServiceStateReportingError(enum.IntEnum):
    k_service_not_found = 0



