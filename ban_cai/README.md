# Bộ cài Binance Futures Scanner 1.8.0

- **BinanceScanner_Setup_1.8.0.exe**: bấm vào tên file → **Download raw file** → bấm đúp để cài (Windows cảnh báo: More info → Run anyway).
- **BinanceScanner_Portable_1.8.0.zip**: bản không cần cài.

Mới trong 1.8.0: bot viết lại – vào lệnh SHORT và LONG, chốt lời từng phần (TP1/TP2), dời SL về hòa vốn, SL bám giá,
đóng khi giữ lệnh quá lâu, lọc theo BTC và độ dày sổ lệnh; **giao dịch trực tiếp trên ứng dụng** (xem tài khoản và vị thế,
xem trước rồi xác nhận vào lệnh, đóng lệnh, dời SL hòa vốn) với cùng cơ chế bảo vệ như bot. Tiền thật vẫn bị khoá cho tới
khi config.yaml ghi `bot: mode: live` và bạn gõ câu xác nhận. Đọc README mục 8 trước khi dùng tiền thật.

Các bản trước: 1.7 giao diện mới + bảng điểm kết luận · 1.6 sổ lệnh & dòng tiền lớn · 1.5 mô hình nến · 1.4 đa khung + Wyckoff.
