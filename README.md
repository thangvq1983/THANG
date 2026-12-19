# Coin Nóng 3.5.1 – theo dõi coin tăng nóng và toàn thị trường trên Binance Futures

Phần mềm Windows (và Android) chỉ làm **một việc**: theo dõi các coin **tăng nóng** trên Binance Futures (USDT-M), báo cho bạn khi có coin vừa nóng hoặc có tin hủy niêm yết, và cho bạn xem số liệu **kiểm chứng trên dữ liệu thật** trước khi vào lệnh.

> Chỉ đọc dữ liệu công khai của Binance. **Không cần API key, không đặt lệnh, không giữ tiền của bạn.**
> Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.

## Mới trong 3.5.1 – 🆕 cập nhật coin mới

- Danh sách coin **tự cập nhật mỗi giờ** từ Binance: coin mới niêm yết tự có mặt, không cần cài lại phần mềm.
- Toàn thị trường có thêm bộ lọc **"🆕 Mới niêm yết (60 ngày)"**: xếp coin mới nhất lên đầu, ghi số ngày/giờ đã niêm yết, kèm danh sách coin **sắp niêm yết** (nếu Binance đã công bố).
- Coin vừa niêm yết dưới 30 giờ nay cũng hiện ở Toàn thị trường (trước đây phải đợi đủ 30 nến 1h).
- Bỏ hợp đồng chỉ số (ALL, BTCDOM) và cổ phiếu/hàng hóa TradFi khỏi danh sách coin.
- Coin tên chữ Hán (牛来, 哈基米, 币安人生…) mở được ở màn hình chi tiết, Scalping và khi bấm thông báo.
- Tín hiệu Coin nóng vẫn chỉ áp dụng cho coin đã niêm yết ≥ 7 ngày (đúng phạm vi đã kiểm chứng).

## Từ 3.5 – 📒 Kết quả THẬT của các tín hiệu + mặc định chỉ báo tín hiệu ⭐

- **Kết quả thật:**
  - Phần mềm tự ghi lại mọi tín hiệu VÀO NGAY đã báo: giá lúc báo, cắt lỗ, chốt lời, giờ đóng.
  - Sau đó tự chấm thắng/thua theo nến 15 phút thật trên Binance, dùng cùng quy ước thận trọng như kiểm chứng: cùng nến chạm cả cắt lỗ và chốt lời thì tính thua; trừ ~0,2% phí + trượt giá.
  - Khung **"📒 Kết quả THẬT các tín hiệu đã báo"** nằm ở tab Bảng lệnh: tỷ lệ thắng, lãi trung bình mỗi lệnh (R), tổng R theo từng loại tín hiệu và riêng tín hiệu ⭐, cùng 30 lệnh gần nhất.
  - So con số này với kiểm chứng để biết lợi thế còn hay đã mất. Chạy cả trên máy tính và điện thoại. Dữ liệu lưu trong `du_lieu/nhat_ky_tin_hieu.json`.
- **Mặc định chỉ báo tín hiệu SHORT ⭐ mạnh**, vì đây là nhóm có tỷ lệ thắng cao nhất đã kiểm chứng (~68%).
  - Bảng lệnh vẫn hiện mọi tín hiệu.
  - Muốn nhận cả tín hiệu thường thì tắt mục "⭐ Chỉ báo tín hiệu SHORT MẠNH" trong Cài đặt.
- Bảng lệnh: dòng CHỜ của SHORT coin nóng ghi rõ "đặt lệnh chờ bán (Stop Market)" thay cho "chờ nến đóng".

## Từ 3.4 – tăng tỷ lệ thắng (đã kiểm chứng, không làm giảm lãi kỳ vọng)

- **⭐ Tín hiệu SHORT MẠNH:** tín hiệu short coin nóng có tỷ lệ tài khoản long/short lúc nóng **≥ 3** được gắn ⭐ và xếp lên đầu Bảng lệnh.
  - Kiểm chứng 62 lệnh: thắng ~68%, +0,31R mỗi lệnh, dương ở cả hai giai đoạn. Tín hiệu thường chỉ được ~62% và +0,1R.
  - Cài đặt mới **"⭐ Chỉ báo tín hiệu SHORT MẠNH"**: bật lên để chỉ nhận tín hiệu ⭐. Ít lệnh hơn nhiều.
  - Lưu ý: mẫu nhỏ, và ngưỡng 3 được chọn sau khi xem dữ liệu.
- **LONG hồi khi thị trường sập: thêm chốt lời +20%** (bằng khoảng cắt lỗ).
  - Thắng 70% / 67%, +0,29R mỗi lệnh ở cả hai giai đoạn.
  - Lãi tương đương cách cũ (giữ đủ 72 giờ), nhưng ổn định hơn.
- **Đã thử và KHÔNG dùng:**
  - Chốt lời SHORT gần hơn (0,5R): tỷ lệ thắng lên 70–73% nhưng lãi mỗi lệnh giảm khoảng một nửa.
  - Chốt một nửa sớm, dời cắt lỗ về hòa vốn: lãi thấp hơn.
- Chi tiết: `coin_nong/nghien_cuu_ty_le_thang/`.

## Từ 3.3 – vào lệnh SỚM hơn (SHORT coin nóng gãy đà tăng)

- Trước đây phải đợi **nến 1h đóng cửa** dưới mức gãy rồi mới báo, nên lúc nhận tin giá thường đã giảm khá xa đỉnh.
- Nay khi coin đủ điều kiện, phần mềm đưa ngay **LỆNH CHỜ BÁN (Stop Market) tại mức gãy** kèm cắt lỗ, chốt lời, khối lượng, và gửi thông báo "⏳ ĐẶT LỆNH CHỜ SHORT". Đặt sẵn lệnh này trên Binance: giá thủng mức gãy là tự khớp, không phụ thuộc lúc bạn xem điện thoại.
- Giá lập đỉnh mới thì mức gãy dời lên: phần mềm báo mức mới để hủy lệnh cũ, đặt lại.
- Nếu không đặt lệnh chờ: giá hiện tại vừa thủng mức gãy là báo **SHORT NGAY** luôn, không đợi nến đóng.
- **Kiểm chứng** (cùng bộ lọc, có phí + trượt giá + funding): vào sớm kiểu này vào gần đỉnh hơn (trung vị −9,5% so với −12,3%); lãi +0,09R (trước 07/2025, 141 lệnh) và +0,16R (từ 07/2025, 210 lệnh), so với đợi nến đóng +0,14R / +0,12R – **tương đương, không phải lợi thế mới**.
- Đã thử vào sớm cho **LONG hồi khi thị trường sập** (ngưỡng −12%, −15%, lệnh mua chờ ở −20%): đều **kém hơn** cách hiện tại → giữ nguyên. Tin hủy niêm yết: 30 phút sau tin vẫn là mốc sớm nhất có lãi → giữ nguyên.
- Sửa lỗi câu hướng dẫn: thẻ "Nên làm gì?" còn ghi chốt lời 1,5R/2R, đúng ra là 1R/1,5R từ bản 3.1.

## Từ 3.2 – ⚡ màn hình Scalping chuyên sâu (mặc định EVAA, dùng được mọi coin)

Nút **⚡ Scalping** trên thanh trên cùng. Cập nhật mỗi 3 giây, chỉ đọc dữ liệu công khai, không đặt lệnh.

- **Biểu đồ nến 1 phút** với VWAP 1 giờ, EMA9/EMA21, các mức giá quan trọng (VWAP ±2σ, đỉnh/đáy 60 phút, tường lệnh).
- **Sổ lệnh** 10 bậc mỗi bên, độ dày trong ±0,5% / ±1%, thước cân bằng mua–bán, tường lệnh lớn (cảnh báo có thể là lệnh mồi).
- **Dòng lệnh chủ động**: mua/bán chủ động 60 giây, 5/15/60 phút, CVD, các lệnh khớp lớn nhất.
- **Bảng kiểm tra "Có nên scalp lúc này?"** (7 điều kiện): spread, biến động 1 phút so với phí, độ dày sổ lệnh, giờ funding, volume, cú giật bất thường, coin đang bơm/sập.
- **Máy tính lệnh scalp**: khối lượng làm tròn theo bước của Binance sao cho chạm cắt lỗ mất đúng số tiền rủi ro (đã gồm phí + trượt giá), giá hòa vốn, lãi/lỗ ròng, **tỷ lệ thắng tối thiểu để hòa vốn**, đòn bẩy tối đa, cảnh báo dưới mức lệnh tối thiểu hoặc cắt lỗ nhỏ hơn nhiễu.
- **Nhật ký & kỷ luật**: ghi từng lệnh, thống kê thắng/thua, kỳ vọng mỗi lệnh, **tự báo NGỪNG** khi lỗ trong ngày chạm giới hạn hoặc thua liên tiếp; xuất CSV.

**Kiểm chứng trung thực (620.129 nến 1 phút EVAA, 10/2025 → 12/2026):** 4 kiểu scalping kinh điển (phá đỉnh/đáy + volume, đánh ngược khi lệch VWAP, hồi về EMA20, RSI cực đoan) × khung 1/5/15 phút – **không kiểu nào có lãi sau phí ở cả hai giai đoạn**, kể cả khi vào bằng lệnh limit. Lãi gộp trước phí quanh 0; phí khứ hồi (~0,12–0,14%) chiếm khoảng một nửa biến động trung bình của một nến 1 phút. Vì vậy màn hình này **không phát tín hiệu vào lệnh** – nó giúp bạn đo chi phí, tránh lúc xấu, tính lệnh đúng và giữ kỷ luật.

**Lưu ý riêng EVAA:** từ 27/11 đến 03/12/2026 EVAA tăng từ ~1,3 lên ~20 USDT rồi sập **97% trong ngày 04/12/2026**. Bảng kiểm tra đánh dấu ⛔ cho tới khi giá ổn định trở lại.

## Từ 3.1 – kiểm tra lại toàn bộ tín hiệu trên dữ liệu lịch sử, tối ưu có kiểm soát

- **Đối chiếu phần mềm thật với kiểm chứng**: cho phần mềm chạy lại trên 4.207 lần coin tăng nóng 2024–2026 – tạo đúng 349/349 lệnh như mô phỏng, cắt lỗ không lệch.
- **SHORT coin nóng: chốt lời chính 1R (trước là 1,5R)**. Tỷ lệ thắng lên ~63–64% (trước 56–62%), lãi trung bình không giảm ở cả 2 giai đoạn và ở mọi mức cắt lỗ đã thử; bỏ 3 ngày tốt nhất vẫn dương ở cả 2 giai đoạn (bản cũ bị âm trong mẫu).
- **SHORT coin nóng: được vào trong 2 giờ** sau khi gãy (trước 1 giờ) – kiểm chứng vào trễ 1 giờ vẫn tốt như vào ngay; trễ 2 giờ thì yếu đi nên vẫn không báo.
- **Long hồi khi thị trường sập: giữ nguyên** – đã thử cắt lỗ 10/15/20/30%, chốt lời 1R/2R, giữ 48/72/120 giờ: không cách nào tốt hơn rõ ràng ở cả 2 giai đoạn, nên không đổi (đổi chỉ là khớp quá khứ).
- **Short sau tin hủy niêm yết**: thêm lưu ý vào càng sớm càng tốt (vào phút 30 lãi TB +6,5%, phút 120 chỉ +3,8%).

Thành thật: mọi thay đổi được chọn sau khi đã nhìn dữ liệu, nên lợi ích thật có thể nhỏ hơn bảng. Không có cách nào làm tỷ lệ thắng "chắc chắn" – vẫn có chuỗi thua 4–6 lệnh.

## Từ 3.0 – bản chính thức sau rà soát toàn diện

Rà soát lại toàn bộ dưới 3 góc nhìn (quản lý rủi ro tài chính, cơ chế thị trường coin, chất lượng phần mềm) và sửa các lỗi tìm được:

- **Không còn gợi ý SHORT khi giá đã vượt cắt lỗ** (hoặc cắt lỗ xa hơn 50%): tín hiệu chuyển thành "BỎ – điểm vào không còn hợp lệ".
- **Hủy niêm yết FUTURES luôn được ưu tiên** trên tin hủy spot: coin sắp bị gỡ hợp đồng thì CẤM vào, không gợi ý short.
- **Rủi ro mỗi lệnh có trần thật sự**: short sau tin 0,5% vốn; long hồi khi thị trường sập: TỔNG 1% vốn chia cho mọi coin sập cùng đợt (24 giờ); đòn bẩy tối đa x10, tính theo ký quỹ duy trì 2,5%.
- **Kế hoạch LONG hồi chỉ hiện trong cửa sổ đã kiểm chứng**, không hiện sau khi đã quá giờ.
- **Bảng lệnh tự bỏ dòng "VÀO NGAY" khi dữ liệu cũ hơn 15 phút hoặc đã quá giờ vào**, và cảnh báo khi khối lượng dưới mức tối thiểu 5 USDT của Binance.
- **Thông báo đi đúng như màn hình**: tín hiệu bị chặn (tin xấu, hủy niêm yết, quá giờ) không còn lọt qua Telegram/điện thoại; thông báo kẹt quá 10 phút bị bỏ thay vì gửi trễ.
- **Bảo mật**: đổi cài đặt cần khoá phiên (so sánh hằng thời gian), giới hạn kích thước yêu cầu, chống chèn ký tự vào thông báo Windows.
- **Android**: đánh thức máy theo lịch thay cho giữ máy thức liên tục (đỡ hao pin), báo rõ khi thông báo của ứng dụng bị tắt, quay lại ứng dụng thì tự cập nhật dữ liệu cũ, bấm thông báo cũ mở đúng coin.

Giới hạn trung thực: lợi thế của các tín hiệu vẫn **mỏng** và mẫu kiểm chứng nhỏ; có thể thua nhiều lệnh liên tiếp. Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.

## Từ 2.8 – 🎯 Bảng lệnh: chọn coin có tín hiệu tốt, ghi rõ điểm vào

- Tab mới **🎯 Bảng lệnh** (đầu tiên trong danh sách) gom **mọi coin đang có tín hiệu đã kiểm chứng**, mỗi coin một thẻ:
  **① Điểm vào** (giá và hạn giờ vào) · **② Cắt lỗ** · **③ Chốt lời** · **④ Giờ đóng lệnh** · khối lượng, số tiền mất nếu chạm cắt lỗ, đòn bẩy tối đa.
- **VÀO NGAY** = vào lệnh được bây giờ. **⏳ CHỜ** = chưa vào; thẻ ghi rõ điều kiện (ví dụ “khi nến 1h đóng cửa dưới 2,31” hoặc “từ 14:30 đến 16:00”).
- Chỉ gồm 3 loại tín hiệu có lãi sau phí trong kiểm chứng: SHORT sau tin hủy niêm yết spot, LONG hồi khi cả thị trường sập, SHORT coin nóng gãy đà tăng. Báo sớm, dấu hiệu sắp giảm và phiếu tổng hợp **không** vào bảng vì không có lãi ổn định.
- Tín hiệu tốt hiếm (thường vài lần mỗi tuần) nên bảng hay trống – đó là bình thường; phần mềm sẽ báo khi có.

## Từ 2.7 – ⏱️ Báo sớm khi coin BẮT ĐẦU tăng/giảm mạnh

- Báo ngay khi **nến 1h vừa đóng** cho thấy coin đã chạy **≥10% trong 4 giờ** (lần đầu trong 24h, coin chưa tăng ≥30%/chưa giảm ≥20% trong 24h, volume 24h ≥ 20 triệu USDT). Trung bình khoảng **6,5 lần/ngày**. Các coin cùng lúc được **gộp vào một thông báo**.
- Nhãn **🚀 BẮT ĐẦU TĂNG / 🔻 BẮT ĐẦU GIẢM** trong danh sách, bộ lọc "Bắt đầu tăng / Bắt đầu giảm" ở tab Toàn thị trường, thẻ **"⏱️ Báo sớm"** trong trang chi tiết coin (giá lúc báo, đã chạy thêm bao nhiêu từ lúc báo).
- Bật/tắt trong **Cài đặt → Thông báo**.
- **Thành thật:** đã kiểm chứng trên 935 coin 2024-01 → 2026-11. Lúc coin mới bắt đầu chạy, khả năng chạy tiếp thêm 10% (31–51%) và quay đầu 10% (32–52%) gần ngang nhau; vào LONG/SHORT theo hướng hay ngược hướng đều **không có lãi ổn định sau phí**. Vì vậy báo sớm **chỉ để theo dõi**, không gắn nhãn LONG/SHORT. Chi tiết: trang Kiểm chứng và `coin_nong/nghien_cuu_bat_dau/`.

## Từ 2.6 – rà soát toàn bộ, sửa lỗi, câu chữ dễ hiểu

**Dễ dùng hơn cho người không chuyên**
- Mỗi coin có **một thẻ duy nhất "🧭 Nên làm gì?"** ở trên cùng: NÊN SHORT / NÊN LONG / KHÔNG VÀO LỆNH / CHƯA VÀO LỆNH, kèm các bước đánh số ① ② ③ ④ (giá vào, cắt lỗ, chốt lời, giờ đóng lệnh, khối lượng).
- Khung **"📱 Cách đặt lệnh trên Binance (an toàn)"**: chọn Isolated, đòn bẩy tối đa, khối lượng, đặt cắt lỗ ngay.
- Mục **"📖 Giải thích từ ngữ"** (LONG, SHORT, cắt lỗ, R, funding, OI, đòn bẩy, thanh lý, trong mẫu / ngoài mẫu…). Lý do, bảng chỉ số và số liệu 6 sàn được thu gọn – bấm để xem.
- **Mọi giờ hiển thị theo giờ Việt Nam (UTC+7)** – trên giao diện, biểu đồ, Telegram và thông báo điện thoại – bất kể máy đặt múi giờ gì.

**Sửa lỗi phương pháp (để khớp đúng với kiểm chứng)**
- "Lần tăng nóng" giờ đúng định nghĩa kiểm chứng (lần đầu sau ≥72 giờ yên, coin niêm yết ≥7 ngày). Bản cũ có thể "trượt" sang nến sau và báo SHORT ngoài khoảng đã kiểm chứng.
- Tín hiệu SHORT chỉ báo **VÀO trong đúng 1 giờ** sau nến gãy (bản cũ cho thêm 1 giờ chưa kiểm chứng).
- Funding dùng **kỳ đã chốt** (như kiểm chứng) thay vì funding dự kiến; tỷ lệ long/short lúc nóng lấy **khung 5 phút** như dữ liệu kiểm chứng (bản cũ dùng khung 1 giờ).
- Long hồi khi thị trường sập: nhiều coin sập **cùng lúc** là cùng một rủi ro → tổng rủi ro mọi lệnh long hồi giữ ở **1% vốn**.
- **Đòn bẩy tối đa** tính an toàn hơn: giá thanh lý cách xa gấp ~2 lần cắt lỗ. Tín hiệu SHORT coin nóng giới hạn rủi ro 0,5% vốn, tin hủy niêm yết 1%.
- Sửa các con số ghi sai so với tệp kiểm chứng (long hồi, short sau giảm sâu, tin hủy niêm yết). Khoảng tin cậy đổi sang **95%** cho thống nhất.
- Dấu hiệu sắp giảm: tính lại với chi phí thực tế 0,30% (bản cũ 0,12%) – short theo dấu hiệu vẫn **không** có lãi chắc chắn, chỉ dùng để cảnh báo.
- Nói rõ hơn giới hạn: tín hiệu SHORT coin nóng được chọn sau khi xem cả hai giai đoạn, khoảng tin cậy 95% vẫn chạm 0 → lợi thế thật có thể bằng 0.

**Sửa lỗi phần mềm**
- Android: không còn sập khi khởi động máy (Xiaomi…), không treo khi Telegram chậm, nút tắt âm thanh hoạt động trên Android 8+, chặn ứng dụng khác gửi lệnh vào phần mềm, giờ "–" thay vì giờ sai khi thiếu dữ liệu.
- Danh sách không còn hiện nửa vời trong lúc đang cập nhật; lượt đầu tải chưa đủ coin không còn báo nhầm "coin mới nóng".
- Tìm coin không có trong tab đang xem: hiện đúng số liệu thay vì "undefined".
- Tệp cài đặt hỏng không làm sập phần mềm; Google Calendar ghi đúng hướng LONG/SHORT.

## Cài đặt

1. Tải `CoinNong_Setup_2.8.0.exe` và chạy nó. Không cần quyền quản trị, và Python đã có sẵn trong bộ cài.
2. Nếu Windows SmartScreen cảnh báo (vì bộ cài chưa ký số), bấm **More info → Run anyway**.
3. Bộ cài tạo biểu tượng **Coin Nóng** trên Desktop và trong Start menu. Nó cũng bật chế độ chạy nền khi đăng nhập Windows; bạn có thể tắt chế độ này trong trang Cài đặt.
4. Nếu máy có bản cũ *Binance Futures Scanner*:
   - Bộ cài tắt bản cũ và bỏ chế độ tự khởi động của nó.
   - Bộ cài chép cài đặt Telegram và Google Calendar của bản cũ sang.
   - Bản cũ không bị xóa. Muốn xóa thì vào **Settings → Apps**.

Bản **portable** (`CoinNong_Portable_2.8.0.zip`): giải nén ra rồi chạy `Mo Coin Nong.bat`.

### Điện thoại Android (`CoinNong_2.8.0.apk`)

Bản Android có **đủ các chỉ số như bản máy tính**: cùng giao diện, cùng 6 danh sách (Sắp nóng, Đang nóng, Đã nóng, Giảm sâu, Tin sàn, Toàn thị trường), cùng dữ liệu 5 sàn khác, cùng bộ Kết luận Long/Short, OI và lực mua bán, trang Kiểm chứng, và thông báo (trên điện thoại, Telegram, Google Calendar). Phần tính toán được viết lại bằng Java và cho kết quả **giống hệt** bản Python trên cùng dữ liệu Binance.

Cài trên Redmi / Xiaomi (Android 7 trở lên):

1. Tải file `.apk` về điện thoại rồi mở nó. Nếu máy hỏi, cho phép **cài ứng dụng không rõ nguồn gốc** cho trình duyệt hoặc trình quản lý tệp.
2. Nếu Google Play Protect cảnh báo (vì ứng dụng không có trên Play Store), bấm **Thêm chi tiết → Vẫn cài đặt**.
3. Mở **Coin Nóng** và bấm **Cho phép** khi máy hỏi quyền thông báo. Lần đầu mất khoảng 1–2 phút để tải nến 1h của mọi coin.
4. Mặc định ứng dụng chạy **thủ công**: chỉ tải dữ liệu khi bạn mở ứng dụng và khi bấm nút **🔄** trên thanh trên cùng. Không chạy ẩn, không giữ máy thức, không tự gọi Binance khi bạn không bấm → không hao pin và đỡ tốn dữ liệu mạng. Bấm **Quay lại** là thoát hẳn.
   - Lần đầu tải khoảng 20 MB. Nến 1h được lưu lại trên máy, nên sau đó mỗi lần mở ứng dụng hoặc bấm 🔄 chỉ tải phần còn thiếu: thường khoảng 1–3 MB.
   - Ở chế độ này chỉ có thông báo khi ứng dụng đang mở và vừa cập nhật. **Tín hiệu SHORT chỉ đúng trong 1–2 giờ**, nên nếu muốn được báo kịp thì bật một trong hai mục dưới đây.

Muốn báo tin liên tục như bản máy tính: **Cài đặt → 📱 Điện thoại**:

- **Tự cập nhật khi đang mở ứng dụng**: tự tải lại theo ô "Cập nhật mỗi (phút)" khi ứng dụng đang mở.
- **Chạy nền để báo tin**: chạy liên tục kể cả khi tắt màn hình (có biểu tượng cố định trên thanh thông báo), **tốn pin** và khoảng 10–15 MB dữ liệu mỗi giờ. Khi bật, nên:
  - bấm **Mở cài đặt** (chạy nền không giới hạn pin) → **Cho phép**;
  - trên Xiaomi/Redmi: **Cài đặt → Ứng dụng → Coin Nóng → Tiết kiệm pin → Không hạn chế**, và **Tự khởi chạy → Bật**.

Lưu ý:

- Cài bản mới đè lên bản cũ được, cài đặt vẫn giữ nguyên.

## Giao diện

Phần mềm mở trong cửa sổ riêng (dùng Edge hoặc Chrome có sẵn trên máy, chế độ ứng dụng, không có thanh địa chỉ). Bấm 🌓 để đổi nền tối hoặc sáng. **Đóng cửa sổ thì phần mềm vẫn chạy nền** để tiếp tục báo; muốn tắt hẳn thì vào **Cài đặt → Thoát hẳn**.

### Kết luận cuối cùng: Long hay Short?

Ở đầu cột phải, mỗi coin có một thẻ **Kết luận cuối cùng**. Thẻ gộp mọi chỉ số rồi đưa ra **một** trong các kết luận sau:

| Kết luận | Khi nào | Vì sao |
|---|---|---|
| **SHORT NGAY – tin hủy niêm yết spot** | Coin có tin **hủy niêm yết spot** và đang trong cửa sổ 30–120 phút sau tin | Dương ở cả hai giai đoạn kiểm chứng: trung bình +3,8% đến +6,5%/lệnh sau phí (vào càng sớm càng tốt). Mẫu còn nhỏ: 24 tin. |
| **CHỜ SHORT – tin hủy niêm yết, chưa vào** | Có tin hủy niêm yết nhưng chưa đủ 30 phút | Những phút đầu sau tin, giá hay hồi kỹ thuật. |
| **SHORT NGAY – coin đã gãy đà tăng (thử nghiệm)** | Coin nóng đủ 3 điều kiện **tại lúc nóng** (funding < 0,05%, volume 24h ≥ 20 triệu, tỷ lệ tài khoản long/short ≥ 2) và vừa có nến 1h đóng dưới đáy nến đỉnh | Lợi thế **yếu**: +0,10R/lệnh trong mẫu (140 lệnh, chưa chắc chắn thống kê) và +0,11R/lệnh ngoài mẫu (208 lệnh), thắng ~56–62%. Xem mục bên dưới. |
| **CHỜ SHORT – chưa vào lệnh** | Coin nóng đủ 3 điều kiện nhưng đà tăng chưa gãy | Phần mềm ghi rõ điểm vào: khi một nến 1h đóng cửa dưới mức giá X. Phần mềm báo khi điều đó xảy ra. |
| **KHÔNG VÀO LỆNH – dễ bị ép giá** | Coin nóng có funding ≥ 0,05% hoặc volume 24h < 20 triệu USDT | Đây là các luật né đã đứng vững ở cả hai giai đoạn. |
| **ĐỨNG NGOÀI – chưa có điểm vào** | Mọi coin nóng còn lại | Giá thấp hơn sau 72h khoảng 61–70% số lần, nhưng 37–44% số lần giá còn tăng thêm ≥20% trước đó. Vì vậy short trung bình chỉ hòa hoặc lỗ sau phí. |
| **THEO DÕI – chưa có điểm vào** | Coin sắp nóng | Mô hình đoán được biến động sẽ mạnh, nhưng không đoán được chiều. |

- Khi có điểm vào, thẻ Kết luận có dòng **👉 Làm gì bây giờ** và khung **Cách vào lệnh** theo từng bước: ① mở lệnh ở giá nào, trước mấy giờ; ② đặt cắt lỗ ở đâu; ③ đặt chốt lời ở đâu; ④ mấy giờ thì đóng lệnh nếu chưa chạm; kèm khối lượng lệnh.
- Mỗi dòng trong danh sách Đang nóng / Đã nóng ghi **OI 4h** và **OI 24h** (ví dụ `OI 4h +4% · 24h +48%`); thông báo coin nóng và tín hiệu SHORT cũng kèm hai số này.
- Trong danh sách, dòng có **🔻 vào trước HH:MM** là đang có điểm vào SHORT; dòng có **⏳ vào khi nến 1h đóng < X** là đang chờ.
- **Phần mềm không bao giờ kết luận LONG một coin nóng.** Lý do: mọi cách long đã kiểm chứng đều âm ngoài mẫu. Ví dụ, long khi giá hồi về EMA20 được −0,10R/lệnh.
- Trong thẻ có **bảng chấm từng chỉ số**. Mỗi chỉ số cho biết nó nghiêng về SHORT hay LONG, kèm bằng chứng lịch sử:
  - mức tăng, funding, volume, tuổi coin;
  - khoảng cách tới đỉnh, vị trí so với EMA20 1h;
  - nhóm lịch sử giống nhất;
  - OI 24h/4h, tỷ lệ long/short tài khoản, mua/bán chủ động.
- **Số chỉ số nghiêng về một phía không quyết định kết luận.** Tôi đã thử gộp 20 chỉ số thành một điểm:
  - Trên dữ liệu dùng để dò: +0,37 đến +0,50R/lệnh.
  - Trên dữ liệu mới: chỉ còn khoảng 0R.
  - Kết quả với máy học (ridge, gradient boosting) cũng tương tự.
  - Xem trang **Kiểm chứng** để biết chi tiết.

### Tín hiệu SHORT coin nóng (thử nghiệm)

Phần mềm báo **🔻 SHORT** khi một coin tăng nóng (≥30%/24h) thỏa đủ các điều kiện sau. Đây đúng là quy tắc đã kiểm chứng, không thêm bớt:

1. **Tại lúc coin bắt đầu nóng** (nến 1h đầu tiên giá ≥ 1,3 × giá 24h trước):
   - funding < 0,05%;
   - volume 24h ≥ 20 triệu USDT;
   - **tỷ lệ tài khoản long/short ≥ 2** (đám đông nghiêng long).
2. **Trong 72 giờ sau đó**, một nến 1h **đóng** dưới đáy của nến tạo đỉnh cao nhất (gãy cấu trúc).
3. Vào short trong **2 giờ** sau khi nến gãy đóng (phần mềm ghi rõ "vào trước HH:MM" giờ Việt Nam). Trễ hơn thì phần mềm ghi "Đã qua điểm vào" và không báo.
4. Cắt lỗ = đỉnh cao nhất + 0,5 ATR(1h). Chốt lời **1R** (chính) hoặc 1,5R. Đóng lệnh sau tối đa 72 giờ.

Kết quả kiểm chứng (sau phí, trượt giá 0,15%/chiều và funding thật; khoảng tin cậy 90% theo ngày):

| Cách vào | Trong mẫu (trước 07/2025) | Ngoài mẫu (từ 07/2025) |
|---|---|---|
| **Vào ngay, chốt 1R (đang dùng)** | +0,14R/lệnh [−0,02; +0,29], thắng 63%, 140 lệnh | **+0,12R/lệnh [+0,02; +0,20]**, thắng 64%, 208 lệnh |
| Trễ 1 giờ, chốt 1R | +0,17R [+0,04; +0,29], thắng 65% | +0,13R [+0,04; +0,21], thắng 66% |
| Vào ngay, chốt 1,5R (bản ≤ 3.0) | +0,10R [−0,09; +0,28], thắng 56% | +0,11R [+0,01; +0,20], thắng 62% |
| Vào ngay, chốt 2R | +0,08R [−0,13; +0,27] | +0,09R [−0,00; +0,19] |

Trung bình khoảng 12 tín hiệu mỗi tháng.

**Vì sao chỉ là "thử nghiệm":**

- Lợi thế nhỏ: rủi ro 10 USDT/lệnh thì lãi kỳ vọng chỉ khoảng 1 USDT/lệnh, và có thể bằng 0.
- Trong mẫu, khoảng tin cậy vẫn chứa 0. Bỏ 3 ngày tốt nhất thì trong mẫu thành âm (−0,04R), ngoài mẫu còn +0,06R.
- Lợi thế chỉ có khi tỷ lệ long/short **lúc nóng** ≥ 2. Không lọc đám đông: −0,03R/lệnh. Đo đám đông lúc gãy thay vì lúc nóng: ≈ 0R. Vì vậy phần mềm lấy lại funding và tỷ lệ long/short **đúng lúc nóng** từ lịch sử Binance.
- Tôi đã thử nhiều bộ lọc trước khi chọn bộ này, nên kết quả có thể bị thổi phồng.
- Thua liền 5–8 lệnh là bình thường. **Rủi ro tối đa 0,5% vốn mỗi lệnh**; phiếu lệnh trong phần mềm tự giới hạn ở mức này.

Luật né hiện tại (funding ≥ 0,05% hoặc volume < 20 triệu **lúc này**) vẫn ưu tiên hơn tín hiệu. Phần mềm kiểm tra trên đúng các lần tăng nóng lịch sử: logic trong app cho đúng 349/349 tín hiệu như mô phỏng.

### 📡 Dấu hiệu sắp giảm / sắp tăng (từ 2.5)

Phần mềm đã thử **40 điều kiện** trên mọi coin Binance 2024-01 → 2026-11 (267.510 lần quan sát, 761 coin): giá, đà, EMA, RSI, mua/bán chủ động, volume, đỉnh/đáy 7 và 30 ngày, biến động, funding. Chỉ **3 dấu hiệu** báo trước giá **GIẢM trong 4 giờ tới**, ổn định ở cả giai đoạn thị trường tăng và giảm:

| Dấu hiệu | Điều kiện (so với các coin volume ≥ 20 triệu USDT cùng lúc) |
|---|---|
| Tăng mạnh nhất 24h | thay đổi 24h thuộc 10% coin tăng mạnh nhất |
| Volume đột biến | volume 24h so với trung bình 7 ngày thuộc 10% cao nhất |
| Funding âm nhất | funding thuộc 10% thấp nhất (đám đông short nặng nhất) |

- **Có 2/3 dấu hiệu**: khoảng 57–59% số lần giá thấp hơn sau 4h (mọi coin: 53%). Coin có nhãn **⚠️ sắp giảm 2/3**.
- **Đủ 3/3**: 61–67%, trung bình −0,5% đến −1,0% sau 4h. Nhãn **⚠️ SẮP GIẢM 3/3**, và phần mềm **gửi thông báo** (Windows, Telegram, điện thoại; mỗi coin tối đa 1 lần / 72 giờ; tắt ở Cài đặt → Thông báo → *Dấu hiệu SẮP GIẢM*).
- Xem ở: tab **Toàn thị trường** → nút lọc **⚠️ Dấu hiệu sắp giảm**; nhãn trong mọi danh sách; thẻ **📡 Dấu hiệu sắp giảm** trên trang mỗi coin; bảng kiểm chứng đầy đủ ở trang **Kiểm chứng**.
- **Đây là cảnh báo, không phải lệnh short.** Mức giảm nhỏ, và khi funding âm thì người short phải trả funding. Short 4h theo dấu hiệu, sau phí + funding thật, **chưa có lãi chắc chắn**. Dùng để: đừng long đuổi; đang long thì cân nhắc chốt lời.
- **Sắp tăng:** không điều kiện nào cho giá cao hơn ổn định ở cả hai giai đoạn, nên phần mềm **không báo "sắp tăng"**. Ngoại lệ: tín hiệu long hồi khi cả thị trường sập (tab Giảm sâu).
- Ba dấu hiệu được chọn sau khi xem kết quả của 40 điều kiện, nên con số có thể bị thổi phồng. Chi tiết: `coin_nong/nghien_cuu_dau_hieu/README.md`.

### Toàn thị trường – quyết định cuối cho MỌI coin (tab **Toàn thị trường**)

Từ bản 2.4, phần mềm tổng hợp liên tục cho **mọi** cặp USDT vĩnh cửu của Binance (khoảng 520 coin):

- **Chỉ số Binance** (tính từ nến 1h): thay đổi 4h / 24h / 7 ngày, giá so với EMA 20 ngày, vị trí trong biên độ 30 ngày, khối lượng so với trung bình 7 ngày, tỷ lệ mua chủ động, biên độ 1h, funding.
- **OI Binance cho mọi coin**: OI thay đổi 4h / 24h và tỷ lệ tài khoản long/short. Phần mềm tải dần 40 coin mỗi lượt và làm mới mỗi coin sau 30 phút.
- **Lọc và sắp xếp** (từ 2.4.1): nút lọc **🔥 Tăng cực nóng** (tăng ≥ +30% trong 24h) và **📉 Giảm cực sâu** (giảm ≤ −20% trong 24h), cùng các nút *Có lệnh LONG/SHORT*, *Phiếu nghiêng LONG/SHORT*; mỗi nút ghi số coin. Thanh **Sắp xếp**: Mặc định, % 24h tăng dần ↑, % 24h giảm dần ↓, 7 ngày giảm dần ↓. Thanh sắp xếp có ở mọi danh sách trừ Tin sàn và được nhớ cho lần mở sau.
- **5 sàn khác**: giá, funding, OI và khối lượng 24h của **OKX, Bybit, Bitget, Gate, Hyperliquid**.
  - Funding Hyperliquid được đổi ra kỳ 8 giờ.
  - Funding trung bình được tính theo trọng số OI, kèm số sàn có funding dương / âm.
  - OI các sàn khác thay đổi 4h / 24h chỉ có sau khi phần mềm đã chạy đủ lâu.
- **Toàn thị trường**: giá BTC, tỷ lệ coin trên EMA 20 ngày, tỷ lệ coin tăng trong 24h, funding trung vị, chỉ số **Sợ hãi & Tham lam** (alternative.me), vốn hóa toàn thị trường và tỷ trọng BTC (CoinGecko), tổng OI từng sàn.
- **Phiếu tổng hợp 6 chỉ số**: mỗi chỉ số cho +1 (nghiêng LONG), −1 (nghiêng SHORT) hoặc 0. Sáu chỉ số là xu hướng coin, đà 7 ngày so với thị trường, funding, mua/bán chủ động, thị trường chung và BTC 7 ngày.
- **🏁 Quyết định cuối cùng** cho từng coin: **LONG**, **SHORT**, **CHỜ** hoặc **KHÔNG VÀO**.

**Quyết định cuối không dựa vào phiếu.** Trước khi làm, tôi đã kiểm chứng trên 758 coin, 2024-01 → 2026-11 (133.906 lần quyết định, giữ lệnh 24 giờ, đã trừ phí và funding thật):

- **22 quy tắc phổ biến**: đi theo xu hướng, theo đà, đảo chiều, funding ngược đám đông, mua/bán chủ động, khối lượng đột biến, phá đỉnh/đáy 30 ngày, theo thị trường chung. Kết quả: **0/22** quy tắc có lãi chắc chắn ở cả hai giai đoạn.
- **Gộp phiếu** (8 ngưỡng): lỗ ở giai đoạn 2024-01 → 2025-06, chỉ lãi ở giai đoạn 2025-07 → 2026-11. Vì vậy **không ổn định**.
- **Chênh lệch funding Binance / Hyperliquid** (03 → 11/2026): không có lãi chắc chắn. Các sàn khác không cho tải đủ lịch sử để kiểm chứng.

Vì vậy:

- **LONG / SHORT** chỉ xuất hiện khi coin có tín hiệu đã kiểm chứng riêng: SHORT coin nóng gãy đà, SHORT sau tin hủy niêm yết spot, LONG hồi khi cả thị trường sập.
- **KHÔNG VÀO** khi coin rơi vào luật né, ví dụ dễ bị ép giá hoặc hợp đồng sắp bị đóng.
- Mọi trường hợp còn lại là **CHỜ**.
- Phiếu và số liệu các sàn chỉ để bạn **hiểu thị trường**. Toàn bộ bảng kết quả có trong trang **Kiểm chứng** và `coin_nong/nghien_cuu_toan_thi_truong/README.md`.

Bật / tắt dữ liệu các sàn khác và OI cho mọi coin trong **Cài đặt → 🌐 Dữ liệu toàn thị trường**. Mỗi lần tải dữ liệu các sàn khác tốn khoảng 3 MB, tối đa 10 phút một lần. Bybit chặn một số khu vực. Khi một sàn không truy cập được, phần mềm ghi rõ và vẫn dùng các sàn còn lại.

### Coin giảm sâu – có hồi mạnh không? (tab **Giảm sâu**)

Tab này liệt kê các coin đã giảm ≥20% so với 24 giờ trước (tính theo nến 1h đã đóng) trong 72 giờ qua. Số liệu được kiểm chứng trên 5.981 lần giảm sâu của 704 coin, từ 2024 đến 2026, kể cả coin đã bị hủy niêm yết.

| Trường hợp | Kết quả | Kết luận của phần mềm |
|---|---|---|
| **Cả thị trường sập** (BTC 24h < −3%), trong **2 giờ đầu** | Khoảng 71% số lần giá cao hơn sau 72h. Long ngay, cắt lỗ −20%, giữ 72h: +0,21R (giai đoạn dò, chưa chắc chắn) và +0,40R (giai đoạn kiểm tra lại) mỗi lệnh; tính theo ngày chỉ +0,05R / +0,13R. | **LONG HỒI – thử nghiệm**: rủi ro ≤0,5% vốn mỗi coin và tổng ≤1% cho cả đợt sập, cắt lỗ −20%, giữ 72 giờ |
| Cả thị trường sập nhưng **đã quá 2 giờ** | Lợi thế gần như mất. | ĐỨNG NGOÀI |
| **Coin giảm riêng lẻ** (BTC không sập) | Chỉ khoảng 42% số lần giá cao hơn sau 72h, và 30% số lần giảm thêm ≥20%. | ĐỨNG NGOÀI – không long, không short |
| **Short tiếp** sau khi giảm sâu | Lỗ hoặc hòa ở cả hai giai đoạn. | Không bao giờ short coin vừa giảm sâu |

> **Lợi thế yếu.** Lãi chủ yếu đến từ vài cú sập lớn (ví dụ ngày 10/10/2025). Tính trung bình theo từng ngày sập thì chỉ được khoảng +2%, và chỉ khoảng 55% số ngày sập có lãi. Ngưỡng BTC −3% được chọn khi đã nhìn cả hai giai đoạn. Vì vậy kịch bản này kém chắc chắn hơn kịch bản short sau tin hủy niêm yết. Hãy chia nhỏ vốn cho nhiều coin thay vì dồn vào một coin.

Khi thị trường sập, phần mềm gửi **một** thông báo gộp liệt kê các coin đủ điều kiện, thay vì một thông báo cho mỗi coin. Bạn có thể tắt thông báo này trong trang Cài đặt.

### 1. Giao dịch

- **Cột trái:** danh sách coin theo 5 tab.

  | Tab | Nội dung |
  |---|---|
  | **Sắp nóng** | Coin có khả năng biến động mạnh trong 24h tới. Mô hình đoán **độ mạnh** của biến động, không đoán chiều tăng hay giảm. |
  | **Đang nóng** | Coin tăng ≥30% trong 24h, còn đang chạy. |
  | **Đã nóng** | Coin đã nóng, nay đang nguội hoặc giảm. |
  | **Tin sàn** | Tin niêm yết / hủy niêm yết mới nhất của Binance. |
  | **Giảm sâu** | Coin giảm ≥20% trong 24h. Chỉ có cơ hội long hồi (thử nghiệm) khi cả thị trường sập và trong 2 giờ đầu. |
  | **Toàn thị trường** | Mọi coin, có ô tìm kiếm, kèm quyết định cuối và phiếu tổng hợp. Xem mục *Toàn thị trường* bên dưới. |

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

- **Tín hiệu SHORT coin nóng (thử nghiệm):** báo ngay khi coin nóng gãy cấu trúc và đủ điều kiện, kèm giá vào, cắt lỗ, chốt lời 1R/1,5R và khối lượng theo rủi ro ≤0,5% vốn. Mỗi lần gãy chỉ báo một lần.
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
- Phần mềm chỉ đọc dữ liệu công khai, không gửi thông tin của bạn. Các nguồn: Binance; OKX, Bybit, Bitget, Gate, Hyperliquid, alternative.me, CoinGecko (tắt được trong Cài đặt); Telegram hoặc Google nếu bạn bật.
- Giao diện chạy tại `http://127.0.0.1:8687`, chỉ trên máy của bạn.
- Khi gỡ cài đặt, phần mềm hỏi bạn có muốn xóa luôn cài đặt và dữ liệu không.

## Chạy từ mã nguồn (cho người phát triển)

```bash
pip install -r requirements.txt
python app.py          # mở cửa sổ
python app.py --nen    # chỉ chạy nền
python -m unittest discover -s tests -t . && python -m unittest discover -s coin_nong/tests -t .
bash dong_goi/build.sh # dựng bộ cài Windows (cần nsis, zip, Pillow)
bash dong_goi/apk/build_apk.sh   # dựng APK Android (cần aapt, dalvik-exchange, android-sdk-platform-23, apksigner, zipalign, JDK)
```

Thư mục `coin_nong/nghien_cuu_*` chứa các script nghiên cứu đã dùng để tạo số liệu kiểm chứng.

Kiểm tra bản Android cho kết quả giống bản Python (cùng dữ liệu Binance ghi lại):

```bash
python3 dong_goi/apk/test/rec.py /tmp/fx                      # ghi dữ liệu Binance + kết quả Python
# biên dịch src/vn/thang/coinnong/engine/*.java + test/ParityTest.java, rồi:
java -Dcoinnong.assets=<thư mục chứa coin_nong/*.json> -cp <lớp> ParityTest /tmp/fx
python3 dong_goi/apk/test/so_sanh.py /tmp/fx                  # in số khác biệt (phải là 0)
# tín hiệu short trên 400 ca ngẫu nhiên (biên dịch thêm test/TinHieuTest.java):
python3 dong_goi/apk/test/rec_tin_hieu.py /tmp/th && java -cp <lớp> TinHieuTest /tmp/th/cases.json /tmp/th/java.json
python3 dong_goi/apk/test/so_sanh_tin_hieu.py /tmp/th         # phải là 0 khác biệt
```

---
Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.
