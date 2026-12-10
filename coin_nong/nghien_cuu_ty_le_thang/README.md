# Tăng tỷ lệ thắng mà không làm giảm lãi kỳ vọng (3.4)

Dữ liệu và chi phí giống các nghiên cứu trước: nến 1h, 2024-01 → 2026-11, có phí, trượt giá và funding.
Hai giai đoạn: trước 07/2025 và từ 07/2025.

## SHORT coin nóng (vào sớm tại mức gãy) – `tp_short.py`

| Cách chốt lời | Thắng (trước / sau) | Lãi mỗi lệnh (trước / sau) |
|---|---|---|
| TP 1R (giữ nguyên) | 59% / 66% | +0,09R / +0,15R |
| TP 0,5R | 70% / 73% | +0,02R / +0,08R |
| TP 0,75R | 62% / 68% | +0,04R / +0,12R |

Chốt một nửa sớm, hoặc dời cắt lỗ về hòa vốn, đều cho lãi thấp hơn TP 1R.

## Lọc SHORT coin nóng – `loc_short.py`, `boot.py`

Tỷ lệ tài khoản long/short lúc nóng ≥ 3: 62 lệnh, thắng 68%, +0,31R mỗi lệnh.
- Khoảng tin cậy 90% (lấy mẫu lại theo ngày): +0,13 đến +0,48R.
- Dương ở cả 2 giai đoạn.
- 4/6 nửa năm có lãi.

Cảnh báo: ngưỡng 3 được chọn sau khi đã xem dữ liệu.

## LONG hồi khi thị trường sập – `tp_long.py`

| Cách thoát lệnh | Thắng (trước / sau) | Lãi mỗi lệnh (trước / sau) |
|---|---|---|
| Chốt lời +20% (dùng từ 3.4) | 70% / 67% | +0,29R / +0,29R |
| Giữ 72 giờ, không chốt lời | 69% / 64% | +0,21R / +0,40R |

Hai cách lãi tương đương. Chốt lời +20% ổn định hơn giữa hai giai đoạn.
