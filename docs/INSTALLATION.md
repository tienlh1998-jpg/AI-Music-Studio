# Installation Guide (Windows 10/11 x64)

## 1. Prerequisites

- **OS:** Windows 10 or Windows 11 (64-bit)
- **Python:** Python 3.11 or 3.12 (verified on Python 3.12.10)
- **FFmpeg / FFprobe (Recommended):** Available on `PATH` for extended audio format probing/export.
- **REAPER (Required for Phase 2+ live DAW integration):** Independently installed and properly licensed from the official website.

## 2. Installing REAPER (Official Procedure)

REAPER is **not installed** on the current development machine. To prepare for Phase 2 live integration:

1. Download the official Windows x64 installer from <https://www.reaper.fm/download.php>.
2. Run the installer with default path `C:\Program Files\REAPER (x64)\reaper.exe` (or configure your custom path in AI Music Studio → **Settings**).
3. Activate your legitimate Cockos REAPER license (or use the official evaluation period).
4. Do **not** use modified or cracked binaries.

## 3. Setting Up AI Music Studio

```powershell
cd d:\AI-Music-Studio
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements\dev.txt
```

## 4. Launching the Application

```powershell
.\.venv\Scripts\python.exe -m app.main
# Or:
.\scripts\launch.ps1
```

## 5. Running Automated Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
