# Environment Report

- **Inspected At:** 2026-11-30 (Local Time)
- **Workspace Path:** `d:\AI-Music-Studio` (verified empty prior to initialization)

## Hardware

| Component | Measured Value |
|---|---|
| OS | Microsoft Windows 11 Home Single Language, 64-bit, Version 10.0.26300 |
| CPU | 13th Gen Intel(R) Core(TM) i5-13400 (10 physical cores / 16 logical processors) |
| RAM | 34,033,348,608 bytes (~31.70 GiB / 32 GB) |
| GPU | Intel(R) UHD Graphics 730 (Integrated, ~2.0 GB reported AdapterRAM, Driver `32.0.101.7088`) |
| NVIDIA CUDA | **Not available** (`nvidia-smi` not found) → **CPU-only mode required** |
| Disk `C:\` | 748.40 GB free (204.39 GB used) |
| Disk `D:\` | 1,828.92 GB free (34.10 GB used) |
| Disk `E:\` / `F:\` | 213.95 GB free / 230.06 GB free |

## Installed Developer & Audio Tools

| Tool | Status | Details |
|---|---|---|
| Python | **Installed** | Python `3.12.10` (`C:\Users\tienl\AppData\Local\Microsoft\WindowsApps\python.exe`), `pip 25.0.1` → upgraded to `26.3` in `.venv`, `venv` available. Note: `py` launcher and Python 3.11 not installed. |
| Git | **Installed** | `git version 2.55.0.windows.5` |
| FFmpeg / FFprobe | **Installed** | `ffmpeg 9.0.2-full_build-www.gyan.dev` & `ffprobe 9.0.2` on `PATH` |
| REAPER | **Installed (Phase 2.1)** | `REAPER 7.86/x64` (`Win64`), official installer `reaper786_x64-install.exe` (Authenticode `Valid` — `Cockos Incorporated`), installed at `C:\Users\tienl\AppData\Local\REAPER\reaper.exe` (Portable mode, resource dir `C:\Users\tienl\AppData\Local\REAPER`). |
| Ollama | **Not Installed** | `ollama` not found on `PATH` (optional; Phase 8) |

## Capability Implications

- **CPU-Only Execution:** All DSP and future AI separation/restoration pipelines must work cleanly on CPU with chunked/low-memory support. With 10 cores / 16 threads and 32 GB RAM, CPU DSP and moderate CPU AI inference are feasible, though slower than CUDA.
- **REAPER Missing:** Phase 1 uses a clearly labeled `MockReaperBridgeClient`. Installing official REAPER is a prerequisite before running live integration tests in Phase 2.
