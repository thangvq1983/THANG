# Binance Futures Scanner – coin suy yếu & coin sắp tăng mạnh

Phần mềm quét Binance Futures (USDⓈ-M), mỗi lượt quét cho **hai danh sách**:

1. **Coin tăng mạnh có dấu hiệu SUY YẾU**: coin đang tăng giá mạnh nhưng có dấu hiệu hết đà, để cân nhắc
   lệnh **short**.
2. **Coin có dấu hiệu SẮP TĂNG MẠNH**: coin chưa tăng nhiều nhưng đang tích lũy vị thế, biên độ bị nén,
   phe short đông…, để cân nhắc lệnh **long**.

Đầu trang có **Bối cảnh thị trường** (BTC, BTC dominance, Fear & Greed) và phần **GỢI Ý** gồm các coin
đáng cân nhắc SHORT / LONG. Mỗi coin có sẵn **kế hoạch vào lệnh**: vùng vào, cắt lỗ, TP1, TP2, tỷ lệ R:R.

- Chỉ dùng **dữ liệu công khai**: **không cần API key, không đặt lệnh**.
- Tự giới hạn tần suất gọi API; tự chờ và thử lại khi Binance báo quá tải hoặc khi lỗi mạng.
- Lưu mọi lượt quét vào lịch sử để **kiểm chứng** xem bộ chấm điểm có đúng thật không.

### Tóm tắt tính năng (phiên bản 1.9.0)

| Nhóm | Nội dung |
|---|---|
| Quét | 2 danh sách (SUY YẾU → short, SẮP TĂNG → long), tự quét mỗi 15 phút, cảnh báo âm thanh |
| Dữ liệu | Funding, OI, long/short, taker, nến 15m/1h/4h/1d, sổ lệnh, lệnh khớp, OKX/Bybit, spot, thanh lý, tin niêm yết, Upbit, lịch mở khóa, BTC, Fear & Greed |
| Phân tích | Chấm điểm bộ quét · đa khung (EMA, MACD, RSI, Stoch RSI, Bollinger, ADX, OBV) · Wyckoff · 30+ mô hình nến · sổ lệnh & dòng tiền lớn |
| Kết luận | Điểm tổng hợp có **bảng điểm minh bạch** (giá trị gốc, điểm thuận hướng, trọng số, đóng góp) · nhãn MẠNH / CÂN NHẮC / CHỜ / KHÔNG · **Hướng kỹ thuật** LONG/SHORT |
| Giao dịch | Kế hoạch vào lệnh · bot SHORT/LONG tự đặt lệnh (dry_run / testnet / live) · **vào lệnh tay trên ứng dụng** · TP1/TP2, SL hòa vốn, SL bám giá, đóng khi giữ quá lâu · quản lý rủi ro cứng |
| Kiểm chứng | Lợi nhuận sau 4h/12h/24h, tỉ lệ đúng theo **nhóm điểm** và theo **nhãn kết luận**, mô phỏng kế hoạch (khớp, TP, SL, R) |

Lịch sử: 1.4 đa khung + Wyckoff · 1.5 mô hình nến · 1.6 sổ lệnh & dòng tiền lớn · 1.7 giao diện mới (bảng điểm kết
luận, chi tiết chia 5 mục, phần "Phương pháp"), kiểm chứng theo nhãn kết luận, sửa lỗi · 1.8 bot viết lại: LONG + SHORT,
TP1/TP2, hòa vốn, SL bám giá, lọc BTC/trượt giá, giao dịch trực tiếp trên ứng dụng · 1.9 bản Android (Termux),
sửa cấu hình và điền khoá API ngay trên trang.

> ⚠️ Đây là công cụ lọc tham khảo, **không phải lời khuyên đầu tư**. Hãy để phần mềm chạy vài tuần rồi
> dùng nút **Kiểm chứng** trước khi tin dùng.

---

## 1. Cài đặt (Windows 10/11)

**Cách 1 – Bộ cài (khuyên dùng):**
1. Bấm đúp `BinanceScanner_Setup_x.y.z.exe`.
   - Windows có thể hiện cảnh báo xanh "Windows protected your PC", vì bộ cài chưa có chữ ký số.
   - Bấm **More info**, rồi **Run anyway**.
2. Bấm **Tiếp / Cài đặt**.
   - Không cần quyền admin. Python đã kèm sẵn, không phải cài thêm gì.
   - Phần mềm được cài vào `%LOCALAPPDATA%\BinanceScanner`.
3. Mở biểu tượng **Binance Futures Scanner** trên Desktop hoặc trong Start Menu.

**Cách 2 – Bản portable (không cần cài):**
1. Giải nén `BinanceScanner_Portable_x.y.z.zip`.
2. Bấm đúp **`Mo Binance Scanner.bat`**.

**Cách 3 – Từ mã nguồn:**
1. Cài Python 3.10+ (nhớ tick "Add python.exe to PATH").
2. Bấm đúp **`mo_ung_dung.bat`**. Lần đầu nó tự cài thư viện.

**Nâng cấp:** chạy bộ cài phiên bản mới. Cấu hình của bạn (`config.yaml`), lịch mở khóa và lịch sử quét
được giữ nguyên.

**Gỡ cài đặt:** vào Start Menu → Binance Futures Scanner → **Gỡ cài đặt**, hoặc Settings → Apps. Trình gỡ
sẽ hỏi bạn muốn xóa hay giữ dữ liệu.

> **Lưu ý về khu vực:** Binance chặn truy cập từ một số quốc gia (Mỹ…). Nếu thấy thông báo "HTTP 451",
> mạng bạn đang dùng (hoặc VPN) bị Binance chặn.

## 1b. Cài trên điện thoại Android (Redmi, Xiaomi, Samsung…)

Phần mềm chạy ngay trên điện thoại bằng ứng dụng **Termux** (môi trường Linux cho Android), giao diện mở trong
trình duyệt của máy. Mọi tính năng đều có: quét, phân tích, kiểm chứng, bot và vào lệnh trực tiếp.

**Cài lần đầu (khoảng 5–10 phút, cần mạng):**
1. Cài **Termux** từ **F-Droid** (https://f-droid.org/packages/com.termux/). **Không** dùng bản trên CH Play vì bản đó
   đã cũ và lỗi. Nên cài thêm **Termux:Widget** (cũng trên F-Droid) để có biểu tượng mở 1 chạm.
2. Mở Termux, gõ đúng lệnh sau rồi bấm Enter:
   ```
   curl -L -o cai.sh https://github.com/thangvq1983/THANG/raw/ban-cai/ban_cai/cai_dat_android.sh && bash cai.sh
   ```
   Script tự cài Python và thư viện, tải phần mềm vào `~/BinanceScanner`, tạo lối tắt, rồi mở trình duyệt tới
   `http://127.0.0.1:8686`.
3. Trong trình duyệt (Chrome): menu ⋮ → **Thêm vào màn hình chính**. Từ lần sau, phần mềm mở như một ứng dụng.

**Mở / tắt hằng ngày:**
- Chạm widget **Binance Scanner** (Termux:Widget), hoặc mở Termux gõ `bs`.
- Tắt: widget **Tat Binance Scanner**, gõ `bs-tat`, hoặc nút **Thoát** trên trang.
- Biểu tượng "Thêm vào màn hình chính" chỉ mở trang. Nếu phần mềm chưa chạy, hãy chạm widget / gõ `bs` trước.

**Cài đặt riêng cho Redmi / Xiaomi (MIUI, HyperOS), để phần mềm không bị tắt khi chạy nền:**
- Cài đặt → Ứng dụng → **Termux** → **Tiết kiệm pin: Không hạn chế**; bật **Tự khởi chạy (Autostart)**.
- Mở màn hình đa nhiệm, giữ thẻ Termux → bấm biểu tượng **khoá** để MIUI không dọn.
- Phần mềm tự giữ CPU chạy khi tắt màn hình (`termux-wake-lock`); trên thanh thông báo sẽ có thông báo của Termux.

**Cập nhật bản mới:** chạy lại lệnh ở bước 2. Cấu hình, khoá API và lịch sử được giữ nguyên.

**Cấu hình và khoá API trên điện thoại** (cũng dùng được trên máy tính):
- Nút **Cấu hình** mở trang sửa `config.yaml`; phần mềm kiểm tra lỗi cú pháp trước khi lưu.
- Nút **Khoá API** (khung Bot) mở trang dán khoá. Khoá chỉ lưu trong `.env` trên máy và **không bao giờ hiện lại**.

**Lưu ý khi giao dịch trên điện thoại:**
- Nếu khoá API giới hạn IP: IP **mạng di động thay đổi liên tục**, nên khoá sẽ bị từ chối. Hãy dùng Wi-Fi có IP cố
  định, hoặc chạy bot trên máy tính để bàn.
- Điện thoại có thể tắt Termux khi hết pin hoặc khởi động lại. SL/TP luôn nằm trên sàn, nhưng việc dời SL hòa vốn /
  bám giá chỉ chạy khi phần mềm đang chạy.
- Trang chỉ mở được trên chính điện thoại đó (`127.0.0.1`); máy khác trong mạng không truy cập được.

## 2. Sử dụng

Mở phần mềm sẽ mở một trang trong trình duyệt tại địa chỉ `http://127.0.0.1:8686`. Chỉ máy của bạn
truy cập được địa chỉ này. Phần mềm tự quét ngay, sau đó **tự quét lại mỗi 15 phút**.

**Các nút trên thanh trên cùng:**

| Nút | Việc làm |
|---|---|
| **Quét ngay** | Quét lại ngay lập tức. Mất khoảng 1–2 phút. |
| **Tự động: BẬT/TẮT** | Bật hoặc tắt tự quét theo chu kỳ. Khi có coin **mới** đạt ngưỡng, góc màn hình hiện thông báo kèm tiếng "ting". Hãy cho phép trình duyệt hiện thông báo. |
| **Kiểm chứng** | Xem các gợi ý trước đây đúng hay sai: giá sau 4h/12h/24h, kế hoạch chạm TP hay SL. |
| **Cấu hình** | Mở `config.yaml` để chỉnh ngưỡng và trọng số. Lượt quét sau sẽ dùng cấu hình mới. |
| **Lịch mở khóa** | Mở `lich_mo_khoa.csv` để điền lịch mở khóa token. |
| **Thư mục kết quả** | Mở thư mục chứa báo cáo HTML/CSV và lịch sử. |
| **Thoát** | Tắt phần mềm. Đóng tab trình duyệt **không** tắt phần mềm. |

**Khung "🤖 Bot SHORT tự đặt lệnh"** (dưới phần Gợi ý) điều khiển bot đặt lệnh (xem mục 8):
- chọn chế độ **dry_run** hoặc **testnet**, rồi bấm **Bật bot** / **Tắt bot**;
- **Dừng vào lệnh mới**: bật/tắt file STOP;
- **Khoá API (.env)**: mở file khoá để điền;
- **Kiểm tra tài khoản** và **Thử Telegram**;
- **Đóng lệnh của bot**: gõ `DONG` vào ô bên cạnh rồi bấm. Nút này không đụng lệnh bạn tự mở.

Khung còn hiển thị vị thế đang mở (SL/TP, rủi ro), kết quả (số lệnh, tỷ lệ thắng, lãi lỗ ròng, sụt giảm) và nhật
ký gần nhất. **Tiền thật** chỉ bật được khi `config.yaml` ghi `mode: live` và bạn gõ câu xác nhận, xem 8.7.

**Đọc trang kết quả:**
- **Gợi ý:** mỗi thẻ là một coin, gồm điểm, giá, kế hoạch vào lệnh và 3 lý do chính.
  - **"Vào ngay được":** giá đang nằm trong vùng vào lệnh.
  - **"Chờ giá":** hãy đặt lệnh chờ ở giá ghi trong ô "Vùng vào".
- **Bảng xếp hạng:** gồm hai thẻ, Suy yếu và Sắp tăng.
  - Bấm tiêu đề cột để sắp xếp.
  - Ô "Tìm coin" để lọc theo tên.
  - "Ẩn coin có cờ đỏ" để bỏ các coin nguy hiểm.
  - **Bấm vào một dòng** để xem đầy đủ lý do cộng/trừ điểm, các chỉ số phụ và kế hoạch chi tiết.
- **Màu sắc:**
  - Viền xanh đậm: nhiều dấu hiệu.
  - Viền xanh nhạt: có một số dấu hiệu.
  - Nền đỏ: nguy hiểm cho lệnh theo hướng của danh sách đó.
  - Ký hiệu ⚠ kèm con số: số cờ cảnh báo của coin.

**Dùng bằng dòng lệnh** (bản mã nguồn hoặc bản portable, file `Quet bang dong lenh.bat`):

```bat
python scanner.py                    :: quét 1 lần, mở báo cáo
python scanner.py --watch            :: quét lặp lại mỗi 15 phút trong cửa sổ lệnh
python scanner.py --mode short       :: chỉ danh sách suy yếu (hoặc --mode pump)
python scanner.py review             :: kiểm chứng, mở trang ket_qua\kiem_chung.html
python scanner.py review --mode pump --min-score 50 --days 7
```

## 3. Dữ liệu nằm ở đâu

Trong thư mục `app` của nơi cài đặt (bản cài: `%LOCALAPPDATA%\BinanceScanner\app`):

- **`config.yaml`:** thiết lập của bạn. File này tự được tạo ở lần chạy đầu và được giữ nguyên khi nâng cấp.
  - Mặc định của phiên bản nằm trong `config_default.yaml`. Đừng sửa file này, vì nó bị thay mỗi lần nâng cấp.
  - Thiết lập nào thiếu trong `config.yaml` sẽ tự lấy theo `config_default.yaml`.
- **`lich_mo_khoa.csv`:** lịch mở khóa token do bạn tự điền.
- **`lich_su.db`:** lịch sử mọi lượt quét (SQLite). Có thể mở bằng *DB Browser for SQLite*.
- **`ket_qua\moi_nhat.html`:** lượt quét gần nhất.
- **`ket_qua\quet_YYYYMMDD_HHMM.html`, `..._suy_yeu.csv`, `..._sap_tang.csv`:** kết quả từng lượt quét. File CSV mở được bằng Excel.
- **`ket_qua\kiem_chung.html`, `review_*.csv`:** kết quả kiểm chứng.
- **`ket_qua\scanner.log`, `app_console.log`:** nhật ký hoạt động và lỗi.

## 4. Cách công cụ làm việc

**Bước 1 – Lấy ứng viên:** lấy toàn bộ cặp USDT perpetual đang giao dịch (`exchangeInfo`), ghép với
ticker 24h, giữ tối đa `top_n` (30) coin tăng mạnh nhất có mức tăng ≥ 15% và khối lượng ≥ 20 triệu USDT.

**Bước 2 – Dữ liệu cho từng coin** (8 request/coin, chạy song song 4 luồng):

| Dữ liệu | Endpoint |
|---|---|
| Funding hiện tại (mọi coin, 1 request) | `/fapi/v1/premiumIndex` |
| Chu kỳ funding (coin có chu kỳ 1h/4h) | `/fapi/v1/fundingInfo` |
| 3 kỳ funding gần nhất | `/fapi/v1/fundingRate?limit=3` |
| Open Interest hiện tại + lịch sử 1h | `/fapi/v1/openInterest`, `/futures/data/openInterestHist` |
| L/S tài khoản toàn sàn (1h) | `/futures/data/globalLongShortAccountRatio` |
| L/S vị thế top trader (1h) | `/futures/data/topLongShortPositionRatio` |
| Taker buy/sell (1h) | `/futures/data/takerlongshortRatio` |
| Nến 1h và 4h (100 nến) | `/fapi/v1/klines` |

Giới hạn tần suất (theo tài liệu Binance 11/2026): hạn mức weight/phút đọc trực tiếp từ `exchangeInfo`
(thường 2400) và chỉ dùng tối đa 80%; các endpoint `/futures/data/*` giới hạn 1000 lần/5 phút (công cụ
dừng ở 900); `fundingRate`/`fundingInfo` chung 500 lần/5 phút (công cụ dừng ở 450). Khi gặp HTTP 429/418,
mọi luồng cùng tạm dừng theo header `Retry-After` rồi thử lại.

**Bước 3 – Chấm điểm 0–100.** Mỗi tiêu chí cho từ 0 đến đủ trọng số (tổng trọng số quy về 100), sau đó
trừ điểm phạt. Tất cả trọng số và ngưỡng nằm trong `config.yaml`.

| Tiêu chí cộng điểm | Trọng số mặc định |
|---|---|
| Funding dương cao (60% kỳ hiện tại + 40% TB 3 kỳ trước, quy về 8h) | 15 |
| Giá còn tăng/đi ngang nhưng OI giảm trong 4h hoặc 8h | 20 |
| Nhỏ lẻ nghiêng long trong khi top trader giảm long so với đỉnh 8h | 15 |
| Taker buy/sell ratio 3h gần nhất giảm so với 3h trước (đủ điểm khi ở vùng đỉnh) | 10 |
| RSI 1h / 4h ≥ 75 | 10 |
| Phân kỳ RSI giảm (giá đỉnh cao hơn, RSI đỉnh thấp hơn) khung 1h/4h | 12 |
| Nến râu trên dài (râu ≥ 50% biên độ, ≥ 1.5× thân) kèm khối lượng ≥ 1.5× TB20 | 10 |
| Giá thủng đáy gần nhất trên khung 1h | 8 |

| Trừ điểm + cờ cảnh báo | Điểm trừ |
|---|---|
| Funding âm (phe short đông → nguy cơ short squeeze) – **cờ đỏ** | tới 25 |
| Giá ≥ +3% và OI ≥ +5% trong 4h (dòng tiền mới vẫn vào) – **cờ đỏ** | tới 25 |
| Coin mới list < 14 ngày – **cờ đỏ** | 15 |
| Khối lượng 24h < 50 triệu USDT | 10 |

**Danh sách SẮP TĂNG MẠNH.** Ứng viên là coin có giá 24h từ −10% đến dưới +15% (coin đã tăng mạnh nằm ở
danh sách suy yếu) và khối lượng ≥ 20 triệu USDT. Vì số coin này lớn (thường 150–300), công cụ lọc 2 tầng
để không vượt giới hạn API: **tầng 1** chỉ tải nến 1h (weight 1/coin) và chấm điểm sơ bộ theo các tiêu chí
dựa trên nến; **tầng 2** tải đủ dữ liệu như trên cho 30 coin điểm sơ bộ cao nhất rồi chấm điểm đầy đủ.
Lưu ý: coin chỉ có tín hiệu OI/funding mà nến chưa có gì đặc biệt có thể bị loại ở tầng 1 – hạ
`min_prescore` hoặc tăng `stage2_n` nếu muốn quét rộng hơn (tốn thêm request).

| Tiêu chí cộng điểm (sắp tăng) | Trọng số mặc định |
|---|---|
| OI tăng trong 4h/8h khi giá đi ngang (±3%) – vị thế mới đang tích lũy | 20 |
| Phe short đông: funding âm và/hoặc nhỏ lẻ nghiêng short – nhiên liệu cho short squeeze | 15 |
| Top trader tăng long so với đáy 8h | 15 |
| Taker buy/sell 3h gần nhất tăng so với 3h trước và ≥ 1 | 10 |
| Khối lượng 1h đột biến ≥ 1.8× TB20 (nến xanh mới được đủ điểm) | 10 |
| Biên độ co hẹp: độ rộng Bollinger 1h/4h thuộc nhóm 20% thấp nhất | 10 |
| Nến 1h vừa đóng phá đỉnh 24 nến trước, khối lượng ≥ 1.5× TB20 | 12 |
| RSI 1h tăng ≥ 5 điểm trong 3 nến, nằm trong 50–70 (chưa quá mua) | 8 |

| Trừ điểm + cờ cảnh báo (sắp tăng) | Điểm trừ |
|---|---|
| Funding ≥ 0.05%/8h – phe long đã đông – **cờ đỏ** | tới 25 |
| Giá giảm ≥ 3% trong khi OI tăng ≥ 5% (4h) – phe short đang ép giá – **cờ đỏ** | 25 |
| Giá đã tăng ≥ 8% trong 4h – dễ mua đuổi đỉnh | tới 15 |
| RSI 4h ≥ 75 hoặc RSI 1h ≥ 80 | 10 |
| Coin mới list < 14 ngày – **cờ đỏ** / khối lượng thấp | 15 / 10 |

Tất cả nằm trong mục `pump:` của `config.yaml`. Muốn chỉ quét một danh sách, sửa `modes: [short]`
hoặc dùng `--mode`.

**Bước 5 – Kiểm chứng (`review`).** Với mỗi tín hiệu đã lưu (cũ hơn 4 giờ), công cụ tải nến 5 phút từ lúc
quét và tính: giá thay đổi bao nhiêu % sau 4h, 12h, 24h; giá đã **đi ngược tối đa** bao nhiêu % trong 24h
(đỉnh cao nhất so với giá lúc quét – mức stop-loss bạn sẽ phải chịu); giá đi ngược tối đa bao nhiêu
**trước khi chạm đáy thấp nhất**; và mức giảm sâu nhất. Kết quả đã đủ 24h được lưu lại để lần sau không
phải tải lại. Với danh sách **sắp tăng**, chiều ngược lại: "đúng" là giá tăng, "ngược tối đa" là giá đã
giảm sâu nhất bao nhiêu % (và giảm bao nhiêu trước khi lên đỉnh). Mỗi danh sách được thống kê riêng.

Bảng thống kê theo nhóm điểm so sánh **tất cả ứng viên** (kể cả điểm thấp). Bộ chấm điểm chỉ đáng tin khi
nhóm điểm cao có tỷ lệ giảm giá cao hơn rõ rệt và mức thay đổi trung bình âm hơn nhóm điểm thấp, với đủ nhiều
mẫu (nên ≥ 30 mẫu mỗi nhóm – tức là chạy `--watch` ít nhất vài tuần). Khi `--watch`, một coin chỉ được tính
1 lần trong mỗi 12 giờ (`dedupe_hours`) để không đếm trùng.

## 4b. Phân tích đa khung + nhiều chỉ số + Wyckoff + mô hình nến + sổ lệnh & dòng tiền lớn → KẾT LUẬN (mục `phan_tich:` trong config)

Sau khi bộ quét chấm điểm, mỗi coin trong hai danh sách được phân tích thêm theo 5 lớp.

**1. Bốn khung giờ:** 15 phút, 1 giờ, 4 giờ, 1 ngày (mỗi khung 210 nến). Trên mỗi khung, phần mềm đọc các tín hiệu
sau; mỗi tín hiệu có hướng (▲ tăng / ▼ giảm) và độ mạnh:

| Chỉ số | Tín hiệu |
|---|---|
| EMA 20/50/200 | xu hướng tăng/giảm/đi ngang; giá vừa cắt lên/xuống EMA20 |
| MACD (12,26,9) | cắt lên/xuống đường tín hiệu; histogram mạnh lên/yếu đi |
| RSI 14 | quá mua (≥ 70) / quá bán (≤ 30); phân kỳ giảm / phân kỳ tăng |
| Stochastic RSI | cắt xuống từ vùng quá mua / cắt lên từ vùng quá bán |
| Bollinger %B | vượt dải trên rồi quay vào (dễ đảo chiều giảm) và ngược lại |
| ADX/DMI 14 | ADX ≥ 25: có xu hướng; −DI > +DI là giảm, ngược lại là tăng |
| OBV | OBV giảm khi giá tăng (phân phối ngầm) và ngược lại |
| Khối lượng | nến cuối ≥ 2 lần trung bình 20 nến (nến đỏ/xanh) |

→ Mỗi khung có **điểm từ −1 đến +1**. **Đồng thuận đa khung** là trung bình có trọng số các khung (−100…+100);
khung lớn nặng hơn: 15m = 0.5, 1h = 1, 4h = 1.5, 1d = 2.

**2. Mô hình Wyckoff** (khung 1h và 4h, vùng 60 nến):
- **Phân phối** (sau xu hướng tăng ≥ 15%) → có lợi cho short:
  - **BC**: đỉnh cao trào mua, khối lượng ≥ 1.5 lần trung bình;
  - **AR**: phản ứng giảm, tạo hỗ trợ;
  - **ST**: kiểm tra lại đỉnh với khối lượng thấp hơn;
  - **UTAD**: bẫy tăng giá, vượt đỉnh rồi rơi lại;
  - **SOW**: đóng cửa dưới hỗ trợ;
  - **LPSY**: hồi lên hỗ trợ cũ thất bại.
- **Tích lũy** (sau xu hướng giảm) → có lợi cho long: **SC → AR → ST → Spring → SOS → LPS**.
- **Pha:** A (dừng xu hướng cũ), B (xây vùng giá), **C (bẫy giá)**, **D (xu hướng mới bắt đầu)**, E (đã chạy).
  Điểm cao nhất ở **pha C và D**.
- Chỉ báo cáo khi có **≥ 3 sự kiện** và **độ tin cậy ≥ 50%**. Đây là **quy tắc gần đúng**; người phân tích
  có kinh nghiệm có thể đọc khác. Thử trên 150–300 chuỗi giá ngẫu nhiên, bộ nhận diện báo nhầm ≤ 2%.

**3. Mô hình nến** (cả 4 khung, xét 3 nến gần nhất: nến vừa đóng, 1 và 2 nến trước):

| Nhóm | Mô hình |
|---|---|
| 1 nến | Doji, Doji chuồn chuồn, Doji bia mộ, Doji chân dài, Con xoay (spinning top), Búa, Người treo cổ, Búa ngược, Sao băng, Marubozu xanh/đỏ, Belt hold |
| 2 nến | Nhấn chìm tăng/giảm, Harami tăng/giảm, Harami cross, Xuyên thấu (piercing), Mây đen che phủ, Đáy/đỉnh nhíp (tweezer), Kicker |
| 3 nến | Sao mai / Sao hôm, Sao mai doji / Sao hôm doji, Em bé bị bỏ rơi, Ba chàng lính trắng, Ba con quạ đen, Three Inside Up/Down, Three Outside Up/Down |
| 5 nến | Tăng ba bước (rising three methods), Giảm ba bước (falling three methods) |

- **Bối cảnh:** mô hình đảo chiều chỉ "đúng bối cảnh" khi có xu hướng trước đó (10 nến, ≥ 1.5 ATR). Ví dụ cùng một
  hình búa: sau nhịp giảm là **Búa** (tăng), sau nhịp tăng là **Người treo cổ** (giảm). Sai bối cảnh: độ mạnh chỉ còn 40%
  và có ghi "chưa đúng bối cảnh".
- **Độ mạnh** = độ tin cậy gốc của mô hình (ví dụ Em bé bị bỏ rơi 0.9, Sao mai 0.85, Nhấn chìm 0.7, Búa 0.6, Doji 0.2)
  × bối cảnh × độ mới (nến vừa đóng 100%, 1 nến trước 80%, 2 nến trước 60%) × 1.2 nếu khối lượng ≥ 1.5 lần trung bình.
- Doji, con xoay là nến **lưỡng lự** (không cộng điểm hướng nào).
- **Điểm mô hình nến** (−100…+100) = trung bình có trọng số các khung (cùng trọng số với đồng thuận đa khung).

**4. Sổ lệnh & dòng tiền lớn** (mục `so_lenh_dong_tien:`; ảnh chụp tại lúc quét):

| Thành phần | Dữ liệu | Đọc thế nào |
|---|---|---|
| **Sổ lệnh** | 500 mức giá mỗi bên (`/fapi/v1/depth`) | Tỉ lệ tiền đặt mua/bán trong **±0.5%, ±1%, ±2%** quanh giá (dải gần giá nặng hơn). **Tường lệnh**: mức giá có giá trị ≥ 5 lần trung vị và ≥ 30K USDT. Tường BÁN gần giá = kháng cự (bất lợi cho long); tường MUA gần giá = hỗ trợ. Dải có dấu * là sổ lệnh lấy về không phủ hết dải. |
| **Lệnh lớn** | 1000 giao dịch khớp gần nhất (`/fapi/v1/aggTrades`) | Lệnh ≥ max(20K USDT, 10 lần trung vị) là "lệnh lớn". So **mua chủ động** với **bán chủ động** của các lệnh lớn, có tính tỉ trọng lệnh lớn trong tổng khối lượng. |
| **CVD** | nến 15 phút (thiếu thì nến 1 giờ) | Chênh lệch mua − bán chủ động / tổng khối lượng trong **4 giờ** và **24 giờ**. Giá tăng ≥ 2% mà CVD âm = **dòng tiền rút ra** (dễ phân phối); giá giảm mà CVD dương = **có lực hấp thụ**. |
| **Top trader** | tỉ lệ long/short vị thế của nhóm tài khoản lớn | Tăng = cá voi thêm long, giảm = cá voi giảm long/thêm short (8 giờ). |

- **Điểm dòng tiền** (−100…+100, dương = nghiêng MUA) = 35% sổ lệnh + 65% dòng tiền khớp thật (lệnh lớn 40%, CVD 35%,
  top trader 25%). Sổ lệnh nhẹ hơn vì **tường lệnh có thể là lệnh giả, bị rút ngay** (spoofing).
- Nhãn: **Dòng tiền nghiêng (mạnh) MUA / BÁN** hoặc **trung lập** (ngưỡng 15 và 40 như hướng kỹ thuật).
- Mỗi coin tốn thêm khoảng 30 weight API (sổ lệnh 10 + giao dịch 20). Lượt quét chậm hơn một chút nhưng vẫn nằm
  trong giới hạn của Binance. Muốn tắt: `so_lenh_dong_tien: bat: false`.

**5. Hướng kỹ thuật (LONG hay SHORT):**
- **Hướng** = 40% đồng thuận đa khung + 20% Wyckoff + 20% mô hình nến + 20% sổ lệnh & dòng tiền (−100…+100, dương là
  LONG, âm là SHORT). Không lấy được sổ lệnh thì chia lại theo tỉ lệ 50/25/25. Trọng số ở `trong_so_huong`.
- Nhãn: **Nghiêng mạnh LONG/SHORT** (|hướng| ≥ 40), **Nghiêng LONG/SHORT** (≥ 15), **Trung lập**. Ngưỡng chỉnh ở
  `nguong_huong`, `nguong_huong_manh`.
- Hướng này hiện ở cột **Kết luận** (dòng dưới nhãn) và trong phần chi tiết.

**6. Kết luận cuối cùng:**
- **Điểm tổng hợp** = 40% điểm bộ quét + 20% đồng thuận đa khung (theo hướng lệnh) + 15% Wyckoff + 10% mô hình nến
  + 15% sổ lệnh & dòng tiền.
  Trọng số chỉnh được trong `trong_so_ket_luan`.
- Nếu **hướng kỹ thuật nghiêng mạnh về phía ngược lại** (ví dụ danh sách short nhưng hướng "Nghiêng mạnh LONG"),
  nhãn bị hạ xuống tối đa **CHỜ XÁC NHẬN** – bot sẽ không vào lệnh.
- Nếu **dòng tiền nghiêng mạnh ngược chiều** (ví dụ SHORT MẠNH nhưng "Dòng tiền nghiêng mạnh MUA"), nhãn MẠNH bị hạ
  xuống **CÂN NHẮC**.
- **Nhãn:**
  - **SHORT MẠNH / LONG MẠNH**: điểm ≥ 70 và ≥ 2 khung đồng thuận;
  - **CÂN NHẮC**: điểm ≥ 55;
  - **CHỜ XÁC NHẬN**: điểm ≥ 40;
  - **KHÔNG SHORT / KHÔNG LONG**: điểm thấp hơn, hoặc có cờ đỏ.
- **Điểm tổng hợp thay cho điểm cũ** ở phần Gợi ý, cảnh báo, bot (bot chỉ vào lệnh khi kết luận thuộc
  `bot.yeu_cau_ket_luan`, mặc định SHORT MẠNH hoặc CÂN NHẮC SHORT) và phần **Kiểm chứng**. Nhờ đó bạn đo được
  kết luận mới có đúng hay không.
- Điểm cũ vẫn hiển thị dưới dạng "quét …".

**Xem trên trang:**
- Cột **Kết luận** có nhãn màu, kèm pha Wyckoff nếu có.
- **Bấm vào một dòng** để xem chi tiết, chia 5 mục:
  1. **Kết luận**: nhãn, hướng kỹ thuật, dòng tiền; **bảng điểm** (mỗi thành phần: giá trị gốc −100…+100, điểm thuận
     hướng lệnh 0–100 có thanh màu, trọng số, điểm đóng góp; tổng = điểm tổng hợp) và danh sách lý do;
  2. **Từng khung giờ & mô hình nến** (xu hướng, điểm khung, RSI, MACD, Stoch RSI, ADX, %B, 3 tín hiệu chính, mô hình nến);
  3. **Wyckoff** (pha, các sự kiện với giá và số nến trước, vùng hỗ trợ – kháng cự);
  4. **Sổ lệnh & dòng tiền lớn** (mua/bán theo dải, tường lệnh, lệnh lớn, CVD, top trader);
  5. **Kế hoạch vào lệnh & dấu hiệu bộ quét**.
- Phần **Phương pháp & cách đọc kết quả** (dưới Bối cảnh thị trường) tóm tắt cách phần mềm tính toán.
- Trang **Kiểm chứng** có thêm bảng **Theo nhãn kết luận**: so tỉ lệ đúng của SHORT MẠNH / CÂN NHẮC / CHỜ / KHÔNG.

Muốn tắt phần này: đặt `phan_tich: bat: false` (quay về chấm điểm như cũ).

## 5. Nguồn dữ liệu bổ sung (mục `extras:` trong config)

Ngoài chỉ số futures của Binance, công cụ lấy thêm các nguồn sau. Các nguồn này cho **điểm cộng thêm**
chồng lên điểm gốc (điểm tối đa vẫn là 100). Nguồn nào lỗi hoặc bị chặn sẽ tự bỏ qua, có ghi cảnh báo.

| Nguồn | Dùng để | Ảnh hưởng điểm |
|---|---|---|
| Xu hướng BTC (Binance), BTC dominance (CoinGecko), Fear & Greed (alternative.me) | Bối cảnh thị trường | BTC giảm: + short, − long. BTC tăng: ngược lại |
| Funding + OI của **OKX** và **Bybit** | Phe long/short có đông trên nhiều sàn không | Funding sàn khác dương cao: + short. Âm: + long |
| **Spot Binance** (`data-api.binance.vision`) | Cú tăng do spot mua thật hay chỉ do futures | Spot yếu hoặc không có spot: + short. Spot mua mạnh: + long |
| **Sổ lệnh** futures (±2% quanh giá) | Bên mua hay bên bán dày hơn | Lệch về bán: + short. Lệch về mua: + long |
| **Basis** (giá mark so với giá chỉ số) | Futures bị đẩy quá đà hay bị ép | Basis dương: + short. Basis âm: + long |
| **OI so với vốn hóa lưu hành** | Mức đòn bẩy so với quy mô coin | OI ≥ 10% vốn hóa: + theo phía funding |
| **Thanh lý theo thời gian thực** (websocket) | Phe nào đang bị thanh lý | Long bị thanh lý: + short. Short bị thanh lý: + long, **cờ đỏ** cho short |
| **Thông báo Binance** | Niêm yết mới / hủy niêm yết / nhãn Monitoring | Hủy niêm yết, Monitoring: + short, **cờ đỏ** cho long. Niêm yết mới: **cờ đỏ** cho short |
| **Upbit** | Coin vừa lên sàn KRW, cờ cảnh báo của Upbit | Mới lên Upbit: **cờ đỏ** cho short. Cảnh báo, nạp coin tăng đột biến: + short |
| **Lịch mở khóa token** (`lich_mo_khoa.csv`) | Sắp có lượng lớn token được bán ra | Mở khóa ≥ 1% lưu hành trong 7 ngày: + short, **cờ đỏ** cho long |

**Điền lịch mở khóa:** các nguồn tốt (Tokenomist, CryptoRank) cần API trả phí, nên công cụ đọc file
`lich_mo_khoa.csv` do bạn tự điền. Mở bằng Notepad hoặc Excel, mỗi dòng một đợt mở khóa:

```
coin,ngay,phan_tram_luu_hanh,ghi_chu
ARB,2026-12-16,2.1,Team + nhà đầu tư
SUI,01/12/2026,1.3,
```

**Hạn chế cần biết:**
- **Thanh lý:** Binance chỉ đẩy lệnh thanh lý lớn nhất mỗi giây cho mỗi coin, nên số liệu là ước lượng
  thấp. Khi quét 1 lần, công cụ chỉ nghe được trong lúc quét (vài chục giây); dữ liệu này chỉ thật sự có
  ích ở chế độ `--watch` (theo dõi liên tục, xét 1 giờ gần nhất).
- **Thông báo Binance:** dùng API của trang web (không chính thức), có thể bị chặn hoặc đổi định dạng bất
  cứ lúc nào. Công cụ đọc tên coin từ tiêu đề, nên đôi khi bỏ sót. Thông báo kiểu "Removal of Spot Trading
  Pairs" (chỉ gỡ vài cặp giao dịch) bị bỏ qua vì tín hiệu yếu.
- **Upbit:** lần chạy đầu tiên chỉ ghi nhận danh sách coin hiện có; từ lần sau mới phát hiện được coin
  mới niêm yết.
- **Bybit, Upbit** có thể chặn truy cập tùy quốc gia. Nếu bị chặn, công cụ bỏ qua nguồn đó.
- **Không có:** dòng tiền on-chain (Arkham, Nansen) và tâm lý mạng xã hội (Santiment, LunarCrush) – các
  nguồn này cần API trả phí nên không đưa vào.

Tắt từng nguồn bằng cách đặt `false` trong mục `extras:`; tắt toàn bộ bằng `enabled: false`.

## 6. Kế hoạch vào lệnh (mục `plan:` trong config)

Không ai biết trước giá vào nào là "có lợi nhất". Công cụ dùng **quy tắc cố định** để gợi ý một vùng vào
lệnh có lợi hơn so với mua/bán đuổi, rồi **kiểm chứng quy tắc đó** trong `review`.

**SHORT:**
- **Vùng vào:** chờ giá hồi lên **kháng cự gần nhất**, là đỉnh 1h gần đây hoặc đỉnh 24h, trong phạm vi 2.5 ATR. ATR là biên độ dao động trung bình của 14 nến 1h. Nếu không có kháng cự gần thì vào ở nhịp hồi nhỏ ngay trên giá hiện tại.
- **SL:** trên mép vùng vào 1 ATR. Nếu đỉnh 24h ở gần thì đặt trên đỉnh 24h. SL luôn cách giá vào tối thiểu 1%.
- **TP1:** hỗ trợ gần nhất bên dưới, gồm đáy 1h hoặc EMA20 1h. Nếu không có thì lấy 1.5 lần rủi ro.
- **TP2:** mức hỗ trợ tiếp theo, tối đa 3 lần rủi ro.

**LONG:**
- **Nếu coin vừa phá đỉnh:** chờ giá về **test lại đỉnh vừa phá**.
- **Nếu không:** chờ giá lùi về **hỗ trợ gần nhất**, là đáy 1h hoặc EMA20 1h.
- **SL, TP1, TP2:** đối xứng với lệnh short.

**Cách đọc:**
- **"Giá đang trong vùng… có thể vào ngay quanh X":** giá hiện tại đã nằm trong vùng.
- **"Chờ giá hồi lên / lùi về vùng… đặt lệnh chờ ở X":** giá vào tốt hơn nằm ở giữa vùng; nếu giá không về vùng thì bỏ qua, không đuổi theo.
- **R:R:** lời tới TP1 (hoặc TP2) chia cho lỗ tới SL. Dưới 1.5 thì có cảnh báo "không nên vào". Phần GỢI Ý chỉ liệt kê coin có R:R ≥ 1.5.
- **"SL +3.5%":** nếu dùng đòn bẩy 10x thì mất khoảng 35% ký quỹ khi dính SL. Hãy tính khối lượng lệnh sao cho mỗi lần dính SL chỉ mất 1–2% tài khoản.

**Kiểm chứng trong `review`:** mỗi kế hoạch được mô phỏng trên nến 5 phút trong 24h sau lúc quét, theo cách quản lý lệnh phổ biến: chốt 50% ở TP1, dời SL về giá vào, phần còn lại chờ TP2. Nếu cùng một nến chạm cả SL và TP thì tính là dính SL (thận trọng). Bảng "Kiểm chứng KẾ HOẠCH VÀO LỆNH" cho biết:
- tỷ lệ khớp lệnh;
- tỷ lệ chạm TP trước SL;
- tỷ lệ dính SL;
- lời/lỗ trung bình mỗi lệnh tính theo **R** (1R = số tiền mất nếu dính SL).

Sau nhiều lệnh, **TB R > 0** nghĩa là quy tắc có lãi kỳ vọng. Mô phỏng chưa trừ phí giao dịch, funding và trượt giá.

## 7. Tự chỉnh

Mở `config.yaml` bằng Notepad (lưu dạng UTF-8). Ví dụ:

- Muốn nhiều ứng viên hơn: giảm `min_change_pct` xuống 10.
- Tin OI hơn funding: tăng `oi_divergence`, giảm `funding_high`.
- Đặt một trọng số về `0` để tắt tiêu chí đó.
- Đổi chu kỳ theo dõi: `watch.interval_min`; ngưỡng báo: `watch.alert_score`.
- Phần GỢI Ý: `report.verdict_score` (ngưỡng điểm) và `report.verdict_top` (số coin mỗi chiều).

## 8. Bot đặt lệnh SHORT/LONG và giao dịch trực tiếp trên ứng dụng (`bot.py`)

> ⚠️ **Giao dịch futures có đòn bẩy có thể mất toàn bộ tiền ký quỹ.** Bot chỉ làm theo quy tắc trong
> `config.yaml`, không bảo đảm có lãi. Bộ chấm điểm chưa được kiểm chứng trên tiền thật. Hãy chạy
> **dry_run → testnet nhiều tuần**, xem `bao-cao`, rồi mới cân nhắc tiền thật với số vốn nhỏ.

Bot lấy kết quả từ bộ quét: danh sách **SUY YẾU** để vào **SHORT**, danh sách **SẮP TĂNG** để vào **LONG**
(chọn chiều bằng `huong:`; mặc định chỉ SHORT). Bot chọn coin đủ điều kiện, vào lệnh kèm **stop-loss và
take-profit đặt sẵn trên sàn**, rồi **quản lý lệnh** cho tới khi đóng:
- chốt một phần ở **TP1**, phần còn lại ở **TP2**;
- sau TP1, **dời SL về hòa vốn** rồi cho **SL bám theo giá**;
- giữ lệnh quá lâu mà chưa chạm TP1 thì đóng.

Bạn cũng có thể **tự vào lệnh ngay trên ứng dụng** (mục 8.9). Lệnh tay được bảo vệ y như lệnh của bot.

### 8.1 Ba chế độ chạy (`bot: mode:` trong `config.yaml`, mặc định `dry_run`)

| Chế độ | Việc làm | Cách chạy |
|---|---|---|
| `dry_run` | Mô phỏng: chỉ ghi nhật ký **"sẽ đặt lệnh gì"**, không gọi API đặt lệnh, không cần khoá API. Lệnh giấy được theo dõi SL/TP bằng giá thật (nến 1 phút) để có thống kê. | Ứng dụng → **Bật bot** (chọn dry_run), hoặc `chay_bot_dry_run.bat` |
| `testnet` | Đặt lệnh thật trên **sàn thử nghiệm** của Binance (tiền ảo). Cần khoá API testnet. | Ứng dụng → **Bật bot** (chọn testnet), hoặc `chay_bot_testnet.bat` |
| `live` | **TIỀN THẬT.** Chỉ chạy khi `config.yaml` ghi `mode: live` **và** có xác nhận: trong ứng dụng là gõ câu `TOI DONG Y DANH TIEN THAT`, ở dòng lệnh là tham số `--xac-nhan-tien-that`. Thiếu một trong hai thì bot từ chối chạy. Trước khi chạy, bot còn **kiểm tra tài khoản** (8.4) và từ chối nếu chưa đạt. | Ứng dụng → chọn **live** → gõ câu xác nhận → **Bật bot**; hoặc `python bot.py chay --xac-nhan-tien-that` |

### 8.2 Tạo khoá API testnet và điền `.env`

1. Vào **https://demo.binance.com** (Binance Demo Trading – môi trường thử nghiệm Futures hiện hành). Đăng nhập
   bằng tài khoản Binance, chọn **API Management**, rồi tạo khoá API.
   - Bot mặc định gọi `https://demo-fapi.binance.com`.
   - Nếu bạn tạo khoá ở trang testnet cũ **https://testnet.binancefuture.com**, hãy đổi
     `testnet_base_url: https://testnet.binancefuture.com` trong `config.yaml`.
   - Nếu bot báo lỗi `-2015 Invalid API-key`, hãy thử đổi giữa hai địa chỉ này.
2. Chép file **`.env.example`** thành **`.env`**, để cùng thư mục với `bot.py`.
3. Mở `.env` bằng Notepad và điền `BINANCE_TESTNET_API_KEY=` và `BINANCE_TESTNET_API_SECRET=`. Telegram là tuỳ
   chọn, xem 8.6.
4. `.env` đã nằm trong `.gitignore`. Bot **không bao giờ** in hay ghi khoá vào nhật ký; nó chỉ báo "đã điền /
   CHƯA ĐIỀN".

**Khi tạo khoá API (cả testnet lẫn thật):**
- Chỉ bật quyền **Futures**.
- **Không bật** rút tiền (Withdrawals).
- Nên giới hạn theo IP máy bạn.

Bot chỉ gọi một danh sách trắng gồm các endpoint futures:
- đặt và huỷ lệnh;
- xem vị thế, tài khoản, lịch sử khớp lệnh và funding;
- đổi đòn bẩy và kiểu ký quỹ.

Code **không có** và **không thể gọi** endpoint rút tiền hay chuyển tiền (có test kiểm tra điều này).

### 8.3 Bot vào lệnh khi nào

Mỗi `chu_ky_phut` phút, bot chạy bộ quét (danh sách ứng với chiều trong `huong:`). Một coin được vào lệnh khi
**đủ tất cả** các điều kiện sau:
- Điểm tổng hợp ≥ `nguong_diem`.
- **Kết luận phân tích** thuộc `yeu_cau_ket_luan` (SHORT) hoặc `yeu_cau_ket_luan_long` (LONG). Không có kết luận
  (phân tích lỗi) thì **không vào**.
- `chi_vao_trong_vung: true`: giá **đang nằm trong vùng vào lệnh** của kế hoạch; chưa tới vùng thì chờ lượt sau,
  không đuổi giá.
- `loc_btc: true`: không SHORT khi BTC đang tăng mạnh, không LONG khi BTC đang giảm mạnh.
- **Sổ lệnh đủ dày:** chênh giá mua/bán ≤ `chenh_gia_toi_da_pct` và trượt giá ước tính (đi qua sổ lệnh với đúng
  khối lượng sẽ đặt) ≤ `truot_gia_toi_da_pct`.
- **Không** dính cờ cảnh báo nào của bộ quét: funding âm, giá và OI cùng tăng mạnh, coin mới list, khối lượng
  thấp, có tin tốt, short squeeze… Các cờ chỉ mang tính thông tin, như "Upbit lưu ý" hay "OI bằng x% vốn hoá",
  không chặn lệnh.
- Nếu `cho_xac_nhan_pha_day: true`: **nến 1h đã đóng** có giá đóng cửa dưới đáy gần nhất (SHORT) hoặc trên
  đỉnh gần nhất (LONG).
- Coin đó **chưa có vị thế**, kể cả vị thế bạn tự mở tay.
- Coin đó **không bị cắt lỗ** trong `cam_vao_lai_sau_sl_gio` giờ gần nhất.
- Chưa chạm giới hạn rủi ro (8.4).

Mọi quyết định "vào" hoặc "bỏ qua", kèm lý do, đều được lưu vào bảng `bot_signals`.

### 8.4 Quản lý rủi ro (luôn áp dụng)

- **Khối lượng lệnh** được tính sao cho nếu dính stop-loss thì mất khoảng `rui_ro_moi_lenh_pct` % vốn.
  - Công thức: khối lượng = vốn × % rủi ro ÷ |giá SL − giá vào|.
  - Khối lượng luôn được **làm tròn xuống** theo `stepSize` của cặp, nên không bao giờ rủi ro hơn mức đặt.
  - Lệnh bị bỏ qua nếu sau khi làm tròn nhỏ hơn mức tối thiểu của sàn (`minQty`, giá trị tối thiểu).
- **Đòn bẩy** (`don_bay`) và **ký quỹ ISOLATED** được đặt cho cặp **trước** khi vào lệnh.
- **SL/TP được đặt trên sàn ngay sau khi lệnh vào khớp**, dạng lệnh điều kiện **reduce-only**. Theo API hiện
  hành của Binance, đó là `POST /fapi/v1/algoOrder` với `STOP_MARKET` / `TAKE_PROFIT_MARKET`.
  - `stop_loss_kieu: atr`: SL cách giá vào `sl_atr_he_so` × ATR(1h) (SHORT: phía trên; LONG: phía dưới).
  - `stop_loss_kieu: dinh_gan_nhat`: SHORT: SL = đỉnh gần nhất trong `sl_dinh_so_nen` nến 1h + `sl_dinh_dem_atr` × ATR;
    LONG: SL = đáy gần nhất − `sl_dinh_dem_atr` × ATR.
  - SL gần hơn `sl_toi_thieu_pct` % sẽ được nới ra cho đủ. SL xa hơn `sl_toi_da_pct` % thì **bỏ lệnh**.
  - 1R = khoảng cách SL. **TP1** = `tp1_r` R, chốt `chot_loi_mot_phan_pct` % khối lượng; **TP2** = `take_profit_r` R
    cho phần còn lại. Khối lượng quá nhỏ để chia thì chỉ đặt một TP.
  - SL/TP được **tính lại theo giá khớp thật** (giữ đúng R), không theo giá lúc xem trước.
  - **Nếu đặt SL thất bại** (sau 3 lần thử), bot **đóng vị thế ngay** và báo lỗi. Nếu không đóng được, bot báo
    lỗi nghiêm trọng để bạn đóng tay.
  - Nếu giá khớp đã vượt quá mức SL do trượt giá, bot cũng đóng ngay.
- **Quản lý lệnh đang mở** (mỗi `kiem_tra_giay` giây):
  - **Phát hiện TP1 đã khớp** (khối lượng vị thế giảm đúng phần TP1) và báo Telegram.
  - `doi_sl_hoa_von`: sau TP1, dời SL về **giá hòa vốn đã tính phí 2 chiều**.
  - `trailing`: sau TP1, SL **bám theo giá**, cách giá tốt nhất `trailing_atr` × ATR, chỉ dời theo chiều có lợi.
  - Khi dời SL: **đặt SL mới trước, huỷ SL cũ sau**, nên không lúc nào vị thế không có SL. Không dời được (ví dụ giá
    đã quay lại quá mức mới) thì giữ SL cũ.
  - `gio_giu_lenh_toi_da`: giữ quá N giờ mà chưa chạm TP1 thì đóng lệnh (tín hiệu đã hết hiệu lực).
  - Lý do đóng được ghi rõ: SL, SL hòa vốn, SL bám giá, TP, hết giờ, đóng trên ứng dụng, đóng ngoài phần mềm.
- **Giới hạn:**
  - `so_vi_the_toi_da`: số vị thế mở cùng lúc.
  - `tong_ky_quy_toi_da_pct`: tổng ký quỹ, tính theo % vốn.
  - `gia_tri_lenh_toi_da_usdt`: giá trị tối đa của một lệnh (0 = không giới hạn).
  - `lo_toi_da_ngay_pct`: lỗ tối đa trong ngày, gồm lỗ đã chốt cộng lỗ chưa chốt, tính theo giờ máy tính. Khi
    chạm mức này, bot **dừng vào lệnh mới tới hết ngày** và báo Telegram.
  - `thua_lien_tiep_toi_da`: bot thua liên tiếp N lệnh trong ngày thì cũng dừng vào lệnh mới tới hết ngày.
- **Kiểm tra tài khoản trước khi chạy** (testnet/live; nút **Kiểm tra tài khoản** trong ứng dụng, hoặc
  `kiem_tra_tai_khoan.bat`). Bot **từ chối chạy** nếu:
  - khoá sai hoặc ví Futures không có số dư;
  - (live) khoá **đang bật quyền rút tiền**, hoặc chưa bật quyền Futures;
  - tài khoản đang ở **Hedge Mode**;
  - đang bật **Multi-Assets Mode** (chế độ này không dùng được ký quỹ ISOLATED).

  Bot chỉ **lưu ý, không chặn** khi: khoá chưa giới hạn IP, khoá có quyền chuyển tiền nội bộ, có vị thế bạn tự mở
  tay, hoặc chưa cấu hình Telegram. Để đọc quyền của khoá, bot gọi **một** endpoint chỉ đọc là
  `GET /sapi/v1/account/apiRestrictions`; đây là ngoại lệ duy nhất ngoài nhóm Futures.
- **Dừng khẩn cấp:**
  - Bấm **Dừng vào lệnh mới** trong ứng dụng, hoặc tạo file **`STOP`**: bot ngừng vào lệnh mới nhưng vẫn theo dõi
    vị thế. Xoá file `STOP` (hoặc bấm lại nút) để bot vào lệnh trở lại.
  - **Đóng lệnh của bot** (ứng dụng: gõ `DONG` rồi bấm; dòng lệnh: `python bot.py dong-tat-ca`): đóng vị thế và
    huỷ lệnh chờ **do bot mở**, **không đụng lệnh bạn tự mở tay**.
  - **Đóng MỌI vị thế, kể cả lệnh tay:** `python bot.py dong-tat-ca --ca-lenh-tay`, hoặc `dung_khan_cap.bat`
    rồi chọn 3.
  - Ở chế độ live, các lệnh dòng lệnh trên cần thêm `--xac-nhan-tien-that`. File .bat sẽ hỏi bạn gõ `TIENTHAT`.
- **Lỗ tối đa trong ngày chỉ tính lệnh của bot.** Lãi lỗ của lệnh bạn tự mở tay không làm bot tự dừng. Tuy vậy,
  **ký quỹ và số vị thế** của lệnh tay vẫn tính vào giới hạn `tong_ky_quy_toi_da_pct` và `so_vi_the_toi_da`.
- **Khởi động lại an toàn:**
  - Mỗi vòng, bot đọc vị thế và lệnh điều kiện **đang có trên sàn** để đồng bộ, nên không đặt trùng.
  - Vị thế mất SL/TP sẽ được đặt lại SL/TP.
  - Vị thế đã đóng trên sàn (chạm SL/TP hoặc bạn đóng tay) được tính lãi/lỗ, phí và funding từ lịch sử khớp lệnh.
  - Vị thế bạn tự mở tay: bot không động vào, nhưng tính vào giới hạn và không mở thêm ở coin đó.
- **Lệnh vào** dùng mã lệnh riêng (`newClientOrderId`). Nếu rớt mạng đúng lúc đặt lệnh, bot hỏi lại sàn bằng mã
  đó thay vì đặt lại, nên **không đặt trùng**.
- **Đồng bộ giờ:** giờ máy tính được đồng bộ với máy chủ Binance. Gặp lỗi lệch giờ (-1021), bot tự đồng bộ lại.
- **Giới hạn tần suất:** gặp HTTP 429/418, bot tự chờ theo `Retry-After`.
- Bot **chỉ hỗ trợ One-way Mode**. Nếu tài khoản đang ở Hedge Mode, bot từ chối chạy và hướng dẫn chuyển.
- SL/TP **nằm trên sàn**, nên vẫn bảo vệ vị thế khi máy tính tắt. Tuy vậy, cần để bot chạy để có lệnh mới, đặt
  lại SL/TP khi cần, và ghi nhật ký lãi lỗ.

### 8.5 Tham số `bot:` trong `config.yaml`

Mặc định nằm trong `config_default.yaml`. Muốn đổi tham số nào, chép dòng đó (kèm dòng `bot:`) sang `config.yaml`.

| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `mode` | `dry_run` | `dry_run` / `testnet` / `live` |
| `testnet_base_url` | `https://demo-fapi.binance.com` | Địa chỉ API testnet (xem 8.2) |
| `live_base_url` | `https://fapi.binance.com` | Địa chỉ API thật |
| `account_base_url` | `https://api.binance.com` | Chỉ dùng để đọc quyền của khoá API |
| `recv_window_ms` | 5000 | Cửa sổ thời gian hợp lệ của yêu cầu (ms) |
| `huong` | `[short]` | Chiều bot tự vào lệnh: `[short]`, `[long]` hoặc `[short, long]` |
| `tu_vao_lenh` | true | `false`: bot chỉ quản lý lệnh đang mở, không tự mở lệnh mới |
| `nguong_diem` | 70 | Điểm tổng hợp tối thiểu để vào lệnh |
| `yeu_cau_ket_luan` / `yeu_cau_ket_luan_long` | SHORT MẠNH, CÂN NHẮC SHORT / LONG MẠNH, CÂN NHẮC LONG | Nhãn kết luận được phép vào lệnh |
| `cho_xac_nhan_pha_day` | true | Chờ nến 1h đóng dưới đáy (SHORT) / trên đỉnh (LONG) gần nhất |
| `chi_vao_trong_vung` | true | Chỉ vào khi giá trong vùng vào lệnh của kế hoạch |
| `loc_btc` | true | Không ngược chiều BTC khi BTC biến động mạnh |
| `truot_gia_toi_da_pct` / `chenh_gia_toi_da_pct` | 0.3 / 0.2 | Trượt giá ước tính / chênh giá mua-bán tối đa (%) |
| `cam_vao_lai_sau_sl_gio` | 12 | Không vào lại coin vừa cắt lỗ trong N giờ |
| `rui_ro_moi_lenh_pct` | 0.5 | % vốn chịu mất mỗi lệnh nếu dính SL |
| `don_bay` | 3 | Đòn bẩy đặt cho cặp |
| `kieu_ky_quy` | ISOLATED | Kiểu ký quỹ |
| `stop_loss_kieu` | `dinh_gan_nhat` | `atr` hoặc `dinh_gan_nhat` |
| `atr_chu_ky` | 14 | Số nến tính ATR(1h) |
| `sl_atr_he_so` | 2.0 | (atr) SL = giá vào + hệ số × ATR |
| `sl_dinh_so_nen` | 24 | (đỉnh) tìm đỉnh trong N nến 1h |
| `sl_dinh_dem_atr` | 0.3 | (đỉnh) đệm thêm trên đỉnh, tính theo ATR |
| `sl_toi_thieu_pct` / `sl_toi_da_pct` | 1.0 / 8.0 | Khoảng cách SL tối thiểu / tối đa (%) |
| `take_profit_r` | 2.0 | TP2 = 2R |
| `tp1_r` / `chot_loi_mot_phan_pct` | 1.0 / 50 | TP1 = 1R, chốt 50% khối lượng (0 = không chia) |
| `doi_sl_hoa_von` / `trailing` / `trailing_atr` | true / true / 1.5 | Sau TP1: SL về hòa vốn, rồi bám giá cách 1.5 ATR |
| `gio_giu_lenh_toi_da` | 24 | Giữ quá 24 giờ chưa chạm TP1 thì đóng (0 = tắt) |
| `thua_lien_tiep_toi_da` | 3 | Thua liên tiếp N lệnh trong ngày thì dừng tới hôm sau (0 = tắt) |
| `rui_ro_lenh_tay_toi_da_pct` | 1.0 | Lệnh tay trên ứng dụng: rủi ro tối đa mỗi lệnh (% vốn) |
| `working_type` | `MARK_PRICE` | SL/TP kích hoạt theo giá đánh dấu (khuyên dùng) hoặc `CONTRACT_PRICE` |
| `so_vi_the_toi_da` | 3 | Số vị thế mở tối đa |
| `tong_ky_quy_toi_da_pct` | 30 | Tổng ký quỹ tối đa (% vốn) |
| `lo_toi_da_ngay_pct` | 3 | Lỗ tối đa trong ngày (% vốn) – chạm thì dừng tới hôm sau |
| `gia_tri_lenh_toi_da_usdt` | 0 | Giá trị tối đa của 1 lệnh (0 = không giới hạn) |
| `chu_ky_phut` | 15 | Quét tìm lệnh mới mỗi N phút |
| `kiem_tra_giay` | 60 | Kiểm tra vị thế/SL/TP/file STOP mỗi N giây |
| `von_gia_dinh_usdt` | 1000 | (dry_run) vốn giả định |
| `phi_taker_pct` | 0.05 | (dry_run) phí ước tính mỗi chiều |

"Vốn" ở testnet/live = số dư ví futures, lấy theo mức thấp hơn giữa *wallet balance* và *margin balance*.

### 8.6 Nhật ký, báo cáo, Telegram

- **Nhật ký:** mọi tín hiệu, lệnh, lãi/lỗ, phí và funding được lưu vào `lich_su.db`, gồm các bảng `bot_signals`,
  `bot_trades`, `bot_events`, `bot_state`. Nhật ký chữ nằm ở `ket_qua\bot.log`.
- **`bao_cao_bot.bat`** hoặc `python bot.py bao-cao`: thống kê riêng cho từng chế độ, gồm số lệnh, thắng/thua,
  tỷ lệ thắng, lãi lỗ ròng (đã trừ phí, cộng/trừ funding), trung bình thắng/thua, profit factor, mức sụt giảm
  lớn nhất và số lệnh đang mở.
- `python bot.py dong-bo`: xem vị thế đang có.
- **Telegram:**
  - Nhắn **@BotFather** để tạo bot và lấy token, rồi điền vào `TELEGRAM_BOT_TOKEN`.
  - Nhắn một tin cho bot của bạn, rồi lấy chat ID qua **@userinfobot** và điền vào `TELEGRAM_CHAT_ID`.
  - Bot báo khi: khởi động, vào lệnh, chạm SL/TP, có lỗi, tự dừng do lỗ ngày, gặp file STOP, đóng tất cả.

### 8.7 Chuyển sang tiền thật

Ứng dụng Binance trên máy tính **không cần kết nối** với phần mềm này. Bot làm việc trực tiếp với tài khoản qua
**khoá API**. Bạn vẫn dùng ứng dụng Binance song song để theo dõi.

1. **Nên chạy dry_run rồi testnet trước** (vài tuần), xem phần Kết quả hoặc `bao-cao`.
2. **Nên dùng tài khoản phụ (Sub-account) riêng cho bot**, chỉ chuyển vào số tiền bạn chấp nhận mất. Như vậy lệnh
   bot và lệnh tay không lẫn nhau.
3. **Tạo khoá API thật** trên binance.com → Profile → **API Management** → Create API → System generated:
   - **chỉ tick "Enable Futures"**;
   - **KHÔNG tick "Enable Withdrawals"** (nếu bật, bot từ chối chạy);
   - chọn **Restrict access to trusted IPs only** và nhập IP máy bạn.
4. Trong ứng dụng, bấm **Khoá API (.env)**, điền `BINANCE_API_KEY=` và `BINANCE_API_SECRET=`, rồi lưu file.
   Không gửi khoá cho ai, kể cả dán vào khung chat.
5. Trên Binance Futures → ⚙ Preferences:
   - **Position Mode: One-way**;
   - **Asset Mode: Single-Asset** (tắt Multi-Assets).
6. Bấm **Cấu hình**, thêm vào `config.yaml`, rồi lưu file:
   ```yaml
   bot:
     mode: live
     rui_ro_moi_lenh_pct: 0.25
     so_vi_the_toi_da: 2
     lo_toi_da_ngay_pct: 2
   ```
7. Trong khung Bot:
   - chọn **live – TIỀN THẬT**, bấm **Kiểm tra tài khoản** và xử lý mọi dòng ✗;
   - gõ `TOI DONG Y DANH TIEN THAT` vào ô xác nhận, rồi bấm **Bật bot**.
8. **Giữ ứng dụng chạy** để bot hoạt động. Tắt ứng dụng là tắt bot; SL/TP đã đặt vẫn nằm trên sàn.
9. Khi bot vào lệnh đầu tiên, mở ứng dụng Binance → Futures → **Open Orders (TP/SL)** để kiểm tra có đủ:
   - 1 Stop Market (SL: SHORT ở trên giá vào, LONG ở dưới);
   - 2 Take Profit Market (TP1, TP2).

Chạy bằng dòng lệnh vẫn được: `python bot.py chay --xac-nhan-tien-that`. Với bản cài:
`cd /d "%LOCALAPPDATA%\BinanceScanner\app"` rồi `..\python\python.exe bot.py chay --xac-nhan-tien-that`.

### 8.8 Kiểm thử

```bat
python -m unittest discover -s tests -v
```

Bộ test có 156 test (gồm ~85 test bot, 3 test trang khoá API, test đa khung/Wyckoff, ~30 test mô hình nến, test sổ lệnh & dòng tiền):
- **Test đơn vị:** làm tròn giá/khối lượng; tính khối lượng theo rủi ro (không bao giờ vượt mức rủi ro); SL/TP;
  điều kiện vào lệnh; giới hạn và lỗ ngày; chế độ live bị chặn khi thiếu xác nhận; danh sách trắng endpoint;
  chữ ký HMAC (đối chiếu ví dụ trong tài liệu Binance); không lộ khoá.
- **Test tích hợp** trên một **sàn giả lập** (`tests/mock_exchange.py`, kiểm tra chữ ký HMAC):
  - vào lệnh kèm SL/TP reduce-only; ký quỹ isolated và đòn bẩy đặt trước;
  - khởi động lại không đặt trùng; SL bị huỷ thì đặt lại;
  - đặt SL thất bại thì đóng ngay;
  - chạm SL thì ghi lãi/lỗ, phí, funding và cấm vào lại;
  - file STOP; lỗ tối đa ngày; số vị thế tối đa; đóng tất cả;
  - rớt mạng khi đặt lệnh; lệch giờ máy chủ;
  - theo dõi SL/TP của lệnh mô phỏng;
  - chế độ live: từ chối khi khoá có quyền rút tiền, thiếu quyền Futures, hoặc bật Multi-Assets; "đóng lệnh của
    bot" không đụng lệnh tay; lỗ của lệnh tay không làm bot tự dừng;
  - **LONG trọn vòng:** vào lệnh → TP1 khớp một phần → SL về hòa vốn (đặt mới trước, huỷ cũ sau) → SL bám giá →
    chạm SL bám giá, đóng có lãi, không sót lệnh chờ;
  - đóng do giữ quá lâu; chênh giá quá lớn thì không vào; chế độ chỉ quản lý lệnh;
  - **lệnh tay trên ứng dụng:** xem trước, chặn rủi ro vượt mức, chặn khi đã có vị thế, dời SL hòa vốn, đóng lệnh,
    bị chặn khi chạm lỗ tối đa ngày, đóng vị thế ngoài phần mềm chỉ khi bạn yêu cầu;
  - mô phỏng dry_run nhiều bước: TP1 → hòa vốn → chạm SL hòa vốn.
  - **tình huống lỗi:** mất phản hồi khi vào lệnh (vẫn nhận ra vị thế, đặt SL, không vào trùng); tắt máy giữa lúc vào
    lệnh (lần sau nhận lại vị thế và đặt SL/TP); đóng khẩn cấp thất bại (lệnh vẫn được theo dõi và thử lại); đóng tất
    cả thất bại ở một coin (SL của coin đó được giữ nguyên); bot không vào trùng coin bạn vừa vào lệnh tay.

**Chưa kiểm thử được với testnet/sàn thật của Binance.** Hãy chạy testnet và theo dõi kỹ những lệnh đầu tiên.

### 8.9 Giao dịch trực tiếp trên ứng dụng

Khung **🤖 Bot & giao dịch trên Binance** trong ứng dụng làm việc với chế độ đang chọn ở ô **Chế độ**
(dry_run / testnet / live).

**Tài khoản & vị thế** (tự làm mới mỗi 15 giây):
- Số dư ví, số dư ký quỹ, khả dụng, lãi/lỗ chưa chốt, lãi/lỗ đã chốt hôm nay.
- Mọi vị thế, kể cả vị thế mở ngoài phần mềm: chiều, khối lượng, giá vào, giá hiện tại, lãi/lỗ (USDT, % ROE, R),
  SL, TP1 (✓ khi đã chốt), TP2, nguồn (Bot / Lệnh tay / Ngoài phần mềm).
- Nút với lệnh của phần mềm: **Hòa vốn** (dời SL về hòa vốn ngay, khi giá đã đi đủ xa) và **Đóng** (đóng theo giá
  thị trường, huỷ SL/TP của lệnh đó).
- Nút **Đóng…** với vị thế ngoài phần mềm: phải gõ `DONG` mới đóng.

**Vào lệnh tay:**
1. Bấm vào một coin trong bảng kết quả → mục **6 · Vào lệnh trên Binance**.
2. Nhập **rủi ro % vốn** (tối đa `rui_ro_lenh_tay_toi_da_pct`, mặc định 1%).
3. Bấm **Xem trước SHORT** hoặc **Xem trước LONG**. Phần mềm tính và hiện (chưa đặt lệnh): giá, khối lượng, giá trị
   và ký quỹ, SL, TP1, TP2, số tiền rủi ro, trượt giá ước tính, và mọi lý do bị chặn.
4. Bấm **XÁC NHẬN VÀO LỆNH**. Ở chế độ tiền thật còn có thêm hộp thoại xác nhận.

Lệnh tay đi qua **đúng quy trình của bot**: ký quỹ ISOLATED + đòn bẩy, lệnh thị trường, SL đặt ngay (lỗi thì đóng
ngay), TP1/TP2. Các giới hạn vẫn áp dụng: lỗ tối đa ngày, số vị thế, tổng ký quỹ, chênh giá và trượt giá, không mở
thêm ở coin đã có vị thế.

**Quản lý lệnh tay** (TP1 → hòa vốn → SL bám giá → hết giờ) chạy khi **ứng dụng đang mở** hoặc **bot đang chạy**.
SL/TP luôn nằm trên sàn kể cả khi tắt máy. Muốn bot chỉ quản lý lệnh mà không tự mở lệnh mới, tick
**Chỉ quản lý lệnh** rồi bấm **Bật bot**.

**Tiền thật trên ứng dụng** bị khoá cho tới khi đủ cả hai điều kiện:
- `config.yaml` ghi `bot: mode: live`;
- bạn gõ `TOI DONG Y DANH TIEN THAT` rồi bấm **Mở khoá tiền thật** (mở trong 8 giờ hoặc tới khi tắt ứng dụng; bấm
  **Khoá lại** để khoá sớm).

Lần đầu dùng mỗi chế độ, phần mềm còn kiểm tra tài khoản như khi bật bot (8.4). Bot đang chạy và lệnh tay dùng
chung một khoá thao tác, nên không bao giờ cùng lúc sửa một vị thế.

## 9. Cấu trúc mã nguồn và đóng gói

| File | Nội dung |
|---|---|
| `scanner.py` | Chương trình chính: quét, `--watch`, `review` |
| `binance_client.py` | Gọi API Binance (futures, spot), giới hạn tần suất, thử lại |
| `extra_sources.py` | Nguồn bổ sung: BTC, OKX, Bybit, thông báo, Upbit, lịch mở khóa, thanh lý |
| `scoring.py` | Tính chỉ số, chấm điểm suy yếu (`score_short`) và sắp tăng (`score_pump`), câu giải thích |
| `indicators.py` | RSI, phân kỳ, râu nến, phá đáy, độ rộng Bollinger |
| `trade_plan.py` | Kế hoạch vào lệnh (vùng vào, SL, TP) và mô phỏng kiểm chứng |
| `mtf_analysis.py` | Phân tích đa khung, nhiều chỉ số, Wyckoff và kết luận cuối cùng |
| `candles.py` | Nhận diện mô hình nến (1–5 nến), bối cảnh xu hướng, điểm mô hình nến |
| `orderflow.py` | Soi sổ lệnh (dải giá, tường lệnh), lệnh lớn, CVD, top trader → điểm dòng tiền |
| `bot.py` | Bot đặt lệnh SHORT: chạy, đồng bộ, đóng tất cả, báo cáo |
| `bot_core.py` | Tính toán của bot: làm tròn, khối lượng, SL/TP, điều kiện vào lệnh, giới hạn rủi ro |
| `trader_client.py` | Client có ký cho đặt lệnh (danh sách trắng endpoint, đồng bộ giờ) |
| `bot_store.py`, `notifier.py` | Nhật ký của bot trong SQLite; đọc `.env` và gửi Telegram |
| `tests/` | Bộ test (`python -m unittest discover -s tests -v`) |
| `report.py` | Bảng màn hình, HTML, CSV |
| `storage.py` | Lưu SQLite |
| `app.py` | Ứng dụng: máy chủ nội bộ + bảng điều khiển trong trình duyệt |
| `report_html.py` | Giao diện trang kết quả và trang kiểm chứng |
| `android/` | Script cài / mở / tắt trên Android (Termux); gói dựng bằng `bash dong_goi/build_android.sh` |
| `dong_goi/` | Script dựng bộ cài: `bash dong_goi/build.sh` (Linux/WSL, cần `nsis`, `zip`, Pillow) tạo `dong_goi/dist/BinanceScanner_Setup_*.exe` và bản portable |
