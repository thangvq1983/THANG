# Nghiên cứu và kiểm chứng: giao dịch VÀNG trên Binance Futures (XAUUSDT)

Nghiên cứu thực hiện tháng 12/2026. Chạy lại bằng lệnh `python -m vang.backtest`.

## 1. Hợp đồng vàng trên Binance (kiểm tra qua exchangeInfo, 01/12/2026)

| Hợp đồng | Loại | Ghi chú |
|---|---|---|
| **XAUUSDT** | `TRADIFI_PERPETUAL`, loại tài sản COMMODITY | 1 hợp đồng = 1 ounce, tick 0,01, bước khối lượng 0,001, ký quỹ duy trì 2,5%, **funding mỗi 4 giờ (trần ±0,5%)**. Niêm yết 11/12/2025. Volume 24h khoảng 2,4 tỷ USDT, OI khoảng 116 nghìn oz (~425 triệu USD) |
| PAXGUSDT, XAUTUSDT | `PERPETUAL` (coin) | Vàng token hóa. Thanh khoản nhỏ hơn nhiều (27–66 triệu USDT/ngày); giá lệch khoảng −0,4% so với XAU |
| XAGUSDT | `TRADIFI_PERPETUAL` | Bạc |

- **Lưu ý cho phần mềm:** các bộ quét coin chỉ lọc `PERPETUAL`, nên trước đây đã **bỏ sót XAUUSDT**. Từ bản 1.20, bộ thu thập dữ liệu nhận cả hợp đồng TradFi loại hàng hóa.
- **Giờ giao dịch:** Binance mở 24/7. Ngoài giờ của thị trường vàng thế giới (tối thứ 6 tới tối Chủ nhật, giờ UTC), giá chỉ số gần như đứng yên và volume chỉ còn khoảng 15–20% ngày thường.
- **Mở cửa tối Chủ nhật** (nến 23h UTC, 46 tuần): giá nhảy trung bình ±0,33%, lớn nhất 1,67%; 7% số tuần nhảy quá 1%. Vì vậy phần mềm **đóng lệnh lúc 20h UTC thứ 6 và không mở lệnh cuối tuần**.
- **Giờ sôi động:** 13–15h UTC (20–22h giờ VN), là giờ ra tin của Mỹ. Phiên Á biến động thấp nhất.

## 2. Các yếu tố thường được nhắc tới và điều dữ liệu cho thấy

| Giả thuyết | Kiểm tra | Kết quả |
|---|---|---|
| Vàng đi ngược **lãi suất thực** | Tương quan lợi nhuận ngày của vàng (PAXG) với thay đổi DFII10 (FRED), từng năm | −0,40 / −0,48 / −0,47 / −0,25 (2021–2024), **0,0 (2025)**, −0,18 (2026): quan hệ yếu dần |
| Vàng đi ngược **USD** | Với chỉ số USD rộng DTWEXBGS | Ổn định từ −0,30 tới −0,43 |
| Dùng xu hướng lãi suất thực để **đoán trước** | Xu hướng 20 ngày (trễ 1 ngày) → lợi nhuận ngày kế tiếp | +1,25 điểm cơ bản/ngày, t = 0,41: **không có tác dụng** |
| Momentum chuỗi thời gian | Dấu lợi nhuận N ngày → ngày kế (2020–2026) | 20 ngày: t = 1,38; 60 ngày: t = 1,45. Dương nhưng **chưa có ý nghĩa thống kê** |
| Mùa vụ trong ngày | Lợi nhuận trung bình theo giờ, chỉ ngày thường | 21–23h UTC hơi dương (t tới 2,6), nhưng chỉ khoảng 1–2 điểm cơ bản/giờ, **nhỏ hơn phí** (12 điểm cơ bản khứ hồi) |
| Funding / long-short / mua bán chủ động dự báo giá | XAUUSDT 12/2025–11/2026, z-score với lợi nhuận 4h/24h/72h | Mọi \|t\| < 1,6: **không dự báo được** |

Nguồn bối cảnh (tham khảo, không phải dữ liệu kiểm chứng): tháng 11/2026 lãi suất thực 10 năm tăng khoảng 0,2 điểm %, vàng giảm từ khoảng 3.880 xuống 3.530 USD. Thị trường đặt cược khoảng 98% Fed tăng lãi suất kỳ họp 8–9/12. Ngân hàng trung ương mua ròng 321 tấn trong quý 3, là lực đỡ dài hạn.

## 3. Ba thiết lập: kiểm chứng walk-forward

Điều kiện kiểm chứng:
- Phí taker 0,05%/chiều, trượt giá 0,01%/chiều.
- Vào lệnh ở giá mở của nến kế tiếp. Trong cùng một nến chạm cả SL và TP thì tính là chạm SL.
- Không vào lệnh cuối tuần, chiều tối thứ 6, ngay sau khi mở cửa đầu tuần, hay trong ±3 giờ quanh FOMC. Đóng lệnh lúc 20h UTC thứ 6. Giữ tối đa 72 giờ.

Cách chọn tham số: thử SL ∈ {1; 1,5; 2; 3} × ATR(1h, 14) và R:R ∈ {1,5; 2; 3}. Chọn trên PAXG 09/2020–12/2023 (trong mẫu), rồi kiểm tra ngoài mẫu.

| Thiết lập | Tham số chọn | Trong mẫu PAXG 2020–23 | Ngoài mẫu PAXG 2024 → 10/2026 | Ngoài mẫu XAUUSDT 12/2025 → 10/2026 |
|---|---|---|---|---|
| Theo xu hướng – vào khi giá hồi về EMA20 | SL 3×ATR, R:R 2 | 186 lệnh, −0,02R, t = −0,27 | 243 lệnh, +0,07R, t = 0,85 | 40 lệnh, **−0,27R**, t = −1,42 |
| Phá đỉnh/đáy 20 ngày | SL 3×ATR, R:R 1,5 | 112 lệnh, **−0,24R, t = −2,55** | 113 lệnh, +0,17R, t = 1,62 | 39 lệnh, +0,11R, t = 0,56 |
| Phá biên phiên Á trong phiên Âu–Mỹ | SL 3×ATR, R:R 2 | 285 lệnh, −0,07R, t = −1,05 | 252 lệnh, +0,08R, t = 0,97 | 90 lệnh, +0,15R, t = 1,12 |

**Kết luận trung thực:**
- Không thiết lập nào có lợi thế ổn định. Cả 3 đều **lỗ trong giai đoạn 2020–2023**, khi vàng đi ngang và tăng chậm, và chỉ lãi khi vàng chạy thành xu hướng rất mạnh (tăng gần gấp đôi 2024–2025, rồi giảm hơn 30% từ đỉnh 5.625 năm 2026). Đây là đặc điểm chung của chiến lược theo xu hướng.
- Mọi kết quả ngoài mẫu đều có |t| < 2, tức **chưa có ý nghĩa thống kê**.
- Thiết lập "theo xu hướng – vào khi giá hồi" lỗ trên chính XAUUSDT, nên **tắt sẵn** (`bat: false`).
- Lưu ý chất lượng dữ liệu: PAXG spot 2020–2023 thanh khoản thấp, bước giá 1 USD. Kết quả trong mẫu vì vậy có nhiễu.

## 4. Phần mềm dùng kết quả này như thế nào

- Trang **/vang** hiện:
  - Kết luận (LONG / SHORT / CHỜ THIẾT LẬP / ĐỨNG NGOÀI) và phiếu lệnh tính sẵn: khối lượng XAU, đòn bẩy thấp nhất đủ ký quỹ, rủi ro 1% vốn, giá thanh lý ước tính.
  - Mức kích hoạt của từng thiết lập, kèm bảng kiểm chứng ở trên.
  - Lịch FOMC (lấy tự động), NFP (ước tính) và tin bạn nhập tay.
  - Vĩ mô từ FRED, vị thế trên Binance, so sánh PAXG/XAUT/XAG.
- **Nhật ký chạy thử trên giấy:** mỗi tín hiệu được ghi lại và tự tính kết quả theo đúng luật. Đây là cách duy nhất để biết hệ thống có hiệu quả **từ nay về sau** hay không. Nên theo dõi vài tháng trước khi dùng tiền thật.

> Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.


## 5. Bổ sung (bản 1.21): kết luận LONG/SHORT luôn có sẵn kèm SL/TP, và mở rộng cho BTC, ETH, BNB, SOL

### 5.1 Kết luận LONG/SHORT
- **Thiết lập kích hoạt:** nếu có thiết lập (đã kiểm chứng) kích hoạt ở nến 1h vừa đóng, kết luận theo thiết lập đó. Độ tin cậy **TRUNG BÌNH**, trạng thái **CÓ THỂ VÀO**.
- **Hướng nghiêng:** nếu không có thiết lập nào kích hoạt, kết luận theo **hướng nghiêng**. Điểm hướng từ −5 tới +5, gồm xu hướng D1 (±2), xu hướng H4 (±1), động lực 20 ngày (±1) và 60 ngày (±1). Độ tin cậy **THẤP**, và **RẤT THẤP** khi |điểm| < 2 hoặc khi nến H4 gần nhất đã đóng sai phía EMA50 (H4). Trạng thái **CHỈ THAM KHẢO**.
- **Phương án lệnh:**
  - Phương án 1 – vào ngay: SL và TP theo ATR(1h), với tham số của thiết lập.
  - Phương án 2 – lệnh chờ ở EMA20 (1h), khi giá đang cách EMA20 hơn 0,3 ATR về phía thuận lợi.
  - Điểm sai: nến 4 giờ đóng sai phía EMA50 (H4).
- **Kiểm chứng hướng nghiêng** (vào lúc 13h UTC mỗi ngày làm việc khi |điểm| ≥ 2):
  - Vàng: PAXG 2020–23 **−0,18R (t = −2,38)**, PAXG 2024→ +0,05R, XAUUSDT −0,05R.
  - Kết luận: **không có lợi thế**, vì vậy chỉ ghi nhật ký và không gửi thông báo.

### 5.2 BTC, ETH, BNB, SOL
- **Dữ liệu và cách làm:** futures USDⓈ-M 1h của chính từng coin, 01/2020 → 10/2026 (SOL từ 09/2020). Chọn tham số trên 2020–2023, kiểm tra trên 2024 → nay. Luật crypto: không có luật cuối tuần, vẫn tránh ±3 giờ quanh FOMC.

| Coin | Thiết lập | Tham số chọn | Trong mẫu 2020–23 | Ngoài mẫu 2024 → |
|---|---|---|---|---|
| BTCUSDT | Theo xu hướng khi giá hồi | SL 3.0×ATR, R:R 2.0 | 327 lệnh, +0.04R, t = 0.57 | 265 lệnh, **-0.01R**, t = -0.1 |
| BTCUSDT | Phá đỉnh/đáy 20 ngày | SL 3.0×ATR, R:R 3.0 | 141 lệnh, +0.20R, t = 1.48 | 115 lệnh, **+0.06R**, t = 0.38 |
| BTCUSDT | Phá biên phiên Á | SL 2.0×ATR, R:R 3.0 | 499 lệnh, +0.01R, t = 0.07 | 375 lệnh, **+0.08R**, t = 0.85 |
| BTCUSDT | Hướng nghiêng hằng ngày | SL 3.0×ATR, R:R 2.0 | 409 lệnh, +0.02R, t = 0.36 | 299 lệnh, **-0.00R**, t = -0.04 |
| ETHUSDT | Theo xu hướng khi giá hồi | SL 3.0×ATR, R:R 3.0 | 317 lệnh, +0.07R, t = 0.89 | 237 lệnh, **-0.12R**, t = -1.32 |
| ETHUSDT | Phá đỉnh/đáy 20 ngày | SL 3.0×ATR, R:R 3.0 | 148 lệnh, +0.26R, t = 1.97 | 105 lệnh, **+0.04R**, t = 0.28 |
| ETHUSDT | Phá biên phiên Á | SL 2.0×ATR, R:R 3.0 | 495 lệnh, +0.09R, t = 1.12 | 375 lệnh, **-0.03R**, t = -0.33 |
| ETHUSDT | Hướng nghiêng hằng ngày | SL 3.0×ATR, R:R 3.0 | 383 lệnh, +0.13R, t = 1.7 | 257 lệnh, **-0.04R**, t = -0.41 |
| BNBUSDT | Theo xu hướng khi giá hồi | SL 2.0×ATR, R:R 3.0 | 360 lệnh, +0.12R, t = 1.32 | 346 lệnh, **-0.07R**, t = -0.77 |
| BNBUSDT | Phá đỉnh/đáy 20 ngày | SL 2.0×ATR, R:R 3.0 | 162 lệnh, +0.35R, t = 2.43 | 130 lệnh, **+0.02R**, t = 0.1 |
| BNBUSDT | Phá biên phiên Á | SL 3.0×ATR, R:R 3.0 | 431 lệnh, -0.02R, t = -0.22 | 311 lệnh, **+0.06R**, t = 0.63 |
| BNBUSDT | Hướng nghiêng hằng ngày | SL 3.0×ATR, R:R 3.0 | 377 lệnh, +0.11R, t = 1.37 | 278 lệnh, **+0.06R**, t = 0.65 |
| SOLUSDT | Theo xu hướng khi giá hồi | SL 2.0×ATR, R:R 3.0 | 330 lệnh, +0.21R, t = 2.23 | 316 lệnh, **-0.11R**, t = -1.26 |
| SOLUSDT | Phá đỉnh/đáy 20 ngày | SL 2.0×ATR, R:R 3.0 | 163 lệnh, +0.32R, t = 2.29 | 133 lệnh, **-0.03R**, t = -0.23 |
| SOLUSDT | Phá biên phiên Á | SL 3.0×ATR, R:R 3.0 | 364 lệnh, +0.04R, t = 0.55 | 312 lệnh, **+0.03R**, t = 0.31 |
| SOLUSDT | Hướng nghiêng hằng ngày | SL 2.0×ATR, R:R 3.0 | 473 lệnh, +0.15R, t = 1.9 | 367 lệnh, **-0.13R**, t = -1.58 |

**Kết luận trung thực:**
- Với coin, các chiến lược theo xu hướng **có lãi trong giai đoạn 2020–2023**. Rõ nhất là phá đỉnh/đáy 20 ngày: +0,20 tới +0,35R/lệnh, t tới 2,4.
- Nhưng **lợi thế gần như biến mất từ 2024**: đa số kết quả ngoài mẫu quanh 0, một số âm (SOL −0,11 tới −0,13R).
- Không thiết lập nào có kết quả ngoài mẫu đạt ý nghĩa thống kê.
- Thiết lập nào lỗ ngay trong mẫu thì tắt sẵn (BNB: phá biên phiên Á).
