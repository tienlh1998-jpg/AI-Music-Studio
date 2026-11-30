# Changelog

All notable changes to **AI Music Studio** are documented in this file.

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
