"""Unit tests for settings persistence and VI/EN localization."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.localization.translator import LocalizationManager
from core.config.settings import SettingsManager


@pytest.mark.unit
def test_settings_defaults_are_offline_first(tmp_path: Path) -> None:
    mgr = SettingsManager(tmp_path / "settings.json")
    assert mgr.settings.language == "vi"
    assert mgr.settings.allow_cloud_ai is False
    assert mgr.settings.reaper_bridge_mode == "mock"


@pytest.mark.unit
def test_settings_atomic_save_and_reload(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    mgr = SettingsManager(path)
    mgr.update(language="en", max_concurrent_jobs=4, log_level="DEBUG")
    assert path.exists()

    reloaded = SettingsManager(path)
    assert reloaded.settings.language == "en"
    assert reloaded.settings.max_concurrent_jobs == 4
    assert reloaded.settings.log_level == "DEBUG"


@pytest.mark.unit
def test_localization_switches_vi_and_en() -> None:
    i18n = LocalizationManager("vi")
    assert i18n.t("nav.projects") == "Dự án"
    observed: list[str] = []
    i18n.add_listener(observed.append)

    i18n.set_language("en")
    assert i18n.t("nav.projects") == "Projects"
    assert observed == ["en"]
