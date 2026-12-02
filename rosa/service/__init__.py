# ts2x-generated package
from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .service_types import Endpoint as Endpoint
    from .service_types import EndpointKind as EndpointKind
    from .service_types import EndpointScope as EndpointScope
    from .service_types import GrpcLocator as GrpcLocator
    from .service_types import Iceoryx2Locator as Iceoryx2Locator
    from .service_types import JsonDocument as JsonDocument
    from .service_types import JsonSchemaDocument as JsonSchemaDocument
    from .registration import RegisterServiceError as RegisterServiceError
    from .discovery import ResolveError as ResolveError
    from .service_context import ServiceContext as ServiceContext
    from .service_types import ServiceDescriptor as ServiceDescriptor
    from .service_types import ServiceKey as ServiceKey
    from .service_types import ServiceMetadata as ServiceMetadata
    from .registration import ServiceRegistrar as ServiceRegistrar
    from .discovery import ServiceResolver as ServiceResolver
    from .service_types import ServiceState as ServiceState
    from .registration import ServiceStateReportingError as ServiceStateReportingError

_EXPORTS = {
    "Endpoint": ".service_types",
    "EndpointKind": ".service_types",
    "EndpointScope": ".service_types",
    "GrpcLocator": ".service_types",
    "Iceoryx2Locator": ".service_types",
    "JsonDocument": ".service_types",
    "JsonSchemaDocument": ".service_types",
    "RegisterServiceError": ".registration",
    "ResolveError": ".discovery",
    "ServiceContext": ".service_context",
    "ServiceDescriptor": ".service_types",
    "ServiceKey": ".service_types",
    "ServiceMetadata": ".service_types",
    "ServiceRegistrar": ".registration",
    "ServiceResolver": ".discovery",
    "ServiceState": ".service_types",
    "ServiceStateReportingError": ".registration",
}
__all__ = list(_EXPORTS)

def __getattr__(name: str) -> Any:
    if name not in _EXPORTS:
        raise AttributeError(name)
    value = getattr(import_module(_EXPORTS[name], __name__), name)
    globals()[name] = value
    return value
