# Bridge Protocol & Command Capability Report

- **Protocol Version:** `1.0.0`
- **Bridge Version:** `0.2.0`
- **Transport:** Local Atomic JSON File-IPC (`<ipc_root>/bridge/{requests,processing,responses,quarantine,state,logs}`)
- **Max IPC File Size:** `1,048,576 bytes` (1 MiB)

## Command Matrix (26 Allowlisted Commands)

| Group | Command | Python Schema & Bounds | Lua Implementation (`ams_commands.lua`) | Live REAPER 7.86 Verified? |
|---|---|---|---|---|
| **A — Discovery** | `ping`, `get_reaper_version`, `get_project_info`, `list_tracks`, `get_transport_state` | Implemented | Implemented | **VERIFIED LIVE** |
| **B — Tracks/Media** | `create_track`, `rename_track`, `import_audio`, `import_stems` | Implemented (GUID + path safety) | Implemented (`PCM_Source_CreateFromFile` + `AddMediaItemToTrack` + Undo block) | **VERIFIED LIVE** |
| **C — Mixer** | `set_track_volume`, `set_track_pan`, `set_track_mute`, `set_track_solo` | Implemented (dB/pan bounds) | Implemented (dB→linear `D_VOL`, `D_PAN`, `B_MUTE`, `I_SOLO`) | **VERIFIED LIVE** |
| **D — Transport** | `play`, `pause`, `stop` | Implemented | Implemented (`OnPlayButton`, `OnPauseButton`, `OnStopButton`) | **VERIFIED LIVE** |
| **E — Project** | `save_project`, `undo`, `redo`, `set_project_tempo` | Implemented | Implemented (`Main_SaveProjectEx`, `Undo_DoUndo2`/`Redo2`, `SetCurrentBPM`) | **VERIFIED LIVE** |
| **F — FX** | `list_track_fx`, `add_track_fx`, `get_fx_parameters`, `set_fx_parameter` | Implemented | Implemented (`TrackFX_*` dynamic discovery, tested with ReaEQ & ReaComp) | **VERIFIED LIVE** |
| **G — Render** | `configure_render`, `render_project` | Implemented | Implemented (`RENDER_*` + Action `42230`, verified via SoundFile & FFprobe) | **VERIFIED LIVE** |

## Security & Reliability Controls Verified in Unit Tests
- Strict 26-command allowlist (arbitrary Lua/shell commands rejected by Pydantic).
- Protocol version verification on both request and response.
- Expiration (`expires_at`) and duplicate `request_id` rejection.
- Path traversal (`..`) and null-byte (`\x00`) rejection.
- Malformed response JSON quarantined in `quarantine/` with `.reason.txt`.
- Uncertain mutating timeouts return `UNKNOWN_EXECUTION_STATE` (never blind-retried).
- REAPER restart detected via changed `bridge_instance_id`.
