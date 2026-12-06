# Kiểm chứng: quyết định LONG / SHORT cho MỌI coin (bản 2.4.0)

Câu hỏi: gộp các chỉ số Binance, các sàn khác và toàn thị trường thì có ra được quyết định LONG / SHORT có lãi cho mọi coin không?

## Cách làm
- **Dữ liệu**: nến 1h của 758 coin USDT vĩnh cửu Binance (gồm coin đã hủy niêm yết) và toàn bộ lịch sử funding (`fdl_all.py`), từ 2024-01 đến 2026-11.
- **Quyết định**: Mỗi ngày lúc 00:00 UTC, với mọi coin có volume 24h ≥ 20 triệu USDT: áp dụng quy tắc, giữ lệnh 24 giờ. (133,906 lần, 1034 ngày; `build.py`)
- **Chi phí**: Đã trừ phí + trượt giá 0,12% mỗi lệnh và funding thật trong lúc giữ lệnh. Khoảng tin cậy 95% tính theo NGÀY (gộp các lệnh cùng ngày) để không bị thổi phồng.
- **Giai đoạn**: trong mẫu 2024-01 → 2025-06 · ngoài mẫu 2025-07 → 2026-11. Giai đoạn đầu phần lớn là thị trường tăng, giai đoạn sau phần lớn là thị trường giảm. Một quy tắc chỉ đáng tin khi có lãi ở CẢ HAI.
- Các quy tắc được chọn TRƯỚC khi xem kết quả (`an.py`, `an_vote.py`); bảng dưới là toàn bộ, không bỏ bớt quy tắc nào.

## Kết quả (lãi trung bình mỗi ngày sau phí, [khoảng tin cậy 95%])
| Quy tắc | Trong mẫu | Ngoài mẫu |
|---|---|---|
| Mốc so sánh: LONG mọi coin | -0.13% [-0.52, +0.23] | -0.20% [-0.49, +0.07] |
| Mốc so sánh: SHORT mọi coin | -0.11% [-0.47, +0.28] | -0.04% [-0.31, +0.25] |
| Theo xu hướng: giá trên EMA 20 ngày và tăng 7 ngày → LONG | +0.04% [-0.40, +0.47] | -0.06% [-0.39, +0.32] |
| Theo xu hướng: giá dưới EMA 20 ngày và giảm 7 ngày → SHORT | -0.02% [-0.46, +0.39] | +0.13% [-0.22, +0.47] |
| Theo đà: 10% coin tăng mạnh nhất 7 ngày → LONG | +0.12% [-0.33, +0.63] | +0.04% [-0.53, +0.66] |
| Theo đà: 10% coin giảm mạnh nhất 7 ngày → SHORT | -0.11% [-0.55, +0.32] | +0.15% [-0.37, +0.61] |
| Bắt đáy: 10% coin giảm mạnh nhất 7 ngày → LONG | -0.13% [-0.56, +0.31] | -0.39% [-0.85, +0.13] |
| Bắt đỉnh: 10% coin tăng mạnh nhất 7 ngày → SHORT | -0.36% [-0.87, +0.09] | -0.28% [-0.90, +0.29] |
| Bắt đáy: 10% coin giảm mạnh nhất 24h → LONG | -0.06% [-0.50, +0.41] | -0.17% [-0.67, +0.39] |
| Bắt đỉnh: 10% coin tăng mạnh nhất 24h → SHORT | -0.08% [-0.53, +0.36] | -0.52% [-1.17, +0.13] |
| Funding ≤ −0,05% (đám đông short) → LONG | -0.08% [-0.84, +0.58] | -0.21% [-0.73, +0.33] |
| Funding ≥ +0,05% (đám đông long) → SHORT | -3.94% [-11.55, +0.51] | +0.33% [-1.33, +2.02] |
| 10% coin funding thấp nhất → LONG | -0.09% [-0.48, +0.32] | -0.14% [-0.63, +0.35] |
| 10% coin funding cao nhất → SHORT | -0.19% [-0.60, +0.22] | +0.10% [-0.40, +0.57] |
| 10% coin mua chủ động mạnh nhất → LONG | -0.06% [-0.43, +0.33] | -0.24% [-0.64, +0.16] |
| 10% coin bán chủ động mạnh nhất → SHORT | -0.07% [-0.45, +0.32] | +0.24% [-0.10, +0.59] |
| Khối lượng gấp 3 và giá tăng 24h → LONG | -0.01% [-0.60, +0.67] | +0.18% [-0.52, +0.93] |
| Khối lượng gấp 3 và giá giảm 24h → SHORT | -0.45% [-1.47, +0.47] | -0.07% [-1.06, +0.87] |
| Giá ở đỉnh 30 ngày → LONG | -0.50% [-1.48, +0.43] | -2.35% [-3.96, -0.54] |
| Giá ở đáy 30 ngày → SHORT | +0.25% [-0.93, +1.37] | +0.60% [-1.02, +1.94] |
| Thị trường tăng (>60% coin trên EMA, BTC trên EMA) → LONG mọi coin | +0.13% [-0.44, +0.78] | -0.15% [-0.64, +0.37] |
| Thị trường giảm (<40% coin trên EMA, BTC dưới EMA) → SHORT mọi coin | -0.34% [-0.99, +0.27] | -0.36% [-0.82, +0.12] |
| BTC trên EMA 20 ngày → LONG BTC | +0.04% [-0.23, +0.35] | -0.13% [-0.38, +0.14] |
| BTC dưới EMA 20 ngày → SHORT BTC | -0.33% [-0.75, +0.04] | +0.06% [-0.23, +0.30] |

### Gộp phiếu 6 chỉ số (giống cách phần mềm tính "phiếu")
| Ngưỡng | Trong mẫu | Ngoài mẫu |
|---|---|---|
| Tổng phiếu ≥ +2 → LONG | +0.10% [-0.45, +0.67] | +0.11% [-0.88, +1.09] |
| Tổng phiếu ≤ -2 → SHORT | +0.07% [-0.45, +0.56] | +0.48% [-0.13, +1.06] |
| Tổng phiếu ≥ +3 → LONG | -0.08% [-0.60, +0.49] | +1.27% [-0.14, +3.32] |
| Tổng phiếu ≤ -3 → SHORT | -0.04% [-0.58, +0.50] | -0.31% [-1.11, +0.41] |
| Tổng phiếu ≥ +4 → LONG | +0.04% [-0.56, +0.69] | +0.60% [-0.57, +2.13] |
| Tổng phiếu ≤ -4 → SHORT | -0.41% [-1.14, +0.34] | +0.37% [-0.27, +1.01] |
| Tổng phiếu ≥ +5 → LONG | -0.20% [-0.86, +0.47] | +2.01% [+0.34, +4.16] |
| Tổng phiếu ≤ -5 → SHORT | -0.60% [-1.40, +0.22] | +1.24% [+0.43, +2.01] |

gộp phiếu không có lãi ổn định qua kiểm chứng (lỗ trước 07/2025, chỉ lãi sau đó)

### Các sàn khác: funding Binance so với Hyperliquid (03/2026 → 11/2026, 35 coin có ở cả Binance và Hyperliquid, 6,156 lần quyết định; `hl_dl.py`, `an_hl.py`)
| Quy tắc | Nửa đầu | Nửa sau |
|---|---|---|
| Mốc: LONG mọi coin có HL | -0.21% [-0.61, +0.15] | -0.05% [-0.64, +0.58] |
| Mốc: SHORT mọi coin có HL | -0.03% [-0.39, +0.37] | -0.19% [-0.82, +0.40] |
| Binance funding cao hơn HL (top 20%) → SHORT | -0.00% [-0.46, +0.40] | -0.06% [-0.76, +0.65] |
| Binance funding thấp hơn HL (đáy 20%) → LONG | -0.17% [-0.73, +0.38] | -0.22% [-0.90, +0.49] |
| Cả hai sàn funding ≥ 0,03%/8h → SHORT | – | – |
| Cả hai sàn funding ≤ -0,01%/8h → LONG | +0.14% [-0.37, +0.71] | -0.38% [-1.31, +0.46] |
| Hai sàn trái dấu funding → SHORT | -0.19% [-0.63, +0.21] | -0.32% [-1.01, +0.33] |

Chỉ Hyperliquid cho tải lịch sử funding đủ dài. Không cách nào có lãi chắc chắn ở cả hai nửa giai đoạn – số liệu các sàn khác trong phần mềm để MÔ TẢ thị trường, không phải tín hiệu. OKX, Bybit, Bitget, Gate chỉ cho lấy lịch sử funding ngắn (vài tuần đến 3 tháng), không đủ để kiểm chứng.

## Kết luận
0/22 quy tắc và 0/8 cách gộp phiếu có lãi chắc chắn (khoảng tin cậy > 0) ở cả hai giai đoạn. Vì vậy với coin không có tín hiệu riêng, quyết định cuối là CHỜ – phiếu tổng hợp chỉ để tham khảo. LONG / SHORT chỉ đến từ: tín hiệu SHORT coin nóng gãy đà, tin hủy niêm yết spot, long hồi khi cả thị trường sập.

Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.
