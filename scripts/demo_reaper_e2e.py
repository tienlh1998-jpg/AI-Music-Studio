"""End-to-end Phase 2 REAPER Bridge demo using synthetic WAV fixtures.

NOTE: The generated WAV files (demo_vocal.wav, demo_drums.wav, demo_bass.wav,
demo_other.wav) are synthetic test signals, NOT AI-separated stems.

Usage:
  Live REAPER (requires REAPER running with ams_bridge.lua):
    python scripts/demo_reaper_e2e.py --ipc-dir <path>
  Mock dry-run (clearly labeled as mock):
    python scripts/demo_reaper_e2e.py --mock
"""

from __future__ import annotations

import argparse
import hashlib
import tempfile
import time
from pathlib import Path

import numpy as np
import soundfile as sf

from reaper_bridge.transport.base import ReaperBridgeClient
from reaper_bridge.transport.file_ipc import FileIPCReaperBridgeClient
from reaper_bridge.transport.mock_adapter import MockReaperBridgeClient


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate_synthetic_stems(out_dir: Path, sample_rate: int = 48000, sec: float = 1.0) -> dict[str, Path]:
    """Generate 4 distinct synthetic sine/impulse WAV fixtures."""
    out_dir.mkdir(parents=True, exist_ok=True)
    t = np.linspace(0.0, sec, int(sample_rate * sec), endpoint=False, dtype=np.float32)
    specs = {
        "demo_vocal.wav": 0.25 * np.sin(2.0 * np.pi * 440.0 * t),
        "demo_drums.wav": 0.30 * np.sin(2.0 * np.pi * 110.0 * t),
        "demo_bass.wav": 0.25 * np.sin(2.0 * np.pi * 82.4 * t),
        "demo_other.wav": 0.20 * np.sin(2.0 * np.pi * 659.25 * t),
    }
    paths: dict[str, Path] = {}
    for fname, mono in specs.items():
        stereo = np.column_stack([mono, mono * 0.9])
        fpath = out_dir / fname
        sf.write(str(fpath), stereo, sample_rate, subtype="PCM_24")
        paths[fname] = fpath
    return paths


def run_demo(client: ReaperBridgeClient, work_dir: Path) -> int:
    print(f"=== AI Music Studio Phase 2 E2E Demo ({client.adapter_name}) ===")
    if client.is_mock:
        print("WARNING: Running against MOCK adapter — NOT a real REAPER instance.")

    fixtures = generate_synthetic_stems(work_dir / "fixtures")
    hashes_before = {name: _sha256(p) for name, p in fixtures.items()}

    if not client.connect():
        print("ERROR: Failed to connect to REAPER Bridge.")
        return 1

    ver = client.get_reaper_version()
    assert ver.ok, f"get_reaper_version failed: {ver.error_message}"
    print(f"Connected REAPER version: {ver.data.get('reaper_version')}")

    info = client.get_project_info()
    assert info.ok, f"get_project_info failed: {info.error_message}"
    proj_id = info.data.get("project_identity")

    # Import 4 synthetic stems aligned to 0.0s
    stems_payload = [
        {"file_path": str(path), "track_name": Path(name).stem}
        for name, path in fixtures.items()
    ]
    imp = client.import_stems(stems_payload, align_to_sec=0.0, project_identity=proj_id)
    assert imp.ok, f"import_stems failed: {imp.error_message}"
    tracks = imp.data["tracks"]
    assert len(tracks) == 4
    first_guid = tracks[0]["guid"]

    # Rename, volume, pan, mute, solo
    assert client.rename_track("Lead Vocal (Demo)", track_guid=first_guid, project_identity=proj_id).ok
    assert client.set_track_volume(volume_db=-3.0, track_guid=first_guid, project_identity=proj_id).ok
    assert client.set_track_pan(pan=-0.25, track_guid=first_guid, project_identity=proj_id).ok
    assert client.set_track_mute(True, track_guid=first_guid, project_identity=proj_id).ok
    assert client.set_track_mute(False, track_guid=first_guid, project_identity=proj_id).ok
    assert client.set_track_solo(True, track_guid=first_guid, project_identity=proj_id).ok
    assert client.set_track_solo(False, track_guid=first_guid, project_identity=proj_id).ok

    # Transport play & stop
    assert client.play().ok
    time.sleep(0.1)
    assert client.stop().ok

    # Undo & Redo
    assert client.undo(project_identity=proj_id).ok
    assert client.redo(project_identity=proj_id).ok

    # Save dedicated test RPP
    rpp_path = work_dir / "ams_phase2_demo.rpp"
    assert client.save_project(str(rpp_path), project_identity=proj_id).ok

    # Verify source audio SHA-256 hashes unchanged
    for name, path in fixtures.items():
        assert _sha256(path) == hashes_before[name], f"Source hash mutated for {name}!"

    # Disconnect and reconnect
    client.disconnect()
    assert client.connect(), "Failed to reconnect!"
    client.disconnect()

    print("E2E Demo completed successfully. All source SHA-256 hashes preserved.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="AI Music Studio Phase 2 E2E REAPER Demo")
    parser.add_argument("--mock", action="store_true", help="Run against Mock adapter (dry-run)")
    parser.add_argument("--ipc-dir", type=Path, default=Path.cwd() / "ipc_runtime")
    args = parser.parse_args()

    client: ReaperBridgeClient = (
        MockReaperBridgeClient()
        if args.mock
        else FileIPCReaperBridgeClient(ipc_root=args.ipc_dir)
    )
    with tempfile.TemporaryDirectory(prefix="ams_e2e_") as tmp:
        return run_demo(client, Path(tmp))


if __name__ == "__main__":
    raise SystemExit(main())
