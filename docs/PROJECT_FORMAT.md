# Project Format Specification (`v1.0.0`)

## Directory Layout

Each project lives in its own isolated directory `<projects_root>/<slug>-<short-uuid>/`:

```
my-song-a1b2c3d4/
├── project.json     # Versioned JSON manifest (atomic writes)
├── sources/         # Preserved copies of imported original audio files
├── stems/           # Imported or AI-separated stems
├── working/         # Intermediate non-destructive processing outputs
├── exports/         # Final mastered exports (WAV/FLAC/MP3)
├── backups/         # Timestamped project manifest backups
└── reports/         # Audio analysis and export QC reports
```

## Manifest Schema (`project.json`)

- `schema_version`: `"1.0.0"`
- `id`: UUIDv4 project identifier
- `name`, `slug`, `description`, `root_path`
- `created_at`, `updated_at`: UTC ISO-8601 timestamps
- `reaper_rpp_path` *(Phase 2, optional)*: Absolute path to linked REAPER `.rpp` project
- `track_guid_map` *(Phase 2, optional)*: Dictionary mapping `asset_id` → stable REAPER Track GUID (`{...}`)
- `assets[]`: Array of `AudioAssetRecord` (`id`, `role`, `original_path`, `stored_path`, `sha256`, `format`, `subtype`, `sample_rate`, `channels`, `frames`, `duration_sec`, `file_size_bytes`, `is_preserved_source`, `metadata`, `registered_at`)
- `history[]`: Append-only audit log of `ProcessingHistoryEntry`

## Non-Destructive Guarantees

1. Original files outside the project directory are only read and copied — never modified or deleted.
2. Importing a file with a duplicate filename generates a unique suffix (`file_1.wav`) instead of overwriting.
3. Every copied source file is verified with SHA-256 against the original immediately after copying.
4. `project.json` is written atomically via `.json.tmp` + `os.replace`.
