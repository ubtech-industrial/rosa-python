"""Convenience bindings for ROSA gRPC spatial service interfaces."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from rosa.runtime.bindings import BindingCatalog, BindingFailure, ServiceBinding
from rosa.runtime.result import Failure, Result
from rosa.service.service_types import ServiceKey
from rosa.spatial.static_transforms import StaticTransforms


def add_spatial_bindings(
    catalog: BindingCatalog,
    provider_instances: Mapping[type[Any], str | None],
) -> Result[None, BindingFailure]:
    """Add explicit gRPC bindings for selected spatial service interfaces.

    Args:
        catalog: Mutable binding catalog used by a ``RosaRuntime``.
        provider_instances: Exact ROSA ``rosa.instance`` for each service type,
            or ``None`` to leave it unpinned for multi-provider broadcast/route-by
            discovery.

    Returns:
        A value result, or a ``BindingFailure`` when the request is invalid.

    """
    from rosa.spatial._internal.static_transforms_binding import STATIC_TRANSFORMS_BINDING

    specs: dict[type[Any], tuple[str, Any]] = {
        StaticTransforms: ("StaticTransforms", STATIC_TRANSFORMS_BINDING),
    }
    unknown = set(provider_instances).difference(specs)
    if unknown:
        return Result(
            error=Failure(
                BindingFailure.INVALID_SERVICE,
                int(BindingFailure.INVALID_SERVICE),
                f"unsupported spatial service types: {unknown!r}",
            )
        )
    pending = []
    for interface, instance in provider_instances.items():
        if instance == "":
            return Result(
                error=Failure(
                    BindingFailure.INVALID_SERVICE,
                    int(BindingFailure.INVALID_SERVICE),
                    f"provider instance is empty for {interface!r}",
                )
            )
        name, remote_binding = specs[interface]
        binding = ServiceBinding.from_remote(
            remote_binding,
            key=ServiceKey(
                ns="spatial.grpc",
                name=name,
                instance=instance or "",
            ),
            contract_version="1",
            method_policies={},
        )
        validation = binding.validate()
        if validation.error is not None:
            return validation
        pending.append(binding)
    for binding in pending:
        added = catalog.add_service(binding)
        if added.error is not None:
            return added
    return Result()


__all__ = ["add_spatial_bindings"]
