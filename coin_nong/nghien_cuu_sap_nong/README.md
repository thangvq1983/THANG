# Mã nghiên cứu mô hình "sắp biến động mạnh" (coin_nong/mo_hinh_sap_nong.json)

Chạy sau `python -m coin_nong.nghien_cuu <thư_mục>` (đã tải nến 1h mọi coin vào `<thư_mục>/k`). Các script dùng đường dẫn
`/tmp/claude-0/hot` (dữ liệu) và `/tmp/claude-0/pre` (kết quả) – sửa lại cho máy của bạn. Cần numpy.

1. `build.py` – đặc trưng mỗi 2 giờ cho mọi coin + nhãn (giá đóng cao nhất 24h tới ≥ +30%) → X.npy (~6 triệu dòng)
2. `an.py` – tỷ lệ nhãn theo thập phân vị từng đặc trưng (trong / ngoài mẫu)
3. `lr.py` – hồi quy logistic học trên 2024-01..2025-06, AUC + top-k ngoài mẫu
4. `calib2.py` – bảng xác suất theo nhóm điểm cho coin có 24h từ −10% đến +30% → mo_hinh_sap_nong.json
5. `sim2.py` – mô phỏng LONG top 3 / top 10 mỗi 2 giờ (vào ngay hoặc chờ phá đỉnh 24h), cắt lỗ 2 ATR(1h), TP 2R/3R, phí + trượt + funding
6. `parity.py` – so điểm của bản Python thuần (coin_nong/du_bao.py) với bản numpy

Kết quả: AUC ~0,85 ngoài mẫu (xếp hạng biến động tốt) nhưng long theo danh sách lỗ −0,04..−0,13R/lệnh ở cả hai giai đoạn.
