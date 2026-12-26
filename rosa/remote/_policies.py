"""Session, server, keepalive, backoff, and recovery policies."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import TYPE_CHECKING

from rosa import Duration

if TYPE_CHECKING:
    from ._interceptor import ClientInterceptor, ServerInterceptor


@dataclass(frozen=True, slots=True)
class ObservationRecoveryPolicy:
    initial_delay: Duration = Duration.from_milliseconds(50)
    max_delay: Duration = Duration.from_seconds(2)

    def __post_init__(self) -> None:
        if self.initial_delay.ticks <= 0 or self.max_delay < self.initial_delay:
            raise ValueError("invalid reconnect delay range")


@dataclass(frozen=True, slots=True)
class KeepalivePolicy:
    interval: Duration
    timeout: Duration
    permit_without_calls: bool = True

    def __post_init__(self) -> None:
        if self.interval.ticks <= 0 or self.timeout.ticks <= 0:
            raise ValueError("keepalive interval and timeout must be positive")
        if type(self.permit_without_calls) is not bool:
            raise TypeError("permit_without_calls must be bool")

    @staticmethod
    def balanced() -> KeepalivePolicy:
        return KeepalivePolicy(Duration.from_seconds(30), Duration.from_seconds(10))


@dataclass(frozen=True, slots=True)
class ServerKeepalivePolicy:
    min_ping_interval: Duration = Duration.from_seconds(15)
    permit_without_calls: bool = True
    max_ping_strikes: int = 2

    def __post_init__(self) -> None:
        if (
            self.min_ping_interval.ticks < 0
            or type(self.max_ping_strikes) is not int
            or not 0 <= self.max_ping_strikes <= (1 << 31) - 1
        ):
            raise ValueError("server keepalive limits must be nonnegative")
        if type(self.permit_without_calls) is not bool:
            raise TypeError("permit_without_calls must be bool")


def _grpc_milliseconds(duration: Duration) -> int:
    return min((duration.ticks + 999_999) // 1_000_000, (1 << 31) - 1)


_DEFAULT_MESSAGE_LIMIT = 16 * 1024 * 1024


def _validate_message_limits(receive: int, send: int) -> None:
    if any(type(limit) is not int or not 0 < limit <= (1 << 31) - 1 for limit in (receive, send)):
        raise ValueError("message limits must be positive 32-bit integers")


@dataclass(frozen=True, slots=True)
class ConnectBackoffPolicy:
    initial_delay: Duration = Duration(100_000_000)
    max_delay: Duration = Duration(5_000_000_000)
    multiplier: float = 1.6
    jitter: float = 0.2

    def __post_init__(self) -> None:
        if (
            self.initial_delay.ticks <= 0
            or self.max_delay < self.initial_delay
            or not isfinite(self.multiplier)
            or self.multiplier <= 1
            or not 0 <= self.jitter < 1
        ):
            raise ValueError("invalid connection backoff policy")
        if self.multiplier != 1.6 or self.jitter != 0.2:
            raise ValueError("gRPC Python enforces fixed connection backoff multiplier and jitter")


@dataclass(frozen=True, slots=True)
class SessionOptions:
    default_timeout: Duration = Duration(5_000_000_000)
    max_unary: int = 256
    max_streams: int = 256
    observation_recovery_policy: ObservationRecoveryPolicy = ObservationRecoveryPolicy()
    max_receive_message_bytes: int = 16 * 1024 * 1024
    max_send_message_bytes: int = 16 * 1024 * 1024
    use_environment_proxy: bool = False
    keepalive: KeepalivePolicy | None = None
    connect_backoff: ConnectBackoffPolicy = ConnectBackoffPolicy()
    interceptors: tuple[ClientInterceptor, ...] = ()

    def __post_init__(self) -> None:
        interceptors = tuple(self.interceptors)
        if any(interceptor is None for interceptor in interceptors):
            raise ValueError("interceptors must be nonempty objects")
        object.__setattr__(self, "interceptors", interceptors)
        _validate_message_limits(self.max_receive_message_bytes, self.max_send_message_bytes)
        if type(self.use_environment_proxy) is not bool:
            raise TypeError("use_environment_proxy must be bool")
        if self.default_timeout.ticks <= 0:
            raise ValueError("default timeout must be positive")
        if type(self.max_unary) is not int or self.max_unary <= 0:
            raise ValueError("max_unary must be a positive integer")
        if type(self.max_streams) is not int or self.max_streams <= 0:
            raise ValueError("max_streams must be a positive integer")


@dataclass(frozen=True, slots=True)
class ServerOptions:
    shutdown_grace: Duration = Duration.from_seconds(5)
    max_receive_message_bytes: int = 16 * 1024 * 1024
    max_send_message_bytes: int = 16 * 1024 * 1024
    allow_port_reuse: bool = False
    keepalive: ServerKeepalivePolicy = ServerKeepalivePolicy()
    interceptors: tuple[ServerInterceptor, ...] = ()

    def __post_init__(self) -> None:
        interceptors = tuple(self.interceptors)
        if any(interceptor is None for interceptor in interceptors):
            raise ValueError("interceptors must be nonempty objects")
        object.__setattr__(self, "interceptors", interceptors)
        _validate_message_limits(self.max_receive_message_bytes, self.max_send_message_bytes)
        if type(self.allow_port_reuse) is not bool:
            raise TypeError("allow_port_reuse must be bool")
        if self.shutdown_grace < Duration.ZERO:
            raise ValueError("shutdown grace must be nonnegative")
