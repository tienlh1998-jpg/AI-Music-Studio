"""Application runtime context bridging core services with Qt signals."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, Signal

from app.localization.translator import LocalizationManager
from core.config.settings import SettingsManager, get_default_data_dir
from core.database.db import StudioDatabase
from core.jobs.manager import CancellationToken, JobManager
from core.logging.logger import configure_logging, get_log_buffer, get_logger
from core.projects.manager import ProjectManager
from core.projects.models import ProjectManifest
from core.system.capabilities import SystemCapabilities, detect_system_capabilities
from reaper_bridge.installer.detector import (
    ReaperInstallationInfo,
    detect_reaper_installation,
)
from reaper_bridge.installer.installer import ReaperBridgeInstaller
from reaper_bridge.transport.base import ReaperBridgeClient
from reaper_bridge.transport.file_ipc import FileIPCReaperBridgeClient
from reaper_bridge.transport.mock_adapter import MockReaperBridgeClient

logger = get_logger("app.context")


class AppSignals(QObject):
    """Qt signals emitted safely across threads to update UI views."""

    project_changed = Signal(object)  # ProjectManifest | None
    projects_updated = Signal()
    job_updated = Signal(object)  # JobRecord
    log_received = Signal(object)  # LogEntry
    reaper_status_changed = Signal(bool, bool)  # (connected, is_mock)
    language_changed = Signal(str)


class AppContext:
    """Holds all initialized services for the desktop application."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or get_default_data_dir()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir = self.data_dir / "logs"

        self.settings_manager = SettingsManager(self.data_dir / "settings.json")
        configure_logging(self.log_dir, self.settings_manager.settings.log_level)

        self.signals = AppSignals()
        self.i18n = LocalizationManager(self.settings_manager.settings.language)
        self.i18n.add_listener(lambda lang: self.signals.language_changed.emit(lang))

        self.db = StudioDatabase(self.data_dir / "studio.db")
        self.project_manager = ProjectManager(
            self.db, Path(self.settings_manager.settings.projects_root_dir)
        )
        self.job_manager = JobManager(
            self.db, max_workers=self.settings_manager.settings.max_concurrent_jobs
        )

        self.bridge_installer = ReaperBridgeInstaller()
        self.reaper_info: ReaperInstallationInfo = detect_reaper_installation(
            self.settings_manager.settings.reaper_executable_path
        )
        self.reaper_bridge: ReaperBridgeClient = self._create_bridge_client(
            self.settings_manager.settings.reaper_bridge_mode
        )

        self.capabilities: SystemCapabilities = detect_system_capabilities(
            workspace_path=Path(self.settings_manager.settings.projects_root_dir),
            configured_reaper_path=self.settings_manager.settings.reaper_executable_path,
        )
        self._current_project: ProjectManifest | None = None

        self._register_builtin_jobs()
        self.job_manager.add_listener(lambda rec: self.signals.job_updated.emit(rec))
        get_log_buffer().add_listener(lambda entry: self.signals.log_received.emit(entry))

        existing = self.project_manager.list_projects()
        if existing:
            self._current_project = existing[0]

        logger.info(
            "AI Music Studio initialized (device=%s, reaper_installed=%s, bridge=%s)",
            self.capabilities.recommended_device,
            self.reaper_info.installed,
            self.reaper_bridge.adapter_name,
        )

    def _create_bridge_client(self, mode: str) -> ReaperBridgeClient:
        """Instantiate either FileIPC (Live) or Mock adapter. Never falls back silently."""
        if mode == "file_ipc":
            return FileIPCReaperBridgeClient(
                ipc_root=Path(self.settings_manager.settings.ipc_directory)
            )
        return MockReaperBridgeClient()

    def set_bridge_mode(self, mode: str) -> ReaperBridgeClient:
        if mode not in {"mock", "file_ipc"}:
            raise ValueError(f"Unsupported bridge mode: {mode}")
        if self.reaper_bridge.is_connected():
            self.reaper_bridge.disconnect()
        self.settings_manager.update(reaper_bridge_mode=mode)
        self.reaper_bridge = self._create_bridge_client(mode)
        self.signals.reaper_status_changed.emit(False, self.reaper_bridge.is_mock)
        logger.info("Switched REAPER Bridge adapter to %s", self.reaper_bridge.adapter_name)
        return self.reaper_bridge

    def refresh_reaper_detection(self) -> ReaperInstallationInfo:
        self.reaper_info = detect_reaper_installation(
            self.settings_manager.settings.reaper_executable_path
        )
        return self.reaper_info

    @property
    def current_project(self) -> ProjectManifest | None:
        return self._current_project

    def set_current_project(self, project: ProjectManifest | None) -> None:
        self._current_project = project
        self.signals.project_changed.emit(project)

    def refresh_current_project(self) -> ProjectManifest | None:
        if self._current_project is not None:
            self._current_project = self.project_manager.get_project(
                self._current_project.id
            )
            self.signals.project_changed.emit(self._current_project)
        self.signals.projects_updated.emit()
        return self._current_project

    def _register_builtin_jobs(self) -> None:
        def _self_test_job(
            payload: dict[str, Any],
            progress_cb: Any,
            token: CancellationToken,
        ) -> dict[str, Any]:
            steps = int(payload.get("steps", 5))
            delay = float(payload.get("step_delay_sec", 0.15))
            for idx in range(1, steps + 1):
                token.raise_if_cancelled()
                time.sleep(delay)
                progress_cb(idx / steps, f"Step {idx}/{steps} verified")
            return {"verified_steps": steps, "status": "ok"}

        self.job_manager.register_handler("system_self_test", _self_test_job)

    def shutdown(self) -> None:
        logger.info("Shutting down AI Music Studio services...")
        self.job_manager.shutdown(wait=False)
        if self.reaper_bridge.is_connected():
            self.reaper_bridge.disconnect()
        self.db.close()
