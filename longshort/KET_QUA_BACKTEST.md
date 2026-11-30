# Kết quả kiểm chứng bộ quyết định Long/Short

**Dữ liệu và cách chạy**
- 120 cặp USDT perpetual lớn nhất, **01/05–28/10/2026**, đánh giá mỗi giờ.
- Chỉ dùng dữ liệu đã có tại thời điểm đó. Có test riêng chứng minh không dùng nến chưa đóng.
- Vào lệnh ở giá mở nến 15m kế tiếp sau nến kích hoạt. Thoát ở stop, mục tiêu hoặc sau 72 giờ. Nếu cùng một nến chạm cả stop và mục tiêu thì tính là stop.
- Trừ phí 0,05%/chiều, trượt giá 0,02%/chiều (gấp đôi với coin volume < 50 triệu USDT), và **funding thật** trong thời gian giữ lệnh.
- Dữ liệu lịch sử không có luồng thanh lý và sổ lệnh, nên hai phần này chỉ dùng khi chạy trực tiếp.
- Tái hiện: `python -m longshort.backtest --thu-muc <cache> --tu 2026-05-01 --den 2026-10-28 --ra ls_bt.jsonl --nguong-thu 25` rồi `python -m longshort.phan_tich_bt ls_bt.jsonl`.
- Chi tiết đầy đủ: `ket_qua_backtest_phan_tich.txt`.

## 1. Ngưỡng khởi điểm của tài liệu (±60)
- **Chỉ 1 tín hiệu trong 6 tháng.** Đứng ngoài gần như luôn luôn.
- Tổng điểm có trọng số rất hiếm khi vượt ±50. Wyckoff ít khi có sự kiện, BTC thường chặn Long altcoin, và R:R sau phí ≥ 2 loại rất nhiều trường hợp.

## 2. Hiệu chỉnh ngưỡng (walk-forward)

| Ngưỡng \|tổng\| | Trong mẫu 05–07/2026 | Ngoài mẫu 08–10/2026 |
|---|---|---|
| ≥ 25 | 92 lệnh · thắng 37% · **+0,26R** | 280 lệnh · thắng 35% · **+0,22R** |
| ≥ 30 | 41 lệnh · +0,25R | 185 lệnh · +0,18R |
| ≥ 35 | 12 lệnh · −0,12R | 79 lệnh · −0,03R |
| ≥ 40 | 5 lệnh · +0,11R | 44 lệnh · +0,01R |

- Chọn **±25** vì tốt nhất trong mẫu. Kết quả ngoài mẫu vẫn dương.
- Cả kỳ: **372 tín hiệu, thắng 35%, trung bình +0,23R/lệnh sau phí và funding**. Khoảng tin cậy 95% là [−0,03; +0,49]R.

## 3. Độ bền – vì sao CHƯA coi là đã chứng minh
- **Khoảng tin cậy vẫn chạm 0.** Gộp các tín hiệu theo ngày (93 ngày) được +0,18R/ngày, khoảng tin cậy [−0,17; +0,52]R.
- **Lợi nhuận tập trung vào vài ngày:** bỏ 3 ngày tốt nhất thì tổng giảm từ +84,6R xuống +6,8R.
- **2/6 tháng lỗ:** 07/2026 (−0,74R/lệnh) và 10/2026 (−0,27R/lệnh).
- **Hạng A/B không tốt hơn hạng C:** A có 3 lệnh, −0,54R; B có 39 lệnh, −0,00R; C có 330 lệnh, +0,26R.
- **Không nhóm nào đủ điều kiện hạng A** (≥ 50 mẫu và cận dưới khoảng tin cậy dương). Phần mềm vì thế không phát hạng A.
- **Spring:** 28 lệnh, thắng 68%, +2,16R. Kết quả tốt nhất, nhưng 11 lệnh đến từ PROM, 6 từ XPL, và chỉ nằm trong 08–09/2026. Cần thêm dữ liệu.
- **Theo chế độ thị trường:** xu hướng giảm +0,95R (37 lệnh); đi ngang +0,33R (109 lệnh); xu hướng tăng −0,17R (39 lệnh).

## Kết luận
- Bộ quyết định theo kiến trúc cho kết quả **dương nhưng chưa có ý nghĩa thống kê** trên 6 tháng dữ liệu.
- Đúng như tài liệu yêu cầu:
  - mỗi tín hiệu hiển thị thống kê của nhóm cùng loại, và nhóm chưa đủ mẫu ghi "chưa đủ dữ liệu";
  - hạng C chỉ theo dõi;
  - phần mềm tự ghi kết quả chạy thử trên giấy của mọi tín hiệu, và tự chuyển nhóm sang "chỉ theo dõi" nếu kết quả thật kém hơn backtest.
- **Chưa dùng tiền thật cho tới khi chạy thử đủ 4–8 tuần và kỳ vọng vẫn dương sau phí.**

**Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.**
