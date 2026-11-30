# Hướng dẫn sử dụng AI Music Studio (Tiếng Việt) — Giai đoạn 1

## 1. Khởi chạy ứng dụng

Mở PowerShell tại thư mục dự án `d:\AI-Music-Studio` và chạy:

```powershell
.\scripts\launch.ps1
```

Hoặc chạy trực tiếp:

```powershell
.\.venv\Scripts\python.exe -m app.main
```

## 2. Các chức năng hiện có (Giai đoạn 1)

1. **Tổng quan (Dashboard):**
   - Xem dự án đang mở, thông số phần cứng thật (CPU, RAM, ổ đĩa, CUDA/CPU, FFmpeg, REAPER).
   - Theo dõi tác vụ nền gần đây, chạy kiểm tra tác vụ nền (`Chạy kiểm tra tác vụ nền`), Hủy (`Cancel`) hoặc Thử lại (`Retry`).
2. **Dự án (Projects):**
   - Tạo dự án mới với cấu trúc thư mục tách biệt (`sources/`, `stems/`, `working/`, `exports/`, `backups/`, `reports/`).
   - Mở dự án cũ từ tệp `project.json`.
   - Đăng ký tệp âm thanh (`WAV`, `FLAC`, `MP3`, `OGG`, `AIFF`, `M4A`): ứng dụng tự động đọc tần số mẫu, số kênh, thời lượng, sao chép không ghi đè vào `sources/` và kiểm tra mã băm SHA-256. Tệp gốc của bạn **không bao giờ bị sửa đổi**.
   - Tạo bản sao lưu (`Tạo bản sao lưu`) cho tệp manifest dự án.
3. **Cầu nối REAPER (REAPER Bridge — Live File-IPC & Mock):**
   - Hỗ trợ chọn rõ ràng giữa **Live File-IPC (REAPER thật)** và **Mock Adapter (Giả lập)** — không bao giờ âm thầm chuyển về Mock khi REAPER thật chưa kết nối.
   - Tích hợp **Quét REAPER**, **Chọn reaper.exe**, **Mở REAPER**, **Cài đặt Cầu nối** (có xem trước danh sách tệp & yêu cầu xác nhận trước khi ghi vào thư mục REAPER), **Hướng dẫn cài đặt**, **Kết nối / Ngắt kết nối**, **Nhập Audio / Nhập Stems dự án**, và **Mở Nhật ký Bridge**.
4. **Cài đặt (Settings):**
   - Chuyển đổi ngôn ngữ Tiếng Việt / English trực tiếp không cần khởi động lại.
   - Cấu hình thư mục dự án, đường dẫn `reaper.exe`, thiết bị tính toán, số tác vụ nền và mức ghi nhật ký.
   - Tùy chọn AI đám mây mặc định **tắt** (ưu tiên Offline).
5. **Nhật ký (Logs):**
   - Theo dõi nhật ký hệ thống theo thời gian thực và lọc theo mức độ (`DEBUG`, `INFO`, `WARNING`, `ERROR`).

## 3. Các mục đang lên kế hoạch

Các mục **Phân tích âm thanh**, **Tách Stem AI**, **Phục hồi âm thanh**, **Trộn âm AI**, **Mastering**, **Trợ lý AI**, và **Quản lý Mô hình** được gắn nhãn rõ ràng là chưa khả dụng trong Giai đoạn 1 và sẽ được kích hoạt dần từ Giai đoạn 3 đến Giai đoạn 8.
