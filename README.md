# AI Music Studio

**Subtitle:** Intelligent Audio Post-Production Workstation *(Trạm Hậu Kỳ Âm Thanh Thông Minh)*

AI Music Studio is an offline-first, modular Windows desktop workstation for post-production of AI-generated music (such as Suno AI and Udio), integrating an independently installed **REAPER** DAW with a local Python audio and AI processing engine.

> **Current Status:** Phase 0, Phase 1, and **Phase 2 / 2.1 (Real REAPER 7.86/x64 Bridge Integration)** are **COMPLETE** (`26/26` tests passing, including 7 live REAPER tests covering handshake, Vietnamese Unicode & 4-stem import, mixer, transport, Undo/Redo, `.rpp` save, Stock FX ReaEQ/ReaComp, and verified 48 kHz WAV render). Ready for Phase 3 (Audio Analyzer).

## Key Capabilities Implemented (Phase 1)

- **PySide6 Desktop Application:** Professional dark theme, 12-module navigation sidebar, live Vietnamese/English (`vi`/`en`) localization, and real-time hardware/tool detection.
- **Non-Destructive Project Manager:** Create/open projects with versioned `project.json` manifests, structured subdirectories (`sources/`, `stems/`, `working/`, `exports/`, `backups/`, `reports/`), real audio metadata probing (`soundfile` + `ffprobe` fallback), SHA-256 checksum verification, source-file preservation (never overwrites originals), and timestamped backups.
- **SQLite Persistence & Structured Logging:** WAL-mode SQLite (`studio.db`) for projects, audio assets, processing history, and jobs; rotating text + JSONL logs (`studio.jsonl`) plus live UI log viewer.
- **Bounded Background Job Framework:** `ThreadPoolExecutor`-backed jobs with live progress, cancellation tokens, retries, and automatic crash recovery (`running` → `interrupted`).
- **REAPER Bridge Protocol & Mock Adapter:** Versioned JSON command envelope (`v1.0.0`), 26-command allowlist, parameter bounds validation, expiration, duplicate `request_id` protection, and a clearly-labeled **Mock REAPER Bridge** adapter with Undo/Redo support.

## Quick Start (Windows 10/11 x64)

```powershell
cd d:\AI-Music-Studio
.\.venv\Scripts\python.exe -m app.main
```

Or use the helper script:

```powershell
.\scripts\launch.ps1
```

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [REAPER Bridge Protocol](docs/REAPER_BRIDGE.md)
- [Project Format](docs/PROJECT_FORMAT.md)
- [AI Engine Design](docs/AI_ENGINE.md)
- [Security & Safety](docs/SECURITY.md)
- [Installation Guide](docs/INSTALLATION.md)
- [Hướng dẫn sử dụng (Tiếng Việt)](docs/USER_GUIDE_VI.md)
- [Phase 0 Report](reports/PHASE_0_REPORT.md) | [Phase 1 Report](reports/PHASE_1_REPORT.md) | [Test Report](reports/TEST_REPORT.md)
