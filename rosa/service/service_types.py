# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar



import enum

@dataclass(frozen=True, kw_only=True)
class ServiceKey:
    ns: _ts2x_builtins.str
    name: _ts2x_builtins.str
    instance: _ts2x_builtins.str


class EndpointScope(enum.IntEnum):
    intra_process = 0
    intra_host = 1
    base_subnet = 2


class EndpointKind(enum.IntEnum):
    grpc = 0
    iceoryx2 = 1


@dataclass(frozen=True, kw_only=True)
class GrpcLocator:
    host: _ts2x_builtins.str
    port: _ts2x_builtins.int
    service_fqn: _ts2x_builtins.str


@dataclass(frozen=True, kw_only=True)
class Iceoryx2Locator:
    domain: _ts2x_builtins.str
    service_name: _ts2x_builtins.str


@dataclass(frozen=True, kw_only=True)
class Endpoint:
    id: _ts2x_builtins.str
    scope: EndpointScope
    kind: EndpointKind
    grpc: Optional[GrpcLocator]
    iceoryx2: Optional[Iceoryx2Locator]


@dataclass(frozen=True, kw_only=True)
class ServiceDescriptor:
    endpoints: _ts2x_builtins.list[Endpoint]
    attributes: _ts2x_builtins.dict[_ts2x_builtins.str, _ts2x_builtins.str]


class ServiceState(enum.IntEnum):
    stopped = 0
    starting = 1
    started = 2
    stopping = 3


@dataclass(frozen=True, kw_only=True)
class ServiceMetadata:
    name: _ts2x_builtins.str
    version: Optional[_ts2x_builtins.int]
    config_schema: Optional[JsonSchemaDocument]



JsonSchemaDocument = _ts2x_builtins.str


JsonDocument = _ts2x_builtins.str


