# Kiểm chứng: OI và lực mua bán có cho biết coin tăng nóng sẽ đi đâu? (bản 1.27.0)

## Dữ liệu
- **Sự kiện**: 4.321 lần tăng nóng, tức tăng ≥30% so với 24h trước, tính trên nến 1h đã đóng. Giai đoạn 2024-01..2026-11, gồm cả coin đã hủy niêm yết.
- **Chỉ số phái sinh**: file `metrics` 5 phút của data.binance.vision (`dl.py`), lấy tại đúng lúc nến nóng đóng:
  - OI;
  - tỷ lệ vị thế long/short của top trader;
  - tỷ lệ long/short theo tài khoản;
  - tỷ lệ mua/bán chủ động (taker).
- **Chia giai đoạn**: trước 2025-07 là “trong mẫu” (1.240 lần), từ 2025-07 trở đi là “ngoài mẫu” (3.081 lần).
- **Kết quả theo dõi**: giá có thấp hơn sau 72h không, có còn tăng thêm ≥20% trong 72h không, và lãi/lỗ (R) của lệnh “short ngay, cắt lỗ trên đỉnh, chốt 2R”, đã trừ phí và funding.

## Kết quả theo 5 nhóm (từ thấp đến cao, `an.py`, `stats.py`)
| Chỉ số | Giá thấp hơn sau 72h, nhóm 1 → nhóm 5 | Short R, nhóm 1 → nhóm 5 | Nhận xét |
|---|---|---|---|
| OI thay đổi 24h | 65% → 71% | −0,03 … −0,12 | OI tăng mạnh: giá dễ thấp hơn sau 72h hơn một chút, nhưng còn tăng thêm ≥20% vẫn ~40% |
| OI thay đổi 4h | 66% → 73% | −0,05 … −0,14 | như trên |
| Tài khoản long/short | 60% → 73% | −0,23 → +0,06 | đám đông nghiêng long: giá dễ thấp hơn sau 72h hơn; cùng chiều ở cả hai giai đoạn |
| Mua/bán chủ động 1h | 70% → 62% | +0,01 → −0,16 | mua chủ động mạnh: giá ít giảm hơn một chút |
| Top trader long/short | 69% → 65% | không rõ | yếu |
| OI / khối lượng 24h | không rõ | không rõ | không ổn định giữa hai giai đoạn |

Chi tiết từng giai đoạn: `coin_nong/oi_kiem_chung.json` (các khóa `trong_mau` và `ngoai_mau`).

## Kết luận
- Các chỉ số OI **mô tả được lực mua bán**, và vài chỉ số có liên hệ yếu nhưng cùng chiều với hướng giá 72h sau.
- **Không chỉ số nào giúp short coin nóng có lãi ổn định sau phí.** Nhóm tốt nhất chỉ được +0,06R/lệnh và không ổn định, vì xác suất coin còn tăng thêm ≥20% (bị ép short) vẫn khoảng 40% ở mọi nhóm.
- Vì vậy phần mềm hiện các chỉ số này **để bạn hiểu lực mua bán**, kèm thống kê lịch sử của nhóm tương tự, chứ không biến chúng thành tín hiệu vào lệnh.

Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.
