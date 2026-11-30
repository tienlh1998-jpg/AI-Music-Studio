"""Atomic File-IPC directory layout, Windows-safe file ops, quarantine, and cleanup."""

from __future__ import annotations

import json
import os
import shutil
import time
import uuid
from pathlib import Path
from typing import Any

from core.logging.logger import get_logger
from reaper_bridge.protocol.models import MAX_IPC_FILE_BYTES
from reaper_bridge.transport.exceptions import BridgeProtocolError, BridgeSecurityError

logger = get_logger("reaper_bridge.session")

IPC_SUBDIRS = (
    "requests",
    "processing",
    "responses",
    "quarantine",
    "state",
    "logs",
)


def atomic_write_json(
    target_path: Path,
    payload: str | dict[str, Any],
    max_retries: int = 8,
    retry_delay_sec: float = 0.025,
) -> None:
    """Write JSON atomically via same-filesystem .tmp file and os.replace with Windows retry."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False, indent=2)
    encoded = text.encode("utf-8")
    if len(encoded) > MAX_IPC_FILE_BYTES:
        raise BridgeSecurityError(
            "PAYLOAD_TOO_LARGE",
            f"IPC payload ({len(encoded)} bytes) exceeds max limit ({MAX_IPC_FILE_BYTES} bytes).",
        )

    tmp_path = target_path.parent / f".{target_path.name}.{uuid.uuid4().hex[:8]}.tmp"
    try:
        with tmp_path.open("wb") as fh:
            fh.write(encoded)
            fh.flush()
            os.fsync(fh.fileno())

        last_exc: OSError | None = None
        for attempt in range(max_retries):
            try:
                os.replace(tmp_path, target_path)
                return
            except PermissionError as exc:
                last_exc = exc
                time.sleep(retry_delay_sec * (attempt + 1))
        if last_exc is not None:
            raise last_exc
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass


def safe_read_json(
    file_path: Path,
    max_retries: int = 8,
    retry_delay_sec: float = 0.025,
) -> dict[str, Any]:
    """Read and parse a JSON file with size cap and Windows file-lock retries."""
    last_exc: Exception | None = None
    for attempt in range(max_retries):
        try:
            size = file_path.stat().st_size
            if size > MAX_IPC_FILE_BYTES:
                raise BridgeSecurityError(
                    "FILE_TOO_LARGE",
                    f"IPC file '{file_path.name}' ({size} bytes) exceeds {MAX_IPC_FILE_BYTES} bytes.",
                )
            raw = file_path.read_text(encoding="utf-8")
            parsed = json.loads(raw)
            if not isinstance(parsed, dict):
                raise BridgeProtocolError(
                    "INVALID_JSON_OBJECT",
                    f"Expected JSON object in '{file_path.name}'.",
                )
            return parsed
        except (PermissionError, OSError) as exc:
            last_exc = exc
            time.sleep(retry_delay_sec * (attempt + 1))
        except json.JSONDecodeError as exc:
            raise BridgeProtocolError(
                "MALFORMED_JSON",
                f"Malformed JSON in '{file_path.name}': {exc}",
            ) from exc

    raise BridgeProtocolError(
        "FILE_READ_FAILED",
        f"Failed to read '{file_path.name}' after {max_retries} retries: {last_exc}",
    )


class BridgeIPCSession:
    """Manages an isolated, versioned app-private bridge IPC directory."""

    def __init__(self, ipc_root: Path, session_id: str | None = None) -> None:
        self.ipc_root = ipc_root.resolve()
        self.bridge_dir = self.ipc_root / "bridge"
        self.session_id = session_id or f"ams-{uuid.uuid4().hex[:12]}"
        self.ensure_directories()

    @property
    def requests_dir(self) -> Path:
        return self.bridge_dir / "requests"

    @property
    def processing_dir(self) -> Path:
        return self.bridge_dir / "processing"

    @property
    def responses_dir(self) -> Path:
        return self.bridge_dir / "responses"

    @property
    def quarantine_dir(self) -> Path:
        return self.bridge_dir / "quarantine"

    @property
    def state_dir(self) -> Path:
        return self.bridge_dir / "state"

    @property
    def logs_dir(self) -> Path:
        return self.bridge_dir / "logs"

    @property
    def heartbeat_path(self) -> Path:
        return self.state_dir / "heartbeat.json"

    def ensure_directories(self) -> None:
        for sub in IPC_SUBDIRS:
            (self.bridge_dir / sub).mkdir(parents=True, exist_ok=True)

    def request_path(self, request_id: str) -> Path:
        return self._safe_child(self.requests_dir, f"{request_id}.json")

    def processing_path(self, request_id: str) -> Path:
        return self._safe_child(self.processing_dir, f"{request_id}.json")

    def response_path(self, request_id: str) -> Path:
        return self._safe_child(self.responses_dir, f"{request_id}.json")

    def quarantine_file(self, src_path: Path, reason: str) -> Path | None:
        """Move a malformed or untrusted file into quarantine/ for forensics."""
        if not src_path.exists():
            return None
        dest = self.quarantine_dir / f"{int(time.time())}_{src_path.name}"
        try:
            shutil.move(str(src_path), str(dest))
            meta = dest.with_suffix(".reason.txt")
            meta.write_text(reason, encoding="utf-8")
            logger.warning("Quarantined IPC file %s -> %s (%s)", src_path.name, dest.name, reason)
            return dest
        except OSError as exc:
            logger.error("Failed to quarantine %s: %s", src_path, exc)
            return None

    def cleanup_stale_files(self, max_age_sec: float = 300.0) -> int:
        """Remove expired response/request temp files older than max_age_sec."""
        removed = 0
        now = time.time()
        for folder in (self.requests_dir, self.responses_dir):
            if not folder.exists():
                continue
            for item in folder.iterdir():
                if not item.is_file():
                    continue
                try:
                    if (now - item.stat().st_mtime) > max_age_sec:
                        item.unlink(missing_ok=True)
                        removed += 1
                except OSError:
                    pass
        return removed

    @staticmethod
    def _safe_child(parent: Path, filename: str) -> Path:
        if "/" in filename or "\\" in filename or ".." in filename or "\x00" in filename:
            raise BridgeSecurityError("PATH_TRAVERSAL", f"Unsafe IPC filename: {filename}")
        candidate = (parent / filename).resolve()
        if candidate.parent != parent.resolve():
            raise BridgeSecurityError("PATH_TRAVERSAL", f"Escaped IPC directory: {filename}")
        return candidate
