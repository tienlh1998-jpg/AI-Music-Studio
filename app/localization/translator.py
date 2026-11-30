"""Vietnamese and English localization support for AI Music Studio."""

from __future__ import annotations

from typing import Callable

TRANSLATIONS: dict[str, dict[str, str]] = {
    "vi": {
        "app.title": "AI Music Studio",
        "app.subtitle": "Trạm Hậu Kỳ Âm Thanh Thông Minh",
        "nav.dashboard": "Tổng quan",
        "nav.projects": "Dự án",
        "nav.analyzer": "Phân tích âm thanh",
        "nav.separation": "Tách Stem AI",
        "nav.restoration": "Phục hồi âm thanh",
        "nav.mixing": "Trộn âm AI",
        "nav.mastering": "Mastering",
        "nav.assistant": "Trợ lý AI",
        "nav.reaper_bridge": "Cầu nối REAPER",
        "nav.models": "Quản lý Mô hình",
        "nav.settings": "Cài đặt",
        "nav.logs": "Nhật ký",
        "status.no_project": "Chưa chọn dự án",
        "status.active_project": "Dự án: {name}",
        "status.reaper_mock": "REAPER: MOCK (Chưa kết nối thật)",
        "status.reaper_live_connected": "REAPER: LIVE (Đã kết nối)",
        "status.reaper_disconnected": "REAPER: LIVE (Chưa kết nối)",
        "status.device": "Thiết bị: {device}",
        "dashboard.title": "Bảng điều khiển",
        "dashboard.current_project": "Dự án hiện tại",
        "dashboard.no_project_hint": "Hãy tạo hoặc mở một dự án trong mục Dự án để bắt đầu làm việc không phá hủy dữ liệu gốc.",
        "dashboard.hardware": "Tài nguyên Hệ thống & Công cụ",
        "dashboard.reaper_status": "Trạng thái Cầu nối REAPER",
        "dashboard.recent_jobs": "Tác vụ nền gần đây",
        "dashboard.quick_actions": "Thao tác nhanh",
        "dashboard.btn_new_project": "Tạo dự án mới",
        "dashboard.btn_open_projects": "Quản lý dự án",
        "dashboard.btn_test_job": "Chạy kiểm tra tác vụ nền",
        "dashboard.btn_reaper_ping": "Ping Mock REAPER",
        "dashboard.cancel_job": "Hủy",
        "dashboard.retry_job": "Thử lại",
        "projects.title": "Quản lý Dự án",
        "projects.create_group": "Tạo dự án mới",
        "projects.name_placeholder": "Tên dự án (VD: Suno Ballad Master 01)",
        "projects.desc_placeholder": "Mô tả ngắn (tùy chọn)",
        "projects.btn_create": "Tạo dự án",
        "projects.btn_open_manifest": "Mở project.json...",
        "projects.btn_register_audio": "Đăng ký file âm thanh...",
        "projects.btn_backup": "Tạo bản sao lưu",
        "projects.list_title": "Danh sách Dự án",
        "projects.assets_title": "Tệp âm thanh đã đăng ký (Bảo toàn file gốc)",
        "projects.history_title": "Lịch sử xử lý",
        "projects.created_ok": "Đã tạo dự án '{name}'.",
        "projects.backup_ok": "Đã tạo bản sao lưu: {path}",
        "projects.registered_ok": "Đã đăng ký tệp âm thanh '{name}' ({sr} Hz, {ch} kênh).",
        "reaper.title": "Cầu nối REAPER (REAPER Bridge)",
        "reaper.mock_banner": "CẢNH BÁO: Đang sử dụng Mock REAPER Bridge (Giai đoạn 1). Không kết nối với ứng dụng REAPER thật. Giao thức IPC Lua ReaScript thật sẽ được triển khai ở Giai đoạn 2.",
        "reaper.btn_connect": "Kết nối Mock",
        "reaper.btn_disconnect": "Ngắt kết nối",
        "reaper.btn_ping": "Gửi Ping",
        "reaper.btn_project_info": "Lấy thông tin dự án",
        "reaper.btn_create_track": "Tạo Track mẫu",
        "reaper.btn_undo": "Hoàn tác (Undo)",
        "reaper.btn_redo": "Làm lại (Redo)",
        "reaper.response_title": "Phản hồi giao thức JSON gần nhất",
        "settings.title": "Cài đặt Ứng dụng",
        "settings.language": "Ngôn ngữ giao diện",
        "settings.projects_dir": "Thư mục lưu dự án",
        "settings.reaper_path": "Đường dẫn REAPER (reaper.exe)",
        "settings.compute_device": "Thiết bị tính toán ưu tiên",
        "settings.allow_cloud": "Cho phép AI đám mây (Mặc định tắt - ưu tiên Offline)",
        "settings.max_jobs": "Số tác vụ nền tối đa",
        "settings.log_level": "Mức ghi nhật ký",
        "settings.btn_save": "Lưu cài đặt",
        "settings.saved_ok": "Đã lưu cài đặt thành công.",
        "logs.title": "Nhật ký Hệ thống",
        "logs.level_filter": "Lọc theo mức độ:",
        "logs.btn_clear": "Xóa màn hình nhật ký",
        "logs.file_location": "Tệp nhật ký: {path}",
        "planned.badge": "CHƯA KHẢ DỤNG TRONG GIAI ĐOẠN 1 — ĐÃ LÊN KẾ HOẠCH",
        "planned.phase_label": "Kế hoạch triển khai: {phase}",
        "planned.honesty_note": "AI Music Studio không tạo nút giả lập hoạt động. Tính năng này sẽ được kích hoạt sau khi hoàn tất và kiểm thử đầy đủ ở giai đoạn tương ứng.",
        "common.error": "Lỗi",
        "common.info": "Thông báo",
        "common.col_name": "Tên",
        "common.col_status": "Trạng thái",
        "common.col_progress": "Tiến độ",
        "common.col_message": "Thông điệp",
        "common.col_actions": "Thao tác",
        "common.col_time": "Thời gian",
        "common.col_level": "Mức",
        "common.col_logger": "Mô-đun",
        "common.col_role": "Vai trò",
        "common.col_format": "Định dạng",
        "common.col_sr": "Tần số mẫu",
        "common.col_channels": "Kênh",
        "common.col_duration": "Thời lượng (s)",
        "common.col_sha": "SHA-256",
    },
    "en": {
        "app.title": "AI Music Studio",
        "app.subtitle": "Intelligent Audio Post-Production Workstation",
        "nav.dashboard": "Dashboard",
        "nav.projects": "Projects",
        "nav.analyzer": "Audio Analyzer",
        "nav.separation": "Stem Separation",
        "nav.restoration": "Audio Restoration",
        "nav.mixing": "AI Mixing",
        "nav.mastering": "Mastering",
        "nav.assistant": "AI Assistant",
        "nav.reaper_bridge": "REAPER Bridge",
        "nav.models": "Model Manager",
        "nav.settings": "Settings",
        "nav.logs": "Logs",
        "status.no_project": "No project selected",
        "status.active_project": "Project: {name}",
        "status.reaper_mock": "REAPER: MOCK (Not Real REAPER)",
        "status.reaper_live_connected": "REAPER: LIVE (Connected)",
        "status.reaper_disconnected": "REAPER: LIVE (Disconnected)",
        "status.device": "Device: {device}",
        "dashboard.title": "Dashboard",
        "dashboard.current_project": "Current Project",
        "dashboard.no_project_hint": "Create or open a project in the Projects tab to begin non-destructive audio work.",
        "dashboard.hardware": "System Resources & Tools",
        "dashboard.reaper_status": "REAPER Bridge Status",
        "dashboard.recent_jobs": "Recent Background Jobs",
        "dashboard.quick_actions": "Quick Actions",
        "dashboard.btn_new_project": "New Project",
        "dashboard.btn_open_projects": "Manage Projects",
        "dashboard.btn_test_job": "Run Background Job Self-Test",
        "dashboard.btn_reaper_ping": "Ping Mock REAPER",
        "dashboard.cancel_job": "Cancel",
        "dashboard.retry_job": "Retry",
        "projects.title": "Project Manager",
        "projects.create_group": "Create New Project",
        "projects.name_placeholder": "Project name (e.g., Suno Ballad Master 01)",
        "projects.desc_placeholder": "Short description (optional)",
        "projects.btn_create": "Create Project",
        "projects.btn_open_manifest": "Open project.json...",
        "projects.btn_register_audio": "Register Audio File...",
        "projects.btn_backup": "Create Backup",
        "projects.list_title": "Projects",
        "projects.assets_title": "Registered Audio Assets (Originals Preserved)",
        "projects.history_title": "Processing History",
        "projects.created_ok": "Created project '{name}'.",
        "projects.backup_ok": "Created backup: {path}",
        "projects.registered_ok": "Registered audio '{name}' ({sr} Hz, {ch} ch).",
        "reaper.title": "REAPER Bridge",
        "reaper.mock_banner": "WARNING: Mock REAPER Bridge is active (Phase 1). This is NOT connected to a real REAPER instance. The real Lua ReaScript file-IPC bridge will be implemented in Phase 2.",
        "reaper.btn_connect": "Connect Mock",
        "reaper.btn_disconnect": "Disconnect",
        "reaper.btn_ping": "Send Ping",
        "reaper.btn_project_info": "Get Project Info",
        "reaper.btn_create_track": "Create Mock Track",
        "reaper.btn_undo": "Undo",
        "reaper.btn_redo": "Redo",
        "reaper.response_title": "Latest JSON Protocol Response",
        "settings.title": "Application Settings",
        "settings.language": "Interface Language",
        "settings.projects_dir": "Projects Root Directory",
        "settings.reaper_path": "REAPER Executable Path (reaper.exe)",
        "settings.compute_device": "Preferred Compute Device",
        "settings.allow_cloud": "Allow Cloud AI (Disabled by default - Offline-first)",
        "settings.max_jobs": "Max Concurrent Background Jobs",
        "settings.log_level": "Log Level",
        "settings.btn_save": "Save Settings",
        "settings.saved_ok": "Settings saved successfully.",
        "logs.title": "System Logs",
        "logs.level_filter": "Filter by level:",
        "logs.btn_clear": "Clear Log View",
        "logs.file_location": "Log file: {path}",
        "planned.badge": "UNAVAILABLE IN PHASE 1 — PLANNED",
        "planned.phase_label": "Scheduled Implementation: {phase}",
        "planned.honesty_note": "AI Music Studio does not ship fake working buttons. This module will be enabled once implemented and tested in its target phase.",
        "common.error": "Error",
        "common.info": "Information",
        "common.col_name": "Name",
        "common.col_status": "Status",
        "common.col_progress": "Progress",
        "common.col_message": "Message",
        "common.col_actions": "Actions",
        "common.col_time": "Time",
        "common.col_level": "Level",
        "common.col_logger": "Module",
        "common.col_role": "Role",
        "common.col_format": "Format",
        "common.col_sr": "Sample Rate",
        "common.col_channels": "Channels",
        "common.col_duration": "Duration (s)",
        "common.col_sha": "SHA-256",
    },
}


class LocalizationManager:
    """Manages active UI language and notifies views when language changes."""

    def __init__(self, language: str = "vi") -> None:
        self._language = language if language in TRANSLATIONS else "vi"
        self._listeners: list[Callable[[str], None]] = []

    @property
    def language(self) -> str:
        return self._language

    def set_language(self, language: str) -> None:
        if language not in TRANSLATIONS:
            raise ValueError(f"Unsupported language: {language}")
        if language == self._language:
            return
        self._language = language
        for listener in list(self._listeners):
            listener(self._language)

    def add_listener(self, callback: Callable[[str], None]) -> None:
        if callback not in self._listeners:
            self._listeners.append(callback)

    def t(self, key: str, **kwargs: object) -> str:
        table = TRANSLATIONS.get(self._language, TRANSLATIONS["en"])
        template = table.get(key, TRANSLATIONS["en"].get(key, key))
        if kwargs:
            try:
                return template.format(**kwargs)
            except Exception:
                return template
        return template
