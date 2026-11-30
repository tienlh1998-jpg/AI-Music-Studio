"""Application configuration and persistent settings management."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

DEFAULT_APP_DIR_NAME = "AI-Music-Studio"


def get_default_data_dir() -> Path:
    """Return the default per-user application data directory on Windows."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / DEFAULT_APP_DIR_NAME
    return Path.home() / f".{DEFAULT_APP_DIR_NAME.lower()}"


class AppSettings(BaseModel):
    """Persisted user settings with safe, offline-first defaults."""

    schema_version: str = Field(default="1.0.0")
    language: Literal["vi", "en"] = Field(default="vi")
    theme: Literal["dark"] = Field(default="dark")
    projects_root_dir: str = Field(
        default_factory=lambda: str(Path.cwd() / "user_projects")
    )
    reaper_executable_path: str = Field(default="")
    reaper_bridge_mode: Literal["mock", "file_ipc"] = Field(default="mock")
    ipc_directory: str = Field(
        default_factory=lambda: str(Path.cwd() / "ipc_runtime")
    )
    compute_device: Literal["auto", "cpu", "cuda"] = Field(default="auto")
    allow_cloud_ai: bool = Field(default=False)
    max_concurrent_jobs: int = Field(default=2, ge=1, le=8)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(default="INFO")


class SettingsManager:
    """Loads and atomically saves AppSettings to a JSON file."""

    def __init__(self, settings_path: Path | None = None) -> None:
        self.settings_path = settings_path or (get_default_data_dir() / "settings.json")
        self._settings = self.load()

    @property
    def settings(self) -> AppSettings:
        return self._settings

    def load(self) -> AppSettings:
        if not self.settings_path.exists():
            return AppSettings()
        try:
            raw = self.settings_path.read_text(encoding="utf-8")
            data = json.loads(raw)
            return AppSettings.model_validate(data)
        except Exception:
            # Fall back to safe defaults if the settings file is corrupted.
            return AppSettings()

    def save(self, settings: AppSettings | None = None) -> AppSettings:
        if settings is not None:
            self._settings = settings
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.settings_path.with_suffix(".json.tmp")
        payload = self._settings.model_dump_json(indent=2)
        tmp_path.write_text(payload, encoding="utf-8")
        os.replace(tmp_path, self.settings_path)
        return self._settings

    def update(self, **kwargs: object) -> AppSettings:
        merged = self._settings.model_dump()
        merged.update(kwargs)
        updated = AppSettings.model_validate(merged)
        return self.save(updated)
