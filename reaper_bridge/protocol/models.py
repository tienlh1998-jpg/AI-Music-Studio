"""Versioned JSON command protocol and validation for the REAPER Bridge."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

PROTOCOL_VERSION = "1.0.0"

ALLOWED_COMMANDS: frozenset[str] = frozenset(
    {
        "ping",
        "get_reaper_version",
        "get_project_info",
        "list_tracks",
        "create_track",
        "import_audio",
        "import_stems",
        "rename_track",
        "set_track_volume",
        "set_track_pan",
        "set_track_mute",
        "set_track_solo",
        "list_track_fx",
        "add_track_fx",
        "set_fx_parameter",
        "get_fx_parameters",
        "set_project_tempo",
        "get_transport_state",
        "play",
        "pause",
        "stop",
        "save_project",
        "undo",
        "redo",
        "configure_render",
        "render_project",
    }
)


class ProtocolValidationError(ValueError):
    """Raised when a bridge command fails schema, allowlist, or bounds validation."""


def _utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


class BridgeCommandRequest(BaseModel):
    """Versioned, allowlisted command envelope sent to the REAPER Bridge."""

    protocol_version: str = Field(default=PROTOCOL_VERSION)
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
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


def validate_command_params(command: str, params: dict[str, Any]) -> None:
    """Validate parameter bounds and prevent unsafe payloads."""
    if command == "set_track_volume":
        volume_db = params.get("volume_db")
        if not isinstance(volume_db, (int, float)) or not (-150.0 <= float(volume_db) <= 24.0):
            raise ProtocolValidationError(
                "volume_db must be a number between -150.0 and +24.0 dB."
            )
        if not isinstance(params.get("track_index"), int) or params["track_index"] < 0:
            raise ProtocolValidationError("track_index must be a non-negative integer.")

    elif command == "set_track_pan":
        pan = params.get("pan")
        if not isinstance(pan, (int, float)) or not (-1.0 <= float(pan) <= 1.0):
            raise ProtocolValidationError("pan must be a number between -1.0 and 1.0.")
        if not isinstance(params.get("track_index"), int) or params["track_index"] < 0:
            raise ProtocolValidationError("track_index must be a non-negative integer.")

    elif command == "set_project_tempo":
        bpm = params.get("tempo_bpm")
        if not isinstance(bpm, (int, float)) or not (20.0 <= float(bpm) <= 300.0):
            raise ProtocolValidationError("tempo_bpm must be between 20.0 and 300.0 BPM.")

    elif command == "create_track":
        name = params.get("name", "")
        if not isinstance(name, str) or len(name) > 128:
            raise ProtocolValidationError("Track name must be a string up to 128 chars.")

    elif command == "rename_track":
        name = params.get("name")
        if not isinstance(name, str) or not name.strip() or len(name) > 128:
            raise ProtocolValidationError("New track name must be a non-empty string.")
        if not isinstance(params.get("track_index"), int) or params["track_index"] < 0:
            raise ProtocolValidationError("track_index must be a non-negative integer.")

    elif command == "import_audio":
        file_path = params.get("file_path")
        if not isinstance(file_path, str) or not file_path.strip():
            raise ProtocolValidationError("import_audio requires a non-empty file_path.")
