# REAPER Live Integration Test Report

- **Date:** 2026-11-30
- **Live Acceptance Status:** **PASSED (7 / 7 Live Tests Passed)**
- **Actual REAPER Version Detected:** `7.86/x64` (`Win64`)
- **Executable Path:** `C:\Users\tienl\AppData\Local\REAPER\reaper.exe` (Portable)
- **Resource Directory:** `C:\Users\tienl\AppData\Local\REAPER`
- **Bridge Version / Protocol:** `v0.2.0` / `v1.0.0` (`adapter_mode = "reaper_live"`, `is_mock = false`)

## Live Test Execution (`$env:AMS_RUN_REAPER_LIVE="1"; .\.venv\Scripts\python.exe -m pytest -m reaper_live -v`)

| Test Case | Scope Verified Against Real REAPER 7.86 | Result |
|---|---|---|
| `test_live_handshake_heartbeat_and_version` | Live heartbeat (`age < 5s`), `ping`, `reaper_version == "7.86/x64"`, `protocol_version == "1.0.0"`, 26 capabilities | **PASSED** |
| `test_live_tracks_unicode_stems_alignment_and_source_sha256` | Vietnamese Unicode path with spaces (`Nhạc Suno Tiếng Việt\giọng hát chính 01.wav`), 4 synthetic stems aligned to `0.0s`, real GUIDs, item count & duration, source SHA-256 unchanged | **PASSED** |
| `test_live_mixer_transport_tempo_and_undo_redo` | Track rename, `-6.0 dB` volume (dB↔linear verified), `-0.35` pan, mute/solo toggles, tempo change, real Undo/Redo state restoration, play/pause/stop | **PASSED** |
| `test_live_safety_project_identity_and_invalid_targets` | Rejects `PROJECT_IDENTITY_MISMATCH`, `TRACK_NOT_FOUND` (bad GUID), and `FILE_NOT_FOUND` (missing WAV) without dialogs | **PASSED** |
| `test_live_save_rpp_and_reconnect` | Saves real `.rpp` file (>100 bytes verified on disk), disconnects, reconnects, and re-pings | **PASSED** |
| `test_live_stock_fx_reaeq_and_reacomp` | Adds `ReaEQ` & `ReaComp`, lists FX, dynamically discovers parameter index/range, sets parameter value, verifies change, undoes | **PASSED** |
| `test_live_render_wav_and_verify_with_soundfile_and_ffprobe` | Configures 48 kHz Stereo WAV render, runs Action `42230`, verifies non-zero file, 48000 Hz, 2ch, duration >= 0.5s, non-silent, no clipping (`peak <= 1.0`) via SoundFile & FFprobe | **PASSED** |
