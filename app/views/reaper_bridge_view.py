"""REAPER Bridge view with prominent Mock warning and interactive protocol tester."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.ui.context import AppContext
from reaper_bridge.protocol.models import BridgeCommandResponse


class ReaperBridgeView(QWidget):
    """Inspects and tests the REAPER Bridge (Mock adapter in Phase 1)."""

    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.ctx = ctx
        self._track_counter = 1

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        self.header_label = QLabel()
        self.header_label.setObjectName("ViewHeader")
        layout.addWidget(self.header_label)

        self.mock_banner = QLabel()
        self.mock_banner.setObjectName("MockBanner")
        self.mock_banner.setWordWrap(True)
        layout.addWidget(self.mock_banner)

        controls_card = QFrame()
        controls_card.setProperty("card", True)
        controls_layout = QVBoxLayout(controls_card)
        controls_layout.setContentsMargins(16, 14, 16, 14)
        controls_layout.setSpacing(10)

        row1 = QHBoxLayout()
        self.btn_connect = QPushButton()
        self.btn_connect.setProperty("primary", True)
        self.btn_connect.clicked.connect(self._connect)

        self.btn_disconnect = QPushButton()
        self.btn_disconnect.clicked.connect(self._disconnect)

        self.btn_ping = QPushButton()
        self.btn_ping.clicked.connect(lambda: self._show_response(self.ctx.reaper_bridge.ping()))

        self.btn_project_info = QPushButton()
        self.btn_project_info.clicked.connect(
            lambda: self._show_response(self.ctx.reaper_bridge.get_project_info())
        )

        row1.addWidget(self.btn_connect)
        row1.addWidget(self.btn_disconnect)
        row1.addWidget(self.btn_ping)
        row1.addWidget(self.btn_project_info)
        row1.addStretch(1)
        controls_layout.addLayout(row1)

        row2 = QHBoxLayout()
        self.btn_create_track = QPushButton()
        self.btn_create_track.clicked.connect(self._create_mock_track)

        self.btn_undo = QPushButton()
        self.btn_undo.clicked.connect(lambda: self._show_response(self.ctx.reaper_bridge.undo()))

        self.btn_redo = QPushButton()
        self.btn_redo.clicked.connect(lambda: self._show_response(self.ctx.reaper_bridge.redo()))

        row2.addWidget(self.btn_create_track)
        row2.addWidget(self.btn_undo)
        row2.addWidget(self.btn_redo)
        row2.addStretch(1)
        controls_layout.addLayout(row2)

        layout.addWidget(controls_card)

        response_card = QFrame()
        response_card.setProperty("card", True)
        response_layout = QVBoxLayout(response_card)
        response_layout.setContentsMargins(16, 14, 16, 14)
        response_layout.setSpacing(8)

        self.response_title = QLabel()
        self.response_title.setObjectName("SectionTitle")
        response_layout.addWidget(self.response_title)

        self.response_output = QPlainTextEdit()
        self.response_output.setReadOnly(True)
        response_layout.addWidget(self.response_output)

        layout.addWidget(response_card, stretch=1)

        self.ctx.signals.language_changed.connect(lambda _: self.retranslate())
        self.retranslate()

    def _connect(self) -> None:
        ok = self.ctx.reaper_bridge.connect()
        self.ctx.signals.reaper_status_changed.emit(ok, self.ctx.reaper_bridge.is_mock)
        self._show_response(self.ctx.reaper_bridge.ping())

    def _disconnect(self) -> None:
        self.ctx.reaper_bridge.disconnect()
        self.ctx.signals.reaper_status_changed.emit(False, self.ctx.reaper_bridge.is_mock)
        self.response_output.setPlainText("Disconnected from Mock REAPER Bridge.")

    def _create_mock_track(self) -> None:
        resp = self.ctx.reaper_bridge.create_track(f"Vocal Mock {self._track_counter}")
        self._track_counter += 1
        self._show_response(resp)

    def _show_response(self, response: BridgeCommandResponse) -> None:
        self.response_output.setPlainText(response.model_dump_json(indent=2))

    def retranslate(self) -> None:
        t = self.ctx.i18n.t
        self.header_label.setText(t("reaper.title"))
        self.mock_banner.setText(t("reaper.mock_banner"))
        self.btn_connect.setText(t("reaper.btn_connect"))
        self.btn_disconnect.setText(t("reaper.btn_disconnect"))
        self.btn_ping.setText(t("reaper.btn_ping"))
        self.btn_project_info.setText(t("reaper.btn_project_info"))
        self.btn_create_track.setText(t("reaper.btn_create_track"))
        self.btn_undo.setText(t("reaper.btn_undo"))
        self.btn_redo.setText(t("reaper.btn_redo"))
        self.response_title.setText(t("reaper.response_title"))
