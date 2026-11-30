"""Main application window with 12-module navigation sidebar and live status bar."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from app.ui.context import AppContext
from app.views.dashboard_view import DashboardView
from app.views.logs_view import LogsView
from app.views.planned_view import PlannedFeatureView
from app.views.projects_view import ProjectsView
from app.views.reaper_bridge_view import ReaperBridgeView
from app.views.settings_view import SettingsView

NAV_ITEMS: list[tuple[str, str]] = [
    ("dashboard", "nav.dashboard"),
    ("projects", "nav.projects"),
    ("analyzer", "nav.analyzer"),
    ("separation", "nav.separation"),
    ("restoration", "nav.restoration"),
    ("mixing", "nav.mixing"),
    ("mastering", "nav.mastering"),
    ("assistant", "nav.assistant"),
    ("reaper_bridge", "nav.reaper_bridge"),
    ("models", "nav.models"),
    ("settings", "nav.settings"),
    ("logs", "nav.logs"),
]


class MainWindow(QMainWindow):
    """Primary desktop window for AI Music Studio."""

    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.ctx = ctx
        self.setMinimumSize(1120, 720)
        self.resize(1280, 820)

        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Left sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(235)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(12, 16, 12, 16)
        sidebar_layout.setSpacing(10)

        self.brand_title = QLabel()
        self.brand_title.setObjectName("AppBrandTitle")
        self.brand_subtitle = QLabel()
        self.brand_subtitle.setObjectName("AppBrandSubtitle")
        self.brand_subtitle.setWordWrap(True)
        sidebar_layout.addWidget(self.brand_title)
        sidebar_layout.addWidget(self.brand_subtitle)

        self.nav_list = QListWidget()
        self.nav_list.setObjectName("NavList")
        self._nav_key_to_index: dict[str, int] = {}
        for idx, (key, _label_key) in enumerate(NAV_ITEMS):
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, key)
            self.nav_list.addItem(item)
            self._nav_key_to_index[key] = idx
        self.nav_list.currentRowChanged.connect(self._on_nav_changed)
        sidebar_layout.addWidget(self.nav_list, stretch=1)

        self.lang_toggle_btn = QPushButton()
        self.lang_toggle_btn.clicked.connect(self._toggle_language)
        sidebar_layout.addWidget(self.lang_toggle_btn)

        root_layout.addWidget(sidebar)

        # Right content area
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        self.stack = QStackedWidget()
        self._views: dict[str, QWidget] = {
            "dashboard": DashboardView(ctx, navigate_to=self.navigate_to),
            "projects": ProjectsView(ctx),
            "analyzer": PlannedFeatureView(
                ctx,
                "nav.analyzer",
                "Phase 3 (Audio Analyzer)",
                "Phân tích waveform, phổ tần số, LUFS tích hợp, True Peak, clipping, stereo correlation, ước lượng BPM và khóa nhạc có báo cáo độ bất định.",
                "Waveform, frequency spectrum, integrated LUFS, True Peak, clipping detection, stereo correlation, and uncertainty-aware BPM/key estimation.",
            ),
            "separation": PlannedFeatureView(
                ctx,
                "nav.separation",
                "Phase 4 (AI Stem Separation)",
                "Tách stem theo kiến trúc adapter (Demucs, BS-RoFormer, Mel-Band RoFormer) trên CPU/GPU, kiểm tra căn chỉnh mẫu và nhập stem vào REAPER.",
                "Adapter-based AI stem separation (Demucs, BS-RoFormer, Mel-Band RoFormer) on CPU/GPU with sample alignment validation and REAPER import.",
            ),
            "restoration": PlannedFeatureView(
                ctx,
                "nav.restoration",
                "Phase 5 (Audio Restoration)",
                "Khử nhiễu, de-click, de-clip, de-ess, giảm chói gắt, loại bỏ DC offset và so sánh A/B không phá hủy.",
                "Non-destructive noise reduction, de-click, de-clip, de-essing, harshness reduction, DC offset removal, and A/B comparison.",
            ),
            "mixing": PlannedFeatureView(
                ctx,
                "nav.mixing",
                "Phase 6 (AI Mixing Assistant)",
                "Phân tích từng track và đề xuất kế hoạch trộn âm có thể kiểm duyệt (ReaEQ, ReaComp, ReaXcomp, ReaGate, ReaDelay, ReaVerbate) với Undo đầy đủ.",
                "Per-track analysis and inspectable mixing action plans prioritizing REAPER stock FX with preview, approval, verification, and Undo.",
            ),
            "mastering": PlannedFeatureView(
                ctx,
                "nav.mastering",
                "Phase 7 (AI Mastering)",
                "Mastering theo bài tham chiếu (Matchering adapter), chuỗi DSP tùy biến, mục tiêu LUFS/True Peak và so sánh A/B cân bằng âm lượng.",
                "Reference-based mastering (Matchering adapter), custom DSP mastering chain, configurable LUFS/True-Peak targets, and loudness-matched A/B comparison.",
            ),
            "assistant": PlannedFeatureView(
                ctx,
                "nav.assistant",
                "Phase 8 (AI Audio Engineer & MCP)",
                "Trợ lý kỹ sư âm thanh tiếng Việt/Anh dùng tool calling có cấu trúc, dựa trên dữ liệu đo thật, tách biệt phân tích và thực thi có phê duyệt.",
                "Natural-language AI audio engineer with structured tool calling grounded in measured audio data and explicit human approval.",
            ),
            "reaper_bridge": ReaperBridgeView(ctx),
            "models": PlannedFeatureView(
                ctx,
                "nav.models",
                "Phase 4 (Model Manager)",
                "Quản lý tải xuống, bộ nhớ đệm, kiểm tra SHA-256 và giấy phép của các mô hình AI cục bộ (Demucs, RoFormer).",
                "Local AI model download manager, cache management, SHA-256 checksum verification, and model license auditing.",
            ),
            "settings": SettingsView(ctx),
            "logs": LogsView(ctx),
        }

        for key, _label_key in NAV_ITEMS:
            self.stack.addWidget(self._views[key])

        right_layout.addWidget(self.stack, stretch=1)
        root_layout.addWidget(right_container, stretch=1)
        self.setCentralWidget(root)

        # Status bar
        status_bar = QStatusBar()
        self.lbl_status_project = QLabel()
        self.lbl_status_reaper = QLabel()
        self.lbl_status_device = QLabel()
        status_bar.addWidget(self.lbl_status_project, stretch=1)
        status_bar.addPermanentWidget(self.lbl_status_reaper)
        status_bar.addPermanentWidget(self.lbl_status_device)
        self.setStatusBar(status_bar)

        self.ctx.signals.project_changed.connect(lambda _: self._refresh_status_bar())
        self.ctx.signals.reaper_status_changed.connect(lambda *_: self._refresh_status_bar())
        self.ctx.signals.language_changed.connect(lambda _: self.retranslate())

        self.retranslate()
        self.nav_list.setCurrentRow(0)

    def navigate_to(self, nav_key: str) -> None:
        idx = self._nav_key_to_index.get(nav_key)
        if idx is not None:
            self.nav_list.setCurrentRow(idx)

    def _on_nav_changed(self, row: int) -> None:
        if 0 <= row < self.stack.count():
            self.stack.setCurrentIndex(row)

    def _toggle_language(self) -> None:
        next_lang = "en" if self.ctx.i18n.language == "vi" else "vi"
        self.ctx.settings_manager.update(language=next_lang)
        self.ctx.i18n.set_language(next_lang)

    def _refresh_status_bar(self) -> None:
        t = self.ctx.i18n.t
        proj = self.ctx.current_project
        if proj:
            self.lbl_status_project.setText(t("status.active_project", name=proj.name))
        else:
            self.lbl_status_project.setText(t("status.no_project"))

        if self.ctx.reaper_bridge.is_mock:
            self.lbl_status_reaper.setText(t("status.reaper_mock"))
        elif self.ctx.reaper_bridge.is_connected():
            self.lbl_status_reaper.setText(t("status.reaper_live_connected"))
        else:
            self.lbl_status_reaper.setText(t("status.reaper_disconnected"))

        self.lbl_status_device.setText(
            t("status.device", device=self.ctx.capabilities.recommended_device.upper())
        )

    def retranslate(self) -> None:
        t = self.ctx.i18n.t
        self.setWindowTitle(f"{t('app.title')} — {t('app.subtitle')}")
        self.brand_title.setText(t("app.title"))
        self.brand_subtitle.setText(t("app.subtitle"))
        for idx, (_key, label_key) in enumerate(NAV_ITEMS):
            item = self.nav_list.item(idx)
            if item is not None:
                item.setText(t(label_key))
        self.lang_toggle_btn.setText(
            "Switch to English (EN)" if self.ctx.i18n.language == "vi" else "Chuyển sang Tiếng Việt (VI)"
        )
        self._refresh_status_bar()

    def closeEvent(self, event: QCloseEvent) -> None:
        self.ctx.shutdown()
        super().closeEvent(event)
