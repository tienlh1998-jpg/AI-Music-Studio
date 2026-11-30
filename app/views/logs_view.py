"""Live structured log inspector view."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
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
from core.logging.logger import LogEntry, get_log_buffer


class LogsView(QWidget):
    """Displays live in-memory structured logs with level filtering."""

    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.ctx = ctx

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        self.header_label = QLabel()
        self.header_label.setObjectName("ViewHeader")
        layout.addWidget(self.header_label)

        toolbar = QHBoxLayout()
        self.filter_label = QLabel()
        self.level_combo = QComboBox()
        self.level_combo.addItems(["DEBUG", "INFO", "WARNING", "ERROR"])
        self.level_combo.setCurrentText("INFO")
        self.level_combo.currentTextChanged.connect(self._reload_table)

        self.btn_clear = QPushButton()
        self.btn_clear.clicked.connect(self._clear_logs)

        self.file_path_label = QLabel()
        self.file_path_label.setStyleSheet("color: #8B95A7;")

        toolbar.addWidget(self.filter_label)
        toolbar.addWidget(self.level_combo)
        toolbar.addWidget(self.btn_clear)
        toolbar.addStretch(1)
        toolbar.addWidget(self.file_path_label)
        layout.addLayout(toolbar)

        card = QFrame()
        card.setProperty("card", True)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(12, 12, 12, 12)

        self.table = QTableWidget(0, 4)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        card_layout.addWidget(self.table)
        layout.addWidget(card, stretch=1)

        self.ctx.signals.log_received.connect(self._on_new_log)
        self.ctx.signals.language_changed.connect(lambda _: self.retranslate())

        self.retranslate()
        self._reload_table()

    def _on_new_log(self, _entry: LogEntry) -> None:
        self._reload_table()

    def _clear_logs(self) -> None:
        get_log_buffer().clear()
        self._reload_table()

    def _reload_table(self) -> None:
        entries = get_log_buffer().get_entries(min_level=self.level_combo.currentText())
        self.table.setRowCount(len(entries))
        for row_idx, entry in enumerate(reversed(entries)):
            self.table.setItem(row_idx, 0, QTableWidgetItem(entry.timestamp))
            self.table.setItem(row_idx, 1, QTableWidgetItem(entry.level))
            self.table.setItem(row_idx, 2, QTableWidgetItem(entry.logger_name))
            self.table.setItem(row_idx, 3, QTableWidgetItem(entry.message))

    def retranslate(self) -> None:
        t = self.ctx.i18n.t
        self.header_label.setText(t("logs.title"))
        self.filter_label.setText(t("logs.level_filter"))
        self.btn_clear.setText(t("logs.btn_clear"))
        self.file_path_label.setText(
            t("logs.file_location", path=str(self.ctx.log_dir / "studio.jsonl"))
        )
        self.table.setHorizontalHeaderLabels(
            [
                t("common.col_time"),
                t("common.col_level"),
                t("common.col_logger"),
                t("common.col_message"),
            ]
        )
