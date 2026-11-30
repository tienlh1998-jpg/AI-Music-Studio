"""Project Manager view for creating/opening projects, registering audio, and backups."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.ui.context import AppContext
from core.projects.manager import ProjectError
from core.projects.models import AudioAssetRole, ProjectManifest


class ProjectsView(QWidget):
    """Non-destructive project creation, audio registration, backup, and history view."""

    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.ctx = ctx
        self._projects: list[ProjectManifest] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        self.header_label = QLabel()
        self.header_label.setObjectName("ViewHeader")
        layout.addWidget(self.header_label)

        # Create project form
        create_card = QFrame()
        create_card.setProperty("card", True)
        create_layout = QVBoxLayout(create_card)
        create_layout.setContentsMargins(16, 14, 16, 14)
        create_layout.setSpacing(10)

        self.create_title = QLabel()
        self.create_title.setObjectName("SectionTitle")
        create_layout.addWidget(self.create_title)

        form_row = QHBoxLayout()
        self.name_input = QLineEdit()
        self.desc_input = QLineEdit()
        self.btn_create = QPushButton()
        self.btn_create.setProperty("primary", True)
        self.btn_create.clicked.connect(self._create_project)

        self.btn_open = QPushButton()
        self.btn_open.clicked.connect(self._open_manifest)

        form_row.addWidget(self.name_input, stretch=2)
        form_row.addWidget(self.desc_input, stretch=2)
        form_row.addWidget(self.btn_create)
        form_row.addWidget(self.btn_open)
        create_layout.addLayout(form_row)
        layout.addWidget(create_card)

        # Projects list + actions
        list_card = QFrame()
        list_card.setProperty("card", True)
        list_layout = QVBoxLayout(list_card)
        list_layout.setContentsMargins(16, 14, 16, 14)
        list_layout.setSpacing(8)

        header_row = QHBoxLayout()
        self.list_title = QLabel()
        self.list_title.setObjectName("SectionTitle")
        header_row.addWidget(self.list_title)
        header_row.addStretch(1)

        self.role_combo = QComboBox()
        self.role_combo.addItems(
            [
                "master_source",
                "stem_vocals",
                "stem_instrumental",
                "stem_drums",
                "stem_bass",
                "stem_other",
                "reference",
            ]
        )
        self.btn_register = QPushButton()
        self.btn_register.clicked.connect(self._register_audio)
        self.btn_backup = QPushButton()
        self.btn_backup.clicked.connect(self._create_backup)

        header_row.addWidget(self.role_combo)
        header_row.addWidget(self.btn_register)
        header_row.addWidget(self.btn_backup)
        list_layout.addLayout(header_row)

        self.projects_table = QTableWidget(0, 3)
        self.projects_table.setAlternatingRowColors(True)
        self.projects_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.projects_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.projects_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.projects_table.itemSelectionChanged.connect(self._on_project_selected)
        list_layout.addWidget(self.projects_table)
        layout.addWidget(list_card, stretch=1)

        # Registered assets table
        assets_card = QFrame()
        assets_card.setProperty("card", True)
        assets_layout = QVBoxLayout(assets_card)
        assets_layout.setContentsMargins(16, 14, 16, 14)
        assets_layout.setSpacing(8)

        self.assets_title = QLabel()
        self.assets_title.setObjectName("SectionTitle")
        assets_layout.addWidget(self.assets_title)

        self.assets_table = QTableWidget(0, 6)
        self.assets_table.setAlternatingRowColors(True)
        self.assets_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.assets_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        assets_layout.addWidget(self.assets_table)
        layout.addWidget(assets_card, stretch=1)

        self.ctx.signals.projects_updated.connect(self._refresh_projects)
        self.ctx.signals.language_changed.connect(lambda _: self.retranslate())

        self.retranslate()
        self._refresh_projects()

    def _create_project(self) -> None:
        name = self.name_input.text().strip()
        desc = self.desc_input.text().strip()
        try:
            manifest = self.ctx.project_manager.create_project(name=name, description=desc)
            self.name_input.clear()
            self.desc_input.clear()
            self.ctx.set_current_project(manifest)
            self.ctx.signals.projects_updated.emit()
            QMessageBox.information(
                self,
                self.ctx.i18n.t("common.info"),
                self.ctx.i18n.t("projects.created_ok", name=manifest.name),
            )
        except ProjectError as exc:
            QMessageBox.warning(self, self.ctx.i18n.t("common.error"), str(exc))

    def _open_manifest(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            self.ctx.i18n.t("projects.btn_open_manifest"),
            self.ctx.settings_manager.settings.projects_root_dir,
            "Project Manifest (project.json);;JSON Files (*.json)",
        )
        if not file_path:
            return
        try:
            manifest = self.ctx.project_manager.open_project_from_manifest(Path(file_path))
            self.ctx.set_current_project(manifest)
            self.ctx.signals.projects_updated.emit()
        except ProjectError as exc:
            QMessageBox.warning(self, self.ctx.i18n.t("common.error"), str(exc))

    def _register_audio(self) -> None:
        proj = self.ctx.current_project
        if proj is None:
            QMessageBox.warning(
                self,
                self.ctx.i18n.t("common.error"),
                self.ctx.i18n.t("status.no_project"),
            )
            return
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            self.ctx.i18n.t("projects.btn_register_audio"),
            "",
            "Audio Files (*.wav *.flac *.mp3 *.ogg *.aiff *.aif *.m4a);;All Files (*.*)",
        )
        if not file_path:
            return
        role: AudioAssetRole = self.role_combo.currentText()  # type: ignore[assignment]
        try:
            asset = self.ctx.project_manager.register_audio_file(
                project_id=proj.id,
                source_file=Path(file_path),
                role=role,
            )
            self.ctx.refresh_current_project()
            QMessageBox.information(
                self,
                self.ctx.i18n.t("common.info"),
                self.ctx.i18n.t(
                    "projects.registered_ok",
                    name=Path(asset.stored_path).name,
                    sr=asset.sample_rate,
                    ch=asset.channels,
                ),
            )
        except ProjectError as exc:
            QMessageBox.warning(self, self.ctx.i18n.t("common.error"), str(exc))

    def _create_backup(self) -> None:
        proj = self.ctx.current_project
        if proj is None:
            QMessageBox.warning(
                self,
                self.ctx.i18n.t("common.error"),
                self.ctx.i18n.t("status.no_project"),
            )
            return
        try:
            backup_path = self.ctx.project_manager.create_backup(proj.id)
            self.ctx.refresh_current_project()
            QMessageBox.information(
                self,
                self.ctx.i18n.t("common.info"),
                self.ctx.i18n.t("projects.backup_ok", path=str(backup_path)),
            )
        except ProjectError as exc:
            QMessageBox.warning(self, self.ctx.i18n.t("common.error"), str(exc))

    def _on_project_selected(self) -> None:
        rows = self.projects_table.selectionModel().selectedRows()
        if not rows:
            return
        idx = rows[0].row()
        if 0 <= idx < len(self._projects):
            self.ctx.set_current_project(self._projects[idx])
            self._refresh_assets()

    def _refresh_projects(self) -> None:
        self._projects = self.ctx.project_manager.list_projects()
        self.projects_table.setRowCount(len(self._projects))
        for row_idx, proj in enumerate(self._projects):
            self.projects_table.setItem(row_idx, 0, QTableWidgetItem(proj.name))
            self.projects_table.setItem(row_idx, 1, QTableWidgetItem(str(len(proj.assets))))
            self.projects_table.setItem(row_idx, 2, QTableWidgetItem(proj.root_path))
        self._refresh_assets()

    def _refresh_assets(self) -> None:
        proj = self.ctx.current_project
        assets = proj.assets if proj else []
        self.assets_table.setRowCount(len(assets))
        for row_idx, asset in enumerate(assets):
            self.assets_table.setItem(
                row_idx, 0, QTableWidgetItem(Path(asset.stored_path).name)
            )
            self.assets_table.setItem(row_idx, 1, QTableWidgetItem(asset.role))
            self.assets_table.setItem(
                row_idx, 2, QTableWidgetItem(f"{asset.format}/{asset.subtype}")
            )
            self.assets_table.setItem(row_idx, 3, QTableWidgetItem(f"{asset.sample_rate} Hz"))
            self.assets_table.setItem(row_idx, 4, QTableWidgetItem(f"{asset.duration_sec:.2f}s"))
            self.assets_table.setItem(row_idx, 5, QTableWidgetItem(asset.sha256[:12] + "..."))

    def retranslate(self) -> None:
        t = self.ctx.i18n.t
        self.header_label.setText(t("projects.title"))
        self.create_title.setText(t("projects.create_group"))
        self.name_input.setPlaceholderText(t("projects.name_placeholder"))
        self.desc_input.setPlaceholderText(t("projects.desc_placeholder"))
        self.btn_create.setText(t("projects.btn_create"))
        self.btn_open.setText(t("projects.btn_open_manifest"))
        self.list_title.setText(t("projects.list_title"))
        self.btn_register.setText(t("projects.btn_register_audio"))
        self.btn_backup.setText(t("projects.btn_backup"))
        self.assets_title.setText(t("projects.assets_title"))
        self.projects_table.setHorizontalHeaderLabels(
            [t("common.col_name"), "Assets", "Root Path"]
        )
        self.assets_table.setHorizontalHeaderLabels(
            [
                t("common.col_name"),
                t("common.col_role"),
                t("common.col_format"),
                t("common.col_sr"),
                t("common.col_duration"),
                t("common.col_sha"),
            ]
        )
