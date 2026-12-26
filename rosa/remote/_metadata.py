"""Service and method metadata descriptors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Generic, TypeVar

if TYPE_CHECKING:
    from ._routing import RouteScope, TargetResolver
    from ._server import Server
    from ._session import Session


class CallKind(Enum):
    UNARY = "unary"
    STATE_VIEW = "stateView"
    EVENT_STREAM = "eventStream"


class DispatchMode(Enum):
    SINGLE = "single"
    ROUTE_BY = "routeBy"
    BROADCAST = "broadcast"
    SCATTER_BY = "scatterBy"


class AggregationPolicy(Enum):
    ALL_OK = "allOk"
    CONCAT = "concat"
    CONCAT_BY_INPUT_ORDER = "concatByInputOrder"
    UNION = "union"
    MERGE_MAPS = "mergeMaps"
    FIRST_SOME = "firstSome"
    ALL_EQUAL = "allEqual"
    MERGE_EVENTS = "mergeEvents"
    UNIQUE_SOME = "uniqueSome"


@dataclass(frozen=True, slots=True)
class MethodMetadata:
    name: str
    call_kind: CallKind
    tags: tuple[str, ...]
    dispatch_mode: DispatchMode = DispatchMode.SINGLE
    aggregation_policy: AggregationPolicy | None = None


@dataclass(frozen=True, slots=True)
class ServiceMetadata:
    contract_module: str
    interface_name: str
    wire_service_fqn: str
    tags: tuple[str, ...]
    methods: tuple[MethodMetadata, ...]
    schema_fingerprint: str


_I = TypeVar("_I")


@dataclass(frozen=True, slots=True)
class ServiceBinding(Generic[_I]):
    interface: type[_I]
    metadata: ServiceMetadata
    create_client: Callable[[Session], _I] | None = None
    create_routed_client: Callable[[TargetResolver, RouteScope | None], _I] | None = None
    register_to: Callable[[Server, _I], None] | None = None
