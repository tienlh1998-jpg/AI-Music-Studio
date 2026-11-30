"""Clearly labeled Mock REAPER Bridge adapter for development and testing.

WARNING: This adapter does NOT communicate with a real REAPER instance.
It simulates REAPER state in memory while enforcing the real JSON command protocol,
allowlist, parameter bounds, expiration, duplicate request protection, track GUIDs,
and undo blocks.
"""

from __future__ import annotations

import copy
import uuid
from dataclasses import dataclass, field
from threading import Event
from typing import Any

from core.logging.logger import get_logger
from reaper_bridge.protocol.models import (
    ALLOWED_COMMANDS,
    PROTOCOL_VERSION,
    BridgeCommandRequest,
    BridgeCommandResponse,
    ProtocolValidationError,
    validate_command_params,
)
from reaper_bridge.transport.base import ReaperBridgeClient

logger = get_logger("reaper_bridge.mock")

MOCK_WARNING = (
    "MOCK ADAPTER ACTIVE: Not connected to a real REAPER instance. "
    "Switch to Live File-IPC mode with ams_bridge.lua running in REAPER for real DAW control."
)


@dataclass
class _MockState:
    project_identity: str = "MOCK-PROJECT-0001"
    project_name: str = "Mock Session (Not Real REAPER)"
    tempo_bpm: float = 120.0
    transport_state: str = "stopped"
    saved: bool = True
    tracks: list[dict[str, Any]] = field(default_factory=list)


class MockReaperBridgeClient(ReaperBridgeClient):
    """In-memory mock REAPER Bridge with full protocol validation and undo/redo."""

    def __init__(self) -> None:
        self._connected = False
        self._state = _MockState()
        self._undo_stack: list[tuple[str, _MockState]] = []
        self._redo_stack: list[tuple[str, _MockState]] = []
        self._seen_request_ids: set[str] = set()

    @property
    def is_mock(self) -> bool:
        return True

    @property
    def adapter_name(self) -> str:
        return "Mock REAPER Bridge (Simulated - Not Real REAPER)"

    def get_capabilities(self) -> list[str]:
        return sorted(ALLOWED_COMMANDS)

    def connect(self) -> bool:
        self._connected = True
        logger.info("Connected to %s", self.adapter_name)
        return True

    def disconnect(self) -> None:
        self._connected = False
        logger.info("Disconnected from %s", self.adapter_name)

    def is_connected(self) -> bool:
        return self._connected

    def _resolve_track(self, params: dict[str, Any]) -> dict[str, Any] | None:
        guid = params.get("track_guid")
        if guid is not None:
            for track in self._state.tracks:
                if track["guid"] == guid:
                    return track
            return None
        idx = params.get("track_index")
        if isinstance(idx, int) and 0 <= idx < len(self._state.tracks):
            return self._state.tracks[idx]
        return None

    def send_command(
        self,
        request: BridgeCommandRequest,
        timeout_sec: float = 10.0,
        cancel_event: Event | None = None,
    ) -> BridgeCommandResponse:
        if not self._connected:
            return self._error(
                request.request_id,
                "NOT_CONNECTED",
                "Mock REAPER Bridge is not connected. Call connect() first.",
            )

        if request.is_expired():
            return self._error(
                request.request_id,
                "COMMAND_EXPIRED",
                f"Command '{request.command}' expired at {request.expires_at}.",
            )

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

        if (
            request.project_identity
            and request.project_identity != self._state.project_identity
        ):
            return self._error(
                request.request_id,
                "PROJECT_IDENTITY_MISMATCH",
                f"Target project '{request.project_identity}' does not match active "
                f"project '{self._state.project_identity}'.",
            )

        cmd = request.command
        p = request.params

        if cmd == "ping":
            return self._ok(
                request.request_id,
                {
                    "pong": True,
                    "protocol_version": PROTOCOL_VERSION,
                    "reaper_version": "MOCK-0.0.0 (Not Real REAPER)",
                    "capabilities": sorted(ALLOWED_COMMANDS),
                    "warning": MOCK_WARNING,
                },
            )

        if cmd == "get_reaper_version":
            return self._ok(
                request.request_id,
                {
                    "reaper_version": "MOCK-0.0.0 (Not Real REAPER)",
                    "warning": MOCK_WARNING,
                },
            )

        if cmd == "get_project_info":
            return self._ok(
                request.request_id,
                {
                    "project_identity": self._state.project_identity,
                    "project_name": self._state.project_name,
                    "tempo_bpm": self._state.tempo_bpm,
                    "track_count": len(self._state.tracks),
                    "saved": self._state.saved,
                    "transport_state": self._state.transport_state,
                    "warning": MOCK_WARNING,
                },
            )

        if cmd == "list_tracks":
            return self._ok(
                request.request_id,
                {
                    "tracks": copy.deepcopy(self._state.tracks),
                    "warning": MOCK_WARNING,
                },
            )

        if cmd == "create_track":
            self._push_undo(f"Create track '{p.get('name', '')}'")
            track = {
                "index": len(self._state.tracks),
                "guid": f"{{{str(uuid.uuid4()).upper()}}}",
                "name": p.get("name") or f"Track {len(self._state.tracks) + 1}",
                "volume_db": 0.0,
                "pan": 0.0,
                "mute": False,
                "solo": False,
                "items": [],
                "fx": [],
            }
            self._state.tracks.append(track)
            self._state.saved = False
            return self._ok(
                request.request_id, {"track": copy.deepcopy(track), "warning": MOCK_WARNING}
            )

        if cmd == "import_audio":
            self._push_undo(f"Import audio '{p['file_path']}'")
            track_name = p.get("track_name") or f"Imported Audio {len(self._state.tracks) + 1}"
            pos = float(p.get("position_sec", 0.0))
            track = {
                "index": len(self._state.tracks),
                "guid": f"{{{str(uuid.uuid4()).upper()}}}",
                "name": track_name,
                "volume_db": 0.0,
                "pan": 0.0,
                "mute": False,
                "solo": False,
                "items": [{"file_path": p["file_path"], "position_sec": pos}],
                "fx": [],
            }
            self._state.tracks.append(track)
            self._state.saved = False
            return self._ok(
                request.request_id, {"track": copy.deepcopy(track), "warning": MOCK_WARNING}
            )

        if cmd == "import_stems":
            self._push_undo("Import stems")
            pos = float(p.get("align_to_sec", 0.0))
            created = []
            for item in p["stems"]:
                t_name = item.get("track_name") or f"Stem {len(self._state.tracks) + 1}"
                track = {
                    "index": len(self._state.tracks),
                    "guid": f"{{{str(uuid.uuid4()).upper()}}}",
                    "name": t_name,
                    "volume_db": 0.0,
                    "pan": 0.0,
                    "mute": False,
                    "solo": False,
                    "items": [{"file_path": item["file_path"], "position_sec": pos}],
                    "fx": [],
                }
                self._state.tracks.append(track)
                created.append(copy.deepcopy(track))
            self._state.saved = False
            return self._ok(
                request.request_id, {"tracks": created, "count": len(created), "warning": MOCK_WARNING}
            )

        if cmd in {"rename_track", "set_track_volume", "set_track_pan", "set_track_mute", "set_track_solo"}:
            track = self._resolve_track(p)
            if track is None:
                return self._error(request.request_id, "TRACK_NOT_FOUND", "Target track not found.")
            self._push_undo(f"{cmd} on track {track['index']}")
            if cmd == "rename_track":
                track["name"] = p["name"].strip()
            elif cmd == "set_track_volume":
                track["volume_db"] = float(p["volume_db"])
            elif cmd == "set_track_pan":
                track["pan"] = float(p["pan"])
            elif cmd == "set_track_mute":
                track["mute"] = bool(p["muted"])
            elif cmd == "set_track_solo":
                track["solo"] = bool(p["solo"])
            self._state.saved = False
            return self._ok(
                request.request_id, {"track": copy.deepcopy(track), "warning": MOCK_WARNING}
            )

        if cmd == "set_project_tempo":
            self._push_undo("Set project tempo")
            self._state.tempo_bpm = float(p["tempo_bpm"])
            self._state.saved = False
            return self._ok(
                request.request_id, {"tempo_bpm": self._state.tempo_bpm, "warning": MOCK_WARNING}
            )

        if cmd == "save_project":
            self._state.saved = True
            return self._ok(request.request_id, {"saved": True, "warning": MOCK_WARNING})

        if cmd == "undo":
            if not self._undo_stack:
                return self._error(request.request_id, "NOTHING_TO_UNDO", "Undo stack is empty.")
            label, prev_state = self._undo_stack.pop()
            self._redo_stack.append((label, copy.deepcopy(self._state)))
            self._state = prev_state
            return self._ok(request.request_id, {"undone": label, "warning": MOCK_WARNING})

        if cmd == "redo":
            if not self._redo_stack:
                return self._error(request.request_id, "NOTHING_TO_REDO", "Redo stack is empty.")
            label, next_state = self._redo_stack.pop()
            self._undo_stack.append((label, copy.deepcopy(self._state)))
            self._state = next_state
            return self._ok(request.request_id, {"redone": label, "warning": MOCK_WARNING})

        if cmd in {"play", "pause", "stop"}:
            self._state.transport_state = (
                "playing" if cmd == "play" else ("paused" if cmd == "pause" else "stopped")
            )
            return self._ok(
                request.request_id,
                {"transport_state": self._state.transport_state, "warning": MOCK_WARNING},
            )

        if cmd == "get_transport_state":
            return self._ok(
                request.request_id,
                {"transport_state": self._state.transport_state, "warning": MOCK_WARNING},
            )

        return self._error(
            request.request_id,
            "NOT_IMPLEMENTED_IN_MOCK",
            f"Command '{cmd}' is allowlisted in protocol v{PROTOCOL_VERSION}.",
        )

    def _push_undo(self, label: str) -> None:
        self._undo_stack.append((label, copy.deepcopy(self._state)))
        self._redo_stack.clear()

    def _ok(self, request_id: str, data: dict[str, Any]) -> BridgeCommandResponse:
        return BridgeCommandResponse(
            request_id=request_id,
            ok=True,
            status="ok",
            data=data,
            adapter_mode="mock",
            is_mock=True,
        )

    def _error(self, request_id: str, code: str, message: str) -> BridgeCommandResponse:
        return BridgeCommandResponse(
            request_id=request_id,
            ok=False,
            status="error",
            error_code=code,
            error_message=message,
            adapter_mode="mock",
            is_mock=True,
        )
