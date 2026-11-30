# Phase 2.1 Report — Live REAPER Integration & Stabilization

- **Overall Status:** **COMPLETE** (All Mandatory Gates A–E + Optional Gates F & G **PASSED**)
- **Verified REAPER Version:** `7.86/x64` (`Win64`, official installer `reaper786_x64-install.exe`, Authenticode `Valid` — `Cockos Incorporated`, SHA-256 `02AF50CC5C5417B92EFDE1E8FBDB4F37564E8545C3DA409782ECBE7C0E90DF76`)
- **Installed Location:** `C:\Users\tienl\AppData\Local\REAPER\reaper.exe` (Portable mode, resource dir `C:\Users\tienl\AppData\Local\REAPER`)

## 1. Acceptance Gates Verification

| Gate | Description | Status | Measured Evidence |
|---|---|---|---|
| **GATE A** | Regression tests, editable install, `pip check`, GUI startup | **PASSED** | `26 passed in 31.28s`, `No broken requirements found`, `--smoke-test` exit code `0`. |
| **GATE B** | Real REAPER 7.86 detected, Lua Bridge installed with approval, live handshake & heartbeat | **PASSED** | `LIVE_CONNECT: True`, `reaper_version: "7.86/x64"`, `HeartbeatStatus(alive=True, age_sec=1.05)`, 26 capabilities discovered. |
| **GATE C** | Real track creation, Vietnamese/Unicode & 4-stem import aligned at `0.0s`, mixer, transport, Undo/Redo, `.rpp` save | **PASSED** | All verified in `tests/integration/test_reaper_live.py` against live REAPER 7.86. |
| **GATE D** | Source SHA-256 unchanged, project identity & bad GUID rejection, single-instance guard, failure recovery | **PASSED** | `PROJECT_IDENTITY_MISMATCH`, `TRACK_NOT_FOUND`, `FILE_NOT_FOUND`, `UNKNOWN_EXECUTION_STATE`, SHA-256 preservation verified. |
| **GATE E** | CPU-first ADR-003, updated docs & live evidence reports | **PASSED** | `docs/adr/ADR-003-cpu-first-ai-engine.md` and all Phase 2.1 reports written. |
| **OPTIONAL GATE F** | Stock FX (`ReaEQ` & `ReaComp`) live add, list, dynamic param discovery, set, Undo | **PASSED** | See `reports/FX_VALIDATION_REPORT.md`. |
| **OPTIONAL GATE G** | Real 48 kHz Stereo WAV render via Action `42230`, verified on disk with SoundFile & FFprobe | **PASSED** | See `reports/RENDER_VALIDATION_REPORT.md`. |

## 2. Live Defects Caught & Fixed During Phase 2.1
1. **Multi-Track Stem Import Reliability (`ams_commands.lua`):** Live testing caught that `reaper.InsertMedia(file_path, 0)` depended on REAPER's "last touched track" state, causing multi-stem imports to land on track 0 instead of newly created tracks. Replaced with deterministic official API calls (`reaper.PCM_Source_CreateFromFile` + `reaper.AddMediaItemToTrack` + `reaper.AddTakeToMediaItem` + `reaper.SetMediaItemTake_Source` + `reaper.GetMediaSourceLength`), verified across 4 stems + Vietnamese Unicode path (`Nhạc Suno Tiếng Việt\giọng hát chính 01.wav`).
2. **Stable Project Identity Across Save (`ams_state.lua`):** Updated `get_project_identity()` to use REAPER's stable `ReaProject` handle (`tostring(proj)`), preventing false mismatches when an unsaved project tab is saved mid-session.
3. **Single-Instance Lua Bridge Guard (`ams_bridge.lua`):** Live testing caught that launching `ams_bridge.lua` twice in REAPER could leave an older instance racing on `requests/`. Added a `reaper.SetExtState` / `reaper.GetExtState` active-instance guard in both `main_loop()` and `on_exit()` so older instances exit cleanly without deleting the newer instance's `heartbeat.json`.
4. **Auto-Close Render Action (`ams_commands.lua`):** Switched `render_project` from Action `41824` to Action `42230` (`File: Render project, using the most recent render settings, auto-close render dialog`) and configured `RENDER_FILE`, `RENDER_PATTERN`, `RENDER_BOUNDSFLAG=1`, `RENDER_CHANNELS=2`, `RENDER_SRATE` so rendering completes non-interactively and outputs a verified WAV.

## 3. CPU-First Architecture Documentation
- Created `docs/adr/ADR-003-cpu-first-ai-engine.md` establishing the CPU-first, GPU-optional, offline-first strategy for Phases 3–8 without installing any AI models during Phase 2.1.

## 4. Test Results Summary
- **Complete Suite (`AMS_RUN_REAPER_LIVE=1 pytest -v`):** **26 passed, 0 failed, 0 skipped, 0 warnings** (`31.28s`) — consisting of 19 unit/mock/UI tests + **7 live REAPER 7.86 integration tests**.
- **Dependency Check (`pip check`):** `No broken requirements found.`
- **App Startup (`--smoke-test`):** `SMOKE_EXIT_CODE=0`.

## 5. Known Issues & Remaining Blockers
- **Remaining Blockers:** None for Phase 2. All mandatory Gates A–E and optional Gates F–G passed.
- **Known Operational Note:** Native REAPER (without SWS) requires running `ams_bridge.lua` via REAPER's Action List once per REAPER session (or via startup action if configured by user).

## 6. Recommended Next Phase
- **Phase 2 is now COMPLETE.** Ready for Project Owner sign-off to proceed to **Phase 3: Audio Analyzer** (CPU-first DSP analysis: waveform, spectrum, integrated LUFS, True Peak, clipping, stereo correlation, uncertainty-aware BPM/key estimation, and playback).
