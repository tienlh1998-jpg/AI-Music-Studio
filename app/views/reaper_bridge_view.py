"""Phase 2 REAPER Bridge view supporting Live File-IPC and clearly-labeled Mock mode."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.ui.context import AppContext
from reaper_bridge.protocol.models import (
    BRIDGE_VERSION,
    PROTOCOL_VERSION,
    BridgeCommandResponse,
)


class ReaperBridgeView(QWidget):
    """Inspects, installs, connects, and controls REAPER via File-IPC or Mock adapter."""

    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.ctx = ctx
        self._track_counter = 1
        self._active_project_identity: str | None = None
        self._track_count: int = 0

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        # Header + Mode Selector
        header_row = QHBoxLayout()
        self.header_label = QLabel()
        self.header_label.setObjectName("ViewHeader")
        header_row.addWidget(self.header_label)
        header_row.addStretch(1)

        self.mode_label = QLabel()
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("Live File-IPC (Real REAPER)", "file_ipc")
        self.mode_combo.addItem("Mock Adapter (Simulated)", "mock")
        self.mode_combo.setCurrentIndex(
            0 if self.ctx.settings_manager.settings.reaper_bridge_mode == "file_ipc" else 1
        )
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)

        header_row.addWidget(self.mode_label)
        header_row.addWidget(self.mode_combo)
        layout.addLayout(header_row)

        # Mode Warning / Status Banner
        self.mode_banner = QLabel()
        self.mode_banner.setObjectName("MockBanner")
        self.mode_banner.setWordWrap(True)
        layout.addWidget(self.mode_banner)

        # Installation & Connection Info Grid
        info_card = QFrame()
        info_card.setProperty("card", True)
        grid = QGridLayout(info_card)
        grid.setContentsMargins(16, 12, 16, 12)
        grid.setSpacing(8)

        self.lbl_reaper_status = QLabel()
        self.lbl_bridge_status = QLabel()
        self.lbl_connection_status = QLabel()
        self.lbl_project_status = QLabel()
        for lbl in (
            self.lbl_reaper_status,
            self.lbl_bridge_status,
            self.lbl_connection_status,
            self.lbl_project_status,
        ):
            lbl.setWordWrap(True)

        grid.addWidget(self.lbl_reaper_status, 0, 0)
        grid.addWidget(self.lbl_bridge_status, 0, 1)
        grid.addWidget(self.lbl_connection_status, 1, 0)
        grid.addWidget(self.lbl_project_status, 1, 1)
        layout.addWidget(info_card)

        # Setup & Installation Actions
        setup_card = QFrame()
        setup_card.setProperty("card", True)
        setup_layout = QVBoxLayout(setup_card)
        setup_layout.setContentsMargins(16, 12, 16, 12)
        setup_layout.setSpacing(8)

        row_setup = QHBoxLayout()
        self.btn_detect = QPushButton()
        self.btn_detect.clicked.connect(self._detect_reaper)

        self.btn_select_exe = QPushButton()
        self.btn_select_exe.clicked.connect(self._select_reaper_exe)

        self.btn_launch_reaper = QPushButton()
        self.btn_launch_reaper.clicked.connect(self._launch_reaper)

        self.btn_install_bridge = QPushButton()
        self.btn_install_bridge.clicked.connect(self._install_bridge)

        self.btn_instructions = QPushButton()
        self.btn_instructions.clicked.connect(self._show_instructions)

        self.btn_open_logs = QPushButton()
        self.btn_open_logs.clicked.connect(self._open_bridge_logs)

        for btn in (
            self.btn_detect,
            self.btn_select_exe,
            self.btn_launch_reaper,
            self.btn_install_bridge,
            self.btn_instructions,
            self.btn_open_logs,
        ):
            row_setup.addWidget(btn)
        row_setup.addStretch(1)
        setup_layout.addLayout(row_setup)

        # Connection & Command Actions
        row_conn = QHBoxLayout()
        self.btn_connect = QPushButton()
        self.btn_connect.setProperty("primary", True)
        self.btn_connect.clicked.connect(self._connect)

        self.btn_disconnect = QPushButton()
        self.btn_disconnect.clicked.connect(self._disconnect)

        self.btn_test_conn = QPushButton()
        self.btn_test_conn.clicked.connect(lambda: self._run_command("ping"))

        self.btn_refresh_project = QPushButton()
        self.btn_refresh_project.clicked.connect(lambda: self._run_command("get_project_info"))

        self.btn_list_tracks = QPushButton()
        self.btn_list_tracks.clicked.connect(lambda: self._run_command("list_tracks"))

        for btn in (
            self.btn_connect,
            self.btn_disconnect,
            self.btn_test_conn,
            self.btn_refresh_project,
            self.btn_list_tracks,
        ):
            row_conn.addWidget(btn)
        row_conn.addStretch(1)
        setup_layout.addLayout(row_conn)

        row_mut = QHBoxLayout()
        self.btn_create_track = QPushButton()
        self.btn_create_track.clicked.connect(self._create_test_track)

        self.btn_import_audio = QPushButton()
        self.btn_import_audio.clicked.connect(self._import_audio)

        self.btn_import_stems = QPushButton()
        self.btn_import_stems.clicked.connect(self._import_project_stems)

        self.btn_undo = QPushButton()
        self.btn_undo.clicked.connect(lambda: self._run_command("undo"))

        self.btn_redo = QPushButton()
        self.btn_redo.clicked.connect(lambda: self._run_command("redo"))

        for btn in (
            self.btn_create_track,
            self.btn_import_audio,
            self.btn_import_stems,
            self.btn_undo,
            self.btn_redo,
        ):
            row_mut.addWidget(btn)
        row_mut.addStretch(1)
        setup_layout.addLayout(row_mut)

        layout.addWidget(setup_card)

        # JSON Response & Capabilities Output
        resp_card = QFrame()
        resp_card.setProperty("card", True)
        resp_layout = QVBoxLayout(resp_card)
        resp_layout.setContentsMargins(16, 12, 16, 12)
        resp_layout.setSpacing(6)

        self.response_title = QLabel()
        self.response_title.setObjectName("SectionTitle")
        resp_layout.addWidget(self.response_title)

        self.response_output = QPlainTextEdit()
        self.response_output.setReadOnly(True)
        resp_layout.addWidget(self.response_output)
        layout.addWidget(resp_card, stretch=1)

        self.ctx.signals.language_changed.connect(lambda _: self.retranslate())
        self.ctx.signals.reaper_status_changed.connect(lambda *_: self._refresh_ui_state())
        self.ctx.signals.project_changed.connect(lambda _: self._refresh_ui_state())

        self.retranslate()
        self._refresh_ui_state()

    def _on_mode_changed(self) -> None:
        mode = str(self.mode_combo.currentData())
        self.ctx.set_bridge_mode(mode)
        self._active_project_identity = None
        self._track_count = 0
        self._refresh_ui_state()

    def _detect_reaper(self) -> None:
        self.ctx.refresh_reaper_detection()
        self._refresh_ui_state()

    def _select_reaper_exe(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select reaper.exe",
            r"C:\Program Files",
            "REAPER Executable (reaper.exe);;Executable (*.exe)",
        )
        if not path:
            return
        self.ctx.settings_manager.update(reaper_executable_path=path)
        self.ctx.refresh_reaper_detection()
        self._refresh_ui_state()

    def _launch_reaper(self) -> None:
        exe = self.ctx.reaper_info.executable_path
        if not exe or not Path(exe).is_file():
            QMessageBox.warning(self, "REAPER", "REAPER executable not found.")
            return
        try:
            subprocess.Popen([exe])
        except OSError as exc:
            QMessageBox.warning(self, "REAPER", f"Failed to launch REAPER: {exc}")

    def _install_bridge(self) -> None:
        res_dir = self.ctx.reaper_info.resource_dir
        if not res_dir:
            chosen = QFileDialog.getExistingDirectory(
                self, "Select REAPER Resource Directory (contains Scripts/)"
            )
            if not chosen:
                return
            res_dir = chosen

        ipc_dir = Path(self.ctx.settings_manager.settings.ipc_directory)
        preview = self.ctx.bridge_installer.preview_install(Path(res_dir), ipc_dir)
        files_text = "\n".join(f"• {f['filename']}" for f in preview.files_to_install)
        reply = QMessageBox.question(
            self,
            "Install REAPER Bridge",
            f"Install AI Music Studio Bridge v{preview.bridge_version} into:\n"
            f"{preview.target_dir}\n\n"
            f"Files:\n{files_text}\n\n"
            "Only AI Music Studio bridge files will be written. Proceed?",
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        status = self.ctx.bridge_installer.install(Path(res_dir), ipc_dir, approved=True)
        QMessageBox.information(
            self,
            "Install REAPER Bridge",
            f"Installed v{status.installed_version} (hashes_valid={status.hashes_valid}).\n"
            "Load Scripts/AI Music Studio/ams_bridge.lua in REAPER Action List and Run it.",
        )
        self._refresh_ui_state()

    def _show_instructions(self) -> None:
        res_dir = (
            Path(self.ctx.reaper_info.resource_dir)
            if self.ctx.reaper_info.resource_dir
            else None
        )
        ipc_dir = Path(self.ctx.settings_manager.settings.ipc_directory)
        text = self.ctx.bridge_installer.manual_setup_instructions(
            res_dir, ipc_dir, language=self.ctx.i18n.language
        )
        QMessageBox.information(self, "REAPER Bridge Setup", text)

    def _open_bridge_logs(self) -> None:
        log_dir = Path(self.ctx.settings_manager.settings.ipc_directory) / "bridge" / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            os.startfile(str(log_dir))  # type: ignore[attr-defined]

    def _connect(self) -> None:
        ok = self.ctx.reaper_bridge.connect()
        self.ctx.signals.reaper_status_changed.emit(ok, self.ctx.reaper_bridge.is_mock)
        if ok:
            self._run_command("get_project_info")
        else:
            hb = self.ctx.reaper_bridge.get_heartbeat_status()
            msg = hb.error if hb else "Connection failed."
            self.response_output.setPlainText(f"LIVE CONNECTION FAILED:\n{msg}")
        self._refresh_ui_state()

    def _disconnect(self) -> None:
        self.ctx.reaper_bridge.disconnect()
        self.ctx.signals.reaper_status_changed.emit(False, self.ctx.reaper_bridge.is_mock)
        self.response_output.setPlainText("Disconnected.")
        self._refresh_ui_state()

    def _run_command(self, command: str) -> None:
        resp = self.ctx.reaper_bridge.execute(
            command, project_identity=self._active_project_identity
        )
        self._handle_response(resp)

    def _create_test_track(self) -> None:
        resp = self.ctx.reaper_bridge.create_track(
            f"AMS Track {self._track_counter}",
            project_identity=self._active_project_identity,
        )
        self._track_counter += 1
        self._handle_response(resp)

    def _import_audio(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Audio File to Import into REAPER",
            "",
            "Audio Files (*.wav *.flac *.mp3 *.ogg *.aiff);;All Files (*.*)",
        )
        if not path:
            return
        resp = self.ctx.reaper_bridge.import_audio(
            file_path=path,
            track_name=Path(path).stem,
            position_sec=0.0,
            project_identity=self._active_project_identity,
        )
        self._handle_response(resp)

    def _import_project_stems(self) -> None:
        proj = self.ctx.current_project
        if proj is None:
            QMessageBox.warning(self, "Project", self.ctx.i18n.t("status.no_project"))
            return
        try:
            resp = self.ctx.project_manager.import_stems_to_reaper(
                proj.id,
                self.ctx.reaper_bridge,
                align_to_sec=0.0,
                project_identity=self._active_project_identity,
            )
            self.ctx.refresh_current_project()
            self._handle_response(resp)
        except Exception as exc:
            QMessageBox.warning(self, "Import Stems", str(exc))

    def _handle_response(self, response: BridgeCommandResponse) -> None:
        if response.ok:
            if "project_identity" in response.data:
                self._active_project_identity = str(response.data["project_identity"])
            if "track_count" in response.data:
                self._track_count = int(response.data["track_count"])
        self.response_output.setPlainText(response.model_dump_json(indent=2))
        self._refresh_ui_state()

    def _refresh_ui_state(self) -> None:
        info = self.ctx.reaper_info
        bridge = self.ctx.reaper_bridge
        connected = bridge.is_connected()
        is_mock = bridge.is_mock

        reaper_line = (
            f"REAPER: {'Installed' if info.installed else 'NOT INSTALLED'}\n"
            f"Path: {info.executable_path or '—'}\n"
            f"Version: {info.version or '—'} ({info.architecture or '—'}) | "
            f"Portable: {info.is_portable}"
        )
        self.lbl_reaper_status.setText(reaper_line)

        install_status_str = "Not Installed"
        if info.resource_dir:
            st = self.ctx.bridge_installer.inspect_installed(Path(info.resource_dir))
            if st.installed:
                install_status_str = f"Installed v{st.installed_version} (hashes_ok={st.hashes_valid})"
        self.lbl_bridge_status.setText(
            f"Bridge Scripts: {install_status_str}\n"
            f"Bridge Version: {BRIDGE_VERSION} | Protocol: {PROTOCOL_VERSION}\n"
            f"Mode: {'MOCK (Simulated)' if is_mock else 'LIVE File-IPC'}"
        )

        hb = bridge.get_heartbeat_status()
        hb_text = (
            f"Alive (age {hb.age_sec}s)"
            if (hb and hb.alive)
            else (hb.error if hb else "N/A (Mock Mode)")
        )
        caps = bridge.get_capabilities()
        self.lbl_connection_status.setText(
            f"Connection: {'Connected' if connected else 'Disconnected'}\n"
            f"Heartbeat: {hb_text}\n"
            f"Capabilities: {len(caps)} allowlisted command(s)"
        )

        self.lbl_project_status.setText(
            f"Target REAPER Project: {self._active_project_identity or '(Query after connect)'}\n"
            f"Track Count: {self._track_count}\n"
            f"Studio Project: {self.ctx.current_project.name if self.ctx.current_project else 'None'}"
        )

        if is_mock:
            self.mode_banner.setText(self.ctx.i18n.t("reaper.mock_banner"))
        else:
            self.mode_banner.setText(
                "LIVE FILE-IPC MODE: Communicates with real REAPER via ams_bridge.lua. "
                "Never falls back to Mock mode silently."
            )

        # Enable actions only when requirements are satisfied
        self.btn_launch_reaper.setEnabled(info.installed)
        self.btn_disconnect.setEnabled(connected)
        for btn in (
            self.btn_test_conn,
            self.btn_refresh_project,
            self.btn_list_tracks,
            self.btn_create_track,
            self.btn_import_audio,
            self.btn_undo,
            self.btn_redo,
        ):
            btn.setEnabled(connected)
        self.btn_import_stems.setEnabled(
            connected and self.ctx.current_project is not None and len(self.ctx.current_project.assets) > 0
        )

    def retranslate(self) -> None:
        t = self.ctx.i18n.t
        vi = self.ctx.i18n.language == "vi"
        self.header_label.setText(t("reaper.title"))
        self.mode_label.setText("Chế độ:" if vi else "Mode:")
        self.btn_detect.setText("Quét REAPER" if vi else "Detect REAPER")
        self.btn_select_exe.setText("Chọn reaper.exe..." if vi else "Select reaper.exe...")
        self.btn_launch_reaper.setText("Mở REAPER" if vi else "Launch REAPER")
        self.btn_install_bridge.setText("Cài đặt Cầu nối..." if vi else "Install Bridge...")
        self.btn_instructions.setText("Hướng dẫn cài đặt" if vi else "Setup Instructions")
        self.btn_open_logs.setText("Mở Nhật ký Bridge" if vi else "Open Bridge Logs")
        self.btn_connect.setText("Kết nối" if vi else "Connect")
        self.btn_disconnect.setText(t("reaper.btn_disconnect"))
        self.btn_test_conn.setText("Kiểm tra kết nối" if vi else "Test Connection")
        self.btn_refresh_project.setText("Làm mới Dự án" if vi else "Refresh Project")
        self.btn_list_tracks.setText("Danh sách Track" if vi else "List Tracks")
        self.btn_create_track.setText("Tạo Track thử" if vi else "Create Test Track")
        self.btn_import_audio.setText("Nhập Audio..." if vi else "Import Audio...")
        self.btn_import_stems.setText("Nhập Stems dự án" if vi else "Import Project Stems")
        self.btn_undo.setText(t("reaper.btn_undo"))
        self.btn_redo.setText(t("reaper.btn_redo"))
        self.response_title.setText(t("reaper.response_title"))
        self._refresh_ui_state()
