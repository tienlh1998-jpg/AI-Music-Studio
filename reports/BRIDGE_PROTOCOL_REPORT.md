# Bridge Protocol & Command Capability Report

- **Protocol Version:** `1.0.0`
- **Bridge Version:** `0.2.0`
- **Transport:** Local Atomic JSON File-IPC (`<ipc_root>/bridge/{requests,processing,responses,quarantine,state,logs}`)
- **Max IPC File Size:** `1,048,576 bytes` (1 MiB)

## Command Matrix (26 Allowlisted Commands)

| Group | Command | Python Schema & Bounds | Lua Implementation (`ams_commands.lua`) | Live REAPER Verified? |
|---|---|---|---|---|
| **A — Discovery** | `ping` | Implemented | Implemented | Blocked (No REAPER) |
| **A — Discovery** | `get_reaper_version` | Implemented | Implemented (`reaper.GetAppVersion`) | Blocked (No REAPER) |
| **A — Discovery** | `get_project_info` | Implemented | Implemented (`EnumProjects`, `Master_GetTempo`, `CountTracks`) | Blocked (No REAPER) |
| **A — Discovery** | `list_tracks` | Implemented | Implemented (returns stable `GetTrackGUID`) | Blocked (No REAPER) |
| **A — Discovery** | `get_transport_state` | Implemented | Implemented (`GetPlayState`, `GetPlayPosition`) | Blocked (No REAPER) |
| **B — Tracks/Media** | `create_track` | Implemented | Implemented (`InsertTrackAtIndex` + Undo block) | Blocked (No REAPER) |
| **B — Tracks/Media** | `rename_track` | Implemented (GUID/index) | Implemented (`GetSetMediaTrackInfo_String`) | Blocked (No REAPER) |
| **B — Tracks/Media** | `import_audio` | Implemented (path traversal safe) | Implemented (`InsertMedia` + `D_POSITION` verify) | Blocked (No REAPER) |
| **B — Tracks/Media** | `import_stems` | Implemented (aligned stems) | Implemented (single Undo block, aligned `D_POSITION`) | Blocked (No REAPER) |
| **C — Mixer** | `set_track_volume` | Implemented (`[-150, +24]` dB) | Implemented (dB → linear gain `D_VOL`) | Blocked (No REAPER) |
| **C — Mixer** | `set_track_pan` | Implemented (`[-1.0, 1.0]`) | Implemented (`D_PAN`) | Blocked (No REAPER) |
| **C — Mixer** | `set_track_mute` | Implemented (`bool`) | Implemented (`B_MUTE`) | Blocked (No REAPER) |
| **C — Mixer** | `set_track_solo` | Implemented (`bool`) | Implemented (`I_SOLO`) | Blocked (No REAPER) |
| **D — Transport** | `play`, `pause`, `stop` | Implemented | Implemented (`OnPlayButton`, `OnPauseButton`, `OnStopButton`) | Blocked (No REAPER) |
| **E — Project** | `save_project` | Implemented | Implemented (`Main_SaveProject` / `Main_SaveProjectEx`) | Blocked (No REAPER) |
| **E — Project** | `undo`, `redo` | Implemented | Implemented (`Undo_DoUndo2`, `Undo_DoRedo2`) | Blocked (No REAPER) |
| **E — Project** | `set_project_tempo` | Implemented (`[20, 300]` BPM) | Implemented (`SetCurrentBPM`) | Blocked (No REAPER) |
| **F — FX** | `list_track_fx`, `add_track_fx`, `get_fx_parameters`, `set_fx_parameter` | Implemented | Implemented (`TrackFX_*` APIs) | Blocked (No REAPER) |
| **G — Render** | `configure_render`, `render_project` | Implemented | Implemented (`RENDER_FILE`/`RENDER_SRATE`, Action `41824`) | Blocked (No REAPER) |

## Security & Reliability Controls Verified in Unit Tests
- Strict 26-command allowlist (arbitrary Lua/shell commands rejected by Pydantic).
- Protocol version verification on both request and response.
- Expiration (`expires_at`) and duplicate `request_id` rejection.
- Path traversal (`..`) and null-byte (`\x00`) rejection.
- Malformed response JSON quarantined in `quarantine/` with `.reason.txt`.
- Uncertain mutating timeouts return `UNKNOWN_EXECUTION_STATE` (never blind-retried).
- REAPER restart detected via changed `bridge_instance_id`.
