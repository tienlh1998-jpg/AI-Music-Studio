"""Real local atomic JSON File-IPC REAPER Bridge client (Phase 2).

Communicates with the persistent Lua ReaScript bridge (ams_bridge.lua) running
inside an independently installed REAPER instance. Never silently falls back to Mock.
"""

from __future__ import annotations

import time
from pathlib import Path
from threading import Event, RLock
from typing import Any, Callable

from pydantic import ValidationError

from core.logging.logger import get_logger
from reaper_bridge.protocol.models import (
    BRIDGE_VERSION,
    MUTATING_COMMANDS,
    PROTOCOL_VERSION,
    BridgeCommandRequest,
    BridgeCommandResponse,
    ProtocolValidationError,
    validate_command_params,
)
from reaper_bridge.transport.base import ReaperBridgeClient
from reaper_bridge.transport.exceptions import BridgeProtocolError, BridgeSecurityError
from reaper_bridge.transport.heartbeat import HeartbeatMonitor, HeartbeatStatus
from reaper_bridge.transport.session import (
    BridgeIPCSession,
    atomic_write_json,
    safe_read_json,
)

logger = get_logger("reaper_bridge.file_ipc")


class FileIPCReaperBridgeClient(ReaperBridgeClient):
    """Real File-IPC client for communicating with ams_bridge.lua inside REAPER."""

    def __init__(
        self,
        ipc_root: Path,
        heartbeat_max_age_sec: float = 5.0,
        poll_interval_sec: float = 0.025,
        default_timeout_sec: float = 10.0,
    ) -> None:
        self.session = BridgeIPCSession(ipc_root)
        self.heartbeat_monitor = HeartbeatMonitor(
            self.session.heartbeat_path, max_age_sec=heartbeat_max_age_sec
        )
        self.poll_interval_sec = poll_interval_sec
        self.default_timeout_sec = default_timeout_sec

        self._lock = RLock()
        self._connected = False
        self._bridge_instance_id: str | None = None
        self._reaper_version: str = ""
        self._capabilities: list[str] = []
        self._unsupported_capabilities: dict[str, str] = {}
        self._seen_request_ids: set[str] = set()
        self._listeners: list[Callable[[bool, str], None]] = []

    @property
    def is_mock(self) -> bool:
        return False

    @property
    def adapter_name(self) -> str:
        return f"REAPER Live File-IPC Bridge (v{BRIDGE_VERSION})"

    @property
    def bridge_instance_id(self) -> str | None:
        return self._bridge_instance_id

    @property
    def reaper_version(self) -> str:
        return self._reaper_version

    def add_state_listener(self, callback: Callable[[bool, str], None]) -> None:
        with self._lock:
            if callback not in self._listeners:
                self._listeners.append(callback)

    def _emit_state(self, connected: bool, reason: str) -> None:
        with self._lock:
            listeners = list(self._listeners)
        for cb in listeners:
            try:
                cb(connected, reason)
            except Exception:
                pass

    def get_heartbeat_status(self) -> HeartbeatStatus:
        return self.heartbeat_monitor.check()

    def get_capabilities(self) -> list[str]:
        return list(self._capabilities)

    def get_unsupported_capabilities(self) -> dict[str, str]:
        return dict(self._unsupported_capabilities)

    def connect(self) -> bool:
        """Verify live Lua bridge heartbeat and perform versioned handshake."""
        self.session.ensure_directories()
        self.session.cleanup_stale_files()

        hb = self.heartbeat_monitor.check()
        if not hb.alive or hb.heartbeat is None:
            self._connected = False
            logger.warning("Live REAPER Bridge connect failed: %s", hb.error)
            self._emit_state(False, hb.error or "Heartbeat unavailable")
            return False

        if hb.heartbeat.protocol_version != PROTOCOL_VERSION:
            self._connected = False
            msg = (
                f"Protocol mismatch: bridge reports v{hb.heartbeat.protocol_version}, "
                f"expected v{PROTOCOL_VERSION}."
            )
            logger.error(msg)
            self._emit_state(False, msg)
            return False

        # Temporarily mark connected so we can issue the ping handshake
        self._connected = True
        self._bridge_instance_id = hb.heartbeat.bridge_instance_id
        self._reaper_version = hb.heartbeat.reaper_version
        self._capabilities = list(hb.heartbeat.capabilities)
        self._unsupported_capabilities = dict(hb.heartbeat.unsupported_capabilities)

        resp = self.ping()
        if not resp.ok:
            self._connected = False
            reason = resp.error_message or "Handshake ping failed."
            logger.warning("Live REAPER Bridge handshake failed: %s", reason)
            self._emit_state(False, reason)
            return False

        self._capabilities = list(resp.data.get("capabilities", self._capabilities))
        self._unsupported_capabilities = dict(
            resp.data.get("unsupported_capabilities", self._unsupported_capabilities)
        )
        if resp.data.get("reaper_version"):
            self._reaper_version = str(resp.data["reaper_version"])
        if resp.data.get("bridge_instance_id"):
            self._bridge_instance_id = str(resp.data["bridge_instance_id"])

        logger.info(
            "Connected to LIVE REAPER Bridge (reaper=%s, instance=%s, capabilities=%d)",
            self._reaper_version,
            self._bridge_instance_id,
            len(self._capabilities),
        )
        self._emit_state(True, f"Connected to REAPER {self._reaper_version}")
        return True

    def disconnect(self) -> None:
        self._connected = False
        logger.info("Disconnected from Live REAPER Bridge.")
        self._emit_state(False, "Disconnected by user")

    def is_connected(self) -> bool:
        if not self._connected:
            return False
        hb = self.heartbeat_monitor.check()
        if not hb.alive:
            self._connected = False
            self._emit_state(False, hb.error or "Heartbeat lost")
            return False
        if (
            hb.heartbeat
            and self._bridge_instance_id
            and hb.heartbeat.bridge_instance_id != self._bridge_instance_id
        ):
            # REAPER restarted with a new bridge instance; require clean reconnect
            self._connected = False
            self._emit_state(False, "REAPER bridge restarted; reconnect required.")
            return False
        return True

    def send_command(
        self,
        request: BridgeCommandRequest,
        timeout_sec: float | None = None,
        cancel_event: Event | None = None,
    ) -> BridgeCommandResponse:
        if not self._connected:
            return self._error(
                request.request_id,
                "NOT_CONNECTED",
                "Live REAPER Bridge is not connected. Start ams_bridge.lua in REAPER and click Connect.",
            )

        if request.is_expired():
            return self._error(
                request.request_id,
                "COMMAND_EXPIRED",
                f"Command '{request.command}' expired at {request.expires_at}.",
            )

        with self._lock:
            if request.request_id in self._seen_request_ids:
                return self._error(
                    request.request_id,
                    "DUPLICATE_REQUEST_ID",
                    f"Duplicate request_id '{request.request_id}' rejected.",
                )
            self._seen_request_ids.add(request.request_id)

        try:
            validate_command_params(request.command, request.params)
        except ProtocolValidationError as exc:
            return self._error(request.request_id, "INVALID_PARAMS", str(exc))

        if request.command in self._unsupported_capabilities:
            return self._error(
                request.request_id,
                "UNSUPPORTED_CAPABILITY",
                self._unsupported_capabilities[request.command],
            )

        if not request.session_id:
            request = request.model_copy(update={"session_id": self.session.session_id})

        req_path = self.session.request_path(request.request_id)
        proc_path = self.session.processing_path(request.request_id)
        resp_path = self.session.response_path(request.request_id)

        try:
            atomic_write_json(req_path, request.model_dump_json(indent=2))
        except (BridgeSecurityError, OSError) as exc:
            return self._error(
                request.request_id,
                "REQUEST_WRITE_FAILED",
                f"Failed to publish IPC request: {exc}",
            )

        effective_timeout = (
            timeout_sec if timeout_sec is not None else self.default_timeout_sec
        )
        deadline = time.monotonic() + max(0.05, effective_timeout)

        while time.monotonic() < deadline:
            if cancel_event is not None and cancel_event.is_set():
                return self._error(
                    request.request_id,
                    "WAIT_CANCELLED",
                    "Waiting for response was cancelled. Note: if REAPER already picked up "
                    "this command, the action may still complete in REAPER; refresh project state.",
                )

            if resp_path.is_file():
                return self._consume_response(request.request_id, resp_path)

            time.sleep(self.poll_interval_sec)

        # Timeout reached — check whether REAPER already picked up the command
        if req_path.exists() and not proc_path.exists():
            # Never picked up by Lua; safe to clean up and report clean timeout
            try:
                req_path.unlink(missing_ok=True)
            except OSError:
                pass
            return self._error(
                request.request_id,
                "COMMAND_TIMEOUT",
                f"Command '{request.command}' timed out after {effective_timeout:.1f}s "
                "before REAPER picked it up.",
            )

        # Request was moved to processing/ or removed by Lua — execution state is uncertain!
        if request.command in MUTATING_COMMANDS:
            return self._error(
                request.request_id,
                "UNKNOWN_EXECUTION_STATE",
                f"Mutating command '{request.command}' timed out after REAPER began processing. "
                "Do NOT blindly retry; query REAPER project state to reconcile.",
            )

        return self._error(
            request.request_id,
            "COMMAND_TIMEOUT",
            f"Read-only command '{request.command}' timed out after {effective_timeout:.1f}s.",
        )

    def _consume_response(
        self, expected_request_id: str, resp_path: Path
    ) -> BridgeCommandResponse:
        try:
            raw = safe_read_json(resp_path)
            if raw.get("protocol_version") != PROTOCOL_VERSION:
                self.session.quarantine_file(resp_path, "protocol_version_mismatch")
                return self._error(
                    expected_request_id,
                    "PROTOCOL_MISMATCH",
                    f"Response protocol_version '{raw.get('protocol_version')}' != '{PROTOCOL_VERSION}'.",
                )
            response = BridgeCommandResponse.model_validate(raw)
            if response.request_id != expected_request_id:
                self.session.quarantine_file(resp_path, "request_id_mismatch")
                return self._error(
                    expected_request_id,
                    "REQUEST_ID_MISMATCH",
                    f"Response request_id '{response.request_id}' != '{expected_request_id}'.",
                )
            try:
                resp_path.unlink(missing_ok=True)
            except OSError:
                pass
            return response
        except (BridgeProtocolError, BridgeSecurityError, ValidationError) as exc:
            self.session.quarantine_file(resp_path, str(exc))
            return self._error(
                expected_request_id,
                "MALFORMED_RESPONSE",
                f"Invalid response JSON quarantined: {exc}",
            )

    @staticmethod
    def _error(request_id: str, code: str, message: str) -> BridgeCommandResponse:
        return BridgeCommandResponse(
            request_id=request_id,
            ok=False,
            status="error",
            error_code=code,
            error_message=message,
            adapter_mode="reaper_live",
            is_mock=False,
        )
