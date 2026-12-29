# ETCRAFT FB Poster — Trạm điều khiển

Ứng dụng desktop mã nguồn mở (PySide6 + Playwright) hỗ trợ quản lý và đăng bài nhóm Facebook với giao diện **Trạm điều khiển** (tông tím đêm + cyan), chạy trên phần lõi PRO (`vendor/etcraft_poster/`).

## Tải về & cài đặt (không cần Python)

Truy cập trang phát hành mới nhất:
**[Releases · khacthuan314-boop/ETCRAFT-FB-Poster](https://github.com/khacthuan314-boop/ETCRAFT-FB-Poster/releases/latest)**

- **`ETCRAFT-FB-Poster-Setup.exe`** *(khuyến nghị)*: bộ cài Windows không cần quyền admin, tự tạo lối tắt Desktop & Start Menu, có thể gỡ trong *Settings → Apps*.
- **`ETCRAFT-FB-Poster-win64.zip`**: bản portable — giải nén toàn bộ thư mục và mở `ETCRAFT-FB-Poster.exe` (giữ nguyên thư mục `_internal` đi kèm).

### Yêu cầu
- Windows 10 hoặc 11 (64-bit).
- Đã cài **Cốc Cốc**, **Chrome** hoặc **Microsoft Edge** (Edge có sẵn trên Windows 10/11).
- Nếu Windows SmartScreen hiện *"Windows protected your PC"* do file chưa ký số: bấm **More info** → **Run anyway**.

## Tính năng chính
- **Hôm nay**: vòng tiến độ, nút Đăng ngay / Tạm dừng / Dừng / Chạy thử (mô phỏng), thẻ lịch tự động & ngăn trượt chỉnh lịch/giới hạn, biểu đồ 7 ngày và nhật ký trực tiếp.
- **Nội dung**: quản lý mẫu bài (chèn biến, xoay chữ `{a|b}`, xem trước trực tiếp, khảo sát, ảnh riêng), **Thư viện ảnh** ảo hóa tải nền (chọn nhiều, xóa tại chỗ giữ vị trí cuộn), và chỉnh biến nội dung.
- **Nhóm**: lọc/quản lý nhóm Facebook, kiểm tra quyền đăng, tự tìm nhóm, xuất CSV và tab Tham gia nhóm.
- **Tương tác**: cấu hình, xem trước, chạy phiên và xem lịch sử tương tác.
- **Hệ thống**: quản lý tài khoản dạng thẻ, cài đặt trình duyệt/selector JSON và nhật ký chi tiết.
- Hỗ trợ bảng lệnh nhanh **`Ctrl+K`**, thông báo **Toast**, banner cảnh báo khi Facebook chặn (`sig_blocked`) và đã sửa lỗi `ScheduleService.refresh(cfg)`.

> Dữ liệu người dùng (cơ sở dữ liệu, cấu hình, ảnh, hồ sơ trình duyệt) được lưu tách biệt tại `%APPDATA%\ETCRAFT-FB-Poster` trên máy từng người — không có dữ liệu cá nhân nào nằm trong repository hoặc bộ cài.

## Chạy từ mã nguồn (Windows, Python 3.12)

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python run.py
```

## Đóng gói `.exe` & bộ cài

```powershell
.\.venv\Scripts\pyinstaller --noconfirm --clean --windowed --name ETCRAFT-FB-Poster `
  --icon assets\etcraft.ico `
  --add-data "vendor;vendor" --add-data "assets;assets" `
  --collect-all playwright `
  --hidden-import sqlite3 --hidden-import playwright.sync_api `
  --hidden-import urllib.parse --hidden-import unicodedata `
  --hidden-import secrets --hidden-import PySide6.QtSvg `
  --exclude-module PySide6.QtQml --exclude-module PySide6.QtQuick `
  --exclude-module PySide6.QtPdf --exclude-module PySide6.QtVirtualKeyboard `
  run.py
```

Tạo bộ cài Windows bằng Inno Setup 6: `iscc installer.iss`.

## Đóng góp & bản quyền
- Mọi người đều có thể **Fork**, báo lỗi qua **Issues**, hoặc gửi đề xuất sửa đổi qua **Pull Requests**.
- Repository gốc (`main`) do **[@khacthuan314-boop](https://github.com/khacthuan314-boop)** quản lý và phê duyệt mọi thay đổi.
- Dự án phát hành theo giấy phép **[MIT License](LICENSE)**.
