"""Versioned JSON command protocol and validation for the REAPER Bridge."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

PROTOCOL_VERSION = "1.0.0"
BRIDGE_VERSION = "0.2.0"
MAX_IPC_FILE_BYTES = 1024 * 1024  # 1 MiB safety limit for JSON IPC files

ALLOWED_COMMANDS: frozenset[str] = frozenset(
    {
        # Group A — Connection & Discovery
        "ping",
        "get_reaper_version",
        "get_project_info",
        "list_tracks",
        "get_transport_state",
        # Group B — Track & Media Management
        "create_track",
        "rename_track",
        "import_audio",
        "import_stems",
        # Group C — Mixer Control
        "set_track_volume",
        "set_track_pan",
        "set_track_mute",
        "set_track_solo",
        # Group D — Transport
        "play",
        "pause",
        "stop",
        # Group E — Project Management
        "save_project",
        "undo",
        "redo",
        "set_project_tempo",
        # Group F — FX Foundation
        "list_track_fx",
        "add_track_fx",
        "get_fx_parameters",
        "set_fx_parameter",
        # Group G — Render Foundation
        "configure_render",
        "render_project",
    }
)

MUTATING_COMMANDS: frozenset[str] = frozenset(
    {
        "create_track",
        "rename_track",
        "import_audio",
        "import_stems",
        "set_track_volume",
        "set_track_pan",
        "set_track_mute",
        "set_track_solo",
        "play",
        "pause",
        "stop",
        "save_project",
        "undo",
        "redo",
        "set_project_tempo",
        "add_track_fx",
        "set_fx_parameter",
        "configure_render",
        "render_project",
    }
)


class ProtocolValidationError(ValueError):
    """Raised when a bridge command fails schema, allowlist, or bounds validation."""


def _utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


def validate_safe_file_path(raw_path: Any, field_name: str = "file_path") -> str:
    """Validate that a file path is non-empty, contains no null bytes or traversal."""
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise ProtocolValidationError(f"{field_name} must be a non-empty string.")
    if "\x00" in raw_path:
        raise ProtocolValidationError(f"{field_name} contains illegal null byte.")
    parts = Path(raw_path).parts
    if ".." in parts:
        raise ProtocolValidationError(
            f"{field_name} must not contain parent directory traversal ('..')."
        )
    return raw_path.strip()


def _validate_track_target(params: dict[str, Any]) -> None:
    """Validate that either track_guid (preferred) or track_index (>=0) is provided."""
    guid = params.get("track_guid")
    idx = params.get("track_index")
    if guid is not None:
        if not isinstance(guid, str) or not guid.strip() or len(guid) > 128:
            raise ProtocolValidationError("track_guid must be a non-empty string (<=128 chars).")
        return
    if idx is not None:
        if not isinstance(idx, int) or isinstance(idx, bool) or idx < 0:
            raise ProtocolValidationError("track_index must be a non-negative integer.")
        return
    raise ProtocolValidationError("Either 'track_guid' or 'track_index' is required.")


class BridgeCommandRequest(BaseModel):
    """Versioned, allowlisted command envelope sent to the REAPER Bridge."""

    protocol_version: str = Field(default=PROTOCOL_VERSION)
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str | None = None
    command: str
    params: dict[str, Any] = Field(default_factory=dict)
    project_identity: str | None = None
    created_at: str = Field(default_factory=lambda: _utc_now().isoformat())
    expires_at: str = Field(
        default_factory=lambda: (_utc_now() + timedelta(seconds=30)).isoformat()
    )

    @field_validator("protocol_version")
    @classmethod
    def validate_protocol_version(cls, value: str) -> str:
        if value != PROTOCOL_VERSION:
            raise ValueError(
                f"Unsupported protocol version '{value}'; expected '{PROTOCOL_VERSION}'."
            )
        return value

    @field_validator("command")
    @classmethod
    def validate_command_allowlist(cls, value: str) -> str:
        if value not in ALLOWED_COMMANDS:
            raise ValueError(
                f"Command '{value}' is not in the REAPER Bridge allowlist."
            )
        return value

    @field_validator("request_id")
    @classmethod
    def validate_request_id(cls, value: str) -> str:
        if not value or "/" in value or "\\" in value or ".." in value or "\x00" in value:
            raise ValueError("Invalid request_id: must be a safe filename token.")
        return value

    def is_expired(self, now: datetime | None = None) -> bool:
        current = now or _utc_now()
        exp = datetime.fromisoformat(self.expires_at)
        return current > exp


class BridgeCommandResponse(BaseModel):
    """Standardized response returned by a REAPER Bridge adapter."""

    protocol_version: str = Field(default=PROTOCOL_VERSION)
    request_id: str
    ok: bool
    status: Literal["ok", "error"]
    data: dict[str, Any] = Field(default_factory=dict)
    error_code: str | None = None
    error_message: str | None = None
    adapter_mode: Literal["mock", "reaper_live"]
    is_mock: bool
    timestamp: str = Field(default_factory=lambda: _utc_now().isoformat())


class BridgeHeartbeat(BaseModel):
    """Heartbeat payload periodically written by the persistent Lua ReaScript bridge."""

    protocol_version: str = Field(default=PROTOCOL_VERSION)
    bridge_version: str = Field(default=BRIDGE_VERSION)
    bridge_instance_id: str
    session_id: str | None = None
    reaper_version: str = ""
    project_identity: str = ""
    project_name: str = ""
    track_count: int = 0
    capabilities: list[str] = Field(default_factory=list)
    unsupported_capabilities: dict[str, str] = Field(default_factory=dict)
    updated_at_epoch: float = Field(ge=0.0)


def validate_command_params(command: str, params: dict[str, Any]) -> None:
    """Validate parameter bounds and prevent unsafe payloads."""
    if command == "set_track_volume":
        volume_db = params.get("volume_db")
        if (
            not isinstance(volume_db, (int, float))
            or isinstance(volume_db, bool)
            or not (-150.0 <= float(volume_db) <= 24.0)
        ):
            raise ProtocolValidationError(
                "volume_db must be a number between -150.0 and +24.0 dB."
            )
        _validate_track_target(params)

    elif command == "set_track_pan":
        pan = params.get("pan")
        if (
            not isinstance(pan, (int, float))
            or isinstance(pan, bool)
            or not (-1.0 <= float(pan) <= 1.0)
        ):
            raise ProtocolValidationError("pan must be a number between -1.0 and 1.0.")
        _validate_track_target(params)

    elif command == "set_track_mute":
        if not isinstance(params.get("muted"), bool):
            raise ProtocolValidationError("muted must be a boolean.")
        _validate_track_target(params)

    elif command == "set_track_solo":
        if not isinstance(params.get("solo"), bool):
            raise ProtocolValidationError("solo must be a boolean.")
        _validate_track_target(params)

    elif command == "set_project_tempo":
        bpm = params.get("tempo_bpm")
        if (
            not isinstance(bpm, (int, float))
            or isinstance(bpm, bool)
            or not (20.0 <= float(bpm) <= 300.0)
        ):
            raise ProtocolValidationError("tempo_bpm must be between 20.0 and 300.0 BPM.")

    elif command == "create_track":
        name = params.get("name", "")
        if not isinstance(name, str) or len(name) > 128:
            raise ProtocolValidationError("Track name must be a string up to 128 chars.")

    elif command == "rename_track":
        name = params.get("name")
        if not isinstance(name, str) or not name.strip() or len(name) > 128:
            raise ProtocolValidationError("New track name must be a non-empty string.")
        _validate_track_target(params)

    elif command == "import_audio":
        validate_safe_file_path(params.get("file_path"), "file_path")
        pos = params.get("position_sec", 0.0)
        if not isinstance(pos, (int, float)) or isinstance(pos, bool) or float(pos) < 0.0:
            raise ProtocolValidationError("position_sec must be a non-negative number.")

    elif command == "import_stems":
        stems = params.get("stems")
        if not isinstance(stems, list) or not stems:
            raise ProtocolValidationError("import_stems requires a non-empty 'stems' list.")
        for i, item in enumerate(stems):
            if not isinstance(item, dict):
                raise ProtocolValidationError(f"stems[{i}] must be an object.")
            validate_safe_file_path(item.get("file_path"), f"stems[{i}].file_path")
        pos = params.get("align_to_sec", 0.0)
        if not isinstance(pos, (int, float)) or isinstance(pos, bool) or float(pos) < 0.0:
            raise ProtocolValidationError("align_to_sec must be a non-negative number.")

    elif command == "list_track_fx":
        _validate_track_target(params)

    elif command == "add_track_fx":
        _validate_track_target(params)
        fx_name = params.get("fx_name")
        if not isinstance(fx_name, str) or not fx_name.strip() or len(fx_name) > 128:
            raise ProtocolValidationError("fx_name must be a non-empty string (<=128 chars).")

    elif command == "get_fx_parameters":
        _validate_track_target(params)
        fx_index = params.get("fx_index")
        if not isinstance(fx_index, int) or isinstance(fx_index, bool) or fx_index < 0:
            raise ProtocolValidationError("fx_index must be a non-negative integer.")

    elif command == "set_fx_parameter":
        _validate_track_target(params)
        fx_index = params.get("fx_index")
        param_index = params.get("param_index")
        value = params.get("value")
        if not isinstance(fx_index, int) or isinstance(fx_index, bool) or fx_index < 0:
            raise ProtocolValidationError("fx_index must be a non-negative integer.")
        if not isinstance(param_index, int) or isinstance(param_index, bool) or param_index < 0:
            raise ProtocolValidationError("param_index must be a non-negative integer.")
        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not (0.0 <= float(value) <= 1.0)
        ):
            raise ProtocolValidationError("value must be a normalized float in [0.0, 1.0].")

    elif command == "configure_render":
        output_path = params.get("output_path")
        if output_path is not None:
            validate_safe_file_path(output_path, "output_path")
        sr = params.get("sample_rate")
        if sr is not None and (not isinstance(sr, int) or sr not in {44100, 48000, 88200, 96000}):
            raise ProtocolValidationError("sample_rate must be 44100, 48000, 88200, or 96000.")

    elif command == "save_project":
        project_path = params.get("project_path")
        if project_path is not None:
            validate_safe_file_path(project_path, "project_path")
