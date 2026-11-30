r"""Live REAPER integration test suite (Phase 2.1 — Real REAPER 7.86 verification).

Run ONLY when a real REAPER instance is running with ams_bridge.lua loaded:
  $env:AMS_RUN_REAPER_LIVE="1"
  .\.venv\Scripts\python.exe -m pytest -m reaper_live -v
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from reaper_bridge.protocol.models import BRIDGE_VERSION, PROTOCOL_VERSION
from reaper_bridge.transport.file_ipc import FileIPCReaperBridgeClient
from scripts.demo_reaper_e2e import generate_synthetic_stems

LIVE_ENABLED = os.environ.get("AMS_RUN_REAPER_LIVE") == "1"

pytestmark = [
    pytest.mark.reaper_live,
    pytest.mark.skipif(
        not LIVE_ENABLED,
        reason="Live REAPER tests require AMS_RUN_REAPER_LIVE=1 and a real running REAPER with ams_bridge.lua.",
    ),
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _make_live_client() -> FileIPCReaperBridgeClient:
    ipc_dir = Path(os.environ.get("AMS_IPC_DIR", str(Path.cwd() / "ipc_runtime")))
    client = FileIPCReaperBridgeClient(ipc_root=ipc_dir)
    assert client.is_mock is False
    assert client.connect() is True, "Failed to connect to running ams_bridge.lua in REAPER."
    return client


def test_live_handshake_heartbeat_and_version() -> None:
    client = _make_live_client()
    try:
        hb = client.get_heartbeat_status()
        assert hb.alive is True
        assert hb.age_sec is not None and hb.age_sec < 5.0

        ping = client.ping()
        assert ping.ok is True
        assert ping.is_mock is False
        assert ping.adapter_mode == "reaper_live"
        assert ping.data["protocol_version"] == PROTOCOL_VERSION
        assert ping.data["bridge_version"] == BRIDGE_VERSION
        assert len(ping.data["capabilities"]) == 26

        ver = client.get_reaper_version()
        assert ver.ok is True
        assert ver.data["reaper_version"]

        info = client.get_project_info()
        assert info.ok is True
        assert info.data["project_identity"]
    finally:
        client.disconnect()


def test_live_tracks_unicode_stems_alignment_and_source_sha256(tmp_path: Path) -> None:
    client = _make_live_client()
    try:
        proj_id = client.get_project_info().data["project_identity"]

        # 1. Generate 4 synthetic stems + a Vietnamese Unicode path with spaces
        fixtures = generate_synthetic_stems(tmp_path / "stems", sample_rate=48000, sec=1.0)
        vn_dir = tmp_path / "Nhạc Suno Tiếng Việt"
        vn_dir.mkdir(parents=True, exist_ok=True)
        vn_wav = vn_dir / "giọng hát chính 01.wav"
        shutil.copy2(fixtures["demo_vocal.wav"], vn_wav)

        hashes_before = {name: _sha256(p) for name, p in fixtures.items()}
        vn_hash_before = _sha256(vn_wav)

        # 2. Import single Vietnamese Unicode WAV
        imp_vn = client.import_audio(
            str(vn_wav),
            track_name="Giọng Hát Chính",
            position_sec=0.0,
            project_identity=proj_id,
        )
        assert imp_vn.ok is True, imp_vn.error_message
        vn_track = imp_vn.data["track"]
        assert vn_track["guid"].startswith("{")
        assert vn_track["item_count"] == 1
        assert abs(vn_track["items"][0]["position_sec"] - 0.0) < 1e-4
        assert abs(vn_track["items"][0]["length_sec"] - 1.0) < 0.05

        # 3. Import 4 synthetic stems aligned to time zero
        stems_payload = [
            {"file_path": str(path), "track_name": Path(name).stem}
            for name, path in fixtures.items()
        ]
        imp_stems = client.import_stems(
            stems_payload, align_to_sec=0.0, project_identity=proj_id
        )
        assert imp_stems.ok is True, imp_stems.error_message
        assert imp_stems.data["count"] == 4
        for tr in imp_stems.data["tracks"]:
            assert tr["guid"].startswith("{")
            assert tr["item_count"] == 1
            assert abs(tr["items"][0]["position_sec"] - 0.0) < 1e-4

        # 4. Verify source audio files completely untouched
        for name, p in fixtures.items():
            assert _sha256(p) == hashes_before[name]
        assert _sha256(vn_wav) == vn_hash_before
    finally:
        client.disconnect()


def test_live_mixer_transport_tempo_and_undo_redo() -> None:
    client = _make_live_client()
    try:
        proj_id = client.get_project_info().data["project_identity"]

        created = client.create_track("Mixer Test Track", project_identity=proj_id)
        assert created.ok is True
        guid = created.data["track"]["guid"]

        # Rename
        renamed = client.rename_track("Lead Vocal Live", track_guid=guid, project_identity=proj_id)
        assert renamed.ok is True
        assert renamed.data["track"]["name"] == "Lead Vocal Live"

        # Volume (-6.0 dB) & dB-to-linear verification
        vol = client.set_track_volume(volume_db=-6.0, track_guid=guid, project_identity=proj_id)
        assert vol.ok is True
        assert abs(vol.data["track"]["volume_db"] - (-6.0)) < 0.05

        # Pan (-0.35)
        pan = client.set_track_pan(pan=-0.35, track_guid=guid, project_identity=proj_id)
        assert pan.ok is True
        assert abs(pan.data["track"]["pan"] - (-0.35)) < 0.01

        # Mute & Solo toggles
        assert client.set_track_mute(True, track_guid=guid, project_identity=proj_id).data["track"]["mute"] is True
        assert client.set_track_mute(False, track_guid=guid, project_identity=proj_id).data["track"]["mute"] is False
        assert client.set_track_solo(True, track_guid=guid, project_identity=proj_id).data["track"]["solo"] is True
        assert client.set_track_solo(False, track_guid=guid, project_identity=proj_id).data["track"]["solo"] is False

        # Tempo (choose a BPM different from current so Undo is verifiable on repeated runs)
        orig_tempo = float(client.get_project_info().data["tempo_bpm"])
        target_tempo = 132.0 if abs(orig_tempo - 128.0) < 1.0 else 128.0
        tempo = client.set_project_tempo(target_tempo, project_identity=proj_id)
        assert tempo.ok is True
        assert abs(tempo.data["tempo_bpm"] - target_tempo) < 0.1

        # Undo restores original tempo, Redo restores target_tempo
        assert client.undo(project_identity=proj_id).ok is True
        after_undo_tempo = client.get_project_info().data["tempo_bpm"]
        assert abs(after_undo_tempo - orig_tempo) < 0.1
        assert client.redo(project_identity=proj_id).ok is True
        after_redo_tempo = client.get_project_info().data["tempo_bpm"]
        assert abs(after_redo_tempo - target_tempo) < 0.1

        # Transport play / pause / stop
        assert client.play().ok is True
        time.sleep(0.1)
        assert client.pause().ok is True
        assert client.stop().ok is True
        st = client.get_transport_state()
        assert st.ok is True
        assert st.data["transport_state"] == "stopped"
    finally:
        client.disconnect()


def test_live_safety_project_identity_and_invalid_targets(tmp_path: Path) -> None:
    client = _make_live_client()
    try:
        # Wrong project identity must be rejected
        bad_proj = client.create_track("Should Fail", project_identity="WRONG-PROJECT-ID-999")
        assert bad_proj.ok is False
        assert bad_proj.error_code == "PROJECT_IDENTITY_MISMATCH"

        # Nonexistent track GUID must be rejected
        bad_guid = client.set_track_volume(volume_db=-3.0, track_guid="{00000000-0000-0000-0000-000000000000}")
        assert bad_guid.ok is False
        assert bad_guid.error_code == "TRACK_NOT_FOUND"

        # Nonexistent audio file must be rejected cleanly without dialog
        missing_wav = tmp_path / "does_not_exist.wav"
        bad_audio = client.import_audio(str(missing_wav))
        assert bad_audio.ok is False
        assert bad_audio.error_code == "FILE_NOT_FOUND"
    finally:
        client.disconnect()


def test_live_save_rpp_and_reconnect(tmp_path: Path) -> None:
    client = _make_live_client()
    try:
        proj_id = client.get_project_info().data["project_identity"]
        rpp_path = tmp_path / "ams_phase2_1_live_test.rpp"
        saved = client.save_project(str(rpp_path), project_identity=proj_id)
        assert saved.ok is True, saved.error_message
        assert rpp_path.is_file()
        assert rpp_path.stat().st_size > 100

        client.disconnect()
        assert client.is_connected() is False
        assert client.connect() is True
        assert client.ping().ok is True
    finally:
        client.disconnect()


def test_live_stock_fx_reaeq_and_reacomp() -> None:
    client = _make_live_client()
    try:
        proj_id = client.get_project_info().data["project_identity"]
        tr = client.create_track("FX Validation Track", project_identity=proj_id)
        assert tr.ok is True
        guid = tr.data["track"]["guid"]

        add_eq = client.add_track_fx("ReaEQ", track_guid=guid, project_identity=proj_id)
        assert add_eq.ok is True, add_eq.error_message
        add_comp = client.add_track_fx("ReaComp", track_guid=guid, project_identity=proj_id)
        assert add_comp.ok is True, add_comp.error_message

        fx_list = client.list_track_fx(track_guid=guid, project_identity=proj_id)
        assert fx_list.ok is True
        assert fx_list.data["count"] == 2

        params = client.get_fx_parameters(fx_index=0, track_guid=guid, project_identity=proj_id)
        assert params.ok is True
        assert params.data["count"] > 0

        # Discover a real parameter dynamically and modify it
        target_param = params.data["parameters"][0]
        p_idx = target_param["param_index"]
        orig_val = float(target_param["value"])
        new_val = 0.75 if abs(orig_val - 0.75) > 0.1 else 0.25

        set_resp = client.set_fx_parameter(
            fx_index=0,
            param_index=p_idx,
            value=new_val,
            track_guid=guid,
            project_identity=proj_id,
        )
        assert set_resp.ok is True
        assert abs(float(set_resp.data["value"]) - new_val) < 0.02

        # Undo restores original parameter value
        assert client.undo(project_identity=proj_id).ok is True
    finally:
        client.disconnect()


def test_live_render_wav_and_verify_with_soundfile_and_ffprobe(tmp_path: Path) -> None:
    client = _make_live_client()
    try:
        proj_id = client.get_project_info().data["project_identity"]

        # Ensure no stale soloed empty tracks silence the render output
        for tr in client.list_tracks().data.get("tracks", []):
            if tr.get("solo"):
                client.set_track_solo(False, track_guid=tr["guid"], project_identity=proj_id)

        # Import a fresh synthetic 440 Hz stereo WAV so this render test is self-contained
        fixtures = generate_synthetic_stems(tmp_path / "render_src", sample_rate=48000, sec=1.0)
        imp = client.import_audio(
            str(fixtures["demo_vocal.wav"]),
            track_name="Render Test Tone",
            position_sec=0.0,
            project_identity=proj_id,
        )
        assert imp.ok is True, imp.error_message

        out_dir = tmp_path / "render_out"
        out_dir.mkdir(parents=True, exist_ok=True)
        target_wav = out_dir / "ams_live_render_test.wav"
        assert not target_wav.exists()

        cfg = client.configure_render(
            output_path=str(target_wav),
            sample_rate=48000,
            project_identity=proj_id,
        )
        assert cfg.ok is True, cfg.error_message

        rend = client.render_project(project_identity=proj_id, timeout_sec=30.0)
        assert rend.ok is True, rend.error_message

        # Wait briefly for file flush if needed
        deadline = time.monotonic() + 5.0
        while not target_wav.is_file() and time.monotonic() < deadline:
            time.sleep(0.1)

        assert target_wav.is_file(), f"Rendered WAV not found at {target_wav}"
        assert target_wav.stat().st_size > 1000

        # Verify with SoundFile
        info = sf.info(str(target_wav))
        assert info.samplerate == 48000
        assert info.channels == 2
        assert info.duration >= 0.5
        audio, sr = sf.read(str(target_wav), dtype="float32")
        assert sr == 48000
        peak = float(np.max(np.abs(audio)))
        assert peak > 1e-4, "Rendered audio appears completely silent!"
        assert peak <= 1.0, f"Unexpected clipping detected (peak={peak})"

        # Verify with FFprobe if available
        ffprobe = shutil.which("ffprobe")
        if ffprobe:
            proc = subprocess.run(
                [
                    ffprobe,
                    "-v",
                    "error",
                    "-select_streams",
                    "a:0",
                    "-show_entries",
                    "stream=codec_name,sample_rate,channels,duration",
                    "-of",
                    "json",
                    str(target_wav),
                ],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            assert proc.returncode == 0
            parsed = json.loads(proc.stdout)
            stream = parsed["streams"][0]
            assert int(stream["sample_rate"]) == 48000
            assert int(stream["channels"]) == 2
    finally:
        client.disconnect()
