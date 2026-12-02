# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar



from rosa import TransportError, StateView

import enum

class TransferTask(Protocol):
    @property
    def label(self) -> _ts2x_builtins.str:
        ...
    @property
    def type_(self) -> TransferType:
        ...
    @property
    def config(self) -> TransferConfig:
        ...
    @property
    def status(self) -> StateView[TransferStatus, TransportError]:
        ...
    def queue(self, )-> _ts2x_builtins.bool:
        ...
    def start(self, )-> _ts2x_builtins.bool:
        ...
    def stop(self, )-> _ts2x_builtins.bool:
        ...
    def cleanup(self, )-> _ts2x_builtins.bool:
        ...


class TransferType(enum.IntEnum):
    download = 0
    upload = 1


@dataclass(frozen=True, kw_only=True)
class TransferConfig:
    source: _ts2x_builtins.str
    destination: _ts2x_builtins.str
    checksum: Optional[TransferChecksum]
    overwrite: Optional[_ts2x_builtins.bool]


@dataclass(frozen=True, kw_only=True)
class TransferChecksum:
    algorithm: TransferChecksumAlgorithm
    value: _ts2x_builtins.str


class TransferChecksumAlgorithm(enum.IntEnum):
    md5 = 0
    sha256 = 1


class TransferState(enum.IntEnum):
    idle = 0
    queued = 1
    transferring = 2
    stopped = 3
    aborted = 4
    completed = 5


@dataclass(frozen=True, kw_only=True)
class TransferProgress:
    transferred_bytes: _ts2x_builtins.int
    total_bytes: Optional[_ts2x_builtins.int]


@dataclass(frozen=True, kw_only=True)
class TransferStatus:
    state: TransferState
    progress: TransferProgress
    speed_bytes_per_second: Optional[_ts2x_builtins.int]
    aborted_cause: Optional[AbortedCause]


class AbortedCause(enum.IntEnum):
    channel_broken = 0
    timeout = 1
    checksum_mismatch = 2
    source_unavailable = 3
    destination_already_exists = 4
    remote_rejected = 5
    data_access_failed = 6
    unknown = 7



