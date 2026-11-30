"""Structured exception hierarchy for the REAPER Bridge transport layer."""

from __future__ import annotations


class BridgeError(Exception):
    """Base error for all REAPER Bridge operations."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class BridgeConnectionError(BridgeError):
    """Raised when the bridge is disconnected or heartbeat is stale/missing."""


class BridgeTimeoutError(BridgeError):
    """Raised when a command times out before REAPER starts executing it."""


class UnknownExecutionStateError(BridgeError):
    """Raised when a mutating command times out after REAPER may have started it."""


class BridgeProtocolError(BridgeError):
    """Raised on malformed JSON, schema violations, or protocol version mismatch."""


class BridgeSecurityError(BridgeError):
    """Raised on path traversal, oversized files, or disallowed commands."""


class BridgeCancelledError(BridgeError):
    """Raised when waiting for a response is cancelled by the user."""
