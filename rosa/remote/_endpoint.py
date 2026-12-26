"""Endpoint parsing and connection state model."""

from __future__ import annotations

import posixpath
import re
import sys
from dataclasses import dataclass
from enum import Enum
from ipaddress import IPv6Address
from urllib.parse import quote


@dataclass(frozen=True, slots=True)
class Endpoint:
    address: str

    def __post_init__(self) -> None:
        address = self.address
        if type(address) is not str:
            raise TypeError("endpoint address must be str")
        if not address or any(
            char.isspace() or ord(char) < 32 or ord(char) == 127 for char in address
        ):
            raise ValueError(
                "endpoint must be a nonempty address without whitespace or control characters"
            )
        if address.startswith("ipc://"):
            path = address.removeprefix("ipc://")
            if (
                sys.platform != "linux"
                or not path.startswith("/")
                or path.endswith("/")
                or posixpath.normpath(path) == "/"
            ):
                raise ValueError("expected an absolute Linux IPC socket path")
            return
        host, separator, port = address.removeprefix("tcp://").rpartition(":")
        if not separator or not re.fullmatch(r"[0-9]+", port) or int(port) > 65535:
            raise ValueError("expected a TCP endpoint with a port in 0..65535")
        if host.lower() in {"unix", "unix-abstract", "external", "vsock"}:
            raise ValueError("transport scheme cannot be used as a TCP hostname")
        if host.startswith("[") and host.endswith("]") and "%" not in host:
            IPv6Address(host[1:-1])
        elif not re.fullmatch(
            r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)*\.?",
            host,
        ):
            raise ValueError("expected a TCP hostname or bracketed IPv6 address")

    def _target(self, *, listen: bool = False) -> str:
        if self.address.startswith("ipc://"):
            return "unix:" + quote(self.address.removeprefix("ipc://"))
        address = self.address.removeprefix("tcp://")
        return address if listen else "dns:///" + address


class ConnectionState(Enum):
    IDLE = "idle"
    CONNECTING = "connecting"
    READY = "ready"
    DISCONNECTED = "disconnected"
    CLOSED = "closed"
