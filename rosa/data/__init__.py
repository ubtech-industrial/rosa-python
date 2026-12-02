# ts2x-generated package
from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .transfer import AbortedCause as AbortedCause
    from .inbox import Inbox as Inbox
    from .inbox import InboxItem as InboxItem
    from .inbox import InboxService as InboxService
    from .inbox import ItemPayload as ItemPayload
    from .inbox import PendingInboxItem as PendingInboxItem
    from .inbox import SequenceNumber as SequenceNumber
    from .transfer import TransferChecksum as TransferChecksum
    from .transfer import TransferChecksumAlgorithm as TransferChecksumAlgorithm
    from .transfer import TransferConfig as TransferConfig
    from .transfer import TransferProgress as TransferProgress
    from .transfer import TransferState as TransferState
    from .transfer import TransferStatus as TransferStatus
    from .transfer import TransferTask as TransferTask
    from .transfer import TransferType as TransferType

_EXPORTS = {
    "AbortedCause": ".transfer",
    "Inbox": ".inbox",
    "InboxItem": ".inbox",
    "InboxService": ".inbox",
    "ItemPayload": ".inbox",
    "PendingInboxItem": ".inbox",
    "SequenceNumber": ".inbox",
    "TransferChecksum": ".transfer",
    "TransferChecksumAlgorithm": ".transfer",
    "TransferConfig": ".transfer",
    "TransferProgress": ".transfer",
    "TransferState": ".transfer",
    "TransferStatus": ".transfer",
    "TransferTask": ".transfer",
    "TransferType": ".transfer",
}
__all__ = list(_EXPORTS)

def __getattr__(name: str) -> Any:
    if name not in _EXPORTS:
        raise AttributeError(name)
    value = getattr(import_module(_EXPORTS[name], __name__), name)
    globals()[name] = value
    return value
