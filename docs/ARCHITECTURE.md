# Architecture — AI Music Studio

## 1. System Overview

AI Music Studio is structured into six loosely coupled layers so that the desktop UI, core persistence, local audio DSP, AI inference, REAPER integration, and optional AI agent can evolve and be tested independently.

```
+-----------------------------------------------------------------------+
|                       Desktop UI Layer (PySide6)                      |
|  MainWindow | 12 Views | Dark Theme | VI/EN i18n | Qt Signal Bridge   |
+-----------------------------------+-----------------------------------+
                                    |
+-----------------------------------v-----------------------------------+
|                             Core Layer                                |
|  SettingsManager | ProjectManager | StudioDatabase (SQLite WAL)       |
|  JobManager (ThreadPool + Recovery) | Structured Logger | SystemCaps  |
+-------------+------------------------+-------------------------+------+
              |                        |                         |
+-------------v--------+   +-----------v-----------+   +---------v------+
|   Audio Engine       |   |      AI Engine        |   | REAPER Bridge  |
|  (Phases 3, 5, 7)    |   |    (Phases 4, 8)      |   | Protocol v1.0  |
|  Analysis / DSP /    |   | Separation Adapters / |   | Mock (Phase 1) |
|  Restoration /       |   | Model Manager /       |   | File-IPC Lua   |
|  Mastering / Export  |   | LLM Agent + MCP       |   | (Phase 2)      |
+----------------------+   +-----------------------+   +----------------+
```

## 2. Key Architectural Decisions

- **ADR-001 ([ADR-001-ipc-protocol.md](adr/ADR-001-ipc-protocol.md)):** Atomic JSON file-based local IPC for the Phase 2 REAPER Bridge MVP (no open network ports, zero binary dependencies inside REAPER's Lua runtime, audio stays on disk as file paths).
- **ADR-002 ([ADR-002-python-runtime-and-ui.md](adr/ADR-002-python-runtime-and-ui.md)):** Python 3.12.10 + PySide6 6.12.0 + Pydantic v2 + SQLite WAL for the Phase 1 Windows x64 foundation.

## 3. Non-Destructive Data Flow

1. User imports a source audio file (e.g., Suno WAV/MP3/FLAC).
2. `ProjectManager` validates extension & probes real audio metadata (`soundfile` / `ffprobe`).
3. Source file is copied to `<project>/sources/` using a unique non-colliding filename; SHA-256 checksum is verified against the original. Original file is never modified.
4. Metadata is persisted in SQLite (`audio_assets`, `processing_history`) and atomically written to `project.json`.
5. All future DSP/AI steps write new derived files into `stems/`, `working/`, or `exports/`.

## 4. Threading & Crash Recovery

- The Qt main thread handles rendering and user interaction exclusively.
- Long-running tasks execute in `JobManager`'s bounded `ThreadPoolExecutor` (`max_concurrent_jobs` 1–8, default 2) with `CancellationToken` checks.
- Worker callbacks emit Qt signals (`AppSignals`) so UI updates are thread-safe.
- On startup, `StudioDatabase.recover_interrupted_jobs()` marks any stale `running`/`queued` rows from a prior crash as `interrupted`, allowing safe user retry.
