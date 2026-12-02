# ts2x-generated: DO NOT EDIT.

from __future__ import annotations
import builtins as _ts2x_builtins
from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Any, AsyncIterator, Final, Generic, Literal, Optional, Protocol, TypeAlias, TypeVar



from rosa import TransportError, Result, StateView

import enum

class Inbox(Protocol):
    @property
    def id(self) -> _ts2x_builtins.str:
        ...
    @property
    def type_(self) -> _ts2x_builtins.str:
        ...
    async def get_latest_snapshot(self, )-> Result[_ts2x_builtins.list[InboxItem], TransportError]:
        ...
    async def get_pending_items(self, )-> Result[_ts2x_builtins.list[PendingInboxItem], TransportError]:
        ...
    async def get_payloads(self, sequences: _ts2x_builtins.list[SequenceNumber])-> Result[_ts2x_builtins.list[ItemPayload], TransportError]:
        ...
    async def acknowledge(self, sequences: _ts2x_builtins.list[SequenceNumber])-> Result[None, TransportError]:
        ...
    @property
    def pending_available(self) -> StateView[_ts2x_builtins.bool, TransportError]:
        ...


@dataclass(frozen=True, kw_only=True)
class InboxItem:
    id: _ts2x_builtins.str
    type_: _ts2x_builtins.str
    sequence: SequenceNumber
    revision: _ts2x_builtins.int


@dataclass(frozen=True, kw_only=True)
class PendingInboxItem:
    item: InboxItem
    changed_at: _ts2x_builtins.int
    deleted: _ts2x_builtins.bool


@dataclass(frozen=True, kw_only=True)
class ItemPayload:
    sequence: SequenceNumber
    payload: _ts2x_builtins.bytes


class InboxService(Protocol):
    async def get_latest_snapshot(self, inbox_id: _ts2x_builtins.str, type_: _ts2x_builtins.str)-> Result[_ts2x_builtins.list[InboxItem], TransportError]:
        ...
    async def get_pending_items(self, inbox_id: _ts2x_builtins.str, type_: _ts2x_builtins.str)-> Result[_ts2x_builtins.list[PendingInboxItem], TransportError]:
        ...
    async def get_payloads(self, inbox_id: _ts2x_builtins.str, type_: _ts2x_builtins.str, sequences: _ts2x_builtins.list[SequenceNumber])-> Result[_ts2x_builtins.list[ItemPayload], TransportError]:
        ...
    async def acknowledge(self, inbox_id: _ts2x_builtins.str, type_: _ts2x_builtins.str, sequences: _ts2x_builtins.list[SequenceNumber])-> Result[None, TransportError]:
        ...
    def observe_pending_available(self, inbox_id: _ts2x_builtins.str, type_: _ts2x_builtins.str)-> StateView[_ts2x_builtins.bool, TransportError]:
        ...



SequenceNumber = _ts2x_builtins.int


