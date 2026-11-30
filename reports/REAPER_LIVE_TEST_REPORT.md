# REAPER Live Integration Test Report

- **Date:** 2026-11-30
- **Live Acceptance Status:** **BLOCKED**
- **Actual REAPER Version Detected:** `None (REAPER Not Installed)`

## Detection Evidence
Checked:
- `C:\Program Files\REAPER (x64)\reaper.exe` → Not found
- `C:\Program Files\REAPER\reaper.exe` → Not found
- `C:\Program Files (x86)\REAPER\reaper.exe` → Not found
- `%LOCALAPPDATA%\REAPER\reaper.exe` → Not found
- `D:\REAPER\reaper.exe` / `D:\Program Files\REAPER (x64)\reaper.exe` → Not found
- `%APPDATA%\REAPER` → Not found
- Windows Uninstall registry (`HKLM`/`HKCU`/`WOW6432Node`) → No REAPER entries
- Running processes (`reaper.exe`) → None

## Live Test Execution Result
- `tests/integration/test_reaper_live.py::test_live_reaper_e2e_workflow`: **SKIPPED / BLOCKED**
- **Never reported as passed.**

## How to Unblock and Execute Live Tests
1. Download and install official REAPER (Windows x64) from <https://www.reaper.fm/download.php>.
2. Launch AI Music Studio (`.\scripts\launch.ps1`), open **REAPER Bridge**, click **Detect REAPER** and **Install Bridge**.
3. Open REAPER → **Actions** → **Show action list...** → **New action** → **Load ReaScript...** → select `%APPDATA%\REAPER\Scripts\AI Music Studio\ams_bridge.lua` → click **Run**.
4. Run the opt-in live integration suite against a dedicated empty/temporary REAPER tab:
   ```powershell
   $env:AMS_RUN_REAPER_LIVE="1"
   .\.venv\Scripts\python.exe -m pytest -m reaper_live -v
   ```
