# Kiểm chứng: chỉ số nào báo trước giá SẮP TĂNG / SẮP GIẢM? (bản 2.5.0)

## Cách làm
- Lúc 00:00 và 12:00 UTC mỗi ngày, mọi coin USDT vĩnh cửu Binance có volume 24h ≥ 20 triệu USDT (2024-01 → 2026-11, gồm coin đã hủy niêm yết). Xếp hạng so với các coin khác cùng thời điểm. Đo giá sau 4h, 24h, 72h. (267,510 lần quan sát, 761 coin)
- Lệnh short thử: vào ngay, đóng sau 4 giờ, trừ phí + trượt giá 0,12% và funding THẬT trong 4 giờ đó.
- Giai đoạn: trước = 2024-01 → 2025-06 (phần lớn thị trường tăng) · sau = 2025-07 → 2026-11 (phần lớn thị trường giảm).
- Khoảng tin cậy 95% bootstrap theo NGÀY.
- Dữ liệu: nến 1h + lịch sử funding Binance của mọi coin (cả coin đã hủy niêm yết). Kịch bản: `build2.py` → `an_dh.py` (40 điều kiện) → `fund4.py` (funding thật) → `an_dh2.py` (kết hợp) → `ghi_dh.py` (ghi `../dau_hieu_kiem_chung.json`).

## 40 điều kiện đã thử
Xem `ket_qua_dieu_kien.txt`: tỷ lệ giá cao hơn sau 4h / 24h / 72h và lợi nhuận so với trung bình thị trường cùng lúc, ở cả hai giai đoạn. Chỉ các điều kiện dưới đây khác mốc ổn định ở CẢ HAI giai đoạn, và tất cả đều theo hướng GIẢM.

## Ba dấu hiệu sắp giảm (4 giờ tới)
| Dấu hiệu | Giai đoạn | giá thấp hơn sau 4h · giá TB sau 4h [KTC] · short 4h sau phí + funding [KTC] |
|---|---|---|
| Mọi coin (mốc so sánh) | trước | 53% · -0.08% [-0.22, +0.06] · -0.04% [-0.19, +0.10] |
| | sau | 53% · -0.12% [-0.22, -0.02] · -0.02% [-0.12, +0.08] |
| Tăng mạnh nhất 24h | trước | 56% · -0.17% [-0.33, -0.00] · +0.02% [-0.14, +0.19] |
| | sau | 57% · -0.34% [-0.52, -0.17] · +0.12% [-0.07, +0.31] |
| Volume đột biến | trước | 56% · -0.20% [-0.36, -0.04] · +0.05% [-0.11, +0.21] |
| | sau | 57% · -0.36% [-0.53, -0.19] · +0.13% [-0.06, +0.31] |
| Funding âm nhất | trước | 56% · -0.23% [-0.37, -0.07] · +0.06% [-0.10, +0.21] |
| | sau | 60% · -0.50% [-0.66, -0.34] · +0.13% [-0.02, +0.28] |
| Có 2/3 dấu hiệu | trước | 57% · -0.24% [-0.40, -0.06] · +0.09% [-0.07, +0.26] |
| | sau | 57% · -0.35% [-0.58, -0.14] · +0.12% [-0.11, +0.33] |
| Đủ 3/3 dấu hiệu | trước | 61% · -0.47% [-0.85, -0.09] · +0.15% [-0.24, +0.52] |
| | sau | 67% · -1.04% [-1.52, -0.54] · +0.45% [-0.04, +0.89] |
| Từ 2 dấu hiệu | trước | 58% · -0.28% [-0.45, -0.10] · +0.11% [-0.06, +0.27] |
| | sau | 59% · -0.51% [-0.72, -0.28] · +0.19% [-0.03, +0.39] |

## Sắp tăng
Đã thử 40 điều kiện (giá, đà, EMA, RSI, mua/bán chủ động, volume, đỉnh/đáy 7 và 30 ngày, biến động, funding). KHÔNG điều kiện nào cho giá cao hơn ổn định ở cả hai giai đoạn. Vì vậy phần mềm KHÔNG báo "sắp tăng" (trừ tín hiệu long hồi khi cả thị trường sập đã có từ 2.2).

## Kết luận
Ba dấu hiệu báo trước giá GIẢM trong 4 giờ tới ở cả hai giai đoạn: coin tăng mạnh nhất 24h, volume đột biến, funding âm nhất. Có từ 2 dấu hiệu: khoảng 58–59% số lần giá thấp hơn sau 4h (bình thường 53%); đủ 3: 61–67%. Nhưng mức giảm nhỏ (0,3–1%) và funding âm làm người short phải trả phí, nên short theo dấu hiệu này CHƯA có lãi chắc chắn sau phí + funding. Dùng để CẢNH BÁO (đừng long đuổi, cân nhắc chốt lời lệnh long), không phải lệnh short. Lưu ý: ba dấu hiệu được chọn sau khi xem kết quả của 40 điều kiện, nên có thể bị thổi phồng.

Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.
