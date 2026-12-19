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

## 8. Cấu trúc mã nguồn và đóng gói

| File | Nội dung |
|---|---|
| `scanner.py` | Chương trình chính: quét, `--watch`, `review` |
| `binance_client.py` | Gọi API Binance (futures, spot), giới hạn tần suất, thử lại |
| `extra_sources.py` | Nguồn bổ sung: BTC, OKX, Bybit, thông báo, Upbit, lịch mở khóa, thanh lý |
| `scoring.py` | Tính chỉ số, chấm điểm suy yếu (`score_short`) và sắp tăng (`score_pump`), câu giải thích |
| `indicators.py` | RSI, phân kỳ, râu nến, phá đáy, độ rộng Bollinger |
| `trade_plan.py` | Kế hoạch vào lệnh (vùng vào, SL, TP) và mô phỏng kiểm chứng |
| `report.py` | Bảng màn hình, HTML, CSV |
| `storage.py` | Lưu SQLite |
| `app.py` | Ứng dụng: máy chủ nội bộ + bảng điều khiển trong trình duyệt |
| `report_html.py` | Giao diện trang kết quả và trang kiểm chứng |
| `dong_goi/` | Script dựng bộ cài: `bash dong_goi/build.sh` (Linux/WSL, cần `nsis`, `zip`, Pillow) tạo `dong_goi/dist/BinanceScanner_Setup_*.exe` và bản portable |

## 6. Agent chạy trên đám mây (`cloud_agent.py`)

Binance Futures chặn các máy chủ đám mây ở Mỹ (HTTP 451). `cloud_agent.py` chạy **nguyên bộ chấm điểm**
của scanner trên dữ liệu thay thế do `bitget_adapter.py` cung cấp, theo đúng định dạng của Binance:

- Danh sách coin: các hợp đồng USDT perpetual của Binance Futures (lấy từ kho `data.binance.vision`), bỏ
  hợp đồng vàng/cổ phiếu, giao với các hợp đồng đang giao dịch trên Bitget.
- Giá, nến, funding, sổ lệnh: Bitget USDT-M Futures.
- Lịch sử OI, taker buy/sell, L/S tài khoản, L/S vị thế top trader, ngày niêm yết: OKX (coin không có trên
  OKX thì lấy từ Bitget nếu có).
- Khối lượng Bitget chỉ khoảng 1/10 Binance, nên các ngưỡng khối lượng được nhân `VOL_SCALE = 0.1`.

```bash
python cloud_agent.py
```

Kết quả: `ket_qua/agent_moi_nhat.html` (trang báo cáo tĩnh, xem được trên điện thoại),
`ket_qua/agent_tom_tat.md` (tóm tắt lệnh gợi ý) và `ket_qua/agent_ket_qua.json`.
Số liệu là của sàn khác nên lệch nhẹ so với Binance. Hãy kiểm tra lại giá trên Binance trước khi vào lệnh.
