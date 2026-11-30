# Dependency & License Audit Report (Phase 1)

- **Python Runtime:** Python `3.12.10` (Windows x64, virtual environment at `d:\AI-Music-Studio\.venv`)
- **Pinned Requirements:** `requirements/base.txt`, `requirements/dev.txt`

## Installed & Audited Phase 1 Packages

| Package | Pinned Version | License | Role | Compatibility Notes |
|---|---|---|---|---|
| `PySide6` | `6.12.0` | LGPL-3.0-only / GPL-3.0-only / Commercial | Desktop GUI | Official Qt6 wheel for Windows x64 + Python 3.12 |
| `pydantic` | `2.14.4` | MIT | Config, manifests, IPC schemas | Fast Rust `pydantic-core==2.50.5` wheel |
| `psutil` | `7.2.2` | BSD-3-Clause | Hardware capability detection | Native Windows x64 wheel |
| `soundfile` | `0.14.0` | BSD-3-Clause (wrapper) / LGPL-2.1 (`libsndfile`) | Real audio metadata probing & WAV/FLAC I/O | Includes bundled `libsndfile` DLL |
| `numpy` | `2.5.5` | BSD-3-Clause | Audio array handling & test signals | Native Windows x64 wheel |
| `pytest` (dev) | `9.2.0` | MIT | Unit/integration test runner | Verified passing |
| `pytest-qt` (dev) | `4.5.0` | MIT | PySide6 widget & startup tests | Verified with `PySide6 6.12.0` |

## Deferred Dependencies (Not Installed in Phase 1)

Per Section 11 ("Do not install large AI models during initialization without approval" and incremental roadmap), heavy audio/ML packages are deferred to their target phases:
- **Phase 3 (Audio Analyzer):** `scipy`, `pyloudnorm`, `librosa` (plus `pedalboard` compatibility check on Python 3.12).
- **Phase 4 (AI Stem Separation):** `torch` (CPU/CUDA build selection), `onnxruntime`, Demucs/RoFormer adapters.
- **Phase 7 (Mastering):** `matchering` (evaluate Python 3.12 compatibility before adopting).
- **Phase 8 (AI Agent & MCP):** `httpx`, `mcp`, optional Ollama/cloud SDKs.

## Known Dependency Note

- `setuptools` is not bundled by default in Python 3.12 `venv` environments, so `pip install -e . --no-build-isolation` requires `setuptools` if editable installation is desired. Running `.\.venv\Scripts\python.exe -m app.main` and `.\.venv\Scripts\python.exe -m pytest` from the repo root works directly without editable install.
