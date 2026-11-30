"""Dashboard view displaying current project, real hardware status, REAPER status, and jobs."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.ui.context import AppContext
from core.jobs.manager import JobRecord


class DashboardView(QWidget):
    """Main workstation overview."""

    def __init__(self, ctx: AppContext, navigate_to: object) -> None:
        super().__init__()
        self.ctx = ctx
        self._navigate_to = navigate_to

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        self.header_label = QLabel()
        self.header_label.setObjectName("ViewHeader")
        layout.addWidget(self.header_label)

        # Top summary cards
        grid = QGridLayout()
        grid.setSpacing(14)

        self.project_card, self.project_card_title, self.project_card_body = self._make_card()
        self.hw_card, self.hw_card_title, self.hw_card_body = self._make_card()
        self.reaper_card, self.reaper_card_title, self.reaper_card_body = self._make_card()

        grid.addWidget(self.project_card, 0, 0)
        grid.addWidget(self.hw_card, 0, 1)
        grid.addWidget(self.reaper_card, 0, 2)
        layout.addLayout(grid)

        # Quick actions bar
        actions_card = QFrame()
        actions_card.setProperty("card", True)
        actions_layout = QVBoxLayout(actions_card)
        actions_layout.setContentsMargins(16, 14, 16, 14)
        actions_layout.setSpacing(10)

        self.quick_actions_title = QLabel()
        self.quick_actions_title.setObjectName("SectionTitle")
        actions_layout.addWidget(self.quick_actions_title)

        btn_row = QHBoxLayout()
        self.btn_manage_projects = QPushButton()
        self.btn_manage_projects.setProperty("primary", True)
        self.btn_manage_projects.clicked.connect(lambda: self._navigate_to("projects"))

        self.btn_test_job = QPushButton()
        self.btn_test_job.clicked.connect(self._run_self_test_job)

        self.btn_reaper_ping = QPushButton()
        self.btn_reaper_ping.clicked.connect(lambda: self._navigate_to("reaper_bridge"))

        btn_row.addWidget(self.btn_manage_projects)
        btn_row.addWidget(self.btn_test_job)
        btn_row.addWidget(self.btn_reaper_ping)
        btn_row.addStretch(1)
        actions_layout.addLayout(btn_row)
        layout.addWidget(actions_card)

        # Recent background jobs
        jobs_card = QFrame()
        jobs_card.setProperty("card", True)
        jobs_layout = QVBoxLayout(jobs_card)
        jobs_layout.setContentsMargins(16, 14, 16, 14)
        jobs_layout.setSpacing(10)

        self.jobs_title = QLabel()
        self.jobs_title.setObjectName("SectionTitle")
        jobs_layout.addWidget(self.jobs_title)

        self.jobs_table = QTableWidget(0, 5)
        self.jobs_table.setAlternatingRowColors(True)
        self.jobs_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.jobs_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        jobs_layout.addWidget(self.jobs_table)
        layout.addWidget(jobs_card, stretch=1)

        self.ctx.signals.project_changed.connect(lambda _: self._refresh_project_card())
        self.ctx.signals.job_updated.connect(lambda _: self._refresh_jobs())
        self.ctx.signals.reaper_status_changed.connect(lambda *_: self._refresh_reaper_card())
        self.ctx.signals.language_changed.connect(lambda _: self.retranslate())

        self.retranslate()
        self._refresh_all()

    @staticmethod
    def _make_card() -> tuple[QFrame, QLabel, QLabel]:
        frame = QFrame()
        frame.setProperty("card", True)
        vbox = QVBoxLayout(frame)
        vbox.setContentsMargins(16, 14, 16, 14)
        vbox.setSpacing(6)
        title = QLabel()
        title.setObjectName("SectionTitle")
        body = QLabel()
        body.setWordWrap(True)
        body.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        vbox.addWidget(title)
        vbox.addWidget(body)
        vbox.addStretch(1)
        return frame, title, body

    def _run_self_test_job(self) -> None:
        pid = self.ctx.current_project.id if self.ctx.current_project else None
        self.ctx.job_manager.submit(
            job_type="system_self_test",
            title="Background Job Framework Self-Test",
            payload={"steps": 5, "step_delay_sec": 0.25},
            project_id=pid,
        )

    def _refresh_all(self) -> None:
        self._refresh_project_card()
        self._refresh_hw_card()
        self._refresh_reaper_card()
        self._refresh_jobs()

    def _refresh_project_card(self) -> None:
        proj = self.ctx.current_project
        if proj is None:
            self.project_card_body.setText(self.ctx.i18n.t("dashboard.no_project_hint"))
            return
        self.project_card_body.setText(
            f"{proj.name}\n"
            f"Assets: {len(proj.assets)} | History: {len(proj.history)}\n"
            f"Path: {proj.root_path}"
        )

    def _refresh_hw_card(self) -> None:
        cap = self.ctx.capabilities
        ffmpeg_str = "Installed" if cap.ffmpeg_path else "Missing"
        reaper_str = "Installed" if cap.reaper_path else "Not Installed"
        cuda_str = (
            f"CUDA ({cap.gpu_name}, {cap.vram_total_gb} GB)"
            if cap.cuda_available
            else "CPU-only (No NVIDIA CUDA GPU)"
        )
        self.hw_card_body.setText(
            f"CPU: {cap.cpu_cores_physical}C / {cap.cpu_cores_logical}T\n"
            f"RAM: {cap.ram_available_gb:.1f} / {cap.ram_total_gb:.1f} GB free\n"
            f"Disk Free: {cap.disk_free_gb:.1f} GB\n"
            f"Compute: {cuda_str}\n"
            f"FFmpeg: {ffmpeg_str} | REAPER: {reaper_str}"
        )

    def _refresh_reaper_card(self) -> None:
        bridge = self.ctx.reaper_bridge
        state = "Connected" if bridge.is_connected() else "Disconnected"
        mode = "MOCK ADAPTER (Phase 1)" if bridge.is_mock else "LIVE REAPER"
        self.reaper_card_body.setText(
            f"Adapter: {bridge.adapter_name}\n"
            f"Mode: {mode}\n"
            f"State: {state}"
        )

    def _refresh_jobs(self) -> None:
        jobs: list[JobRecord] = self.ctx.job_manager.list_jobs(limit=15)
        self.jobs_table.setRowCount(len(jobs))
        for row_idx, job in enumerate(jobs):
            self.jobs_table.setItem(row_idx, 0, QTableWidgetItem(job.title))
            self.jobs_table.setItem(row_idx, 1, QTableWidgetItem(job.status))
            self.jobs_table.setItem(row_idx, 2, QTableWidgetItem(f"{int(job.progress * 100)}%"))
            self.jobs_table.setItem(row_idx, 3, QTableWidgetItem(job.error or job.message))

            action_widget = QWidget()
            action_layout = QHBoxLayout(action_widget)
            action_layout.setContentsMargins(4, 2, 4, 2)
            action_layout.setSpacing(6)

            if job.status in {"queued", "running"}:
                cancel_btn = QPushButton(self.ctx.i18n.t("dashboard.cancel_job"))
                cancel_btn.clicked.connect(
                    lambda _=False, jid=job.id: self.ctx.job_manager.cancel(jid)
                )
                action_layout.addWidget(cancel_btn)
            elif job.status in {"failed", "cancelled", "interrupted"}:
                retry_btn = QPushButton(self.ctx.i18n.t("dashboard.retry_job"))
                retry_btn.clicked.connect(
                    lambda _=False, jid=job.id: self.ctx.job_manager.retry(jid)
                )
                action_layout.addWidget(retry_btn)

            action_layout.addStretch(1)
            self.jobs_table.setCellWidget(row_idx, 4, action_widget)

    def retranslate(self) -> None:
        t = self.ctx.i18n.t
        self.header_label.setText(t("dashboard.title"))
        self.project_card_title.setText(t("dashboard.current_project"))
        self.hw_card_title.setText(t("dashboard.hardware"))
        self.reaper_card_title.setText(t("dashboard.reaper_status"))
        self.quick_actions_title.setText(t("dashboard.quick_actions"))
        self.btn_manage_projects.setText(t("dashboard.btn_open_projects"))
        self.btn_test_job.setText(t("dashboard.btn_test_job"))
        self.btn_reaper_ping.setText(t("dashboard.btn_reaper_ping"))
        self.jobs_title.setText(t("dashboard.recent_jobs"))
        self.jobs_table.setHorizontalHeaderLabels(
            [
                t("common.col_name"),
                t("common.col_status"),
                t("common.col_progress"),
                t("common.col_message"),
                t("common.col_actions"),
            ]
        )
        self._refresh_all()
