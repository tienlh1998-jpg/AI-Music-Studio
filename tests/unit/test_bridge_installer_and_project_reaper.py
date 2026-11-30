"""Unit tests for safe REAPER Bridge installer and ProjectManager REAPER integration."""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from core.database.db import StudioDatabase
from core.projects.manager import ProjectError, ProjectManager
from reaper_bridge.installer.installer import ReaperBridgeInstaller
from reaper_bridge.transport.mock_adapter import MockReaperBridgeClient


def _write_wav(path: Path) -> None:
    t = np.linspace(0.0, 0.25, 12000, endpoint=False, dtype=np.float32)
    sf.write(str(path), 0.2 * np.sin(2.0 * np.pi * 440.0 * t), 48000, subtype="PCM_24")


@pytest.mark.unit
def test_bridge_installer_requires_approval_verifies_hashes_and_preserves_other_scripts(
    tmp_path: Path,
) -> None:
    reaper_res = tmp_path / "REAPER"
    ipc_dir = tmp_path / "ipc_runtime"
    installer = ReaperBridgeInstaller()

    preview = installer.preview_install(reaper_res, ipc_dir)
    assert len(preview.files_to_install) == 6
    assert preview.will_backup_existing is False

    # Must refuse without explicit approval
    with pytest.raises(PermissionError):
        installer.install(reaper_res, ipc_dir, approved=False)

    # Create an unrelated user script inside Scripts/AI Music Studio/ to ensure safety
    target_dir = installer.target_scripts_dir(reaper_res)
    target_dir.mkdir(parents=True, exist_ok=True)
    user_script = target_dir / "my_custom_unrelated_script.lua"
    user_script.write_text("-- user owned", encoding="utf-8")

    # Install with approval
    status = installer.install(reaper_res, ipc_dir, approved=True)
    assert status.installed is True
    assert status.hashes_valid is True
    assert user_script.is_file()

    # Re-install creates a backup
    preview2 = installer.preview_install(reaper_res, ipc_dir)
    assert preview2.will_backup_existing is True
    installer.install(reaper_res, ipc_dir, approved=True)
    assert len(list((target_dir / "backups").iterdir())) == 1

    # Tampering with an installed script is detected
    (target_dir / "ams_bridge.lua").write_text("-- tampered", encoding="utf-8")
    tampered = installer.inspect_installed(reaper_res)
    assert tampered.hashes_valid is False
    assert "ams_bridge.lua" in tampered.modified_files

    # Uninstall removes ONLY owned files and leaves user_script intact
    removed = installer.uninstall(reaper_res, approved=True)
    assert "ams_bridge.lua" in removed
    assert user_script.is_file()
    assert installer.inspect_installed(reaper_res).installed is False


@pytest.mark.unit
def test_project_manager_reaper_linking_guid_mapping_and_stem_import(tmp_path: Path) -> None:
    db = StudioDatabase(tmp_path / "studio.db")
    pm = ProjectManager(db, tmp_path / "projects")
    proj = pm.create_project("Phase 2 REAPER Link Test")

    # Reject non-.rpp file
    with pytest.raises(ProjectError):
        pm.link_reaper_project(proj.id, tmp_path / "wrong.txt")

    rpp = Path(proj.root_path) / "working" / "session.rpp"
    linked = pm.link_reaper_project(proj.id, rpp)
    assert linked.reaper_rpp_path == str(rpp.resolve())

    # Register two synthetic stems
    v_wav = tmp_path / "vocal_tiếng_việt.wav"
    d_wav = tmp_path / "drums.wav"
    _write_wav(v_wav)
    _write_wav(d_wav)
    v_sha = hashlib.sha256(v_wav.read_bytes()).hexdigest()

    a1 = pm.register_audio_file(proj.id, v_wav, role="stem_vocals")
    a2 = pm.register_audio_file(proj.id, d_wav, role="stem_drums")

    mock_bridge = MockReaperBridgeClient()
    mock_bridge.connect()
    resp = pm.import_stems_to_reaper(proj.id, mock_bridge, align_to_sec=0.0)
    assert resp.ok is True
    assert resp.data["count"] == 2

    updated = pm.get_project(proj.id)
    assert a1.id in updated.track_guid_map
    assert a2.id in updated.track_guid_map
    # Original audio untouched
    assert hashlib.sha256(v_wav.read_bytes()).hexdigest() == v_sha

    db.close()
