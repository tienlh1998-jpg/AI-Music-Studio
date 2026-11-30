"""Non-destructive project management and audio asset registration."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import soundfile as sf

from core.database.db import StudioDatabase, dumps_json, loads_json, utc_now_iso
from core.logging.logger import get_logger
from core.projects.models import (
    PROJECT_MANIFEST_SCHEMA_VERSION,
    AudioAssetRecord,
    AudioAssetRole,
    ProcessingHistoryEntry,
    ProjectManifest,
)

logger = get_logger("projects")

SUPPORTED_AUDIO_EXTENSIONS = {
    ".wav",
    ".flac",
    ".mp3",
    ".ogg",
    ".aiff",
    ".aif",
    ".m4a",
}

PROJECT_SUBDIRECTORIES = (
    "sources",
    "stems",
    "working",
    "exports",
    "backups",
    "reports",
)


class ProjectError(Exception):
    """Raised when a project operation fails validation or I/O checks."""


def _slugify(name: str) -> str:
    cleaned = re.sub(r"[^\w\s-]", "", name, flags=re.UNICODE).strip().lower()
    slug = re.sub(r"[-\s]+", "-", cleaned)
    return slug or "untitled-project"


def _compute_sha256(file_path: Path) -> str:
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _probe_audio_metadata(file_path: Path) -> dict[str, Any]:
    """Read real audio metadata via soundfile, falling back to ffprobe if needed."""
    try:
        info = sf.info(str(file_path))
        return {
            "format": info.format or file_path.suffix.lstrip(".").upper(),
            "subtype": info.subtype or "UNKNOWN",
            "sample_rate": int(info.samplerate),
            "channels": int(info.channels),
            "frames": int(info.frames),
            "duration_sec": round(float(info.duration), 6),
            "probe_backend": "soundfile",
        }
    except Exception as sf_err:
        ffprobe = shutil.which("ffprobe")
        if not ffprobe:
            raise ProjectError(
                f"Cannot read audio metadata for '{file_path.name}': {sf_err}"
            ) from sf_err

        result = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "stream=codec_name,sample_rate,channels,duration,nb_frames,bits_per_sample",
                "-show_entries",
                "format=format_name,duration",
                "-of",
                "json",
                str(file_path),
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if result.returncode != 0:
            raise ProjectError(
                f"Invalid or unreadable audio file '{file_path.name}': {result.stderr.strip()}"
            ) from sf_err

        parsed = json.loads(result.stdout or "{}")
        streams = parsed.get("streams") or []
        if not streams:
            raise ProjectError(f"No audio stream found in '{file_path.name}'.")
        stream = streams[0]
        fmt = parsed.get("format") or {}
        sr = int(stream.get("sample_rate") or 0)
        channels = int(stream.get("channels") or 0)
        duration = float(stream.get("duration") or fmt.get("duration") or 0.0)
        frames = int(stream.get("nb_frames") or round(sr * duration))
        return {
            "format": str(fmt.get("format_name") or file_path.suffix.lstrip(".").upper()),
            "subtype": str(stream.get("codec_name") or "UNKNOWN"),
            "sample_rate": sr,
            "channels": channels,
            "frames": frames,
            "duration_sec": round(duration, 6),
            "probe_backend": "ffprobe",
        }


def _unique_destination_path(directory: Path, original_name: str) -> Path:
    """Return a non-colliding file path so existing files are never overwritten."""
    candidate = directory / original_name
    if not candidate.exists():
        return candidate
    stem = Path(original_name).stem
    suffix = Path(original_name).suffix
    counter = 1
    while True:
        candidate = directory / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


class ProjectManager:
    """Manages project lifecycle, non-destructive audio registration, and backups."""

    def __init__(self, db: StudioDatabase, projects_root_dir: Path) -> None:
        self.db = db
        self.projects_root_dir = projects_root_dir
        self.projects_root_dir.mkdir(parents=True, exist_ok=True)

    def create_project(
        self,
        name: str,
        description: str = "",
        parent_dir: Path | None = None,
    ) -> ProjectManifest:
        clean_name = name.strip()
        if not clean_name:
            raise ProjectError("Project name cannot be empty.")

        project_id = str(uuid.uuid4())
        slug = _slugify(clean_name)
        base_dir = parent_dir or self.projects_root_dir
        base_dir.mkdir(parents=True, exist_ok=True)

        root_path = base_dir / f"{slug}-{project_id[:8]}"
        if root_path.exists():
            raise ProjectError(f"Project directory already exists: {root_path}")

        root_path.mkdir(parents=True, exist_ok=False)
        for subdir in PROJECT_SUBDIRECTORIES:
            (root_path / subdir).mkdir(parents=True, exist_ok=True)

        now = utc_now_iso()
        manifest = ProjectManifest(
            schema_version=PROJECT_MANIFEST_SCHEMA_VERSION,
            id=project_id,
            name=clean_name,
            slug=slug,
            description=description.strip(),
            root_path=str(root_path.resolve()),
            created_at=now,
            updated_at=now,
            assets=[],
            history=[],
        )

        manifest_path = root_path / "project.json"
        self._write_manifest_atomic(manifest_path, manifest)

        self.db.execute(
            """
            INSERT INTO projects (
                id, name, slug, root_path, manifest_path,
                description, schema_version, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                manifest.id,
                manifest.name,
                manifest.slug,
                manifest.root_path,
                str(manifest_path.resolve()),
                manifest.description,
                manifest.schema_version,
                manifest.created_at,
                manifest.updated_at,
            ),
        )
        self._record_history(
            project_id=manifest.id,
            action_type="project_created",
            summary=f"Created project '{manifest.name}'",
            parameters={"root_path": manifest.root_path},
        )
        logger.info("Created project %s (%s)", manifest.name, manifest.id)
        return self.get_project(manifest.id)

    def list_projects(self) -> list[ProjectManifest]:
        rows = self.db.fetchall("SELECT id FROM projects ORDER BY updated_at DESC")
        return [self.get_project(row["id"]) for row in rows]

    def get_project(self, project_id: str) -> ProjectManifest:
        row = self.db.fetchone("SELECT * FROM projects WHERE id = ?", (project_id,))
        if not row:
            raise ProjectError(f"Project not found: {project_id}")

        asset_rows = self.db.fetchall(
            "SELECT * FROM audio_assets WHERE project_id = ? ORDER BY registered_at ASC",
            (project_id,),
        )
        history_rows = self.db.fetchall(
            "SELECT * FROM processing_history WHERE project_id = ? ORDER BY created_at DESC",
            (project_id,),
        )

        assets = [
            AudioAssetRecord(
                id=a["id"],
                project_id=a["project_id"],
                role=a["role"],
                original_path=a["original_path"],
                stored_path=a["stored_path"],
                sha256=a["sha256"],
                format=a["format"],
                subtype=a["subtype"],
                sample_rate=a["sample_rate"],
                channels=a["channels"],
                frames=a["frames"],
                duration_sec=a["duration_sec"],
                file_size_bytes=a["file_size_bytes"],
                is_preserved_source=bool(a["is_preserved_source"]),
                metadata=loads_json(a["metadata_json"], {}),
                registered_at=a["registered_at"],
            )
            for a in asset_rows
        ]
        history = [
            ProcessingHistoryEntry(
                id=h["id"],
                project_id=h["project_id"],
                action_type=h["action_type"],
                summary=h["summary"],
                parameters=loads_json(h["parameters_json"], {}),
                input_asset_id=h["input_asset_id"],
                output_asset_id=h["output_asset_id"],
                created_at=h["created_at"],
            )
            for h in history_rows
        ]

        return ProjectManifest(
            schema_version=row["schema_version"],
            id=row["id"],
            name=row["name"],
            slug=row["slug"],
            description=row["description"],
            root_path=row["root_path"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            reaper_rpp_path=row.get("reaper_rpp_path"),
            track_guid_map=loads_json(row.get("track_guid_map_json"), {}),
            assets=assets,
            history=history,
        )

    def open_project_from_manifest(self, manifest_path: Path) -> ProjectManifest:
        """Open an existing project.json and ensure it is indexed in SQLite."""
        resolved = manifest_path.resolve()
        if not resolved.is_file():
            raise ProjectError(f"Manifest file not found: {resolved}")
        try:
            manifest = ProjectManifest.model_validate_json(
                resolved.read_text(encoding="utf-8")
            )
        except Exception as exc:
            raise ProjectError(f"Invalid project manifest '{resolved}': {exc}") from exc

        existing = self.db.fetchone("SELECT id FROM projects WHERE id = ?", (manifest.id,))
        if not existing:
            self.db.execute(
                """
                INSERT INTO projects (
                    id, name, slug, root_path, manifest_path,
                    description, schema_version, created_at, updated_at,
                    reaper_rpp_path, track_guid_map_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    manifest.id,
                    manifest.name,
                    manifest.slug,
                    str(resolved.parent),
                    str(resolved),
                    manifest.description,
                    manifest.schema_version,
                    manifest.created_at,
                    manifest.updated_at,
                    manifest.reaper_rpp_path,
                    dumps_json(manifest.track_guid_map),
                ),
            )
            for asset in manifest.assets:
                self.db.execute(
                    """
                    INSERT OR IGNORE INTO audio_assets (
                        id, project_id, role, original_path, stored_path, sha256,
                        format, subtype, sample_rate, channels, frames, duration_sec,
                        file_size_bytes, is_preserved_source, metadata_json, registered_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        asset.id,
                        manifest.id,
                        asset.role,
                        asset.original_path,
                        asset.stored_path,
                        asset.sha256,
                        asset.format,
                        asset.subtype,
                        asset.sample_rate,
                        asset.channels,
                        asset.frames,
                        asset.duration_sec,
                        asset.file_size_bytes,
                        1 if asset.is_preserved_source else 0,
                        dumps_json(asset.metadata),
                        asset.registered_at,
                    ),
                )
        logger.info("Opened project '%s' from %s", manifest.name, resolved)
        return self.get_project(manifest.id)

    def register_audio_file(
        self,
        project_id: str,
        source_file: Path,
        role: AudioAssetRole = "master_source",
    ) -> AudioAssetRecord:
        """Validate, preserve (copy without overwriting), and register an audio file."""
        project = self.get_project(project_id)
        src = source_file.resolve()
        if not src.is_file():
            raise ProjectError(f"Audio file does not exist: {src}")

        ext = src.suffix.lower()
        if ext not in SUPPORTED_AUDIO_EXTENSIONS:
            raise ProjectError(
                f"Unsupported audio format '{ext}'. Supported: "
                f"{', '.join(sorted(SUPPORTED_AUDIO_EXTENSIONS))}"
            )

        meta = _probe_audio_metadata(src)
        original_sha = _compute_sha256(src)

        target_subdir = "stems" if role.startswith("stem_") else "sources"
        dest_dir = Path(project.root_path) / target_subdir
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_path = _unique_destination_path(dest_dir, src.name)

        shutil.copy2(src, dest_path)
        copied_sha = _compute_sha256(dest_path)
        if copied_sha != original_sha:
            dest_path.unlink(missing_ok=True)
            raise ProjectError("Checksum mismatch after copying source audio file.")

        now = utc_now_iso()
        asset = AudioAssetRecord(
            id=str(uuid.uuid4()),
            project_id=project_id,
            role=role,
            original_path=str(src),
            stored_path=str(dest_path.resolve()),
            sha256=copied_sha,
            format=meta["format"],
            subtype=meta["subtype"],
            sample_rate=meta["sample_rate"],
            channels=meta["channels"],
            frames=meta["frames"],
            duration_sec=meta["duration_sec"],
            file_size_bytes=dest_path.stat().st_size,
            is_preserved_source=True,
            metadata={"probe_backend": meta["probe_backend"]},
            registered_at=now,
        )

        self.db.execute(
            """
            INSERT INTO audio_assets (
                id, project_id, role, original_path, stored_path, sha256,
                format, subtype, sample_rate, channels, frames, duration_sec,
                file_size_bytes, is_preserved_source, metadata_json, registered_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                asset.id,
                asset.project_id,
                asset.role,
                asset.original_path,
                asset.stored_path,
                asset.sha256,
                asset.format,
                asset.subtype,
                asset.sample_rate,
                asset.channels,
                asset.frames,
                asset.duration_sec,
                asset.file_size_bytes,
                1,
                dumps_json(asset.metadata),
                asset.registered_at,
            ),
        )
        self._touch_project(project_id, now)
        self._record_history(
            project_id=project_id,
            action_type="audio_registered",
            summary=f"Registered '{src.name}' as {role} ({asset.sample_rate} Hz, {asset.channels} ch)",
            parameters={
                "original_path": asset.original_path,
                "stored_path": asset.stored_path,
                "sha256": asset.sha256,
                "role": role,
            },
            output_asset_id=asset.id,
        )
        self.save_manifest(project_id)
        logger.info("Registered audio asset %s in project %s", src.name, project_id)
        return asset

    def create_backup(self, project_id: str) -> Path:
        """Create a timestamped backup of the project manifest in backups/."""
        manifest = self.save_manifest(project_id)
        backups_dir = Path(manifest.root_path) / "backups"
        backups_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup_path = _unique_destination_path(backups_dir, f"project_backup_{stamp}.json")
        self._write_manifest_atomic(backup_path, manifest)
        self._record_history(
            project_id=project_id,
            action_type="project_backup",
            summary=f"Created project backup '{backup_path.name}'",
            parameters={"backup_path": str(backup_path)},
        )
        self.save_manifest(project_id)
        logger.info("Created backup %s for project %s", backup_path.name, project_id)
        return backup_path

    def save_manifest(self, project_id: str) -> ProjectManifest:
        manifest = self.get_project(project_id)
        manifest_path = Path(manifest.root_path) / "project.json"
        self._write_manifest_atomic(manifest_path, manifest)
        return manifest

    def link_reaper_project(
        self,
        project_id: str,
        rpp_path: Path,
        must_exist: bool = False,
    ) -> ProjectManifest:
        """Link an existing or target REAPER .rpp project path to this studio project."""
        resolved = rpp_path.resolve()
        if resolved.suffix.lower() != ".rpp":
            raise ProjectError(f"REAPER project file must have .rpp extension: {resolved}")
        if must_exist and not resolved.is_file():
            raise ProjectError(f"REAPER project file does not exist: {resolved}")

        now = utc_now_iso()
        self.db.execute(
            "UPDATE projects SET reaper_rpp_path = ?, updated_at = ? WHERE id = ?",
            (str(resolved), now, project_id),
        )
        self._record_history(
            project_id=project_id,
            action_type="reaper_project_linked",
            summary=f"Linked REAPER project '{resolved.name}'",
            parameters={"reaper_rpp_path": str(resolved)},
        )
        return self.save_manifest(project_id)

    def record_track_guid_mapping(
        self, project_id: str, asset_id: str, track_guid: str
    ) -> ProjectManifest:
        """Persist stable mapping between a registered audio asset and its REAPER track GUID."""
        manifest = self.get_project(project_id)
        mapping = dict(manifest.track_guid_map)
        mapping[asset_id] = track_guid
        now = utc_now_iso()
        self.db.execute(
            "UPDATE projects SET track_guid_map_json = ?, updated_at = ? WHERE id = ?",
            (dumps_json(mapping), now, project_id),
        )
        return self.save_manifest(project_id)

    def record_bridge_operation(
        self,
        project_id: str,
        command: str,
        ok: bool,
        summary: str,
        details: dict[str, Any] | None = None,
        input_asset_id: str | None = None,
    ) -> ProcessingHistoryEntry:
        """Record a successful, failed, or uncertain REAPER Bridge action in project history."""
        action_type = f"reaper_bridge_{'ok' if ok else 'error'}"
        entry = self._record_history(
            project_id=project_id,
            action_type=action_type,
            summary=summary,
            parameters={"command": command, "ok": ok, **(details or {})},
            input_asset_id=input_asset_id,
        )
        self._touch_project(project_id, utc_now_iso())
        self.save_manifest(project_id)
        return entry

    def import_asset_to_reaper(
        self,
        project_id: str,
        asset_id: str,
        bridge_client: Any,
        position_sec: float = 0.0,
        project_identity: str | None = None,
    ) -> Any:
        """Import a preserved project audio asset into REAPER and record its track GUID."""
        manifest = self.get_project(project_id)
        asset = next((a for a in manifest.assets if a.id == asset_id), None)
        if asset is None:
            raise ProjectError(f"Asset '{asset_id}' not found in project '{project_id}'.")
        stored = Path(asset.stored_path)
        if not stored.is_file():
            raise ProjectError(f"Preserved audio file missing on disk: {stored}")

        resp = bridge_client.import_audio(
            file_path=str(stored),
            track_name=stored.stem,
            position_sec=position_sec,
            project_identity=project_identity,
        )
        if resp.ok and isinstance(resp.data.get("track"), dict):
            guid = resp.data["track"].get("guid")
            if guid:
                self.record_track_guid_mapping(project_id, asset.id, str(guid))
            self.record_bridge_operation(
                project_id=project_id,
                command="import_audio",
                ok=True,
                summary=f"Imported '{stored.name}' into REAPER (GUID={guid})",
                details={"track_guid": guid, "is_mock": resp.is_mock},
                input_asset_id=asset.id,
            )
        else:
            self.record_bridge_operation(
                project_id=project_id,
                command="import_audio",
                ok=False,
                summary=f"Failed to import '{stored.name}': {resp.error_code}",
                details={"error_code": resp.error_code, "error_message": resp.error_message},
                input_asset_id=asset.id,
            )
        return resp

    def import_stems_to_reaper(
        self,
        project_id: str,
        bridge_client: Any,
        align_to_sec: float = 0.0,
        project_identity: str | None = None,
    ) -> Any:
        """Import all registered stem assets (or all assets if none tagged as stems) aligned in REAPER."""
        manifest = self.get_project(project_id)
        stems = [a for a in manifest.assets if a.role.startswith("stem_")]
        targets = stems if stems else list(manifest.assets)
        if not targets:
            raise ProjectError("No registered audio files in project to import.")

        payload_stems = [
            {"file_path": a.stored_path, "track_name": Path(a.stored_path).stem}
            for a in targets
        ]
        resp = bridge_client.import_stems(
            stems=payload_stems,
            align_to_sec=align_to_sec,
            project_identity=project_identity,
        )
        if resp.ok and isinstance(resp.data.get("tracks"), list):
            for asset, tr in zip(targets, resp.data["tracks"]):
                guid = tr.get("guid")
                if guid:
                    self.record_track_guid_mapping(project_id, asset.id, str(guid))
            self.record_bridge_operation(
                project_id=project_id,
                command="import_stems",
                ok=True,
                summary=f"Imported {len(targets)} stem(s) into REAPER aligned at {align_to_sec}s",
                details={"count": len(targets), "is_mock": resp.is_mock},
            )
        else:
            self.record_bridge_operation(
                project_id=project_id,
                command="import_stems",
                ok=False,
                summary=f"Failed to import stems: {resp.error_code}",
                details={"error_code": resp.error_code, "error_message": resp.error_message},
            )
        return resp

    def _touch_project(self, project_id: str, timestamp: str) -> None:
        self.db.execute(
            "UPDATE projects SET updated_at = ? WHERE id = ?",
            (timestamp, project_id),
        )

    def _record_history(
        self,
        project_id: str,
        action_type: str,
        summary: str,
        parameters: dict[str, Any] | None = None,
        input_asset_id: str | None = None,
        output_asset_id: str | None = None,
    ) -> ProcessingHistoryEntry:
        entry = ProcessingHistoryEntry(
            id=str(uuid.uuid4()),
            project_id=project_id,
            action_type=action_type,
            summary=summary,
            parameters=parameters or {},
            input_asset_id=input_asset_id,
            output_asset_id=output_asset_id,
            created_at=utc_now_iso(),
        )
        self.db.execute(
            """
            INSERT INTO processing_history (
                id, project_id, action_type, summary,
                parameters_json, input_asset_id, output_asset_id, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.id,
                entry.project_id,
                entry.action_type,
                entry.summary,
                dumps_json(entry.parameters),
                entry.input_asset_id,
                entry.output_asset_id,
                entry.created_at,
            ),
        )
        return entry

    @staticmethod
    def _write_manifest_atomic(manifest_path: Path, manifest: ProjectManifest) -> None:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = manifest_path.with_suffix(".json.tmp")
        tmp_path.write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
        os.replace(tmp_path, manifest_path)
