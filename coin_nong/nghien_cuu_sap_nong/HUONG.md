# Có đoán được HƯỚNG của biến động mạnh không? (kiểm chứng 12/2026)

**Câu hỏi:** với coin mà mô hình chấm “sắp biến động mạnh” (top 10% điểm, 24h qua từ −10% đến +30%), giá sẽ chạm **+10% trước** hay **−10% trước** trong 24 giờ?

**Dữ liệu:** 596.474 thời điểm (mọi coin USDT, mỗi 2 giờ, 2024-01..2026-11). Trong đó 238.247 thời điểm (40% số ngày, chọn ngẫu nhiên) có thêm dữ liệu phái sinh từ data.binance.vision: OI, tỷ lệ long/short top trader (vị thế, tài khoản), toàn thị trường, taker mua/bán 5 phút, funding.
Lệnh thử: vào ở giá đóng, chốt lời +10%, cắt lỗ −10%, hết 24h thì đóng; phí + trượt 0,3%. Học trên 2024-01..2025-06, kiểm tra trên 2025-07..2026-11.

| Kiểm tra | Trong mẫu | Ngoài mẫu |
|---|---|---|
| Giá chạm +10% trước (trong các lần chạm một mức) | 57% | 56% |
| LONG mọi lần | −0,021R | −0,036R |
| SHORT mọi lần | −0,039R | −0,024R |
| 28 đặc trưng giá + phái sinh, LONG top 10% theo mô hình | +0,070R | **−0,032R** |
| Như trên, SHORT bottom 10% | +0,052R | **−0,035R** |
| AUC đoán “lên trước” | 0,55 | **0,50** (như tung đồng xu) |

- Không đặc trưng đơn lẻ nào (17 đặc trưng giá/khối lượng, 11 đặc trưng phái sinh) cho kết quả dương ở cả hai giai đoạn.
- Mô hình kết hợp chỉ “học vẹt” giai đoạn học; long theo nó lỗ ở 13/17 tháng ngoài mẫu.

**Kết luận:** với dữ liệu công khai của Binance (giá, khối lượng, lực mua chủ động, OI, tỷ lệ long/short, funding) **không xác định được hướng** của biến động mạnh. Phần mềm vì thế không đưa tín hiệu hướng cho danh sách “sắp nóng”.
Chưa kiểm chứng: tin tức/sự kiện (niêm yết spot, mở khóa token, thông báo dự án), dữ liệu on-chain, sổ lệnh chi tiết theo thời gian.

Mã: `huong2.py` (nhãn + đặc trưng giá), `dl_met.py` (tải metrics + funding), `huong_ps.py` (đặc trưng phái sinh), `huong_ps_an.py` (từng đặc trưng), `huong_mh.py` (mô hình kết hợp).
