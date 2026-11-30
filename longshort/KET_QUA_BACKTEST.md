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
- **Không có tín hiệu nào trong 6 tháng.** Đứng ngoài luôn luôn.
- Tổng điểm có trọng số rất hiếm khi vượt ±50. Wyckoff ít khi có sự kiện, BTC thường chặn Long altcoin, và R:R sau phí ≥ 2 loại rất nhiều trường hợp.

## 2. Hiệu chỉnh ngưỡng (walk-forward)
Luật chọn: ngưỡng có **tổng R trong mẫu lớn nhất** (không chọn theo nhóm quá ít mẫu).

| Ngưỡng \|tổng\| | Trong mẫu 05–07/2026 | Ngoài mẫu 08–10/2026 |
|---|---|---|
| ≥ 25 | 75 lệnh · +0,26R/lệnh · **tổng +19,3R** | 188 lệnh · thắng 36% · **+0,25R/lệnh** |
| ≥ 30 | 32 lệnh · +0,30R · tổng +9,7R | 110 lệnh · +0,10R |
| ≥ 35 | 9 lệnh · +0,18R | 41 lệnh · +0,15R |
| ≥ 40 | 4 lệnh · +0,40R | 23 lệnh · +0,21R |

- Chọn **±25**.
- Cả kỳ: **263 tín hiệu, thắng 37%, trung bình +0,25R/lệnh sau phí và funding**. Khoảng tin cậy 95% là [−0,06; +0,56]R.

## 3. Độ bền – vì sao CHƯA coi là đã chứng minh
- **Khoảng tin cậy vẫn chạm 0.** Gộp các tín hiệu theo ngày (86 ngày) được +0,19R/ngày, khoảng tin cậy [−0,17; +0,55]R.
- **Lợi nhuận tập trung vào vài ngày:** bỏ 3 ngày tốt nhất thì tổng giảm từ +65,7R xuống +7,5R.
- **2/6 tháng lỗ:** 07/2026 (−0,62R/lệnh) và 10/2026 (−0,57R/lệnh).
- **Không có tín hiệu hạng A nào.** Hạng B có 20 lệnh, +0,18R; hạng C có 243 lệnh, +0,26R. Hạng cao hơn chưa cho kết quả tốt hơn.
- **Spring:** 19 lệnh, thắng 63%, +1,38R, khoảng tin cậy [+0,04; +2,72]. Tốt nhất, nhưng chỉ nằm trong 08–09/2026 và tập trung vào PROM, DOGE, XPL. Cần thêm dữ liệu.
- **Theo chế độ thị trường:** xu hướng giảm +1,27R (28 lệnh); đi ngang +0,03R (69 lệnh); xu hướng tăng +0,15R (22 lệnh).

## 4. Lỗi đã sửa trước khi chạy lại (bản 1.17.1)
- **Vùng Wyckoff đã thất bại vẫn được ±70 điểm.** Nay cho 0 điểm.
- **Phản biện bị phạt hai lần khi xếp hạng.** Nay đúng như tài liệu: từ 2 phản biện chỉ hạ một hạng.
- **Chạy trực tiếp:** cùng một tín hiệu bị báo lại sau mỗi lượt quét, và có thể kích hoạt trên chính nến tạo thiết lập. Nay chỉ xét nến H1 đóng sau thiết lập, mỗi nến xét một lần, và không tạo lại thiết lập cùng hướng trong 6 giờ sau tín hiệu (backtest áp dụng cùng luật).
- **Chạy thử trên giấy:**
  - giá mở cửa đã vượt stop nay được tính là "không vào được";
  - mỗi lệnh giới hạn 72 giờ;
  - coin rơi khỏi danh sách quét được tải riêng nến để tiếp tục chấm.

## Kết luận
- Bộ quyết định theo kiến trúc cho kết quả **dương nhưng chưa có ý nghĩa thống kê** trên 6 tháng dữ liệu.
- Đúng như tài liệu yêu cầu:
  - mỗi tín hiệu hiển thị thống kê của nhóm cùng loại, và nhóm chưa đủ mẫu ghi "chưa đủ dữ liệu";
  - hạng C chỉ theo dõi;
  - phần mềm tự ghi kết quả chạy thử trên giấy, và tự chuyển nhóm sang "chỉ theo dõi" nếu kết quả thật kém hơn backtest.
- **Chưa dùng tiền thật cho tới khi chạy thử đủ 4–8 tuần và kỳ vọng vẫn dương sau phí.**

**Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.**
