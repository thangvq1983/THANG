# Quét tín hiệu LONG/SHORT 6 tiêu chí – Binance USDⓈ-M Futures

Công cụ Python quét các cặp USDT perpetual trên Binance Futures, chấm điểm **6 tiêu chí** cho từng chiều LONG và SHORT,
in bảng tiếng Việt, lưu **CSV + HTML**.

- **Chỉ dùng API công khai**: `https://fapi.binance.com`. **Không cần API key, không đặt lệnh**, không đụng tới tài khoản của bạn.
- Nếu khu vực của bạn bị Binance chặn địa chỉ `fapi.binance.com` (lỗi HTTP 451), công cụ tự chuyển sang `https://www.binance.com`, nơi trả về cùng dữ liệu công khai. Địa chỉ dự phòng chỉnh ở `api.du_phong_url`.
- Công cụ đã nằm sẵn trong phần mềm **Binance Futures Scanner** (bấm nút **6 tiêu chí** trên trang chính). Bạn cũng có thể chạy riêng như hướng dẫn dưới đây.

> ⚠ **Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.** Điểm cao không có nghĩa là giá sẽ đi đúng hướng.
> Kiểm tra lại biểu đồ và tự chịu trách nhiệm với lệnh của mình. Futures có đòn bẩy có thể mất toàn bộ vốn.

## 1. Cài đặt trên Windows

**Cách A – đã cài Binance Futures Scanner:** không cần cài gì thêm.
- Start menu → *Binance Futures Scanner* → **Quét 6 tiêu chí (cửa sổ lệnh)**.
- Hoặc chạy file `quet6_mot_lan.bat` / `quet6_lap_15_phut.bat` trong thư mục `app` của phần mềm.

**Cách B – chạy riêng bằng Python của bạn:**
1. Cài Python 3.10 trở lên từ https://www.python.org/downloads/. Khi cài, nhớ tick ô **Add python.exe to PATH**.
2. Mở **Command Prompt** (gõ `cmd` trong Start), đi tới thư mục chứa `quet6`, rồi chạy:
   ```bat
   cd duong_dan\toi\quet6
   python -m pip install -r requirements.txt
   ```
3. Nếu chữ tiếng Việt bị lỗi trong cửa sổ lệnh, gõ `chcp 65001` trước khi chạy.

## 2. Cách chạy

```bat
python main.py              :: quét 1 lần
python main.py --loop 15    :: quét lặp lại mỗi 15 phút (Ctrl+C để dừng)
python main.py --config D:\cau_hinh_khac.yaml
```

Mỗi lượt quét mất khoảng 30–60 giây và gửi khoảng 400–450 request. Kết quả được lưu vào `quet6\ket_qua_6tieuchi\`:
- `quet6_YYYYMMDD_HHMM.csv`: mở bằng Excel (định dạng UTF-8 có BOM, hiển thị đúng tiếng Việt);
- `quet6_YYYYMMDD_HHMM.html` và `moi_nhat.html`: mở bằng trình duyệt.

## 3. Dữ liệu dùng

| Endpoint | Dùng để |
|---|---|
| `/fapi/v1/exchangeInfo` | danh sách cặp USDT perpetual đang TRADING (bỏ hợp đồng cổ phiếu/hàng hoá, tuỳ chọn `chi_coin_crypto`) |
| `/fapi/v1/ticker/24hr` | giá, % thay đổi 24h, volume 24h |
| `/fapi/v1/klines` | 200 nến **đã đóng** mỗi khung 15m, 1h, 4h, 1d |
| `/fapi/v1/premiumIndex` | funding gần nhất |
| `/fapi/v1/fundingInfo` | chu kỳ funding của từng cặp, để quy về **%/8h** (cặp có kỳ 4h thì nhân 2, kỳ 1h nhân 8) |
| `/futures/data/openInterestHist` | OI 1h, 25 điểm (= trọn 24 giờ thay đổi) |
| `/futures/data/globalLongShortAccountRatio` | tỷ lệ tài khoản long/short (chỉ hiển thị trong CSV) |
| `/futures/data/takerlongshortRatio` | tỷ lệ taker mua/bán (chỉ hiển thị trong CSV) |

**Tôn trọng giới hạn tần suất của Binance:**
- theo dõi header `X-MBX-USED-WEIGHT-1M`, chỉ dùng tối đa 70% hạn mức (`weight_toi_da_phan_tram`);
- nghỉ ngắn giữa các request và chạy tối đa 4 request song song;
- gặp HTTP 429/418 thì chờ đúng thời gian `Retry-After` rồi thử lại; gặp 5xx hoặc lỗi mạng thì thử lại với thời gian chờ tăng dần;
- có bộ nhớ đệm (`bo_nho_dem_giay`): khi chạy `--loop`, nến 1d chỉ tải lại mỗi giờ, exchangeInfo cũng vậy.

## 4. Lọc sơ bộ

- Bỏ coin có volume 24h dưới **20 triệu USDT** (`loc.khoi_luong_24h_toi_thieu`).
- Lấy **30 coin tăng mạnh nhất** và **30 coin giảm mạnh nhất** 24h, cộng thêm **BTC, ETH**.
- Muốn quét **toàn bộ** cặp USDT perpetual (khoảng 520 coin): đặt `loc.quet_toan_bo: true`, có thể đặt `khoi_luong_24h_toi_thieu: 0`.
  Một lượt mất khoảng 3–4 phút, vì Binance giới hạn tần suất. Ứng dụng Android "Binance 6 tiêu chí" quét toàn bộ coin theo mặc định.

## 5. Chỉ báo (trên nến đã đóng)

- **EMA 20/50/200, RSI 14 (Wilder), MACD 12/26/9, ATR 14** cho từng khung 15m, 1h, 4h, 1d.
- **Cấu trúc đỉnh-đáy 1h và 4h.** Đỉnh/đáy swing là nến cao/thấp hơn 3 nến mỗi bên. Từ đó xác định HH/HL (xu hướng tăng), LH/LL (xu hướng giảm).
  *Phá cấu trúc* là khi một trong 3 nến đã đóng gần nhất đóng cửa vượt qua đỉnh swing (phá lên) hoặc thủng đáy swing (phá xuống) gần nhất.
- **Phân kỳ RSI 1h và 4h** so 2 đỉnh (2 đáy) swing gần nhất trong 60 nến:
  - giảm: giá tạo đỉnh cao hơn nhưng RSI thấp hơn;
  - tăng: giá tạo đáy thấp hơn nhưng RSI cao hơn.
- **Hỗ trợ / kháng cự gần nhất** lấy từ các đỉnh/đáy swing khung 4h và 1d.
- **Thay đổi OI 4h và 24h**, so với thay đổi giá cùng kỳ.
- **Volume** nến đã đóng gần nhất so với trung bình 20 nến trước đó.

## 6. Chấm điểm – 6 tiêu chí, mỗi tiêu chí 1 điểm, tính riêng LONG và SHORT

| # | Tiêu chí | LONG đạt khi | SHORT đạt khi |
|---|---|---|---|
| 1 | Thuận xu hướng 1d/4h | giá **trên** EMA50 và EMA200 ở **cả** 1d và 4h | giá **dưới** EMA50 và EMA200 ở cả 1d và 4h |
| 2 | Sát vùng giá | giá cách **hỗ trợ** gần nhất ≤ 1 ATR(4h) | giá cách **kháng cự** gần nhất ≤ 1 ATR(4h) |
| 3 | OI xác nhận (4h) | giá↑ OI↑ hoặc giá↓ OI↓ | giá↑ OI↓ hoặc giá↓ OI↑ |
| 4 | Funding (quy về 8h) | < −0.05% | > +0.05% |
| 5 | Khung 1h | phá cấu trúc lên **hoặc** phân kỳ RSI tăng | phá cấu trúc xuống **hoặc** phân kỳ RSI giảm |
| 6 | R:R | lời tới TP1 ≥ 2 × lỗ tới SL | như LONG |

Một số chi tiết:
- **Tiêu chí 3:** giá phải đổi ít nhất 0.5% và OI ít nhất 1% (`gia_thay_doi_toi_thieu_pct`, `oi_thay_doi_toi_thieu_pct`), để dao động nhỏ không được tính.
- **Coin mới niêm yết** chưa đủ 200 nến: EMA200 không tính được, tiêu chí 1 chỉ xét EMA50.
- **Kế hoạch lệnh:**
  - **SL** đặt sau đỉnh (SHORT) hoặc đáy (LONG) swing 1h gần nhất, cộng thêm **0.5 ATR(1h)**.
  - **TP1, TP2** là các mức hỗ trợ (SHORT) hoặc kháng cự (LONG) kế tiếp, cách điểm vào ít nhất 1R.
  - Nếu không có mức phù hợp, TP lấy 2R và 3R. Khi đó **tiêu chí 6 không tính đạt**, vì R:R không dựa trên mức giá thật, và bảng ghi cảnh báo.
  - **Vùng vào** là từ giá hiện tại tới 0.25 ATR(1h) về phía SL.
- **Khối lượng lệnh = (vốn × % rủi ro) / khoảng cách SL.** Vốn và % rủi ro (mặc định 1 000 USDT, 1%) đặt ở mục `von`.
  Ví dụ: vốn 1 000, rủi ro 1% thì nếu dính SL bạn mất khoảng 10 USDT, chưa tính phí và trượt giá.
- Bảng có thêm cảnh báo **SL xa** khi SL cách giá hơn 8%. Coin biến động mạnh, nên giảm đòn bẩy.

## 7. Cảnh báo SHORT coin tăng nóng (> 30%/24h)

| Đánh giá | Khi nào |
|---|---|
| **NGUY HIỂM - KHÔNG SHORT** | funding < −0.3%/8h, **hoặc** OI vẫn tăng mạnh cùng giá (OI 24h ≥ +10% và OI 4h vẫn tăng) |
| **THEO DÕI** | chưa phá cấu trúc 1h, hoặc đã phá nhưng OI chưa giảm / funding chưa dương |
| **ĐỦ ĐIỀU KIỆN** | đã phá cấu trúc 1h, OI 4h giảm, funding dương |

Ngoài ra, mọi lệnh SHORT được cảnh báo thêm khi **BTC tăng hơn 2% trong 4h**.

## 8. Đọc bảng kết quả

- **Dòng đầu tiên** luôn là **bối cảnh BTC**: xu hướng 1d/4h, funding, ΔOI 24h.
- Chỉ hiện coin **từ 4/6 điểm**, sắp xếp theo điểm giảm dần.
- Mỗi dòng gồm:
  - coin, hướng, điểm, giá, %24h, funding/8h, ΔOI 24h, RSI 1h/4h;
  - vùng vào, SL, TP1, TP2, R:R;
  - khối lượng (số coin và giá trị USDT);
  - các tiêu chí đạt: **XH** xu hướng · **S/R** hỗ trợ/kháng cự · **OI** · **FR** funding · **BOS/PK** phá cấu trúc/phân kỳ · **RR**.
- File CSV có thêm các cột: R:R tới TP2, % rủi ro theo giá, hỗ trợ/kháng cự, tỷ lệ long/short tài khoản, tỷ lệ taker, volume.

## 9. Cấu hình (`config.yaml`)

Mọi ngưỡng nằm trong `config.yaml` và có chú thích tiếng Việt. Khi chạy `--loop`, lượt sau tự đọc lại file, nên sửa ngưỡng không cần tắt chương trình.
Khi cập nhật phần mềm, file `quet6\config.yaml` bạn đã sửa **được giữ nguyên**.

## 10. Kiểm thử

```bat
cd duong_dan\toi\thu_muc_cha_cua_quet6
python -m unittest discover -s quet6\tests -t . -v
```
Bộ test kiểm tra:
- chỉ báo: EMA, RSI (so với ví dụ của Wilder), MACD, ATR, đỉnh/đáy, phá cấu trúc, phân kỳ, hỗ trợ/kháng cự;
- chấm điểm từng tiêu chí, SL/TP/R:R, khối lượng lệnh, nhãn coin tăng nóng, cảnh báo BTC;
- phần tải dữ liệu: thử lại khi 429, chuyển địa chỉ khi 451, bộ nhớ đệm, không gửi API key.

## 11. Lưu ý quan trọng

- Bản kiểm chứng lịch sử 2 năm của phần mềm chính (thư mục `backtest/`) **không tìm thấy lợi thế bền vững** cho các tín hiệu kiểu này.
  6 tiêu chí ở đây là một **bộ lọc để bạn xem xét**, không phải hệ thống đã được chứng minh có lãi. Bộ tiêu chí này **chưa được kiểm chứng lịch sử**.
- Dữ liệu OI, long/short, taker của Binance chỉ có cho khoảng 30 ngày gần nhất và có thể trễ vài phút.

**Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.**
