# Bộ cài Binance Futures Scanner 1.9.0

## Máy tính Windows
- **BinanceScanner_Setup_1.9.0.exe**: bấm vào tên file → **Download raw file** → bấm đúp để cài (Windows cảnh báo: More info → Run anyway).
- **BinanceScanner_Portable_1.9.0.zip**: bản không cần cài.

## Điện thoại Android (Redmi, Xiaomi, Samsung…)
1. Cài **Termux** (và **Termux:Widget**) từ F-Droid: https://f-droid.org/packages/com.termux/ – không dùng bản CH Play.
2. Mở Termux, gõ:
   ```
   curl -L -o cai.sh https://github.com/thangvq1983/THANG/raw/ban-cai/ban_cai/cai_dat_android.sh && bash cai.sh
   ```
3. Trình duyệt tự mở `http://127.0.0.1:8686` → menu ⋮ → **Thêm vào màn hình chính**.
4. Lần sau: chạm widget **Binance Scanner** hoặc gõ `bs` trong Termux. Tắt: `bs-tat`.

Redmi/Xiaomi: Cài đặt → Ứng dụng → Termux → Tiết kiệm pin: **Không hạn chế**, bật **Tự khởi chạy**.
Chi tiết: README mục 1b.

Mới trong 1.9.0: bản Android; nút **Cấu hình** và **Khoá API** sửa ngay trên trang (kiểm tra lỗi trước khi lưu, khoá không bao giờ hiện lại).
1.8.0: bot SHORT/LONG viết lại, TP1/TP2, hòa vốn, SL bám giá, giao dịch trực tiếp trên ứng dụng.
Tiền thật vẫn bị khoá cho tới khi config.yaml ghi `bot: mode: live` và bạn gõ câu xác nhận. Đọc README mục 8 trước khi dùng tiền thật.
