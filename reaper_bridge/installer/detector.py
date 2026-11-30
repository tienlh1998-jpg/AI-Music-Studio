"""Detailed REAPER installation, portable mode, and running-process detector."""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import psutil

STANDARD_WINDOWS_REAPER_PATHS = (
    Path(r"C:\Program Files\REAPER (x64)\reaper.exe"),
    Path(r"C:\Program Files\REAPER\reaper.exe"),
    Path(r"C:\Program Files (x86)\REAPER\reaper.exe"),
    Path(r"D:\REAPER\reaper.exe"),
    Path(r"D:\Program Files\REAPER (x64)\reaper.exe"),
)


@dataclass(frozen=True)
class ReaperInstallationInfo:
    """Measured details of an independently installed REAPER DAW."""

    installed: bool
    executable_path: str | None = None
    version: str | None = None
    architecture: str | None = None
    resource_dir: str | None = None
    is_portable: bool = False
    running_pids: list[int] = field(default_factory=list)
    notes: str = ""


def _read_windows_exe_version(exe_path: Path) -> str | None:
    if os.name != "nt" or not exe_path.is_file():
        return None
    try:
        res = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                f"(Get-Item -LiteralPath '{exe_path}').VersionInfo.ProductVersion",
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        ver = res.stdout.strip()
        return ver or None
    except Exception:
        return None


def _detect_running_reaper() -> tuple[list[int], Path | None]:
    pids: list[int] = []
    exe_path: Path | None = None
    for proc in psutil.process_iter(attrs=["pid", "name", "exe"]):
        try:
            name = (proc.info.get("name") or "").lower()
            if name in {"reaper.exe", "reaper"}:
                pids.append(int(proc.info["pid"]))
                if exe_path is None and proc.info.get("exe"):
                    exe_path = Path(proc.info["exe"])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return pids, exe_path


def _detect_architecture(exe_path: Path) -> str:
    lower = str(exe_path).lower()
    if "(x86)" in lower:
        return "x86"
    if "(x64)" in lower:
        return "x64"
    return "x64" if os.environ.get("PROCESSOR_ARCHITECTURE", "").endswith("64") else "unknown"


def _detect_resource_dir(exe_path: Path | None) -> tuple[str | None, bool]:
    # Portable REAPER places reaper.ini alongside reaper.exe
    if exe_path is not None and (exe_path.parent / "reaper.ini").is_file():
        return str(exe_path.parent.resolve()), True

    app_data = os.environ.get("APPDATA")
    if app_data:
        std_res = Path(app_data) / "REAPER"
        if std_res.is_dir():
            return str(std_res.resolve()), False
    return None, False


def detect_reaper_installation(configured_exe_path: str = "") -> ReaperInstallationInfo:
    """Detect REAPER executable, version, architecture, resource directory, and running PIDs."""
    running_pids, running_exe = _detect_running_reaper()

    candidates: list[Path] = []
    if configured_exe_path and configured_exe_path.strip():
        candidates.append(Path(configured_exe_path.strip()))
    if running_exe is not None:
        candidates.append(running_exe)

    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        candidates.append(Path(local_app) / "REAPER" / "reaper.exe")
    candidates.extend(STANDARD_WINDOWS_REAPER_PATHS)

    on_path = shutil.which("reaper")
    if on_path:
        candidates.append(Path(on_path))

    found_exe: Path | None = None
    for cand in candidates:
        if cand.is_file():
            found_exe = cand.resolve()
            break

    resource_dir, is_portable = _detect_resource_dir(found_exe)

    if found_exe is None:
        return ReaperInstallationInfo(
            installed=False,
            executable_path=None,
            version=None,
            architecture=None,
            resource_dir=resource_dir,
            is_portable=False,
            running_pids=running_pids,
            notes=(
                "REAPER was not found on this machine. Install official REAPER from "
                "https://www.reaper.fm/download.php or select reaper.exe manually."
            ),
        )

    return ReaperInstallationInfo(
        installed=True,
        executable_path=str(found_exe),
        version=_read_windows_exe_version(found_exe),
        architecture=_detect_architecture(found_exe),
        resource_dir=resource_dir,
        is_portable=is_portable,
        running_pids=running_pids,
        notes="Detected independently installed REAPER.",
    )
