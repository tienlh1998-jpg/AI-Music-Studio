"""Domain models for AI Music Studio projects and registered audio assets."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

PROJECT_MANIFEST_SCHEMA_VERSION = "1.0.0"

AudioAssetRole = Literal[
    "master_source",
    "stem_vocals",
    "stem_instrumental",
    "stem_drums",
    "stem_bass",
    "stem_guitar",
    "stem_piano",
    "stem_other",
    "reference",
    "working",
    "export",
]


class AudioAssetRecord(BaseModel):
    """Metadata for a registered audio file inside a project."""

    id: str
    project_id: str
    role: AudioAssetRole = "master_source"
    original_path: str
    stored_path: str
    sha256: str
    format: str
    subtype: str
    sample_rate: int = Field(ge=0)
    channels: int = Field(ge=0)
    frames: int = Field(ge=0)
    duration_sec: float = Field(ge=0.0)
    file_size_bytes: int = Field(ge=0)
    is_preserved_source: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)
    registered_at: str


class ProcessingHistoryEntry(BaseModel):
    """Audit trail record for non-destructive project actions."""

    id: str
    project_id: str
    action_type: str
    summary: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    input_asset_id: str | None = None
    output_asset_id: str | None = None
    created_at: str


class ProjectManifest(BaseModel):
    """Versioned project manifest persisted to project.json."""

    schema_version: str = Field(default=PROJECT_MANIFEST_SCHEMA_VERSION)
    id: str
    name: str
    slug: str
    description: str = ""
    root_path: str
    created_at: str
    updated_at: str
    reaper_rpp_path: str | None = None
    track_guid_map: dict[str, str] = Field(default_factory=dict)
    assets: list[AudioAssetRecord] = Field(default_factory=list)
    history: list[ProcessingHistoryEntry] = Field(default_factory=list)
