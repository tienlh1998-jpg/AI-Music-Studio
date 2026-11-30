# Third-Party Notices

AI Music Studio uses the following open-source Python packages in Phase 1. All licenses were audited prior to inclusion.

| Package | Pinned Version | License | Purpose |
|---|---|---|---|
| PySide6 (Qt for Python) | 6.12.0 | LGPL-3.0-only / GPL-3.0-only / Commercial | Desktop GUI framework (dynamically linked Qt libraries) |
| pydantic | 2.14.4 | MIT | Data validation, settings, project manifests, IPC protocol schemas |
| pydantic-core | 2.50.5 | MIT | Rust validation core for Pydantic |
| psutil | 7.2.2 | BSD-3-Clause | Local CPU, RAM, and disk inspection |
| soundfile (libsndfile) | 0.14.0 | BSD-3-Clause (wrapper) / LGPL-2.1 (libsndfile) | Real audio metadata probing and WAV/FLAC I/O |
| numpy | 2.5.5 | BSD-3-Clause | Numerical array operations and test signal generation |
| pytest (dev) | 9.2.0 | MIT | Automated test runner |
| pytest-qt (dev) | 4.5.0 | MIT | PySide6 UI testing plugin |
| setuptools (dev/build) | 84.2.1 | MIT | PEP 517/518 build backend for editable installs |
| wheel (dev/build) | 0.48.0 | MIT | Wheel build support |

## Bundled Pure-Lua Modules

- `reaper_bridge/lua/ams_json.lua`: Project-authored pure-Lua JSON encoder/decoder (MIT License), zero external native DLL dependencies.

## External Independently Installed Tools (Not Bundled)

- **REAPER** (Cockos Incorporated): Proprietary commercial DAW with evaluation license. Not bundled, modified, or redistributed by AI Music Studio. Users install and license REAPER independently from <https://www.reaper.fm/>.
- **FFmpeg / FFprobe**: Externally installed system tool (LGPL/GPL depending on user's build). Invoked as a subprocess only when present on `PATH`.

## AI Model Weights

No AI model weights are bundled or downloaded in Phase 1. Future phases will verify and record each model's code license and weight license separately in the Model Manager.
