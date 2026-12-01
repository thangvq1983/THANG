# Module thu thập dữ liệu thị trường – Binance USDⓈ-M Futures

Module này thu thập dữ liệu thị trường cho app phân tích Long/Short.
- Chỉ dùng **endpoint công khai** của Binance: **không cần API key, không đặt lệnh**.
- Dữ liệu được ghi vào SQLite.
- Mỗi coin có một **snapshot JSON** để module phân tích đọc trực tiếp.

## 1. Cài đặt và chạy

**Trong app (từ bản 1.19):** mở phần mềm là module tự chạy nền. Không cần làm gì thêm.
- Trang chính hiện trạng thái "Dữ liệu thị trường".
- Bấm vào một coin để xem mục **Dữ liệu thị trường** trong ngăn chi tiết.
- Các coin đang có kết luận luôn được lấy dữ liệu chi tiết.
- Tắt bằng `app.thu_thap_du_lieu: false` trong `config.yaml` của app.
- API cho chương trình khác:
  - `GET http://127.0.0.1:8686/api/thitruong`: trạng thái và bối cảnh chung.
  - `GET http://127.0.0.1:8686/api/thitruong/coin?s=SOLUSDT`: snapshot của coin, không kèm nến.

**Chạy riêng ở cửa sổ lệnh:**

Cần Python 3.10 trở lên. Ở thư mục phần mềm, cài thư viện một lần:

```bash
pip install -r requirements.txt
```

`requirements.txt` gồm `requests`, `PyYAML`, `websocket-client`.

| Lệnh | Việc làm |
|---|---|
| `python collect.py nhanh` | Quét nhanh 1 lần cho **tất cả** cặp USDT perpetual đang giao dịch: danh sách coin, ticker 24h, premiumIndex. Khoảng 2 giây, 3–5 request |
| `python collect.py chi-tiet` | Quét nhanh, rồi quét chi tiết cho **top 30** (theo biến động + volume), **danh sách theo dõi** và **BTC/ETH**. Sau đó xuất snapshot |
| `python collect.py loop` | Chạy liên tục: quét nhanh mỗi 5 phút, chi tiết mỗi 15 phút, bối cảnh mỗi 15 phút, và nghe luồng thanh lý ở nền. Dừng bằng Ctrl+C |
| `python collect.py --symbol SOLUSDT` | Lấy đầy đủ **ngay** cho một coin và in snapshot ra màn hình (bỏ phần nến; thêm `--in-nen` để in cả nến) |

Tùy chọn:
- `--config file.yaml`: dùng file cấu hình khác.
- `--thanh-ly-giay 60`: với `chi-tiet` hoặc `--symbol`, nghe luồng thanh lý thêm 60 giây trước khi xuất.
- `-v`: in log chi tiết.

Trên Windows có thể bấm đúp các file:
- `thu_thap_lien_tuc.bat`: chạy `loop`.
- `thu_thap_mot_coin.bat`: hỏi tên coin rồi chạy `--symbol`.

Log được ghi ra màn hình (stderr) và vào file `du_lieu_thi_truong/thu_thap.log`. Log cho biết lấy được gì, lỗi gì, mất bao lâu và đã gửi bao nhiêu request. Khi chạy `--symbol`, stdout chỉ chứa JSON, nên có thể chuyển thẳng sang chương trình khác:

```bash
python collect.py --symbol SOLUSDT > sol.json
```

## 2. Cấu hình (`collector/config.yaml`)

Mọi ngưỡng, khung thời gian và danh sách coin đều nằm trong file này:

| Mục | Nội dung |
|---|---|
| `api` | Địa chỉ chính `fapi.binance.com` và địa chỉ dự phòng (dùng khi gặp HTTP 451). Ngưỡng weight 70%. Giới hạn `/futures/data` và funding mỗi 5 phút |
| `chu_ky` | Chu kỳ quét nhanh, chi tiết, bối cảnh, exchangeInfo; hệ số stale (mặc định 2 chu kỳ) |
| `chon_coin` | `top: 30`, volume tối thiểu để được xếp hạng, `luon_lay: [BTCUSDT, ETHUSDT]`, `theo_doi: [...]` (danh sách của bạn) |
| `chi_tiet` | Khung nến (15m, 1h, 4h, 1d), 500 nến, khung OI hist (5m, 1h, 4h), khung tỷ lệ long/short và taker, `depth_limit`, biên ±1%/±2% |
| `chi_so.pump` | Ngưỡng cờ pump: 24h > 20% hoặc 7d > 40%, **và** OI 24h ≥ +10%, **và** funding ≥ 0,05% (quy về kỳ 8h) |
| `luu_tru.giu_ngay` | Số ngày giữ lại cho từng bảng. Các bảng `/futures/data` giữ mãi, vì Binance chỉ giữ 30 ngày |

## 3. Endpoint đã dùng (đã kiểm tra 12/2026)

Đã đối chiếu với thư viện chính thức `binance/binance-connector-python` (bản 30/11/2026, sinh tự động từ đặc tả API của Binance) và gọi thử thật từng endpoint mà không dùng key.

| Mục | Endpoint | Weight / giới hạn |
|---|---|---|
| A | `GET /fapi/v1/exchangeInfo` (lọc `PERPETUAL` + `USDT` + `TRADING`; `tickSize` lấy từ PRICE_FILTER, `stepSize` từ LOT_SIZE, ngày niêm yết là `onboardDate`) | 1 |
| A | `GET /fapi/v1/fundingInfo` (kỳ funding riêng của coin: 1h, 4h hoặc 8h) | Chung giới hạn 500 lần/5 phút với fundingRate |
| B | `GET /fapi/v1/ticker/24hr` (tất cả cặp) | 40 |
| B | `GET /fapi/v1/klines` | Theo số nến: dưới 100 = 1, 100–499 = 2, 500–1000 = 5 |
| C | `GET /fapi/v1/premiumIndex` (tất cả cặp) | 10 |
| C | `GET /fapi/v1/fundingRate` | 500 lần/5 phút/IP |
| D | `GET /fapi/v1/openInterest` | 1 |
| D | `GET /futures/data/openInterestHist` | 1000 lần/5 phút/IP, chỉ giữ 30 ngày |
| E | `GET /futures/data/topLongShortAccountRatio`, `topLongShortPositionRatio`, `globalLongShortAccountRatio`, `takerlongshortRatio` | Như trên |
| F | `GET /fapi/v1/depth?limit=100` (không gồm lệnh RPI) | 5 |
| G | WebSocket `wss://fstream.binance.com/market/stream?streams=!forceOrder@arr` | – |
| H | `https://api.alternative.me/fng/`, `https://api.coingecko.com/api/v3/global` | CoinGecko công khai có giới hạn chặt |

**Cách giữ trong giới hạn tần suất của Binance:**
- Sau mỗi request, đọc header `X-MBX-USED-WEIGHT-1m`. Header phản ánh **tổng của cả IP**, nên vẫn đúng khi app chính chạy cùng lúc. Khi đã dùng quá 70% của 2400 weight/phút thì tự chờ sang phút mới.
- `/futures/data/*` và funding có bộ đếm riêng, cửa sổ trượt 5 phút.
- **429:** chờ đúng thời gian `Retry-After` rồi thử lại, có giãn cách.
- **418 (IP bị cấm):** dừng **mọi** request tới khi hết hạn cấm, không thử lại.
- **451 (chặn theo khu vực):** tự chuyển sang `www.binance.com`, nơi phục vụ cùng API công khai.
- Một endpoint lỗi chỉ được ghi log và đếm lỗi; lượt quét vẫn chạy tiếp.

**Số request ước tính:**
- Quét nhanh: khoảng 51 weight mỗi 5 phút.
- Quét chi tiết, khoảng 35 coin:
  - Lần đầu: khoảng 1000 weight (500 nến × 4 khung).
  - Các lần sau: **chỉ tải phần mới**, khoảng 13 request/coin (weight klines thường là 1).
- Đo thật: 5 coin hết **65–70 request, khoảng 16 giây**, không lỗi.

## 4. Lưu trữ

File `du_lieu_thi_truong/du_lieu_thi_truong.db` (SQLite):
- Mỗi loại dữ liệu một bảng, khóa chính `(symbol, interval, ts)` (bảng `ratio` có thêm `kind`).
- Ghi kiểu **upsert**, nên chạy lại không tạo dòng trùng.
- Thời gian là **UTC tính bằng mili giây**. Mỗi dòng có `fetched_at`.

| Bảng | Nội dung |
|---|---|
| `symbols` | Cặp, trạng thái, tickSize, stepSize, ngày niêm yết, kỳ funding (giờ) |
| `ticker`, `premium` | Kết quả mỗi lượt quét nhanh: giá, % 24h, volume; mark, index, funding hiện tại, kỳ funding tiếp theo |
| `klines` | Nến 15m, 1h, 4h, 1d, có cột taker buy (để tính CVD) |
| `funding` | Lịch sử funding |
| `oi`, `oi_hist` | OI hiện tại; lịch sử OI 5m, 1h, 4h |
| `ratio` | `top_tai_khoan`, `top_vi_the`, `toan_thi_truong`: % long, % short, tỷ lệ |
| `taker` | Khối lượng taker mua/bán theo khung |
| `depth` | **Chỉ lưu thống kê**, không lưu cả sổ lệnh: giá giữa, spread, tổng bid/ask trong ±1% và ±2%, mức phủ thực tế |
| `liq` | Thanh lý long/short (USDT, số lệnh) theo ô 5m và 1h, cộng dồn |
| `market` | Fear & Greed, BTC/ETH dominance, tổng vốn hóa, nhịp tim luồng thanh lý |
| `runs` | Nhật ký mỗi lượt: thời gian chạy, số lỗi, ghi chú |

Các bảng `/futures/data` chỉ tải phần mới kể từ mốc đã lưu, nên lịch sử trong DB **dài dần vượt 30 ngày** của Binance.

## 5. Snapshot JSON (`du_lieu_thi_truong/snapshots/`)

- **`<SYMBOL>.json`**: mỗi coin của lượt quét chi tiết, gồm:
  - `gia`: giá, mark, index, basis, `thay_doi_pct` 1h/4h/24h/7d, `dinh_day` 7d/30d kèm khoảng cách %.
  - `volume`: volume 24h, trung bình 7 ngày, `he_so_dot_bien`.
  - `oi`: số hợp đồng, giá trị USDT, `thay_doi_pct` 1h/4h/24h, `oi_tren_volume_24h`.
  - `funding`: hiện tại, trung bình 7 ngày, `quy_nam_pct`, `quy_ve_8h`, kỳ tiếp theo.
  - `cvd`: 1h và 4h (USDT và % volume).
  - `ty_le_long_short`, `taker_gan_nhat`, `so_lenh`.
  - `thanh_ly`: 1h và 24h, kèm `do_phu_pct`.
  - `co_pump`: kết quả chung và từng điều kiện.
  - `stale` và `canh_bao`.
  - `nen`: 200 nến gần nhất mỗi khung. Cột `[ts, o, h, l, c, v, qv, taker_buy_qv, da_dong]`; `da_dong = false` là nến đang chạy.
  - `thi_truong`: BTC, ETH, Fear & Greed, dominance, tổng vốn hóa.
- **`_tong_quan.json`**: tất cả cặp (giá, % 24h, volume, mark, funding, funding quy năm, stale). Cập nhật sau mỗi lượt quét nhanh.
- **`_thi_truong.json`**: bối cảnh chung.

**Thời gian:** các trường `*_vn` là giờ Việt Nam (Asia/Ho_Chi_Minh). Module tính bằng UTC+7 cố định, vì Việt Nam không có giờ mùa hè và Python nhúng trên Windows thường thiếu dữ liệu múi giờ.

**Stale:** dữ liệu cũ hơn 2 chu kỳ của chính nó được ghi `stale: true` và có một dòng trong `canh_bao`. Giá trị vẫn có trong file nhưng **không bị dùng âm thầm**.
- Ticker và premium tính theo chu kỳ 5 phút.
- Nến, OI, sổ lệnh tính theo 15 phút.
- Lịch sử funding tính theo kỳ funding của coin.
- Fear & Greed tính theo ngày.

## 6. Cách tính các chỉ số và giới hạn cần biết

- **% thay đổi giá:**
  - 1h, 4h tính so với giá mở của nến 15m chứa mốc thời gian, nên mốc lệch tối đa 15 phút.
  - **24h lấy đúng số rolling của Binance** (ticker); khi không có ticker thì tính từ nến 15m.
  - 7d tính từ nến 1h, mốc lệch tối đa 1 giờ.
  - Lịch sử không đủ thì để `null`, không đoán.
- **Đỉnh/đáy:** 7d tính từ nến 1h, 30d tính từ nến 1d (gồm cả ngày hiện tại).
- **% thay đổi OI:** tính theo số hợp đồng. 1h và 4h từ OI hist 5m, 24h từ OI hist 1h, so với OI hiện tại. `oi_tren_volume_24h` = giá trị OI (USDT) / volume 24h (USDT).
- **Funding quy năm:** funding × (24 / kỳ funding tính bằng giờ) × 365. Coin có kỳ 4h sẽ có quy năm gấp đôi coin kỳ 8h với cùng mức funding.
- **Hệ số đột biến volume:** volume 24h / trung bình 7 ngày **đã đóng** trước đó.
- **CVD:** Σ(2 × taker_buy_qv − qv) trên nến 15m trong cửa sổ, gồm cả nến đang chạy, nên độ phân giải là 15 phút. Bảng `taker` được lưu thêm để đối chiếu.
- **Thanh lý:**
  - Binance **chỉ đẩy lệnh thanh lý lớn nhất của mỗi coin trong mỗi giây**, nên tổng luôn **thấp hơn thực tế**.
  - Lệnh SELL bị thanh lý nghĩa là vị thế **LONG** bị thanh lý.
  - Chỉ có số liệu khi `loop` đang chạy. `do_phu_pct` cho biết luồng đã chạy bao nhiêu % của cửa sổ, và dưới 95% thì có cảnh báo.
  - Địa chỉ WebSocket cũ `/ws/!forceOrder@arr` vẫn kết nối được nhưng **không còn đẩy dữ liệu**; module dùng địa chỉ `/market/stream`.
- **Sổ lệnh ±1%/±2%:**
  - Theo yêu cầu, module dùng `limit 100`. Với coin thanh khoản cao, 100 mức giá chỉ phủ một khoảng rất hẹp. Đo thật: BTC chỉ phủ **±0,02%**, các altcoin khoảng ±0,2–0,9%.
  - Khi đó tổng ±1%/±2% **chưa đủ**. Snapshot ghi `du_1pct: false` kèm cảnh báo, và **không ngoại suy**.
  - Có thể tăng `chi_tiet.depth_limit` lên 500 (weight 10) hoặc 1000 (weight 20). Dù vậy, với BTC thì 1000 mức vẫn chưa tới ±1%.

## 7. Test

```bash
python -m unittest collector.tests.test_collector
```

Bộ test này dùng dữ liệu mẫu, không gọi mạng. Nó cũng nằm trong bộ test chung `python -m unittest discover -s tests`.

Các phần được kiểm tra:
- % thay đổi giá: lấy giá mở của nến chứa mốc, khoảng trống dữ liệu, lịch sử chưa đủ, ưu tiên ticker cho 24h.
- Đỉnh/đáy 7d và 30d.
- % OI và tỷ lệ OI / volume.
- Funding: trung bình 7 ngày, quy năm, kỳ 4h.
- Hệ số đột biến volume, CVD.
- Sổ lệnh ±1%/±2% và mức phủ.
- Đọc tin nhắn thanh lý và cộng dồn theo ô thời gian, độ phủ.
- Cờ pump.
- Stale.
- Upsert không tạo dòng trùng, ghi thanh lý kiểu cộng dồn.
- Snapshot từ DB mẫu.
- Một endpoint lỗi không làm dừng lượt quét.
- 418 thì dừng hẳn, không gửi thêm request.

> Module chỉ thu thập dữ liệu, không đưa ra khuyến nghị. Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.
