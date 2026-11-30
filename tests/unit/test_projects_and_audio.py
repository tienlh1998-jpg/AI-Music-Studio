"""Unit and audio tests for non-destructive project management and audio registration."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from core.database.db import StudioDatabase
from core.projects.manager import ProjectError, ProjectManager


def _write_test_wav(path: Path, sample_rate: int = 44100, channels: int = 2, sec: float = 0.5) -> None:
    t = np.linspace(0.0, sec, int(sample_rate * sec), endpoint=False, dtype=np.float32)
    sine = 0.25 * np.sin(2.0 * np.pi * 440.0 * t)
    data = np.column_stack([sine, sine * 0.8]) if channels == 2 else sine
    sf.write(str(path), data, sample_rate, subtype="PCM_24")


@pytest.mark.unit
@pytest.mark.audio
def test_project_creation_and_audio_registration_preserves_source(tmp_path: Path) -> None:
    db = StudioDatabase(tmp_path / "studio.db")
    pm = ProjectManager(db, tmp_path / "projects")

    manifest = pm.create_project("Suno Ballad Test", description="Unit test project")
    root = Path(manifest.root_path)
    assert (root / "project.json").is_file()
    for sub in ("sources", "stems", "working", "exports", "backups", "reports"):
        assert (root / sub).is_dir()

    src_wav = tmp_path / "suno_original.wav"
    _write_test_wav(src_wav, sample_rate=48000, channels=2, sec=0.5)
    original_bytes = src_wav.read_bytes()

    asset = pm.register_audio_file(manifest.id, src_wav, role="master_source")
    assert asset.sample_rate == 48000
    assert asset.channels == 2
    assert asset.frames == 24000
    assert abs(asset.duration_sec - 0.5) < 0.01
    assert asset.format == "WAV"
    assert asset.subtype == "PCM_24"
    assert Path(asset.stored_path).is_file()
    assert Path(asset.stored_path) != src_wav.resolve()
    assert src_wav.read_bytes() == original_bytes  # Original source untouched

    # Registering same filename again must NOT overwrite the first stored copy
    asset2 = pm.register_audio_file(manifest.id, src_wav, role="master_source")
    assert asset2.stored_path != asset.stored_path
    assert Path(asset.stored_path).is_file()
    assert Path(asset2.stored_path).is_file()

    # Backup creation
    backup_path = pm.create_backup(manifest.id)
    assert backup_path.is_file()

    # Opening project from manifest into a fresh DB
    db2 = StudioDatabase(tmp_path / "studio_reopened.db")
    pm2 = ProjectManager(db2, tmp_path / "projects")
    reopened = pm2.open_project_from_manifest(root / "project.json")
    assert reopened.id == manifest.id
    assert len(reopened.assets) == 2

    db.close()
    db2.close()


@pytest.mark.unit
@pytest.mark.audio
def test_invalid_audio_file_is_rejected(tmp_path: Path) -> None:
    db = StudioDatabase(tmp_path / "studio.db")
    pm = ProjectManager(db, tmp_path / "projects")
    manifest = pm.create_project("Invalid Audio Test")

    bad_ext = tmp_path / "not_audio.txt"
    bad_ext.write_text("hello", encoding="utf-8")
    with pytest.raises(ProjectError, match="Unsupported audio format"):
        pm.register_audio_file(manifest.id, bad_ext)

    corrupt_wav = tmp_path / "corrupt.wav"
    corrupt_wav.write_bytes(b"NOT_A_REAL_RIFF_WAV_FILE")
    with pytest.raises(ProjectError):
        pm.register_audio_file(manifest.id, corrupt_wav)

    db.close()
