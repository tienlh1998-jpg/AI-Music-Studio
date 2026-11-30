# AGENTS.md — Contributor & AI Agent Engineering Guidelines

## Core Principles

1. **Do NOT build a DAW from scratch** and **never modify, crack, redistribute, or reverse-engineer REAPER binaries**. Integrate only through official documented ReaScript APIs.
2. **Non-destructive audio processing:** Never overwrite or mutate original user audio files. Copy or reference originals safely, verify SHA-256 hashes, and generate unique destination paths on collisions.
3. **Offline-first & Explicit Consent:** Core audio processing must work locally without paid cloud APIs. `allow_cloud_ai` defaults to `False`.
4. **Honesty & Zero Fake UI:** Never implement fake working buttons or fabricated audio metrics. Unavailable features must be explicitly labeled as planned or unavailable.
5. **No Arbitrary Execution:** Never expose arbitrary shell execution or arbitrary Lua `loadstring`/code execution through the REAPER Bridge or AI agent. Use strict command allowlists and parameter bounds.
6. **Test Separation:** Clearly separate mocked tests (`MockReaperBridgeClient`) from live REAPER integration tests (`@pytest.mark.reaper_live`). Never report real REAPER integration as passing without testing against an actual REAPER instance.

## Repository Layout

- `app/`: PySide6 desktop UI (`ui/`, `views/`, `widgets/`, `themes/`, `localization/`).
- `core/`: Configuration, SQLite persistence, project management, background jobs, logging, system capabilities.
- `audio_engine/`: Analysis, DSP, restoration, mixing, mastering, export (Phases 3–7).
- `ai_engine/`: Separation adapters, model manager, inference, LLM providers, agent (Phases 4 & 8).
- `reaper_bridge/`: Versioned JSON protocol, transport adapters, Lua ReaScript bridge (Phase 2).
- `mcp_server/`: Optional MCP server (Phase 8).
- `tests/`: `unit/`, `integration/`, `audio/`.
- `docs/` & `reports/`: Architecture, ADRs, user guides, and phase reports.

## Verification Commands

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m app.main --smoke-test
```
