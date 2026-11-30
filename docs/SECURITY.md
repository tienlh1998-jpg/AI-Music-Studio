# Security & Safety Architecture

1. **Non-Destructive Audio Handling:** Source files are never overwritten or modified in place. Imported files are copied to `sources/` with unique collision-safe filenames and verified via SHA-256.
2. **Offline-First & Data Privacy:** `allow_cloud_ai` is `False` by default. No audio files are uploaded to external services without explicit user consent.
3. **No Hardcoded Secrets:** API keys are never committed to the repository (`.env`, `*api_key*`, `secrets/` are gitignored).
4. **No Arbitrary Code Execution:** The REAPER Bridge enforces a strict 26-command allowlist, schema validation, parameter bounds, command expiration, and duplicate `request_id` rejection.
5. **Local-Only IPC:** Phase 2 file-based IPC operates strictly in a local user directory with atomic `.tmp` → rename writes.
6. **Crash Recovery:** SQLite runs in WAL mode with foreign keys enabled; interrupted background jobs are recovered safely on next startup.
7. **License & Model Supply-Chain Hygiene:** All Python dependencies are audited in `THIRD_PARTY_NOTICES.md`. Future AI models will require SHA-256 checksum and license verification before execution.
