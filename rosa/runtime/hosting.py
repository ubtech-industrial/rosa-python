"""Provider-side hosting and borrowed publication contracts."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any, Callable, Mapping, Protocol, Sequence

from rosa.runtime.result import Failure, Result
from rosa.service.service_types import Endpoint


class PublicationFailure(IntEnum):
    """Borrowed publication failures returned by the built-in helper."""

    INVALID_SOURCE = 1
    NOT_READY = 2


class ServiceHost(Protocol):
    """Owns a service endpoint created by a transport-specific host."""

    def start(self) -> Result[Sequence[Endpoint], Any]:
        """Start the host and returns its published endpoints."""

    def ready(self) -> bool:
        """Return whether the host can serve requests."""

    def stop(self) -> Result[None, Any]:
        """Stop the host and releases its transport resources."""


class ServicePublication(Protocol):
    """Describes a publication backed by a host owned outside the Runtime."""

    def activate(self) -> Result[Sequence[Endpoint], Any]:
        """Return endpoints while the external host is serving."""

    def ready(self) -> bool:
        """Return whether the external host is still serving."""

    def deactivate(self) -> Result[None, Any]:
        """Withdraws the ROSA advertisement without stopping the external host."""


class BorrowedIceoryx2Publication:
    """Publishes a running, externally owned iceoryx2 Host endpoint.

    Args:
        owner: Strong reference that keeps the external Host owner alive.
        endpoint_source: Read-only probe returning the current endpoint, or
            ``None`` while the Host is not serving.

    """

    def __init__(
        self,
        owner: Any,
        endpoint_source: Callable[[], Result[Endpoint | None, Any]],
    ) -> None:
        self._owner = owner
        self._endpoint_source = endpoint_source

    def activate(self) -> Result[list[Endpoint], Any]:
        """Return the current endpoint without starting the external Host."""
        snapshot = self._endpoint_source()
        if not isinstance(snapshot, Result):
            return Result(
                error=Failure(
                    PublicationFailure.INVALID_SOURCE,
                    int(PublicationFailure.INVALID_SOURCE),
                    "borrowed endpoint source did not return a Result",
                )
            )
        if snapshot.error is not None:
            return Result(error=snapshot.error)
        if snapshot.value is None:
            return Result(
                error=Failure(
                    PublicationFailure.NOT_READY,
                    int(PublicationFailure.NOT_READY),
                    "device-owned iceoryx2 Host is not running",
                )
            )
        return Result(value=[snapshot.value])

    def ready(self) -> bool:
        """Report whether the endpoint source currently has a live endpoint."""
        snapshot = self._endpoint_source()
        return (
            isinstance(snapshot, Result) and snapshot.error is None and snapshot.value is not None
        )

    def deactivate(self) -> Result[None, Any]:
        """Withdraws the advertisement and leaves the external Host running."""
        return Result(value=None)


@dataclass(frozen=True)
class RegistrationOptions:
    """Optional descriptor attributes and externally owned publication."""

    attributes: Mapping[str, str] = field(default_factory=dict)
    publication: ServicePublication | None = None
