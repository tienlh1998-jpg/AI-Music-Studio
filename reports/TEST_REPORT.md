# Test Report — Phase 1

- **Executed At:** 2026-11-30 (Local Time)
- **Environment:** Windows 11 x64, Python `3.12.10`, `pytest 9.2.0`, `pytest-qt 4.5.0`, `PySide6 6.12.0`

## Summary

| Suite / Verification | Command | Result | Duration |
|---|---|---|---|
| Unit, Audio, Mock Integration & UI Tests | `.\.venv\Scripts\python.exe -m pytest -v` | **12 passed, 0 failed** | `4.56s` |
| Desktop App Startup Smoke Test | `.\.venv\Scripts\python.exe -m app.main --smoke-test --data-dir "$env:TEMP\ams_smoke_test"` | **Passed (`SMOKE_EXIT_CODE=0`)** | ~1.5s |
| Live REAPER Integration Tests (`@pytest.mark.reaper_live`) | *Not executed* | **Not Run (Phase 2 / REAPER not installed)** | — |

## Detailed Test Cases Executed

1. `tests/unit/test_settings_and_i18n.py` (3 passed):
   - `test_settings_defaults_are_offline_first`
   - `test_settings_atomic_save_and_reload`
   - `test_localization_switches_vi_and_en`
2. `tests/unit/test_projects_and_audio.py` (2 passed):
   - `test_project_creation_and_audio_registration_preserves_source` (real 48 kHz 24-bit stereo WAV generated with NumPy + SoundFile, verified metadata, non-destructive copy, duplicate filename collision handling, SHA-256 match, backup creation, and manifest reopen into fresh SQLite DB)
   - `test_invalid_audio_file_is_rejected` (unsupported extension & corrupt `.wav` header rejected)
3. `tests/unit/test_jobs.py` (3 passed):
   - `test_job_completion_and_progress`
   - `test_job_cancellation`
   - `test_job_retry_and_crash_recovery` (`running` → `interrupted` recovery + retry after transient error)
4. `tests/integration/test_reaper_bridge_mock.py` (3 passed — **MOCK ADAPTER ONLY**):
   - `test_protocol_rejects_unlisted_commands_and_wrong_version`
   - `test_mock_bridge_handshake_tracks_bounds_and_undo_redo`
   - `test_mock_bridge_rejects_expired_and_duplicate_requests`
5. `tests/integration/test_ui_startup.py` (1 passed):
   - `test_main_window_launches_with_all_12_views_and_switches_language` (verifies all 12 navigation items render cleanly and live VI ↔ EN switching updates UI text)
