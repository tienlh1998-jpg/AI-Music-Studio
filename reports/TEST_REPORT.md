# Test Report — Phase 2.1 (Complete Live + Regression Suite)

- **Executed At:** 2026-11-30 (Local Time)
- **Environment:** Windows 11 x64, Python `3.12.10`, `pytest 9.2.0`, `pytest-qt 4.5.0`, `PySide6 6.12.0`, **REAPER `7.86/x64`**

## Summary

| Verification | Command | Result |
|---|---|---|
| Complete Suite (Unit + Mock + UI + Live REAPER) | `$env:AMS_RUN_REAPER_LIVE="1"; .\.venv\Scripts\python.exe -m pytest -v` | **26 passed, 0 failed, 0 skipped, 0 warnings** (`31.28s`) |
| Dependency Validation | `.\.venv\Scripts\python.exe -m pip check` | **PASSED** (`No broken requirements found`) |
| Desktop Startup Smoke Test | `.\.venv\Scripts\python.exe -m app.main --smoke-test` | **PASSED (`SMOKE_EXIT_CODE=0`)** |

## Breakdown by Suite
- `tests/integration/test_reaper_live.py` (`@pytest.mark.reaper_live`): **7 passed** (real REAPER 7.86/x64)
- `tests/integration/test_reaper_bridge_mock.py`: **3 passed** (Mock adapter)
- `tests/integration/test_ui_startup.py`: **1 passed** (12-view PySide6 startup + VI/EN toggle)
- `tests/unit/test_file_ipc_bridge.py`: **5 passed** (File-IPC reliability, quarantine, `UNKNOWN_EXECUTION_STATE`, security)
- `tests/unit/test_bridge_installer_and_project_reaper.py`: **2 passed** (approval-gated installer, `.rpp` link, GUID map)
- `tests/unit/test_jobs.py`: **3 passed**
- `tests/unit/test_projects_and_audio.py`: **2 passed**
- `tests/unit/test_settings_and_i18n.py`: **3 passed**
