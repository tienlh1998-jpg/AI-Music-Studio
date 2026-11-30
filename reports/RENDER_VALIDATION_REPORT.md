# Render Live Validation Report (Optional Gate G)

- **Status:** **PASSED**
- **REAPER Version:** `7.86/x64` (`Win64`)
- **Test Case:** `tests/integration/test_reaper_live.py::test_live_render_wav_and_verify_with_soundfile_and_ffprobe`

## Action Audit
- Audited REAPER render actions: switched from Action `41824` (which can leave the render completion dialog open) to **Action `42230`** (`File: Render project, using the most recent render settings, auto-close render dialog`).
- `configure_render` explicitly sets `RENDER_FILE` (directory), `RENDER_PATTERN` (output filename stem), `RENDER_BOUNDSFLAG = 1` (entire project), `RENDER_CHANNELS = 2` (stereo), and `RENDER_SRATE = 48000`.

## Independent Output File Verification (SoundFile + FFprobe)
Rendered synthetic 440 Hz stereo test tone to a fresh, non-existing file path (`ams_live_render_test.wav`):
- **File Existence & Size:** Confirmed on disk (`> 1000 bytes`).
- **SoundFile (`sf.info` & `sf.read`):** Confirmed `samplerate == 48000`, `channels == 2`, `duration >= 0.5s`, non-silent signal (`peak > 1e-4`), and absence of unexpected clipping (`peak <= 1.0`).
- **FFprobe (`ffprobe -show_entries stream=codec_name,sample_rate,channels,duration`):** Confirmed exit code `0`, `sample_rate == 48000`, `channels == 2`.

## Conclusion
Group G (`configure_render`, `render_project`) is **LIVE VERIFIED** on REAPER 7.86/x64. Callers must continue to verify rendered output files independently on disk.
