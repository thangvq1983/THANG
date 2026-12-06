# Kiểm chứng: báo lúc coin BẮT ĐẦU tăng/giảm mạnh có vào lệnh được không? (bản 2.7.0)

## Cách làm
- 935 coin USDT vĩnh cửu Binance, nến 1h, 2024-01 → 2026-11 (gồm coin đã hủy niêm yết).
- "Bắt đầu chạy": nến 1h vừa đóng cao (thấp) hơn giá 4 giờ trước ≥ 10%, coin chưa tăng ≥30% (chưa giảm ≥20%) trong 24h, volume 24h ≥ 20 triệu USDT, lần đầu trong 24 giờ (chuỗi sự kiện ≥5%/4h để biết "lần đầu").
- Đo: giá chạy tiếp thêm 10% hay quay đầu 10% trước (trong 24h); lệnh thử theo hướng và ngược hướng (vào giá mở nến kế tiếp, cắt lỗ 2 ATR, chốt lời 2R, tối đa 24h, trừ 0,30% phí + trượt giá). KTC 95% bootstrap theo ngày.
- Đã thử thêm: ngưỡng 5/8/12%, volume đột biến, hướng BTC, xu hướng 7 ngày, tỷ lệ mua chủ động, funding.
- Kịch bản: `build.py` (tạo sự kiện) → `an.py`, `an2.py`, `tk.py` (phân tích, bộ lọc) → `ghi.py` (ghi `../bat_dau_kiem_chung.json`).

## Kết quả (ngưỡng 10%)
| Nhóm | Giai đoạn | n | chạy tiếp +10% | quay đầu 10% | lệnh theo hướng R/lệnh [KTC] | lệnh ngược R/lệnh [KTC] |
|---|---|---|---|---|---|---|
| Bắt đầu TĂNG | 2024-01→2025-06 | 1664 | 41% | 32% | -0.02 [-0.14, +0.10] | -0.11 [-0.24, +0.02] |
| | 2025-07→2026-11 | 2074 | 49% | 52% | -0.04 [-0.09, +0.01] | -0.00 [-0.06, +0.05] |
| Bắt đầu GIẢM | 2024-01→2025-06 | 1048 | 31% | 41% | -0.09 [-0.36, +0.16] | +0.06 [-0.24, +0.38] |
| | 2025-07→2026-11 | 2072 | 51% | 47% | +0.02 [-0.02, +0.07] | -0.07 [-0.13, -0.02] |

**Kết luận:** không có cách vào lệnh LONG/SHORT nào lúc coin mới bắt đầu chạy có lãi ổn định ở cả hai giai đoạn. Phần mềm chỉ **báo sớm để theo dõi** (khoảng 6,5 lần/ngày), không gắn nhãn LONG/SHORT.
