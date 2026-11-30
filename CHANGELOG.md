# Changelog

All notable changes to **AI Music Studio** are documented in this file.

## [0.2.0] - 2026-11-30 (Phase 2.1 — Live REAPER 7.86 Integration COMPLETE)

### Fixed & Verified Live
- Installed official signed **REAPER 7.86/x64** (`Cockos Incorporated`, Authenticode `Valid`) with user approval.
- Replaced `InsertMedia` with deterministic `PCM_Source_CreateFromFile` + `AddMediaItemToTrack` for multi-track & Vietnamese Unicode stem imports.
- Added `ExtState` single-instance guard in `ams_bridge.lua` (`main_loop` & `on_exit`) to prevent duplicate bridge races.
- Switched `render_project` to auto-close Action `42230` and verified rendered 48 kHz stereo WAV on disk with SoundFile & FFprobe.
- Added `docs/adr/ADR-003-cpu-first-ai-engine.md` (CPU-first, GPU-optional, offline-first AI strategy).
- **All 26 automated tests pass** (`19` unit/mock/UI + `7` live REAPER 7.86 integration tests, `0` failed, `0` skipped, `0` warnings).

## [0.2.0-dev] - 2026-11-30 (Phase 2 — PARTIAL / BLOCKED on Live REAPER)

### Added
- **Editable Packaging Fix:** Configured PEP 517/518 `setuptools` + `wheel` build system, verified `pip install -e .` and `pip check` (`No broken requirements found`).
- **Real Local Atomic File-IPC Bridge (`reaper_bridge/transport/`):** `FileIPCReaperBridgeClient`, `BridgeIPCSession` (`requests/`, `processing/`, `responses/`, `quarantine/`, `state/`, `logs/`), `HeartbeatMonitor`, `UNKNOWN_EXECUTION_STATE` handling for uncertain mutating timeouts, Windows file-lock retries, path traversal & size-cap enforcement.
- **Persistent Lua ReaScript Bridge (`reaper_bridge/lua/`):** `ams_bridge.lua`, `ams_dispatcher.lua`, `ams_commands.lua`, `ams_state.lua`, `ams_json.lua` implementing Groups A–E + FX/Render foundation via `reaper.defer()`, `reaper.atexit()`, stable track GUIDs, and `pcall`-safe Undo blocks.
- **REAPER Detector & Safe Bridge Installer (`reaper_bridge/installer/`):** Detects executable, version, architecture, portable installs, and running PIDs; approval-gated installer with preview, SHA-256 verification, backups, and owned-file-only uninstall.
- **ProjectManager & Desktop UI Integration:** Linked `.rpp` path and `track_guid_map` persistence (SQLite schema v2 auto-migration), upgraded REAPER Bridge view with Live/Mock selector (never silently falls back to Mock), and synthetic 4-stem E2E demo (`scripts/demo_reaper_e2e.py`).
- **Tests:** Expanded suite to 20 tests (**19 passed, 1 live REAPER test skipped/blocked**).

## [0.1.0] - 2026-11-30 (Phase 0 & Phase 1)

### Added
- **Phase 0:** Environment audit, dependency & license evaluation, REAPER ReaScript API research, IPC architecture design, project manifest schema, and ADRs (`ADR-001`, `ADR-002`).
- **Phase 1 Application Foundation:**
  - PySide6 dark-themed desktop application with 12-module navigation sidebar and live Vietnamese/English (`vi`/`en`) switching.
  - Non-destructive `ProjectManager` with versioned `project.json` manifests, SQLite persistence (`studio.db`), real audio metadata probing (`soundfile` + `ffprobe`), SHA-256 verification, and timestamped backups.
  - Structured logging (`studio.log` + `studio.jsonl` + live UI ring buffer).
  - Bounded `JobManager` with progress reporting, cancellation tokens, retries, and SQLite crash recovery.
  - Real hardware and tool capability detection (`core/system/capabilities.py`).
  - Versioned REAPER Bridge JSON protocol (`v1.0.0`), 26-command allowlist, parameter bounds validation, and clearly labeled `MockReaperBridgeClient`.
  - Automated unit, audio, mock integration, and UI startup test suite (`12 passed`) plus `--smoke-test` entrypoint.
