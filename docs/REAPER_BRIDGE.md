# REAPER Bridge Protocol & Integration Design

## 1. Design Principles

- **Official APIs Only:** Integrates with an independently installed, properly licensed REAPER via documented Lua ReaScript APIs (`reaper.defer`, `reaper.InsertMedia`, `reaper.TrackFX_AddByName`, `reaper.Undo_BeginBlock`, `reaper.Undo_EndBlock`, etc.).
- **No Arbitrary Execution:** Strictly enforces a 26-command allowlist (`reaper_bridge/protocol/models.py`). Arbitrary Lua/shell execution is forbidden.
- **No Audio in JSON:** Audio files remain on disk; JSON payloads carry validated file paths only.
- **Local-Only IPC (Phase 2 MVP):** Uses atomic file writes (`.tmp` → rename) inside a local user-owned IPC directory (`requests/`, `responses/`, `heartbeat.json`).

## 2. Protocol Envelope (`v1.0.0`)

### Request
```json
{
  "protocol_version": "1.0.0",
  "request_id": "uuid-v4",
  "command": "set_track_volume",
  "params": { "track_index": 0, "volume_db": -3.5 },
  "project_identity": "optional-project-id",
  "created_at": "2026-11-30T04:45:00+00:00",
  "expires_at": "2026-11-30T04:45:30+00:00"
}
```

### Response
```json
{
  "protocol_version": "1.0.0",
  "request_id": "uuid-v4",
  "ok": true,
  "status": "ok",
  "data": { "track": { "index": 0, "volume_db": -3.5 } },
  "error_code": null,
  "error_message": null,
  "adapter_mode": "mock",
  "is_mock": true,
  "timestamp": "2026-11-30T04:45:00.050000+00:00"
}
```

## 3. Safety & Validation Rules

- **Protocol version check:** Rejects mismatched `protocol_version`.
- **Command allowlist:** Only the 26 documented commands are accepted.
- **Parameter bounds:** `volume_db` ∈ `[-150.0, 24.0]`, `pan` ∈ `[-1.0, 1.0]`, `tempo_bpm` ∈ `[20.0, 300.0]`, track names ≤ 128 chars.
- **Expiration & Replay Protection:** Commands past `expires_at` or repeating a seen `request_id` are rejected.
- **Undo Integration:** Every mutating command in Phase 2 wraps REAPER edits in `reaper.Undo_BeginBlock()` / `reaper.Undo_EndBlock(desc, -1)`.

## 4. Phase 1 Mock Adapter Status

Because REAPER is not installed on the current development machine and Phase 2 has not started, Phase 1 provides `MockReaperBridgeClient`. It is prominently labeled as **MOCK** in the UI, status bar, and every JSON response (`"is_mock": true`).
