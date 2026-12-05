# Coin Nóng 2.0 – theo dõi coin tăng nóng trên Binance Futures

Phần mềm Windows chỉ làm **một việc**: theo dõi các coin **tăng nóng** trên Binance Futures (USDT-M), báo cho bạn khi có coin vừa nóng hoặc có tin hủy niêm yết, và cho bạn xem số liệu **kiểm chứng trên dữ liệu thật** trước khi vào lệnh.

> Chỉ đọc dữ liệu công khai của Binance. **Không cần API key, không đặt lệnh, không giữ tiền của bạn.**
> Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.

## Cài đặt

1. Tải `CoinNong_Setup_2.0.0.exe` và chạy nó. Không cần quyền quản trị, và Python đã có sẵn trong bộ cài.
2. Nếu Windows SmartScreen cảnh báo (vì bộ cài chưa ký số), bấm **More info → Run anyway**.
3. Bộ cài tạo biểu tượng **Coin Nóng** trên Desktop và trong Start menu. Nó cũng bật chế độ chạy nền khi đăng nhập Windows; bạn có thể tắt chế độ này trong trang Cài đặt.
4. Nếu máy có bản cũ *Binance Futures Scanner*:
   - Bộ cài tắt bản cũ và bỏ chế độ tự khởi động của nó.
   - Bộ cài chép cài đặt Telegram và Google Calendar của bản cũ sang.
   - Bản cũ không bị xóa. Muốn xóa thì vào **Settings → Apps**.

Bản **portable** (`CoinNong_Portable_2.0.0.zip`): giải nén ra rồi chạy `Mo Coin Nong.bat`.

## Giao diện

Phần mềm mở trong cửa sổ riêng (dùng Edge hoặc Chrome có sẵn trên máy, chế độ ứng dụng, không có thanh địa chỉ). Bấm 🌓 để đổi nền tối hoặc sáng. **Đóng cửa sổ thì phần mềm vẫn chạy nền** để tiếp tục báo; muốn tắt hẳn thì vào **Cài đặt → Thoát hẳn**.

### 1. Giao dịch

- **Cột trái:** danh sách coin theo 5 tab.

  | Tab | Nội dung |
  |---|---|
  | **Sắp nóng** | Coin có khả năng biến động mạnh trong 24h tới. Mô hình đoán **độ mạnh** của biến động, không đoán chiều tăng hay giảm. |
  | **Đang nóng** | Coin tăng ≥30% trong 24h, còn đang chạy. |
  | **Đã nóng** | Coin đã nóng, nay đang nguội hoặc giảm. |
  | **Tin sàn** | Tin niêm yết / hủy niêm yết mới nhất của Binance. |
  | **Tất cả** | Mọi coin, có ô tìm kiếm. |

- **Giữa:** biểu đồ nến, kèm EMA20, EMA50, khối lượng và đường OI (vị thế mở). Nếu có kế hoạch thì biểu đồ vẽ thêm các đường SL và TP.
- **Cột phải:**
  - Thông tin coin: % 24h, funding, khối lượng.
  - **Lực mua bán (OI)**: OI, tỷ lệ long/short của đám đông và của top trader, taker mua/bán. Kèm thống kê lịch sử của nhóm tương tự.
  - Thẻ kế hoạch, với khối lượng tính theo vốn và % rủi ro của bạn.
  - Các cảnh báo "**không nên short**":
    - funding ≥ 0,05%
    - khối lượng 24h < 20 triệu USDT

### 2. Kiểm chứng

Toàn bộ số liệu kiểm chứng walk-forward (huấn luyện trước 01/07/2025, kiểm tra sau mốc đó), có tính phí và funding. Kết luận ngắn gọn:

| Nội dung | Kết quả |
|---|---|
| Long hoặc short coin nóng theo quy tắc đơn giản | **Không có lợi thế** sau phí. Chỉ có các quy tắc **né** là đứng vững: không short khi funding cao hoặc khối lượng thấp. |
| **Short sau tin hủy niêm yết spot** (vào 30–120 phút sau tin, giữ 8h, SL +15%) | **Dương ở cả hai giai đoạn.** Mẫu còn nhỏ (24 tin), nên dùng vốn nhỏ. |
| Mô hình "sắp nóng" | Dự báo được **độ mạnh** của biến động, **không** dự báo được chiều. |
| OI và tỷ lệ long/short | Chỉ mang tính **mô tả**: quan hệ yếu, không đủ làm tín hiệu vào lệnh. |

### 3. Cài đặt

- Vốn (USDT), % rủi ro mỗi lệnh, chu kỳ cập nhật (phút).
- Bật hoặc tắt từng kênh thông báo:
  - Windows (góc phải màn hình)
  - Âm thanh
  - Telegram
  - Google Calendar
- Bật hoặc tắt từng loại thông báo: *coin vừa nóng*, *tin hủy niêm yết*.
- Điền Telegram (bot token, chat ID) và Google Calendar (URL Apps Script, mã). Các ô bí mật không bao giờ hiển thị lại giá trị; để trống tức là giữ nguyên giá trị cũ.
- **Gửi thử thông báo**, bật hoặc tắt **khởi động cùng Windows**, **Thoát hẳn**.

## Thông báo

- **Coin vừa nóng:** báo khi một coin lần đầu vào nhóm đang nóng. Mỗi coin chỉ báo lại sau 72 giờ.
- **Tin hủy niêm yết:** báo ngay khi có tin (giai đoạn *CHỜ*), rồi báo tiếp khi vào cửa sổ 30–120 phút (*CÓ THỂ SHORT*).
- Bấm vào thông báo Windows để mở đúng coin đó trong phần mềm.

### Telegram

1. Tạo bot với @BotFather và lấy token.
2. Nhắn một tin bất kỳ cho bot của bạn.
3. Mở `https://api.telegram.org/bot<TOKEN>/getUpdates` để lấy `chat.id`.
4. Điền token và chat ID vào trang Cài đặt, rồi bấm **Gửi thử thông báo**.

### Google Calendar (tùy chọn)

1. Tạo Apps Script từ file `google/lich_tin_hieu.gs`.
2. Deploy dưới dạng Web app.
3. Điền URL `https://script.google.com/macros/s/...` và mã bí mật vào trang Cài đặt.

Mã chỉ được gửi tới địa chỉ `script.google.com/macros/s/`.

## Dữ liệu và quyền riêng tư

- Cài đặt được lưu tại `%LOCALAPPDATA%\CoinNong\app\`:
  - `cau_hinh.json`
  - `.env` (bí mật)
  - `du_lieu\`
- Phần mềm chỉ kết nối tới Binance (dữ liệu công khai), và tới Telegram hoặc Google nếu bạn bật.
- Giao diện chạy tại `http://127.0.0.1:8687`, chỉ trên máy của bạn.
- Khi gỡ cài đặt, phần mềm hỏi bạn có muốn xóa luôn cài đặt và dữ liệu không.

## Chạy từ mã nguồn (cho người phát triển)

```bash
pip install -r requirements.txt
python app.py          # mở cửa sổ
python app.py --nen    # chỉ chạy nền
python -m unittest discover -s tests -t . && python -m unittest discover -s coin_nong/tests -t .
bash dong_goi/build.sh # dựng bộ cài Windows (cần nsis, zip, Pillow)
```

Thư mục `coin_nong/nghien_cuu_*` chứa các script nghiên cứu đã dùng để tạo số liệu kiểm chứng.

---
Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.
