# Nghiên cứu chiến lược thay thế – 11/2024 → 10/2026

**Dữ liệu.** Futures USDⓈ-M thật của Binance (data.binance.vision):
- 120 coin; nến 1h và funding từng kỳ; nến spot 1h cho cash-and-carry.
- Mỗi ngày chỉ xét coin có khối lượng trung bình 30 ngày ≥ 20 triệu USDT, trung bình khoảng 57 coin/ngày.

**Quy trình chống "khớp quá mức".**
- Chọn trước các nhóm chiến lược đã có nghiên cứu học thuật về crypto, mỗi nhóm ít tham số.
- Chọn tham số trên **năm đầu** (11/2024–10/2025), kiểm tra trên **năm sau** (11/2025–10/2026).
- Chi phí được tính: phí taker 0.05% + trượt giá mỗi lần đổi vị thế (spot 0.1%); funding phải trả hoặc nhận thật.

**Mốc so sánh – chỉ giữ BTC:**
- năm đầu +55%, Sharpe 1.25;
- năm sau −25%, Sharpe −0.57.

## Kết quả (tham số tốt nhất năm đầu → năm sau)

| Chiến lược | Năm đầu (trong mẫu) | Năm sau (ngoài mẫu) | Mọi tham số, năm sau | Kết luận |
|---|---|---|---|---|
| Động lượng chéo (long mạnh nhất / short yếu nhất) | +68%/năm, Sharpe 2.6 | +3%, Sharpe 0.1, sụt −38% | 7/18 bộ có lãi | ✗ không ổn định |
| Đảo chiều ngắn hạn | −68%, Sharpe −1.3 | −42% | 0/6 | ✗ lỗ |
| Theo xu hướng từng coin (long/short) | −5% | −4% | 1/3 | ✗ không có lợi thế |
| Xu hướng chỉ long + lọc BTC | −28% | +43%, Sharpe 1.0 | 3/3 | ✗ lỗ năm đầu, lãi năm sau: phụ thuộc giai đoạn |
| **Funding carry** (short funding cao, long funding thấp) | +79%, Sharpe 3.8 | +28%, Sharpe 0.9, sụt −16% | **9/9 bộ có lãi** | ⚠ xem kiểm tra sâu |
| Cash-and-carry (mua spot + short futures, nhận funding) | ≈ 0 đến −60% | ≈ 0 đến −12% | 3/36 | ✗ funding dương quá thấp, phí ăn hết |

### Kiểm tra sâu funding carry (vì sao chưa công nhận)

- **Nguồn lãi là funding.** Năm sau lãi +28% = giá −13% + funding +48% − phí 7%. Phần giá lỗ do chân short bị đẩy giá.
- **Phụ thuộc vài coin.** 5 coin (ACE, RIF, PROM, WLD, 1000PEPE) đóng góp phần lớn. **Bỏ 5 coin đó thì năm sau lỗ
  −8% đến −41%/năm** tuỳ tham số.
- **Hiệu quả giảm dần.** Sharpe qua bốn nửa năm liên tiếp: 4.5 → 3.3 → 1.0 → 0.9.
- **Nhạy với chi phí.** Phí gấp đôi thì phiên bản cân bằng 3 ngày/lần về khoảng 0.
- **Rủi ro squeeze.** Ngày tệ nhất −4% đến −8% trên toàn danh mục. Với vị thế tập trung ít coin, sụt giảm tới −40% đến −60%.

## Kết luận

Trong 2 năm dữ liệu, **chưa chiến lược nào vừa có lãi sau chi phí ở cả hai năm, vừa không phụ thuộc vài coin hay một
giai đoạn**. Funding carry gần đạt nhất nhưng mong manh (xem trên).

Kết hợp với kết quả backtest bộ tín hiệu của phần mềm (`KET_QUA.md`), khuyến nghị:
1. **Không giao dịch tiền thật chỉ dựa vào tín hiệu tự động** của phần mềm hay của các chiến lược trên.
2. Dùng phần mềm như **công cụ quan sát**: biến động, funding, OI, long/short, cấu trúc giá, mức SL/TP tham khảo.
3. Quy tắc rủi ro có bằng chứng rõ nhất: **không short altcoin khi BTC đang tăng mạnh**.
4. Nếu muốn thử funding carry:
   - chỉ dùng số tiền nhỏ;
   - đa dạng **≥ 10 coin mỗi chân**;
   - **giới hạn mỗi coin ≤ 5% vốn**;
   - theo dõi ít nhất 2–3 tháng trên tài khoản thử trước khi tăng vốn.

**Hạn chế.**
- Danh sách coin là các coin phổ biến hiện nay, nên có thiên lệch "coin sống sót" (coin đã huỷ niêm yết không có mặt).
- Chỉ 2 năm dữ liệu.
- Giá dùng là giá khớp của nến 1h, không phải giá khớp lệnh thực tế.
- Chưa tính khả năng bị thanh lý trong ngày.

Tệp chi tiết:
- `nghien_cuu_5_chien_luoc.txt`
- `nghien_cuu_funding_carry_kiem_tra_sau.txt`
- `nghien_cuu_cash_and_carry.txt`

Chạy lại:
```
python backtest/tai_lich_su_dai.py --thu-muc /tmp/bt --tu 2024-11 --den 2026-10
python backtest/tai_spot.py --thu-muc /tmp/bt --tu 2024-11 --den 2026-10
python backtest/nghien_cuu.py --thu-muc /tmp/bt
```
