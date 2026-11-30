"""Safe, approval-gated installer for AI Music Studio's REAPER Lua Bridge scripts."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from core.logging.logger import get_logger
from reaper_bridge.protocol.models import BRIDGE_VERSION, PROTOCOL_VERSION

logger = get_logger("reaper_bridge.installer")

BRIDGE_FOLDER_NAME = "AI Music Studio"
MANIFEST_FILENAME = "ams_bridge_manifest.json"
CONFIG_FILENAME = "ams_bridge_config.json"

LUA_SOURCE_FILES = (
    "ams_bridge.lua",
    "ams_dispatcher.lua",
    "ams_commands.lua",
    "ams_json.lua",
    "ams_state.lua",
)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


@dataclass(frozen=True)
class BridgeInstallPreview:
    """Preview of files that will be written into REAPER's Scripts directory."""

    target_dir: str
    bridge_version: str
    protocol_version: str
    files_to_install: list[dict[str, str]]
    will_backup_existing: bool


@dataclass(frozen=True)
class BridgeInstallStatus:
    """Measured installation and integrity status of the Lua Bridge scripts."""

    installed: bool
    target_dir: str
    installed_version: str | None = None
    protocol_version: str | None = None
    hashes_valid: bool = False
    missing_files: list[str] = field(default_factory=list)
    modified_files: list[str] = field(default_factory=list)


class ReaperBridgeInstaller:
    """Installs, updates, verifies, and uninstalls only AI Music Studio bridge files."""

    def __init__(self, lua_source_dir: Path | None = None) -> None:
        self.lua_source_dir = (
            lua_source_dir
            if lua_source_dir is not None
            else Path(__file__).resolve().parent.parent / "lua"
        )

    def target_scripts_dir(self, reaper_resource_dir: Path) -> Path:
        return reaper_resource_dir.resolve() / "Scripts" / BRIDGE_FOLDER_NAME

    def preview_install(
        self, reaper_resource_dir: Path, ipc_directory: Path
    ) -> BridgeInstallPreview:
        target_dir = self.target_scripts_dir(reaper_resource_dir)
        files: list[dict[str, str]] = []
        for fname in LUA_SOURCE_FILES:
            src = self.lua_source_dir / fname
            if not src.is_file():
                raise FileNotFoundError(f"Missing Lua bridge source file: {src}")
            files.append(
                {
                    "filename": fname,
                    "target_path": str(target_dir / fname),
                    "sha256": _sha256_file(src),
                }
            )

        cfg_bytes = self._build_config_bytes(ipc_directory)
        files.append(
            {
                "filename": CONFIG_FILENAME,
                "target_path": str(target_dir / CONFIG_FILENAME),
                "sha256": _sha256_bytes(cfg_bytes),
            }
        )
        return BridgeInstallPreview(
            target_dir=str(target_dir),
            bridge_version=BRIDGE_VERSION,
            protocol_version=PROTOCOL_VERSION,
            files_to_install=files,
            will_backup_existing=(target_dir / MANIFEST_FILENAME).is_file(),
        )

    def install(
        self,
        reaper_resource_dir: Path,
        ipc_directory: Path,
        approved: bool = False,
    ) -> BridgeInstallStatus:
        """Install owned Lua bridge scripts after explicit user approval."""
        if not approved:
            raise PermissionError(
                "Explicit user approval (approved=True) is required before writing "
                "to the REAPER resource directory."
            )

        target_dir = self.target_scripts_dir(reaper_resource_dir)
        target_dir.mkdir(parents=True, exist_ok=True)

        # Backup previous owned bridge files if already installed
        if (target_dir / MANIFEST_FILENAME).is_file():
            stamp = datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup_dir = target_dir / "backups" / stamp
            backup_dir.mkdir(parents=True, exist_ok=True)
            for fname in (*LUA_SOURCE_FILES, CONFIG_FILENAME, MANIFEST_FILENAME):
                existing = target_dir / fname
                if existing.is_file():
                    shutil.copy2(existing, backup_dir / fname)
            logger.info("Backed up previous REAPER Bridge scripts to %s", backup_dir)

        installed_hashes: dict[str, str] = {}
        for fname in LUA_SOURCE_FILES:
            src = self.lua_source_dir / fname
            dst = target_dir / fname
            expected = _sha256_file(src)
            shutil.copy2(src, dst)
            actual = _sha256_file(dst)
            if actual != expected:
                raise IOError(f"Checksum mismatch after installing {fname}")
            installed_hashes[fname] = actual

        cfg_bytes = self._build_config_bytes(ipc_directory)
        cfg_dst = target_dir / CONFIG_FILENAME
        cfg_dst.write_bytes(cfg_bytes)
        installed_hashes[CONFIG_FILENAME] = _sha256_file(cfg_dst)

        manifest = {
            "bridge_version": BRIDGE_VERSION,
            "protocol_version": PROTOCOL_VERSION,
            "installed_at": datetime.now(tz=timezone.utc).isoformat(),
            "owned_files": installed_hashes,
        }
        manifest_dst = target_dir / MANIFEST_FILENAME
        tmp_manifest = manifest_dst.with_suffix(".json.tmp")
        tmp_manifest.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        os.replace(tmp_manifest, manifest_dst)

        logger.info("Installed REAPER Bridge v%s into %s", BRIDGE_VERSION, target_dir)
        return self.inspect_installed(reaper_resource_dir)

    def inspect_installed(self, reaper_resource_dir: Path) -> BridgeInstallStatus:
        target_dir = self.target_scripts_dir(reaper_resource_dir)
        manifest_path = target_dir / MANIFEST_FILENAME
        if not manifest_path.is_file():
            return BridgeInstallStatus(installed=False, target_dir=str(target_dir))

        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            return BridgeInstallStatus(
                installed=True,
                target_dir=str(target_dir),
                hashes_valid=False,
                modified_files=[MANIFEST_FILENAME],
            )

        owned: dict[str, str] = manifest.get("owned_files", {})
        missing: list[str] = []
        modified: list[str] = []
        for fname, expected_sha in owned.items():
            fpath = target_dir / fname
            if not fpath.is_file():
                missing.append(fname)
            elif _sha256_file(fpath) != expected_sha:
                modified.append(fname)

        return BridgeInstallStatus(
            installed=True,
            target_dir=str(target_dir),
            installed_version=manifest.get("bridge_version"),
            protocol_version=manifest.get("protocol_version"),
            hashes_valid=(not missing and not modified),
            missing_files=missing,
            modified_files=modified,
        )

    def uninstall(self, reaper_resource_dir: Path, approved: bool = False) -> list[str]:
        """Remove ONLY files owned by AI Music Studio recorded in the manifest."""
        if not approved:
            raise PermissionError("Explicit user approval is required to uninstall bridge files.")
        target_dir = self.target_scripts_dir(reaper_resource_dir)
        manifest_path = target_dir / MANIFEST_FILENAME
        if not manifest_path.is_file():
            return []

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        removed: list[str] = []
        for fname in list(manifest.get("owned_files", {}).keys()):
            fpath = target_dir / fname
            if fpath.is_file():
                fpath.unlink()
                removed.append(fname)
        manifest_path.unlink(missing_ok=True)
        removed.append(MANIFEST_FILENAME)
        logger.info("Uninstalled owned REAPER Bridge files from %s", target_dir)
        return removed

    @staticmethod
    def _build_config_bytes(ipc_directory: Path) -> bytes:
        payload = {
            "ipc_directory": str(ipc_directory.resolve()),
            "protocol_version": PROTOCOL_VERSION,
            "bridge_version": BRIDGE_VERSION,
            "verbose_console": False,
        }
        return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")

    @staticmethod
    def manual_setup_instructions(
        reaper_resource_dir: Path | None, ipc_directory: Path, language: str = "vi"
    ) -> str:
        scripts_path = (
            str(reaper_resource_dir / "Scripts" / BRIDGE_FOLDER_NAME / "ams_bridge.lua")
            if reaper_resource_dir
            else r"%APPDATA%\REAPER\Scripts\AI Music Studio\ams_bridge.lua"
        )
        if language == "vi":
            return (
                "Hướng dẫn chạy Cầu nối REAPER thủ công:\n"
                "1. Cài đặt REAPER chính thức từ https://www.reaper.fm/download.php.\n"
                "2. Nhấn 'Cài đặt Cầu nối' (hoặc sao chép 5 tệp Lua vào thư mục Scripts/AI Music Studio).\n"
                f"3. Mở REAPER → Actions → Show action list... → New action → Load ReaScript...\n"
                f"4. Chọn tệp: {scripts_path}\n"
                "5. Chọn script 'ams_bridge.lua' và nhấn Run (chạy nền bằng reaper.defer).\n"
                f"6. Quay lại AI Music Studio, chọn chế độ Live File-IPC (thư mục IPC: {ipc_directory}) và nhấn Kết nối."
            )
        return (
            "Manual REAPER Bridge Setup Instructions:\n"
            "1. Install official REAPER from https://www.reaper.fm/download.php.\n"
            "2. Click 'Install Bridge' (or copy the 5 Lua files into Scripts/AI Music Studio).\n"
            "3. Open REAPER → Actions → Show action list... → New action → Load ReaScript...\n"
            f"4. Select: {scripts_path}\n"
            "5. Select 'ams_bridge.lua' and click Run (runs persistently via reaper.defer).\n"
            f"6. Return to AI Music Studio, select Live File-IPC mode (IPC dir: {ipc_directory}), and click Connect."
        )
