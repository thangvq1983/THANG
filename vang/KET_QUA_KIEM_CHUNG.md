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
