"""Real-time hardware, runtime, and external tool capability detection."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import psutil

STANDARD_REAPER_WINDOWS_PATHS = (
    Path(r"C:\Program Files\REAPER (x64)\reaper.exe"),
    Path(r"C:\Program Files\REAPER\reaper.exe"),
    Path(r"C:\Program Files (x86)\REAPER\reaper.exe"),
)


@dataclass(frozen=True)
class SystemCapabilities:
    """Measured capabilities of the local workstation."""

    os_name: str
    os_version: str
    architecture: str
    python_version: str
    cpu_name: str
    cpu_cores_physical: int
    cpu_cores_logical: int
    ram_total_gb: float
    ram_available_gb: float
    disk_free_gb: float
    gpu_name: str
    cuda_available: bool
    vram_total_gb: float | None
    recommended_device: str
    ffmpeg_path: str | None
    ffprobe_path: str | None
    reaper_path: str | None
    ollama_path: str | None


def _detect_nvidia_gpu() -> tuple[bool, str | None, float | None]:
    nvidia_smi = shutil.which("nvidia-smi")
    if not nvidia_smi:
        return False, None, None
    try:
        result = subprocess.run(
            [
                nvidia_smi,
                "--query-gpu=name,memory.total",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if result.returncode == 0 and result.stdout.strip():
            first_line = result.stdout.strip().splitlines()[0]
            parts = [p.strip() for p in first_line.split(",")]
            gpu_name = parts[0] if parts else "NVIDIA GPU"
            vram_gb = round(float(parts[1]) / 1024.0, 2) if len(parts) > 1 else None
            return True, gpu_name, vram_gb
    except Exception:
        pass
    return False, None, None


def detect_reaper_executable(configured_path: str = "") -> str | None:
    """Locate an independently installed REAPER executable without modifying anything."""
    candidates: list[Path] = []
    if configured_path:
        candidates.append(Path(configured_path))
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidates.append(Path(local_app_data) / "REAPER" / "reaper.exe")
    candidates.extend(STANDARD_REAPER_WINDOWS_PATHS)

    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)

    on_path = shutil.which("reaper")
    return on_path


def detect_system_capabilities(
    workspace_path: Path | None = None,
    configured_reaper_path: str = "",
) -> SystemCapabilities:
    """Inspect real local hardware and installed tools."""
    target_path = workspace_path or Path.cwd()
    if not target_path.exists():
        target_path = Path.cwd()

    vm = psutil.virtual_memory()
    disk = psutil.disk_usage(str(target_path))

    cuda_available, nvidia_name, vram_gb = _detect_nvidia_gpu()
    gpu_name = nvidia_name or "CPU-only / No NVIDIA CUDA GPU detected"

    return SystemCapabilities(
        os_name=platform.system(),
        os_version=platform.version(),
        architecture=platform.machine(),
        python_version=platform.python_version(),
        cpu_name=platform.processor() or "Unknown CPU",
        cpu_cores_physical=psutil.cpu_count(logical=False) or 1,
        cpu_cores_logical=psutil.cpu_count(logical=True) or 1,
        ram_total_gb=round(vm.total / (1024**3), 2),
        ram_available_gb=round(vm.available / (1024**3), 2),
        disk_free_gb=round(disk.free / (1024**3), 2),
        gpu_name=gpu_name,
        cuda_available=cuda_available,
        vram_total_gb=vram_gb,
        recommended_device="cuda" if cuda_available else "cpu",
        ffmpeg_path=shutil.which("ffmpeg"),
        ffprobe_path=shutil.which("ffprobe"),
        reaper_path=detect_reaper_executable(configured_reaper_path),
        ollama_path=shutil.which("ollama"),
    )
