"""Honest placeholder view for modules scheduled in upcoming phases."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from app.ui.context import AppContext


class PlannedFeatureView(QWidget):
    """Explicitly communicates that a feature is planned and not yet active."""

    def __init__(
        self,
        ctx: AppContext,
        title_key: str,
        target_phase: str,
        summary_vi: str,
        summary_en: str,
    ) -> None:
        super().__init__()
        self.ctx = ctx
        self.title_key = title_key
        self.target_phase = target_phase
        self.summary_vi = summary_vi
        self.summary_en = summary_en

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        self.header_label = QLabel()
        self.header_label.setObjectName("ViewHeader")
        layout.addWidget(self.header_label)

        card = QFrame()
        card.setProperty("card", True)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(12)

        self.badge_label = QLabel()
        self.badge_label.setObjectName("PlannedBadge")
        self.badge_label.setWordWrap(True)
        card_layout.addWidget(self.badge_label)

        self.phase_label = QLabel()
        self.phase_label.setObjectName("SectionTitle")
        card_layout.addWidget(self.phase_label)

        self.summary_label = QLabel()
        self.summary_label.setWordWrap(True)
        card_layout.addWidget(self.summary_label)

        self.honesty_label = QLabel()
        self.honesty_label.setWordWrap(True)
        self.honesty_label.setStyleSheet("color: #8B95A7;")
        card_layout.addWidget(self.honesty_label)

        layout.addWidget(card)
        layout.addStretch(1)

        self.ctx.signals.language_changed.connect(self.retranslate)
        self.retranslate()

    def retranslate(self) -> None:
        t = self.ctx.i18n.t
        self.header_label.setText(t(self.title_key))
        self.badge_label.setText(t("planned.badge"))
        self.phase_label.setText(t("planned.phase_label", phase=self.target_phase))
        self.summary_label.setText(
            self.summary_vi if self.ctx.i18n.language == "vi" else self.summary_en
        )
        self.honesty_label.setText(t("planned.honesty_note"))
