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

### Trang chính: KẾT LUẬN TỔNG HỢP (từ bản 1.18)

Từ bản 1.18, phần mềm **không còn tách thành nhiều mục**. Bấm **Quét ngay** sẽ chạy cùng lúc cả 3 bộ phân tích
(Bộ quét chính · 6 tiêu chí · Long/Short) và trang chính đưa ra **một kết luận cuối cùng cho mỗi coin**:

| Mức | Ý nghĩa | Làm gì |
|---|---|---|
| **MẠNH** | 3/3 bộ cùng hướng, không bộ nào ngược | Ưu tiên kiểm tra biểu đồ, có sẵn phiếu lệnh |
| **KHÁ** | 2/3 bộ cùng hướng, không bộ nào ngược | Kiểm tra kỹ hơn |
| **THEO DÕI** | Chỉ 1 bộ ủng hộ, hoặc bị **rủi ro chung** (BTC chặn hướng altcoin, sắp có tin vĩ mô, biến động cực đoan, cờ đỏ) | Chưa vào |
| **MÂU THUẪN** | Các bộ cho tín hiệu trái chiều | Đứng ngoài |
| **ĐỨNG NGOÀI** | Không bộ nào bỏ phiếu | Đứng ngoài |

- **Thẻ kết luận** (MẠNH / KHÁ): phiếu của từng bộ (▲ LONG / ▼ SHORT / – không bỏ phiếu), **điểm tổng hợp** −100…+100
  (chỉ để xếp hạng, không phải xác suất), vùng vào, cắt lỗ, mục tiêu, lý do chính, nút **Sao chép phiếu lệnh**.
- **Bảng toàn bộ coin**: lọc theo mức / Long / Short, tìm coin, sắp xếp theo cột; bấm một dòng để mở **ngăn chi tiết**
  (kết luận + phương án lệnh đầy đủ + chi tiết riêng của từng bộ: 5 module Long/Short, 6 tiêu chí ✓/✗, nhãn và lý do của bộ quét chính).
- **Phương án lệnh** lấy từ bộ có phiếu cùng hướng, ưu tiên Long/Short → 6 tiêu chí → Bộ quét chính.
- **Thông báo** (Windows, Telegram, Google Calendar, bảng tín hiệu nổi) chỉ gửi khi một coin **mới** đạt **MẠNH hoặc KHÁ**.
- Các trang riêng của từng bộ vẫn còn trong nút **⚙ Thêm** (cùng Kiểm chứng, Cấu hình, Thông báo, Bảng tín hiệu,
  Khởi động cùng Windows, Lịch mở khóa, Thư mục kết quả, giao diện sáng/tối, Thoát).
- **Trung thực:** từng bộ đã được kiểm chứng riêng (6 tiêu chí ≈ hòa vốn; Long/Short +0.25R/lệnh ngoài mẫu, khoảng tin
  cậy còn chạm 0); **kết luận gộp chưa được backtest**. Hãy coi MẠNH/KHÁ là danh sách ưu tiên để tự kiểm tra, không phải lệnh.

### Màn hình giao dịch coin nóng (trang chính từ bản 1.25.0)

Mở phần mềm là vào màn hình kiểu sàn giao dịch (nền tối, có nút Sáng/Tối):
- **Trái**: 3 danh sách – **Sắp nóng** (coin đi ngang/tăng nhẹ có điểm “sắp biến động mạnh” cao), **Đang nóng** (tăng ≥30%/24h, giá còn gần đỉnh), **Đã nóng** (tăng nóng trong 72h qua, giá đã rời đỉnh, có đánh dấu “gãy cấu trúc”) – và **Tất cả** coin. Ô tìm kiếm.
- **Giữa**: biểu đồ nến 5m / 15m / 1h / 4h / 1D, khối lượng, EMA20, EMA50, đỉnh 24h, đường cắt lỗ / chốt lời; cập nhật mỗi 5 giây.
- **Phải**: xác suất lịch sử (tăng ≥30% / giảm ≥20% trong 24h với coin sắp nóng; giảm sau 72h / còn tăng thêm với coin đang và đã nóng), kịch bản LONG và SHORT (vào, cắt lỗ, chốt lời 1,5R/2R/3R, giá trị lệnh theo 1% vốn, đòn bẩy tối đa) và kết quả kiểm chứng của chính kịch bản đó.
- Trang tổng hợp cũ vẫn ở `/tong-hop`. Dữ liệu: nến 1h của ~520 coin (lần đầu ~2–3 phút, sau đó mỗi giờ chỉ tải nến mới), giá và funding mỗi phút.

**Trung thực về “sắp nóng”** (`coin_nong/du_bao.py`, mã nghiên cứu trong `coin_nong/nghien_cuu_sap_nong/`): mô hình học trên 6 triệu thời điểm của mọi coin 2024-01..2025-06, kiểm tra trên 2025-07..2026-11.
Nó xếp hạng **biến động** tốt: nhóm 0,1% điểm cao nhất có 13% số lần tăng ≥30% trong 24h (bình thường 0,6%), **nhưng 23% số lần giảm ≥20%**.
Long theo danh sách (vào ngay hoặc chờ phá đỉnh 24h, cắt lỗ 2 ATR) **lỗ −0,04 đến −0,13R/lệnh** ở cả hai giai đoạn. Đây là danh sách theo dõi, không phải tín hiệu mua.
**Đoán hướng** (bản 1.25.1, `coin_nong/nghien_cuu_sap_nong/HUONG.md`): đã thử 28 chỉ báo – giá, khối lượng, lực mua chủ động, OI, tỷ lệ long/short top trader và toàn thị trường, funding – trên 238 nghìn lần “sắp biến động”. Mô hình tốt nhất đoán đúng hướng ~50% ngoài mẫu (như tung đồng xu); long/short theo nó đều lỗ. Phần mềm không đưa tín hiệu hướng.

### OI & lực mua bán (từ bản 1.27.0 – `coin_nong/luc_mua_ban.py`)

Màn hình giao dịch hiện OI và lực mua bán cho từng coin. Dữ liệu là bản ghi 5 phút từ API công khai của Binance:
- **OI**: giá trị USDT, thay đổi 4h và 24h, tỷ lệ OI so với khối lượng 24h.
- **Mua/bán chủ động** (taker) trong 1h và 4h.
- **Tỷ lệ long/short**: của top trader và của toàn bộ tài khoản, kèm thay đổi 24h.

Danh sách Đang nóng và Đã nóng có thêm dòng OI 24h, mua/bán chủ động và tỷ lệ long/short. Biểu đồ có đường **OI** (30 ngày gần nhất).
Với coin đang nóng, mỗi chỉ số được so với **4.321 lần tăng nóng 2024–2026** (`coin_nong/nghien_cuu_oi/README.md`): nhóm tương tự sau 72h giá thấp hơn bao nhiêu % số lần, và còn tăng thêm ≥20% bao nhiêu %.
**Kết quả kiểm chứng:** OI tăng mạnh và đám đông nghiêng long đi cùng khả năng giá thấp hơn sau 72h cao hơn một chút, từ khoảng 60–65% lên 71–73%. Nhưng short theo các chỉ số này **vẫn không có lãi ổn định sau phí**. Đây là thông tin để hiểu lực mua bán, không phải tín hiệu.

### Tin niêm yết / hủy niêm yết Binance (từ bản 1.26.0 – `coin_nong/tin_tuc.py`, tab **Tin sàn**)

Phần mềm đọc trang thông báo công khai của Binance mỗi phút (mục niêm yết và hủy niêm yết, không cần API key) và chỉ giữ tin về coin có hợp đồng vĩnh cửu.
Kiểm chứng (`coin_nong/nghien_cuu_tin/README.md`) dùng 66 coin trong 24 tin hủy niêm yết spot, 2024-01 đến 2026-11. Dữ liệu là nến 1 phút thật; kết quả đã trừ phí 0,3% và funding thật, cắt lỗ xét theo từng phút:
- Khi có tin **“Binance Will Delist …”**, giá sập ngay (trung vị −11,7% sau 1 phút) và **thường giảm tiếp**.
  **SHORT vào 30–120 phút sau tin, giữ 8 giờ, cắt lỗ +15%**: vào sau 60 phút được trung bình +4,1%/lệnh ở giai đoạn 2024-01..2025-06 và +6,2%/lệnh ở giai đoạn 2025-07..2026-11.
  Khoảng 1/10 lệnh chạm cắt lỗ. **Mẫu nhỏ**: đây là lợi thế trong quá khứ, chưa chắc lặp lại.
- Vào trong 5 phút đầu thì không có lợi thế, vì giá hay hồi kỹ thuật.
- Tin tốt (niêm yết spot, Earn, HODLer, Launchpool) làm giá nhảy ngay, nhưng long hay short sau đó đều không có lợi thế chắc chắn, nên phần mềm chỉ hiển thị để bạn biết.
  Tin hủy hợp đồng futures chỉ là cảnh báo đóng vị thế.
- Phần mềm báo 2 lần cho mỗi tin hủy niêm yết spot, qua Windows, Telegram và Google Calendar: lần đầu khi phát hiện tin (CHỜ), lần sau khi tới cửa sổ vào lệnh (CÓ THỂ SHORT).
  Tắt bằng `app.tin_niem_yet: false` trong `quet6/config.yaml`.

### Coin tăng nóng (từ bản 1.24.0 – thư mục `coin_nong/`, trang `/coin-nong`)

Kiểm chứng **4.325 lần tăng nóng** (tăng ≥ 30%/24h) của 650 coin Binance Futures 2024–2026, **gồm cả coin đã hủy niêm yết**, có tính phí, trượt giá và funding thật:
- Sau khi tăng nóng, khoảng 2/3 số lần giá thấp hơn sau 72h (trung vị −8,8%), **nhưng 42% số lần còn tăng thêm ≥ 20% và 16% còn tăng thêm ≥ 50%** trong 72h.
- **Không cách short hay long coin nóng nào có lãi ổn định** ở cả hai giai đoạn kiểm chứng – kể cả “short khi cạn đà” mà phần mềm dùng trước đây. Vì thế phần mềm bỏ nhãn “ĐỦ ĐIỀU KIỆN” cho coin nóng.
- Hai luật **KHÔNG SHORT** đứng vững: funding ≥ 0,05%/kỳ, volume 24h < 20 triệu USDT.
- Trang 🔥 Coin tăng nóng cho mỗi coin đang nóng: xác suất lịch sử của nhóm tương tự, xác suất chạm cắt lỗ, khối lượng tối đa theo rủi ro 1% vốn. Chi tiết: `coin_nong/KET_QUA_NGHIEN_CUU.md`.

### Tóm tắt tính năng (phiên bản 1.25.0)

| Nhóm | Nội dung |
|---|---|
| **🧠 Chuyên gia thường trực** | Khung đầu trang chính (và tab đầu tiên của app điện thoại APK 1.3.0): mỗi 5 phút đọc Vàng, BTC, ETH, BNB, SOL như một trader – theo xu hướng lớn, chỉ vào khi nhịp hồi thất bại; quyết định LONG/SHORT có điều kiện (CÓ THỂ VÀO / CHỜ KÍCH HOẠT / CHỜ NHỊP HỒI / ĐỨNG NGOÀI), vào – cắt lỗ – chốt lời – khối lượng, chọn **một** lệnh ưu tiên, độ tin cậy theo kiểm chứng 2020–2026, thông báo khi chuyển sang CÓ THỂ VÀO |
| **Vàng + BTC/ETH/BNB/SOL** | Nút **Au Vàng & coin lớn** trên trang chính mở bảng điều khiển riêng cho từng tài sản (`vang/`, thanh chọn Vàng · BTC · ETH · BNB · SOL): **luôn có kết luận LONG/SHORT + SL/TP** (vào ngay và lệnh chờ, điểm sai, độ tin cậy), phiếu lệnh (khối lượng XAU, đòn bẩy, ký quỹ, thanh lý), biểu đồ, 3 thiết lập đã kiểm chứng, luật thời gian riêng của vàng (không giữ lệnh qua cuối tuần, tránh FOMC/NFP/CPI), vĩ mô từ FRED (lãi suất thực, USD), vị thế trên Binance, nhật ký chạy thử trên giấy. Kết quả nghiên cứu: [vang/KET_QUA_KIEM_CHUNG.md](vang/KET_QUA_KIEM_CHUNG.md) |
| **Dữ liệu thị trường** | Từ 1.19, app tự chạy nền **bộ thu thập dữ liệu** (`collector/`): quét nhanh mọi cặp mỗi 5 phút; mỗi 15 phút lấy chi tiết (nến 15m/1h/4h/1d, OI, funding, long/short, taker, sổ lệnh) cho top 30, BTC/ETH và các coin đang có kết luận; nghe thanh lý liên tục. Ngăn chi tiết mỗi coin có mục **Dữ liệu thị trường**; đầu trang có Fear & Greed, BTC.D, tổng vốn hóa. Tắt bằng `app.thu_thap_du_lieu: false` |
| **Kết luận tổng hợp** | Trang chính gộp 3 bộ thành **một kết luận** cho mỗi coin (MẠNH / KHÁ / THEO DÕI / MÂU THUẪN / ĐỨNG NGOÀI), thẻ kết luận + phiếu lệnh, bảng toàn bộ coin, ngăn chi tiết từng bộ, giao diện sáng/tối, dùng được trên điện thoại |
| Quét | 2 danh sách (SUY YẾU → short, SẮP TĂNG → long), tự quét mỗi 5 phút, chạy cùng Windows, bảng tín hiệu tự ẩn ở mép trái màn hình, tự hiện khi có tín hiệu |
| Dữ liệu | Funding, OI, long/short, taker, nến 15m/1h/4h/1d, sổ lệnh, lệnh khớp, OKX/Bybit, spot, thanh lý, tin niêm yết, Upbit, lịch mở khóa, BTC, Fear & Greed |
| Phân tích | Chấm điểm bộ quét · đa khung (EMA, MACD, RSI, Stoch RSI, Bollinger, ADX, OBV) · Wyckoff · 30+ mô hình nến · sổ lệnh & dòng tiền lớn |
| Kết luận | Điểm tổng hợp có **bảng điểm minh bạch** (giá trị gốc, điểm thuận hướng, trọng số, đóng góp) · nhãn MẠNH / CÂN NHẮC / CHỜ / KHÔNG · **Hướng kỹ thuật** LONG/SHORT |
| Báo tín hiệu | **Tín hiệu đã xác nhận** (đủ mọi điều kiện) → thông báo Windows (bấm vào mở đúng coin), âm thanh, thông báo trên trang, Google Calendar, Telegram · kế hoạch vào lệnh (vùng vào, SL, TP1, TP2, R:R). **Phần mềm không đặt lệnh** – bạn tự vào lệnh trên Binance |
| **Long/Short** | Nút **Long/Short**: bộ quyết định Long / Short / Đứng ngoài theo tài liệu kiến trúc – 5 module độc lập (Bối cảnh BTC, Wyckoff, Phái sinh, Order flow, Coin tăng nóng), phủ quyết, thiết lập → nến kích hoạt, hạng A/B/C, hiệu chuẩn xác suất bằng kho tín hiệu quá khứ, phản biện, quản lý rủi ro, chạy thử trên giấy, tự giám sát, biểu đồ Wyckoff/OI/funding/CVD/cụm thanh lý (mục 13) |
| Quét 6 tiêu chí | Nút **6 tiêu chí**: công cụ riêng (`quet6/`) chấm LONG/SHORT theo 6 tiêu chí (xu hướng 1d/4h, hỗ trợ/kháng cự, OI, funding, phá cấu trúc/phân kỳ 1h, R:R ≥ 2), tính khối lượng lệnh theo % rủi ro, cảnh báo short coin tăng nóng, lưu CSV + HTML. Chạy được riêng: `python quet6\main.py` |
| Kiểm chứng | Lợi nhuận sau 4h/12h/24h, tỉ lệ đúng theo **nhóm điểm** và theo **nhãn kết luận**, mô phỏng kế hoạch (khớp, TP, SL, R) |

Lịch sử: 1.4 đa khung + Wyckoff · 1.5 mô hình nến · 1.6 sổ lệnh & dòng tiền lớn · 1.7 giao diện mới (bảng điểm kết
luận, chi tiết chia 5 mục, phần "Phương pháp"), kiểm chứng theo nhãn kết luận, sửa lỗi · 1.8 bot viết lại: LONG + SHORT,
TP1/TP2, hòa vốn, SL bám giá, lọc BTC/trượt giá, giao dịch trực tiếp trên ứng dụng · 1.9 bản Android (Termux),
sửa cấu hình ngay trên trang · **1.10 bỏ toàn bộ phần đặt lệnh (bot, lệnh tay, khoá API Binance); thêm báo tín hiệu
đã xác nhận trên máy tính** · 1.11 khởi động cùng Windows, bảng tín hiệu, tự quét mỗi 5 phút · 1.12 bảng tín hiệu tự ẩn ở mép trái, tự hiện khi có tín hiệu · 1.13 tín hiệu thành sự kiện trên Google Calendar · 1.14 sửa lỗi: không còn báo LONG khi kỹ thuật/dòng tiền đang nghiêng giảm (và ngược lại) · 1.15 thêm công cụ **quét 6 tiêu chí** (mục 10) · 1.15.1 kiểm tra toàn bộ, sửa 17 lỗi (xem mục 11) · 1.15.2 nhãn "ngay" đổi thành **"giá trong vùng"** (xám kèm "R:R thấp" khi lời ít hơn rủi ro) · **1.16 kiểm chứng 6 tháng bộ 6 tiêu chí; kế hoạch lệnh mới (SL rộng 1.5 lần, 50% ở 1R + hoà vốn, 50% ở 2R – thắng ~50%), trạng thái CÓ THỂ VÀO / BỎ QUA và phiếu lệnh (đòn bẩy, ký quỹ, các bước đặt lệnh)** · **1.17 bộ quyết định Long/Short theo tài liệu kiến trúc 7 tầng (mục 13)** · 1.17.1 kiểm tra toàn bộ, sửa 4 lỗi của bộ Long/Short (Wyckoff thất bại vẫn có điểm, tín hiệu lặp khi chạy trực tiếp, chạy thử trên giấy, phản biện phạt hai lần), chạy lại backtest · **1.23 Chuyên gia thường trực trên máy tính và điện thoại (APK 1.3.0), kiểm chứng riêng, so khớp Java–Python 100%** · **1.22 bản chính thức sau kiểm tra tổng thể (chuyên gia tin học + tài chính): sửa 11 lỗi tài chính (phiếu neo giá tín hiệu, giá thanh lý chính xác, khối lượng trừ phí, funding, giờ vàng...) và 11 lỗi phần mềm – xem vang/KET_QUA_KIEM_CHUNG.md mục 6** · **1.21 kết luận LONG/SHORT luôn có sẵn kèm SL/TP (2 phương án, điểm sai, độ tin cậy); thêm BTC, ETH, BNB, SOL với kiểm chứng riêng từng coin** · **1.20 bảng điều khiển giao dịch VÀNG XAUUSDT (trang /vang): nghiên cứu + kiểm chứng 3 thiết lập, luật cuối tuần/tin vĩ mô, vĩ mô FRED, nhật ký trên giấy** · **1.19 bộ thu thập dữ liệu thị trường chạy nền trong app (OI, funding, long/short, CVD, sổ lệnh, thanh lý, F&G, BTC.D), hiện trong ngăn chi tiết** · **1.18 gom cả 3 bộ thành một KẾT LUẬN CUỐI CÙNG trên trang chính, giao diện mới (một trang, thẻ kết luận, bảng lọc/sắp xếp, ngăn chi tiết, menu ⚙ Thêm), thông báo theo kết luận gộp MẠNH/KHÁ**.

### Module thu thập dữ liệu thị trường (thư mục `collector/`)

Từ 1.19, app tự chạy module này ở nền khi mở phần mềm. Nó cũng chạy riêng được: bấm đúp `thu_thap_lien_tuc.bat` hoặc `thu_thap_mot_coin.bat`. Module chỉ dùng endpoint công khai. Nó thu thập dữ liệu cho tất cả cặp USDT perpetual (danh sách coin, ticker, premiumIndex), và với top 30 + danh sách theo dõi + BTC/ETH thì lấy thêm nến 15m/1h/4h/1d, OI, tỷ lệ long/short, taker, sổ lệnh, funding và thanh lý. Mọi thứ được ghi vào SQLite và xuất thành snapshot JSON cho mỗi coin.

Lệnh chạy:
- `python collect.py loop`
- `python collect.py --symbol SOLUSDT`

Chi tiết xem [collector/README.md](collector/README.md).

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
trình duyệt của máy. Mọi tính năng đều có: quét, phân tích, kiểm chứng và báo tín hiệu.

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

**Cập nhật bản mới:** chạy lại lệnh ở bước 2. Cấu hình, Telegram và lịch sử được giữ nguyên.

**Cấu hình và thông báo trên điện thoại** (cũng dùng được trên máy tính):
- Nút **Cấu hình** mở trang sửa `config.yaml`; phần mềm kiểm tra lỗi cú pháp trước khi lưu.
- Nút **Thông báo** mở trang điền Telegram. Token chỉ lưu trong `.env` trên máy và **không bao giờ hiện lại**.
- Báo tín hiệu trên điện thoại: cài thêm ứng dụng **Termux:API** (F-Droid) và gõ `pkg install termux-api` trong
  Termux; khi có tín hiệu, điện thoại hiện thông báo kèm âm thanh và rung. Hoặc dùng Telegram.
- Trang chỉ mở được trên chính điện thoại đó (`127.0.0.1`); máy khác trong mạng không truy cập được.

## 2. Sử dụng

Mở phần mềm sẽ mở một trang trong trình duyệt tại địa chỉ `http://127.0.0.1:8686`. Chỉ máy của bạn
truy cập được địa chỉ này. Phần mềm tự quét ngay, sau đó **tự quét lại mỗi 5 phút**.

**Các nút trên thanh trên cùng:**

| Nút | Việc làm |
|---|---|
| **Quét ngay** | Chạy cùng lúc cả 3 bộ (Bộ quét chính, 6 tiêu chí, Long/Short) rồi gộp thành kết luận cuối cùng. Mất khoảng 1–3 phút. |
| **Tự động: BẬT/TẮT** | Bật hoặc tắt tự quét theo chu kỳ. Khi có coin **mới** đạt ngưỡng, góc màn hình hiện thông báo kèm tiếng "ting". Hãy cho phép trình duyệt hiện thông báo. |
| **⚙ Thêm** | Menu chứa các nút bên dưới và trang riêng của từng bộ (Bộ quét chính, Long/Short, 6 tiêu chí). |
| **Kiểm chứng** | Xem các gợi ý trước đây đúng hay sai: giá sau 4h/12h/24h, kế hoạch chạm TP hay SL. |
| **Cấu hình** | Mở trang sửa `config.yaml` (kiểm tra lỗi cú pháp trước khi lưu). |
| **Thông báo** | Điền Telegram và **thử thông báo** (thông báo Windows + Telegram). |
| **Lịch mở khóa** | Mở `lich_mo_khoa.csv` để điền lịch mở khóa token. |
| **Thư mục kết quả** | Mở thư mục chứa báo cáo HTML/CSV và lịch sử. |
| **Thoát** | Tắt phần mềm. Đóng tab trình duyệt **không** tắt phần mềm. |

**Khung "✔ Tín hiệu đã xác nhận"** (đầu trang): các coin đủ mọi điều kiện ở lượt quét này, mỗi coin có vùng vào,
SL, TP1, TP2, R:R, nút **Xem chi tiết** và **Mở trên Binance**. Khi có tín hiệu **mới**, phần mềm báo ngay (mục 8).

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
python scanner.py --watch            :: quét lặp lại mỗi 5 phút trong cửa sổ lệnh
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
- Nếu **hướng kỹ thuật nghiêng về phía ngược lại** (từ ±15, ví dụ danh sách sắp tăng nhưng hướng "Nghiêng SHORT"),
  nhãn bị hạ xuống tối đa **CHỜ XÁC NHẬN** – không được báo là tín hiệu đã xác nhận. (Trước bản 1.14 chỉ hạ khi
  nghiêng mạnh từ ±40, nên có thể ra "CÂN NHẮC LONG" trong khi xu hướng đang giảm.)
- Nếu **dòng tiền nghiêng mạnh ngược chiều** (ví dụ SHORT MẠNH nhưng "Dòng tiền nghiêng mạnh MUA"), nhãn MẠNH bị hạ
  xuống **CÂN NHẮC**.
- **Nhãn:**
  - **SHORT MẠNH / LONG MẠNH**: điểm ≥ 70 và ≥ 2 khung đồng thuận;
  - **CÂN NHẮC**: điểm ≥ 55;
  - **CHỜ XÁC NHẬN**: điểm ≥ 40;
  - **KHÔNG SHORT / KHÔNG LONG**: điểm thấp hơn, hoặc có cờ đỏ.
- **Điểm tổng hợp thay cho điểm cũ** ở phần Gợi ý, cảnh báo, báo tín hiệu (chỉ báo khi kết luận thuộc
  `bao_tin_hieu.yeu_cau_ket_luan`, mặc định MẠNH hoặc CÂN NHẮC) và phần **Kiểm chứng**. Nhờ đó bạn đo được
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

## 8. Báo tín hiệu đã xác nhận (mục `bao_tin_hieu:` trong config)

**Phần mềm không đặt lệnh.** Nó chỉ báo cho bạn khi một coin **đủ mọi điều kiện**. Bạn tự kiểm tra lại trên
Binance và tự vào lệnh.

> **Từ bản 1.18:** thông báo dựa trên **kết luận tổng hợp** – chỉ báo khi một coin mới đạt **MẠNH** (3/3 bộ) hoặc
> **KHÁ** (2/3 bộ) cùng hướng và không bị rủi ro chung. Các điều kiện "đã xác nhận" bên dưới của bộ quét chính vẫn được
> tính: coin đã xác nhận có phiếu mạnh hơn trong kết luận gộp. Các kênh báo (8.2) và thời gian nhắc lại giữ nguyên.

### 8.1 Khi nào một coin "đã xác nhận"

Phải đạt **tất cả**:

| Điều kiện | Tham số (mặc định) |
|---|---|
| Điểm tổng hợp đủ cao | `nguong_diem: 65` |
| Kết luận phân tích là MẠNH hoặc CÂN NHẮC | `yeu_cau_ket_luan`, `yeu_cau_ket_luan_long` |
| Không có cờ đỏ / cờ cảnh báo (cờ chỉ mang tính thông tin như "Upbit lưu ý" không chặn) | – |
| Giá **đang nằm trong vùng vào lệnh** của kế hoạch | `chi_trong_vung: true` |
| R:R của kế hoạch đạt mức tối thiểu (`plan.min_rr`) | `can_rr_tot: true` |
| Nến 1h **đã đóng** dưới đáy gần nhất (SHORT) / trên đỉnh gần nhất (LONG) | `cho_xac_nhan_nen_1h: true` |
| Không ngược chiều BTC khi BTC biến động mạnh | `loc_btc: true` |
| **Mọi lớp phân tích cùng chiều**: hướng kỹ thuật nghiêng đúng chiều (≥ 15 cho LONG, ≤ −15 cho SHORT), đồng thuận đa khung không ngược chiều, khung 4 giờ không ngược chiều, dòng tiền không nghiêng ngược | `yeu_cau_cung_huong: true` |
| Chiều được báo | `huong: [short, long]` |

Bấm vào một coin trong bảng: mục **1 · Kết luận** ghi rõ **✔ ĐÃ XÁC NHẬN** hoặc **"Chưa xác nhận: lý do"**
(ví dụ "giá chưa vào vùng vào lệnh", "nến 1h chưa đóng dưới đáy gần nhất"). Cột Kết luận có dấu **✔** cho coin đã
xác nhận.

### 8.2 Bạn được báo bằng cách nào

Khi một tín hiệu **mới** xuất hiện (mỗi coin + chiều chỉ báo lại sau `nhac_lai_sau_gio: 4` giờ, kể cả khi tắt/mở
lại phần mềm):
- **Thông báo Windows** (góc phải màn hình, kèm chuông). Thông báo hiện cả khi trình duyệt đóng và **ở lại cho tới khi
  bạn bấm**. Bấm **Mở xem chi tiết** sẽ mở đúng coin đó trên trang. Tắt bằng `thong_bao_he_thong: false`.
- **Âm thanh** trên máy tính (`am_thanh: true`).
- **Trên trang**: hộp thông báo ở góc màn hình, 3 tiếng bíp, thông báo của trình duyệt (cho phép khi trình duyệt hỏi).
- **Google Calendar** (không bắt buộc): mỗi tín hiệu thành **một sự kiện 30 phút** trên lịch chính của bạn. SHORT màu
  đỏ, LONG màu xanh, có nhắc ngay. Nội dung gồm vùng vào, SL, TP1/TP2, R:R và link Binance. Sự kiện hiện trên điện
  thoại và máy tính như lịch hẹn. Cách kết nối ở mục 8.2c.
- **Telegram** (không bắt buộc): bấm nút **Thông báo** → điền token và chat ID → **Thử thông báo**.
- **Android**: thông báo hệ thống kèm rung nếu đã cài Termux:API (mục 1b).

Nội dung báo gồm: chiều (SHORT/LONG), coin, điểm, kết luận, hướng kỹ thuật, vùng vào, SL (%), TP1, TP2, R:R.

**Để được báo liên tục, giữ phần mềm chạy và bật "Tự động"** (mặc định quét mỗi 5 phút, `watch.interval_min`;
mỗi lượt quét mất khoảng 1–2 phút).

### 8.2b Bảng tín hiệu trên màn hình và khởi động cùng Windows

- **Bảng tín hiệu**: cửa sổ nhỏ liệt kê các coin đã xác nhận (chiều, điểm, kết luận, vùng vào, SL, TP1/TP2, R:R, giờ
  báo), tự cập nhật mỗi 10 giây, ghim trên các cửa sổ khác.
  - **Tự ẩn ở mép TRÁI màn hình**: bình thường bảng nằm khuất, chỉ chừa một **dải màu mỏng** ở mép trái. Dải màu
    **xanh** = đang có tín hiệu, **xám** = không có, **nhấp nháy cam** = vừa có tín hiệu mới.
  - **Có tín hiệu đã xác nhận mới**: bảng **tự trượt ra**, kêu 3 tiếng, coin mới nhấp nháy, rồi **tự ẩn lại sau 90
    giây** (`app.hien_tin_hieu_giay`). Chuột đang nằm trong bảng thì bảng chưa ẩn.
  - **Muốn xem lúc khác**: đưa chuột chạm **mép trái màn hình** (ngang chỗ dải màu), bảng trượt ra; rời chuột thì ẩn.
  - Bấm một coin để mở trang đầy đủ đúng coin đó. Nút **Trang chính** mở trang kết quả. Nút **Bảng tín hiệu** trên
    trang chính cho bảng trượt ra (hoặc mở lại nếu đã đóng). Lỡ đóng bảng thì có tín hiệu mới nó tự mở lại.
  - Bảng mở bằng Edge (có sẵn trên Windows 10/11) hoặc Chrome ở chế độ ứng dụng.
  - Không muốn tự ẩn (để bảng cố định ở góc phải): `app: tu_an_ben_trai: false`. Tắt hẳn bảng: `app: bang_tin_hieu: false`.
- **Khởi động cùng Windows**: bộ cài **bật sẵn**. Mỗi khi đăng nhập Windows, phần mềm tự chạy nền (không mở trang
  chính), tự quét mỗi 5 phút và hiện bảng tín hiệu.
  - Bật/tắt bằng nút **Khởi động cùng Windows: BẬT/TẮT** trên trang chính.
  - Hoặc: Task Manager → Startup apps → Binance Futures Scanner.
  - Lượt quét lỗi (vd vừa bật máy, mạng chưa sẵn sàng) thì tự thử lại sau 1 phút.
Bấm **Thông báo → Thử thông báo** để kiểm tra máy đã hiện thông báo và nhận Telegram chưa.

Nếu không thấy thông báo Windows: vào Settings → System → **Notifications**, bật thông báo cho **Windows
PowerShell**, và tắt **Do not disturb / Focus**.

### 8.2c Kết nối Google Calendar (làm một lần, khoảng 3 phút)

Không cần tạo dự án Google Cloud. Phần mềm gửi tín hiệu tới một **Google Apps Script** chạy trên chính tài khoản Google
của bạn, script tạo sự kiện trên lịch.

1. Trên phần mềm bấm **Thông báo** → mục **📅 Google Calendar** → **Lấy script** → **Chép script**. Script có sẵn một
   **mã bí mật** do phần mềm tạo; mã này chỉ lưu trong `.env` trên máy bạn.
2. Mở **https://script.google.com** → **Dự án mới**, đăng nhập đúng tài khoản Google có lịch muốn dùng. Xoá nội dung
   có sẵn, dán script, bấm 💾 **Lưu**.
3. Bấm **Deploy → New deployment** → ⚙ chọn **Web app**:
   - *Execute as*: **Me**;
   - *Who has access*: **Anyone**;
   - bấm **Deploy**.

   Lần đầu Google hỏi quyền: **Authorize access** → chọn tài khoản → **Advanced → Go to … (unsafe)** → **Allow**.
   Đây là script của chính bạn và chỉ dùng để tạo sự kiện lịch.
4. Chép **Web app URL** (dạng `https://script.google.com/macros/s/…/exec`), dán vào ô trên phần mềm → **Lưu & thử tạo
   sự kiện**. Mở Google Calendar sẽ thấy sự kiện "[THỬ] Binance Scanner…"; sự kiện này xoá được.

Lưu ý:
- Script chỉ tạo sự kiện khi đúng mã bí mật. Phần mềm chỉ gửi mã tới địa chỉ `script.google.com`.
- Muốn ngắt kết nối: tick **ngắt kết nối Google Calendar** trên trang Thông báo; hoặc xoá dự án Apps Script.
- Muốn tắt mà vẫn giữ kết nối: `bao_tin_hieu: google_calendar: false`.
- Sự kiện bắt đầu 2 phút sau lúc báo và nhắc trước 1 phút, nên Google Calendar hiện thông báo gần như ngay.
- Muốn nhận thông báo trên điện thoại: cài ứng dụng **Google Calendar** và bật thông báo của ứng dụng.

### 8.3 Trước khi vào lệnh

- Mở coin trên Binance, kiểm tra giá vẫn nằm trong vùng vào lệnh.
- Đặt **SL ngay khi vào lệnh**. TP1/TP2 trong kế hoạch là gợi ý.
- Tự quyết định khối lượng và đòn bẩy theo mức rủi ro bạn chấp nhận.
- Xem trang **Kiểm chứng**, bảng **"Theo nhãn kết luận"**, dòng **"✔ ĐÃ XÁC NHẬN (đã báo)"**. Dòng này cho biết tỉ
  lệ đúng thực tế của các tín hiệu đã báo, sau 4h/12h/24h, và kết quả mô phỏng theo kế hoạch.

### 8.4 Kiểm thử

```bat
python -m unittest discover -s tests -v
```

Bộ test có 138 test (gồm 41 test của công cụ quét 6 tiêu chí):
- chấm điểm, đa khung, Wyckoff, mô hình nến, sổ lệnh & dòng tiền;
- điều kiện xác nhận tín hiệu (mỗi điều kiện chặn riêng, LONG và SHORT, lọc BTC);
- chống báo trùng (kể cả sau khi tắt/mở lại);
- nội dung thông báo Windows được mã hoá an toàn;
- trang điền Telegram không bao giờ hiện lại token.

> Từ bản 1.10, phần mềm **không còn đặt lệnh** và **không cần khoá API Binance**. Nếu trước đây bạn đã tạo khoá
> API cho phần mềm, hãy **xoá khoá đó** trong Binance → API Management, và xoá các dòng `BINANCE_...` trong file
> `.env`. Mục `bot:` cũ trong `config.yaml` (nếu có) không còn tác dụng, có thể xoá.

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
| `signals.py` | Tín hiệu đã xác nhận: điều kiện, chống báo trùng, thông báo Windows / Android / Telegram |
| `notifier.py` | Đọc `.env` và gửi Telegram |
| `desktop.py` | Bảng tín hiệu tự ẩn ở mép trái (ghim trên cùng), khởi động cùng Windows |
| `google/lich_tin_hieu.gs` | Google Apps Script tạo sự kiện lịch cho mỗi tín hiệu |
| `longshort/` | Bộ quyết định Long/Short theo tài liệu kiến trúc: `config.yaml`, `data.py`, `features.py`, `modules/` (5 module), `decision.py`, `risk.py`, `store.py`, `calibrate.py`, `engine.py`, `ui.py`, `backtest.py`, `tests/` (xem `longshort/README.md`) |
| `quet6/` | Công cụ quét 6 tiêu chí: `config.yaml`, `data.py`, `indicators.py`, `scoring.py`, `report.py`, `main.py`, `tests/` (xem `quet6/README.md`) |
| `tests/` | Bộ test (`python -m unittest discover -s tests -v`) |
| `report.py` | Bảng màn hình, HTML, CSV |
| `storage.py` | Lưu SQLite |
| `app.py` | Ứng dụng: máy chủ nội bộ + bảng điều khiển trong trình duyệt |
| `report_html.py` | Giao diện trang kết quả và trang kiểm chứng |
| `android/` | Script cài / mở / tắt trên Android (Termux); gói dựng bằng `bash dong_goi/build_android.sh` |
| `dong_goi/apk/` | Ứng dụng Android độc lập "Binance 6 tiêu chí" (Java + WebView): `build_apk.sh`, mã nguồn, kiểm thử so khớp với bản Python (mục 12) |
| `dong_goi/` | Script dựng bộ cài: `bash dong_goi/build.sh` (Linux/WSL, cần `nsis`, `zip`, Pillow) tạo `dong_goi/dist/BinanceScanner_Setup_*.exe` và bản portable |

## 10. Quét LONG/SHORT 6 tiêu chí (thư mục `quet6/`)

Công cụ quét thứ hai, độc lập với bộ chấm điểm chính.
- **Chỉ dùng API công khai, không cần API key, không đặt lệnh.**
- Mỗi coin được chấm riêng cho LONG và SHORT, mỗi tiêu chí 1 điểm, tối đa 6:
  1. thuận xu hướng 1d/4h (giá so với EMA50/200);
  2. giá trong 1 ATR(4h) quanh kháng cự (short) / hỗ trợ (long);
  3. OI xác nhận (short: giá↑ OI↓ hoặc giá↓ OI↑; long: ngược lại);
  4. funding (short > +0.05%/8h, long < −0.05%/8h);
  5. phá cấu trúc hoặc phân kỳ RSI 1h;
  6. R:R ≥ 1:2 với SL sau swing gần nhất + 0.5 ATR.

**Cách dùng:**
- **Trong phần mềm:** bấm nút **6 tiêu chí** trên trang chính, rồi bấm **Quét lại 6 tiêu chí** (khoảng 30–60 giây).
  - Khi đang bật *Tự động*, công cụ tự chạy thêm mỗi 15 phút (`app.quet6_moi_phut` trong `config.yaml`; đặt 0 để tắt).
- **Cửa sổ lệnh:**
  - Start menu → *Binance Futures Scanner* → **Quét 6 tiêu chí (cửa sổ lệnh)**;
  - hoặc chạy `quet6_mot_lan.bat` / `quet6_lap_15_phut.bat` trong thư mục `app`;
  - hoặc gõ `python main.py` / `python main.py --loop 15` trong thư mục `quet6`.
- **Kết quả:**
  - Bảng chỉ gồm coin từ 4/6 điểm. Dòng đầu là bối cảnh BTC.
  - Mỗi coin có vùng vào, SL, TP1/TP2, R:R và khối lượng lệnh = (vốn × %rủi ro) / khoảng cách SL.
  - Kết quả được lưu vào `quet6\ket_qua_6tieuchi\` (CSV + HTML).
- **Cấu hình:** mọi ngưỡng, vốn và % rủi ro nằm trong `quet6\config.yaml`. File này được giữ nguyên khi cập nhật phần mềm.
- Hướng dẫn chi tiết: `quet6/README.md`.

**Từ bản 1.16**
- Mỗi tín hiệu có trạng thái **CÓ THỂ VÀO / BỎ QUA** và **phiếu lệnh** gồm đòn bẩy gợi ý, ký quỹ, lệnh vào, cắt lỗ, chốt lời, cách dời SL và nút sao chép.
- **Kế hoạch lệnh mới:** SL rộng 1,5 lần, chốt 50% ở 1R rồi dời SL về hoà vốn, chốt nốt 50% ở 2R. Cách này được chọn bằng kiểm chứng 6 tháng dữ liệu. Chi tiết: `quet6/README.md` mục 6b và `backtest/KET_QUA_6TC.md`.

> ⚠ Kiểm chứng 6 tháng (05–10/2026, 120 coin) cho thấy bộ 6 tiêu chí **chưa có lợi thế rõ ràng**: kết quả trung bình gần hoà vốn sau phí.
> Kế hoạch lệnh mới giúp thắng thường xuyên hơn (khoảng 50%), nhưng không biến bộ tiêu chí thành có lãi chắc chắn.
> Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.

## 11. Bản 1.15.1 – kiểm tra toàn bộ và sửa lỗi

Toàn bộ phần mềm đã được kiểm tra lại: lõi phân tích, ứng dụng và thông báo, giao diện và bộ cài, cùng công cụ 6 tiêu chí. Các lỗi đã sửa:

**Logic giao dịch**
- **Vốn hoá của hợp đồng 1000PEPE, 1000SHIB, 1000BONK, 1MBABYDOGE… bị tính nhỏ đi 1000 lần.**
  Hậu quả là tỷ lệ "OI/vốn hoá" bị phóng lên hàng nghìn %, và các coin này luôn được cộng điểm "đám đông dùng đòn bẩy".
- **Vùng vào và R:R khi không có mức hỗ trợ/kháng cự thật.** Trước đây phần mềm vẫn tính là "giá trong vùng vào" và "R:R đạt" vì TP được tự đặt theo bội số R.
  Đây lại chính là kiểu lệnh yếu nhất. Nay hai điều kiện này **không được tính đạt** nếu không có mức giá thật, nên số tín hiệu "đã xác nhận" sẽ ít hơn nhưng chắc hơn.
- **R:R bằng đúng ngưỡng** có lúc đạt, lúc không do sai số làm tròn số thực. Đã sửa.
- **TP có thể âm** với coin biến động cực mạnh. Đã chặn.
- **RSI trong điểm bộ quét tính cả nến đang chạy**, nên điểm thay đổi giữa chừng nến. Nay chỉ dùng nến đã đóng.

**Báo tín hiệu và ứng dụng**
- **Tín hiệu có thể bị mất 4 giờ:** phần mềm ghi "đã báo" trước khi gửi, nên nếu gửi lỗi (ví dụ `.env` lưu dạng Unicode) thì tín hiệu không được báo lại. Nay chỉ ghi "đã báo" sau khi đã gửi xong, và mỗi kênh gửi (Telegram, Google Calendar, thông báo Windows, bảng tín hiệu) chạy riêng, một kênh lỗi không chặn kênh khác.
- **File `.env` lưu dạng "Unicode"/ANSI bằng Notepad** nay đọc được. Sửa `.env` khi phần mềm đang chạy cũng có hiệu lực ngay, không cần tắt mở lại.
- **Trang Cấu hình** nay kiểm tra cả giá trị, không chỉ cú pháp. Ví dụ `interval_min: abc` hoặc `0` trước đây làm phần mềm quét liên tục không nghỉ, có nguy cơ bị Binance chặn IP.
- **Trang Cấu hình** mở được cả `config.yaml` lưu dạng ANSI.
- **Đổi thư mục kết quả sang thư mục chưa có** không còn làm hỏng trang chính.
- **Bảng tín hiệu** báo rõ khi lượt quét gần nhất bị lỗi hoặc đã lâu không quét được, và làm mờ các tín hiệu cũ để bạn không vào lệnh theo tín hiệu đã hết hạn.
- **Nút "Xem chi tiết" và bấm vào thông báo** nay mở đúng coin, kể cả khi ô tìm kiếm hoặc "ẩn coin có cờ đỏ" đang bật.
- **Trang Thông báo** không còn tràn ngang trên điện thoại.

**Bộ cài**
- **Cài bản cập nhật không còn tự bật lại "Khởi động cùng Windows"** nếu bạn đã tắt.
- **Biểu tượng phần mềm** nay được cài đầy đủ.
- **Gỡ cài đặt kèm xoá dữ liệu** nay xoá cả dữ liệu của công cụ 6 tiêu chí.
- **Android:** chạy lại lệnh cài để cập nhật sẽ tắt bản cũ đang chạy, để lần mở sau chạy đúng bản mới.

**Công cụ 6 tiêu chí**
- **Khi bị Binance chặn IP lâu**, công cụ dừng lượt quét và báo lỗi thay vì treo.
- **Chế độ `--loop`** không còn dừng hẳn khi một lượt quét gặp lỗi.

## 12. Ứng dụng Android (APK) "Binance 6 tiêu chí"

File **`Binance6TieuChi_1.2.0.apk`** là ứng dụng độc lập: cài là chạy, **không cần Termux, không cần Python**.

**Ứng dụng làm gì**
- Chạy công cụ quét 6 tiêu chí (mục 10), viết lại bằng Java cho điện thoại.
- Đã kiểm tra bằng máy: trên cùng dữ liệu thật của 30 coin, 1 050 giá trị (điểm, tiêu chí, SL, TP, R:R, khối lượng) **khớp 100%** với bản máy tính.
- Chỉ dùng API công khai: **không cần API key, không đặt lệnh**.

**Phiếu lệnh (từ bản 1.2.0)**
- Ứng dụng dùng cùng kế hoạch lệnh, trạng thái **CÓ THỂ VÀO / BỎ QUA** và phiếu lệnh như bản máy tính.
- Bấm **📋 Phiếu lệnh** để xem các bước, rồi bấm **Sao chép**.
- Thông báo chỉ gửi cho tín hiệu **CÓ THỂ VÀO** từ 5/6 điểm.
- Đã kiểm tra bằng máy: 62 coin và 79 dòng kết quả (3 082 giá trị) **khớp 100%** với bản Python.

**Quét toàn bộ coin (từ bản 1.1.0)**
- Mặc định ứng dụng quét **toàn bộ** cặp USDT perpetual đang giao dịch, khoảng 520 coin, không lọc volume.
- Coin giao dịch dưới 5 triệu USDT/24h được gắn cảnh báo **Volume thấp** (dễ trượt giá). Ô **"Ẩn volume thấp"** để ẩn các coin này.
- Muốn quét nhanh hơn, tắt **"Quét toàn bộ coin"** trong Cài đặt để chỉ quét top tăng + top giảm 24h.
- **Lần quét đầu:** khoảng 3–4 phút và khoảng 20 MB dữ liệu (nên dùng Wi-Fi).
- **Các lượt sau:** ứng dụng giữ nến đã tải trong máy và chỉ tải nến mới, nên chỉ mất vài chục giây đến 1–2 phút và khoảng 0,1–1 MB.
  - Đã kiểm tra: nến ghép dần giống hệt nến tải lại từ đầu.
- **Không vượt giới hạn tần suất của Binance:** ứng dụng dùng tối đa 70% hạn mức weight/phút và tự giữ dưới 900 request/5 phút cho dữ liệu OI.

**Có gì trong ứng dụng**
- **Tín hiệu:** bối cảnh BTC và các coin từ 4/6 điểm. Mỗi coin có 6 ô tiêu chí, vùng vào, SL, TP1/TP2, R:R, khối lượng lệnh theo vốn và % rủi ro, cảnh báo, và nút "Mở trên Binance".
- **Coin nóng:** đánh giá có nên short coin tăng hơn 30%/24h.
- **Tự động:** quét nền theo chu kỳ (mặc định 30 phút, tối thiểu 15) và hiện thông báo khi có coin đạt từ 5/6 điểm. Bấm thông báo để mở đúng coin. Cùng một coin chỉ được báo lại sau 4 giờ. Chế độ này vẫn chạy khi tắt màn hình và tự bật lại sau khi khởi động lại máy.
- **Cài đặt:** vốn, % rủi ro, các ngưỡng, chu kỳ quét, tuỳ chọn "chỉ quét khi có Wi-Fi".

**Cài trên Redmi 12 / Xiaomi**
1. Trên điện thoại, mở trình duyệt và tải file:
   https://github.com/thangvq1983/THANG/raw/ban-cai/ban_cai/Binance6TieuChi_1.2.0.apk
2. Mở file vừa tải. Nếu máy hỏi, cho phép **"Cài đặt ứng dụng không rõ nguồn gốc"** cho trình duyệt.
   - Nếu MIUI/HyperOS hoặc Play Protect cảnh báo, chọn **Vẫn cài đặt**. Cảnh báo này xuất hiện vì ứng dụng không phát hành qua CH Play.
3. Mở ứng dụng, cho phép **thông báo**, rồi bấm **Quét ngay**.
4. Muốn ứng dụng tự quét và báo khi tắt màn hình: bấm **Tự động: BẬT**. Sau đó vào tab **Cài đặt**:
   - **Pin: Không giới hạn**;
   - **Tự khởi động: bật**;
   - khoá ứng dụng trong danh sách ứng dụng gần đây (biểu tượng 🔒).

   Nếu thiếu các bước này, MIUI/HyperOS hay tắt ứng dụng chạy nền.

**Dựng lại APK** (Linux, không cần Android Studio):
```bash
sudo apt-get install aapt dalvik-exchange android-sdk-platform-23 apksigner zipalign
```
```bash
bash dong_goi/apk/build_apk.sh
```
Kiểm thử phần lõi (chạy trên máy tính, cần Java):
- `dong_goi/apk/test/ParityTest.java`: so kết quả với bản Python trên cùng dữ liệu (tạo dữ liệu bằng `dong_goi/apk/test/dump_python.py`).
- `dong_goi/apk/test/LiveTest.java`: chạy thật một lượt quét.

**Khoá ký APK:** khoá nằm ở `~/.quet6/quet6.jks` trên máy dựng và **không đưa lên GitHub** vì repo đang công khai. Bản cập nhật chỉ cài đè được nếu ký bằng cùng một khoá. Nếu khoá bị mất, cần gỡ ứng dụng cũ trước khi cài bản mới (chỉ mất cài đặt, không mất gì khác).

> ⚠ Đây là công cụ tham khảo, không phải khuyến nghị đầu tư. Bộ 6 tiêu chí chưa được kiểm chứng lịch sử.

## 13. Bộ quyết định Long / Short / Đứng ngoài (thư mục `longshort/`)

Xây theo tài liệu **"Kiến trúc phần mềm quyết định Long/Short trên Binance Futures"** và dùng lại dữ liệu, code có sẵn của phần mềm. Mở bằng nút **Long/Short** trên trang chính.

**Cách hoạt động**
- **5 module chấm điểm độc lập** từ −100 đến +100, mỗi module kèm lý do bằng chữ:
  - **Bối cảnh BTC:** D1/H4, EMA50/200, cấu trúc đỉnh-đáy, cờ rủi ro tin.
  - **Wyckoff:** máy trạng thái trên H4 (SC/AR/ST/Spring/SOS/LPS và chiều đối xứng).
  - **Phái sinh:** giá và OI, funding theo phân vị 30 ngày, thanh lý, nhỏ lẻ vs tài khoản lớn.
  - **Order flow:** hấp thụ, CVD spot xác nhận hoặc phân kỳ.
  - **Coin tăng nóng:** chỉ tìm điểm Short.
- **Bộ quyết định:** trọng số, đồng thuận, phủ quyết, chế độ thị trường, đồng thuận đa khung.
- **Thiết lập → nến kích hoạt H1:** vượt ngưỡng chỉ tạo thiết lập; tín hiệu chỉ phát khi có nến kích hoạt. Thiết lập hết hạn sau 6 nến H1.
- **Xếp hạng A/B/C:** hạng A chỉ khi nhóm cùng loại trong quá khứ có ≥ 50 mẫu và kỳ vọng dương sau phí. Có thêm phản biện tự động.
  - A: vào lệnh với rủi ro đầy đủ.
  - B: vào nửa khối lượng.
  - C: chỉ theo dõi.
- **Quản lý rủi ro:** khối lượng theo % rủi ro, đòn bẩy thấp nhất đủ ký quỹ và kiểm tra giá thanh lý, coin nóng nửa khối lượng, tối đa 3 vị thế, giới hạn lỗ ngày 3%.

**Màn hình và cảnh báo**
- Bảng xếp hạng.
- Trang chi tiết có biểu đồ đánh dấu pha Wyckoff, kèm OI, funding, CVD futures/spot và cụm thanh lý ước tính.
- Phiếu lệnh có nút sao chép.
- Nhật ký: tự chạy thử trên giấy, bạn ghi kết quả thật, báo cáo tuần theo module.
- Trạng thái hệ thống.
- Cảnh báo máy tính/điện thoại và Telegram cho hạng A/B.

**Kiểm chứng 6 tháng (05–10/2026, 120 coin)**
- Ngưỡng ±60 của tài liệu không cho tín hiệu nào.
- Sau hiệu chỉnh walk-forward (±25): **263 tín hiệu, +0,25R/lệnh sau phí và funding**, dương ở cả trong mẫu (+0,26R) lẫn ngoài mẫu (+0,25R).
- **Chưa có ý nghĩa thống kê:** khoảng tin cậy chạm 0, lợi nhuận tập trung vào vài ngày, 2/6 tháng lỗ.
- Không có tín hiệu hạng A nào.
- Chi tiết: `longshort/KET_QUA_BACKTEST.md`. Hướng dẫn: `longshort/README.md`.

> ⚠ Không có phần mềm nào chọn đúng hướng một cách chắc chắn. Chưa dùng tiền thật cho tới khi chạy thử trên giấy đủ 4–8 tuần.
> Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.
