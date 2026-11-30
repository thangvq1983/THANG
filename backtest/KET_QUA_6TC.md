# Kiểm chứng lịch sử bộ quét 6 tiêu chí (quet6)

**Dữ liệu và cách chạy**
- Dữ liệu: 120 cặp USDT perpetual lớn nhất, **01/05–29/10/2026** (khoảng 4 340 giờ).
- Mỗi giờ: chạy lại đúng `quet6/scoring.py`, chỉ dùng dữ liệu có trước thời điểm đó.
- Mô phỏng lệnh trên nến 15m trong 48 giờ, trừ phí + trượt giá 0,07%/chiều. Nếu cùng một nến chạm cả SL và TP thì tính là SL.
- Một coin + hướng chỉ tính một tín hiệu trong mỗi 8 giờ.
- Chia đôi thời gian để tránh "khớp quá khứ": **trong mẫu** 05–07/2026, **ngoài mẫu** 08–10/2026.
- Tái hiện:
  - `python backtest/kiem_chung_6tc.py --thu-muc <cache> --tu 2026-05-01 --den 2026-10-29 --ra 6tc.jsonl`
  - `python backtest/phan_tich_6tc.py 6tc.jsonl tim`
  - `python backtest/bien_the_6tc.py --thu-muc <cache> --tin-hieu 6tc.jsonl`

## 1. Quy tắc gốc (≥ 4/6 điểm, SL sau swing + 0.5 ATR, TP ở mức S/R kế tiếp)

| | Số lệnh | Thắng | R trung bình (sau phí) |
|---|---|---|---|
| LONG | 1 488 | 38% | −0,03 |
| SHORT | 1 113 | 38% | −0,07 |

**Kết luận: gần hoà vốn, hơi lỗ sau phí – chưa có lợi thế.**
- Điểm 5–6 không tốt hơn ổn định so với điểm 4.
- Không tiêu chí đơn lẻ nào giúp ổn định ở cả hai nửa dữ liệu.
- Tiêu chí 6 (R:R ≥ 2 tới mức S/R) **làm kết quả kém hơn** ở cả LONG lẫn SHORT, cả hai nửa: TP đặt xa nên chỉ thắng khoảng 30%.

## 2. Thử 2 592 bộ lọc kết hợp
Các yếu tố thử: điểm, tiêu chí bắt buộc, TP là mức thật, giới hạn SL, volume, lọc BTC 4h, RSI.
- Các bộ tốt nhất trong mẫu đạt **+0,10 đến +0,12R** (SHORT).
- Cùng các bộ đó **ngoài mẫu chỉ còn −0,38 đến −0,52R**, tức là khớp ngẫu nhiên với quá khứ.
- **Không áp dụng bộ lọc nào.**

## 3. Cách đặt SL / TP

Giữ nguyên điểm vào, chỉ đổi cách thoát lệnh. Kết quả cho tín hiệu từ 4 điểm:

| Cách thoát | LONG trong / ngoài mẫu | SHORT trong / ngoài mẫu |
|---|---|---|
| Cũ: TP theo S/R (50% TP1 + hoà vốn + TP2) | −0,117 / −0,015 | −0,038 / −0,156 |
| **Mới: SL rộng ×1,5 · 50% ở 1R + dời SL hoà vốn · 50% ở 2R** | **−0,110 / −0,009** | **−0,015 / −0,108** |

- Với tín hiệu từ 3 điểm, cách mới cũng tốt hơn ở cả 4 ô.
- Tỷ lệ thắng tăng **từ 35–40% lên khoảng 44–52%**.
- **Đã áp dụng làm kế hoạch lệnh mặc định** (`vao_lenh` trong `quet6/config.yaml`).

## 4. Các ngưỡng "bỏ qua"
- **SL xa không xấu hơn.** LONG có SL gốc ≥ 6% còn tốt hơn LONG có SL hẹp, ở cả hai nửa, vì SL hẹp bị phí ăn mòn nhiều tính theo R.
- **Volume 1–5 triệu USDT không xấu hơn rõ rệt.**
- Vì vậy chỉ **BỎ QUA** các trường hợp cực đoan: SL > 25%, volume < 1 triệu USDT, short coin tăng nóng ở mức nguy hiểm. Các trường hợp còn lại chỉ cảnh báo.

## Kết luận
- Bộ 6 tiêu chí **chưa cho lợi thế thống kê**. Kết quả trung bình gần hoà vốn sau phí.
- Thay đổi đã chứng minh được là **cách quản lý lệnh**: thắng thường xuyên hơn, kết quả bằng hoặc tốt hơn.
- Hãy dùng công cụ như bộ lọc tham khảo, rủi ro ≤ 1% vốn mỗi lệnh.
- **Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.**
