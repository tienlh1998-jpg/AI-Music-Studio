"""Settings view with live VI/EN language switching and safe offline-first defaults."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.ui.context import AppContext


class SettingsView(QWidget):
    """Edits and persists application settings."""

    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.ctx = ctx

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        self.header_label = QLabel()
        self.header_label.setObjectName("ViewHeader")
        layout.addWidget(self.header_label)

        card = QFrame()
        card.setProperty("card", True)
        self.form = QFormLayout(card)
        self.form.setContentsMargins(20, 20, 20, 20)
        self.form.setSpacing(12)

        s = self.ctx.settings_manager.settings

        self.lbl_language = QLabel()
        self.lang_combo = QComboBox()
        self.lang_combo.addItem("Tiếng Việt (vi)", "vi")
        self.lang_combo.addItem("English (en)", "en")
        self.lang_combo.setCurrentIndex(0 if s.language == "vi" else 1)

        self.lbl_projects_dir = QLabel()
        self.projects_dir_input = QLineEdit(s.projects_root_dir)

        self.lbl_reaper_path = QLabel()
        self.reaper_path_input = QLineEdit(s.reaper_executable_path)
        self.reaper_path_input.setPlaceholderText(r"C:\Program Files\REAPER (x64)\reaper.exe")

        self.lbl_device = QLabel()
        self.device_combo = QComboBox()
        self.device_combo.addItems(["auto", "cpu", "cuda"])
        self.device_combo.setCurrentText(s.compute_device)

        self.cloud_checkbox = QCheckBox()
        self.cloud_checkbox.setChecked(s.allow_cloud_ai)

        self.lbl_max_jobs = QLabel()
        self.max_jobs_spin = QSpinBox()
        self.max_jobs_spin.setRange(1, 8)
        self.max_jobs_spin.setValue(s.max_concurrent_jobs)

        self.lbl_log_level = QLabel()
        self.log_level_combo = QComboBox()
        self.log_level_combo.addItems(["DEBUG", "INFO", "WARNING", "ERROR"])
        self.log_level_combo.setCurrentText(s.log_level)

        self.form.addRow(self.lbl_language, self.lang_combo)
        self.form.addRow(self.lbl_projects_dir, self.projects_dir_input)
        self.form.addRow(self.lbl_reaper_path, self.reaper_path_input)
        self.form.addRow(self.lbl_device, self.device_combo)
        self.form.addRow("", self.cloud_checkbox)
        self.form.addRow(self.lbl_max_jobs, self.max_jobs_spin)
        self.form.addRow(self.lbl_log_level, self.log_level_combo)

        self.btn_save = QPushButton()
        self.btn_save.setProperty("primary", True)
        self.btn_save.clicked.connect(self._save)
        self.form.addRow("", self.btn_save)

        layout.addWidget(card)
        layout.addStretch(1)

        self.ctx.signals.language_changed.connect(lambda _: self.retranslate())
        self.retranslate()

    def _save(self) -> None:
        lang = str(self.lang_combo.currentData())
        self.ctx.settings_manager.update(
            language=lang,
            projects_root_dir=self.projects_dir_input.text().strip(),
            reaper_executable_path=self.reaper_path_input.text().strip(),
            compute_device=self.device_combo.currentText(),
            allow_cloud_ai=self.cloud_checkbox.isChecked(),
            max_concurrent_jobs=self.max_jobs_spin.value(),
            log_level=self.log_level_combo.currentText(),
        )
        self.ctx.i18n.set_language(lang)
        QMessageBox.information(
            self,
            self.ctx.i18n.t("common.info"),
            self.ctx.i18n.t("settings.saved_ok"),
        )

    def retranslate(self) -> None:
        t = self.ctx.i18n.t
        self.header_label.setText(t("settings.title"))
        self.lbl_language.setText(t("settings.language"))
        self.lbl_projects_dir.setText(t("settings.projects_dir"))
        self.lbl_reaper_path.setText(t("settings.reaper_path"))
        self.lbl_device.setText(t("settings.compute_device"))
        self.cloud_checkbox.setText(t("settings.allow_cloud"))
        self.lbl_max_jobs.setText(t("settings.max_jobs"))
        self.lbl_log_level.setText(t("settings.log_level"))
        self.btn_save.setText(t("settings.btn_save"))
