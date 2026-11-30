# Bộ quyết định Long / Short / Đứng ngoài (thư mục `longshort/`)

Xây theo tài liệu **"Kiến trúc phần mềm quyết định Long/Short trên Binance Futures"**. Mở trong phần mềm bằng nút **Long/Short** trên trang chính, hoặc vào `http://127.0.0.1:8686/long-short`.

> **Không có phần mềm nào chọn đúng hướng một cách chắc chắn.**
> - Phần mềm chỉ nâng xác suất. **Đứng ngoài là kết quả mặc định.**
> - Phần mềm **không đặt lệnh**, không cần API key.
> - **Không dùng tiền thật** cho tới khi chạy thử trên giấy đủ 4–8 tuần và kỳ vọng vẫn dương sau phí.

## Kiến trúc 7 tầng

| Tầng | Tệp | Nội dung |
|---|---|---|
| Dữ liệu | `data.py` | API công khai Binance: nến futures 15m/1h/4h/1d, nến spot 1h, OI 1h (72 giờ), funding 30 ngày, tỷ lệ long/short tài khoản và top trader, sổ lệnh (chỉ cho tín hiệu cuối), luồng thanh lý (WebSocket của phần mềm). Chỉ tải nến mới ở các lượt sau. Kiểm tra nến trùng/hụt và dữ liệu trễ |
| Lưu trữ | `store.py` | SQLite `lich_su_longshort.db`: bảng setups, signals, outcomes (gồm cả kết quả chạy thử trên giấy và kết quả thật bạn ghi), decisions |
| Đặc trưng | `features.py` | ATR, ADX, EMA, RVOL, cấu trúc đỉnh-đáy, delta và CVD (từ khối lượng mua chủ động trong nến futures và spot), phân vị, bản đồ thanh lý ước tính |
| 5 module (−100..+100) | `modules/` | `btc_context`, `wyckoff`, `derivatives`, `orderflow`, `pump_short` – hàm thuần, kèm lý do bằng chữ |
| Bộ quyết định | `decision.py` | Trọng số, đồng thuận, phủ quyết, ngưỡng, chế độ thị trường, đa khung, thiết lập và nến kích hoạt, xếp hạng A/B/C, phản biện |
| Quản lý rủi ro | `risk.py` | Điểm sai, stop (+0.5 ATR), mục tiêu, R:R sau phí và funding, khối lượng, đòn bẩy, coin nóng nửa khối lượng, giới hạn vị thế và lỗ ngày |
| Đầu ra | `engine.py`, `ui.py` | Bảng điều khiển (xếp hạng, chi tiết có biểu đồ, thiết lập chờ, nhật ký, trạng thái hệ thống), cảnh báo máy tính/điện thoại + Telegram, chạy thử trên giấy, tự giám sát |

## Năm module

1. **Bối cảnh BTC:**
   - Ở mỗi khung D1 và H4: giá trên cả EMA50 và EMA200 thì +25, dưới cả hai thì −25; đỉnh-đáy cao dần +25, thấp dần −25.
   - Cờ **rủi ro tin** khi còn dưới 2 giờ tới tin lớn. Lịch tin nhập tay ở `btc.tin_vi_mo` trong `config.yaml`, giờ UTC, ví dụ `"2026-12-10 19:00 FOMC"`.
2. **Wyckoff (H4):** máy trạng thái SC → AR → ST → Pha B → Spring (hoặc đáy cao dần) → SOS → LPS → thoát vùng, với đúng các điều kiện trong bảng của tài liệu. Vùng phân phối dùng chiều đảo lại.
   - Điểm: Spring +70, LPS +80, SOS +50, UTAD −70, LPSY −80, SOW −50.
   - Điểm giảm dần về 0 nếu sau 12 nến H4 giá chưa đi tiếp.
3. **Phái sinh:**
   - Tổ hợp giá và OI trong 4h: +30 / −30 / −10 / +10.
   - Funding theo phân vị 30 ngày của chính coin: ±25.
   - Thanh lý lớn rồi giá ngừng: ±25 (chỉ khi luồng thanh lý đã chạy ≥ 25 giờ).
   - Nhỏ lẻ ngược tài khoản lớn: ±20.
4. **Order flow:**
   - Hấp thụ tại vùng then chốt: |delta 15 phút| vượt phân vị 90 của 7 ngày mà giá không đi theo: ±50.
   - CVD spot 8h xác nhận hướng giá: ±25; phân kỳ với giá: ±30.
5. **Coin tăng nóng** (chỉ tìm điểm Short):
   - Vào danh sách khi tăng > 30%/24h và RVOL D1 > 3.
   - Mỗi dấu hiệu cạn đà −25.
   - Kích hoạt khi có ≥ 3 dấu hiệu và bắt buộc có gãy cấu trúc.
   - Chặn khi OI và giá còn cùng tăng.

## Bộ quyết định và độ chắc chắn

**Các bước quyết định**
- **Trọng số** (coin thường / coin nóng): BTC 20/10%, Wyckoff 30/20%, Phái sinh 25/25%, Order flow 25/15%, Coin nóng 0/30%.
- **Đồng thuận:** ≥ 3 module cùng dấu với tổng điểm, và không module nào ngược dấu quá 50.
- **Phủ quyết** (chỉ cần một điều kiện là Đứng ngoài):
  - rủi ro tin;
  - dữ liệu trễ hoặc thiếu;
  - thanh khoản thấp;
  - BTC dưới −50 chặn Long altcoin, trên +50 chặn Short altcoin (trừ coin nóng đã kích hoạt);
  - R:R sau phí + funding < 2;
  - ngược xu hướng D1;
  - ba khung mâu thuẫn;
  - biến động cực đoan;
  - đã có 3 vị thế mở, hoặc lỗ trong ngày đã chạm 3%.
- **Ngưỡng:** từ +60 là Long, từ −60 là Short.

**Từ thiết lập đến tín hiệu**
- **Thiết lập → nến kích hoạt:** vượt ngưỡng chỉ tạo **thiết lập** (Chờ). Tín hiệu chỉ phát khi nến H1 đóng cửa trở lại trong biên hoặc vượt nến quét, kèm CVD spot cùng chiều. Thiết lập tự hết hạn sau 6 nến H1.
- **Hạng A:** đủ mọi điều kiện, **và** nhóm tín hiệu cùng loại trong quá khứ có ≥ 50 mẫu với cận dưới khoảng tin cậy dương sau phí.
- **Hạng B:** thiếu 1 điều kiện. **Hạng C:** thiếu từ 2 điều kiện, chỉ theo dõi.
- **Phản biện:** có từ 2 phản biện thì hạ một hạng. Các phản biện:
  - cụm thanh lý lớn sau lưng lệnh;
  - tường lệnh chắn đường tới mục tiêu;
  - funding cực đoan ngược phía;
  - CVD spot ngược CVD futures;
  - BTC đang sát vùng then chốt.
- **Tự giám sát:** nếu 30 tín hiệu chạy thử gần nhất của một nhóm có kỳ vọng thấp hơn cận dưới backtest, nhóm đó tự chuyển sang chỉ theo dõi và có cảnh báo.

## Dùng thế nào

1. Bấm **Long/Short** trên trang chính, rồi **Quét ngay**. Lần đầu mất 1–4 phút cho khoảng 110–150 coin.
2. Khi bật **Tự động**, phần mềm tự quét mỗi 15 phút (`app.longshort_moi_phut` trong `config.yaml`).
3. Tín hiệu mới được báo bằng thông báo máy tính/điện thoại và Telegram (nếu đã điền ở trang **Thông báo**). Nội dung gồm:
   - coin, hướng, tổng điểm và điểm từng module;
   - vùng vào, stop, mục tiêu, R:R sau phí;
   - khối lượng và đòn bẩy;
   - 3 lý do chính và điều kiện mất hiệu lực;
   - thống kê tín hiệu cùng loại trong quá khứ.
4. Ghi kết quả ở tab **Nhật ký**: có vào lệnh không và kết quả thật (R). Phần mềm dùng các ghi chép này để giới hạn 3 vị thế và lỗ 3%/ngày, và tự chấm kết quả chạy thử trên giấy của mọi tín hiệu.

## Kiểm định

Chạy từ thư mục gốc của mã nguồn:

- Backtest theo sự kiện:
  ```bash
  python -m longshort.backtest --thu-muc <cache> --tu 2026-05-01 --den 2026-10-28 --ra ls_bt.jsonl --nguong-thu 25
  ```
- Phân tích phễu và hiệu quả, trong mẫu / ngoài mẫu:
  ```bash
  python -m longshort.phan_tich_bt ls_bt.jsonl
  ```
- Hiệu chuẩn, ghi ra `longshort/hieu_chuan.json`:
  ```bash
  python -m longshort.calibrate ls_bt.jsonl
  ```
- Test:
  ```bash
  python -m unittest discover -s longshort/tests -t .
  ```

Kết quả kiểm chứng xem ở `longshort/KET_QUA_BACKTEST.md`.

**Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.**
