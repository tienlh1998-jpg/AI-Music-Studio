# Development Roadmap — AI Music Studio

| Phase | Scope | Status |
|---|---|---|
| **Phase 0** | Environment inspection, ReaScript API research, dependency/license audit, architecture & ADRs | **Completed** |
| **Phase 1** | Repository init, venv, PySide6 dark UI, 12-module nav, VI/EN localization, Project Manager, SQLite, logging, background jobs, REAPER Bridge protocol + Mock adapter, tests & reports | **Completed** |
| **Phase 2** | Real REAPER Bridge MVP (persistent Lua ReaScript using `reaper.defer`, atomic JSON file IPC, handshake, tracks, audio import, volume/pan, save, Undo blocks, real REAPER integration testing) | **Next (Awaiting Review)** |
| **Phase 3** | Audio Analyzer (decoding, waveform, spectrum, LUFS, True Peak, clipping, stereo correlation, BPM/key estimation with uncertainty, playback, reports) | Planned |
| **Phase 4** | AI Stem Separation (Model Manager with SHA-256 & license checks, Demucs / RoFormer adapters, CPU/GPU inference, sample alignment validation, REAPER stem import) | Planned |
| **Phase 5** | Audio Restoration (non-destructive DSP baseline, optional AI restoration models, previews, A/B comparison) | Planned |
| **Phase 6** | AI Mixing Assistant (per-track analysis, inspectable mixing action plans, dynamic REAPER stock FX discovery, preview/approve/apply/verify/undo) | Planned |
| **Phase 7** | AI Mastering (reference-track Matchering adapter, custom DSP chain, configurable genre profiles & LUFS/True-Peak targets, loudness-matched A/B, export verification) | Planned |
| **Phase 8** | AI Audio Engineer & MCP (provider-independent LLM abstraction, optional Ollama/cloud, structured tool calling, Vietnamese assistant, MCP server, approval gates) | Planned |
| **Phase 9** | Production Release (integration & audio regression tests, performance tuning, Windows installer, full license audit, release build) | Planned |
