# Kiểm chứng: biến động giá sau tin niêm yết / hủy niêm yết của Binance (bản 1.26.0)

## Dữ liệu
- **Tin**: toàn bộ thông báo công khai của Binance (API `bapi/composite/v1/public/cms/article/list/query`).
  Mục 48 (niêm yết) có 2.312 bài, mục 161 (hủy niêm yết) có 447 bài. Script: `fetch.py`.
- **Phân loại**: `classify.py`. Chỉ giữ coin đã có hợp đồng vĩnh cửu USDT ít nhất 1 ngày trước tin. Từ 2024-01 có:
  - hủy niêm yết spot 66,
  - thêm vào Earn 58,
  - hủy futures 41,
  - niêm yết spot 32,
  - HODLer 28,
  - Launchpool 5.
- **Giá**: nến 1 phút futures (data.binance.vision) từ ngày −1 đến ngày +2 quanh tin (`dl1m.py`), và funding thật (`dlf.py`).
- **Chia giai đoạn**: “trong mẫu” là 2024-01..2025-06, “ngoài mẫu” là 2025-07..2026-11.
- **Chi phí**: phí và trượt giá 0,3% mỗi vòng, cộng funding thật (lệnh short trả funding khi funding âm).
- **Cắt lỗ**: kiểm tra trên giá cao nhất của từng nến 1 phút. Nếu chạm thì coi như khớp ở mức cắt lỗ, hoặc ở giá mở nếu nến mở vượt mức cắt lỗ.

## Kết quả (`an.py`, `sim.py`, `rob.py`, `final.py`)
| Kịch bản | Giai đoạn 1 (2024-01..2025-06) | Giai đoạn 2 (2025-07..2026-11) |
|---|---|---|
| Tin tốt: giá ngay sau 1 phút | trung vị +4,6% (niêm yết spot +8,4%) | – |
| Hủy spot: giá ngay sau 1 phút | trung vị −11,7% | – |
| **SHORT hủy spot, vào +60 phút, giữ 8 giờ, cắt lỗ 15%** | **+4,1%/lệnh**, thắng 57%, 21 lệnh / 11 tin, KTC90 [−0,9; +10,4] | **+6,2%/lệnh**, thắng 69%, 45 lệnh / 13 tin, KTC90 [+2,3; +9,8] |
| … vào +30 phút | +5,4% | +7,0% |
| … vào +120 phút | +4,0% | +3,7% |
| … vào +5 phút, giữ 4 giờ | gộp: +1,2%, KTC90 [−2,5; +5,4] – không có lợi thế | |
| SHORT “xả” sau tin tốt, vào +60 phút, giữ 4 giờ | +1,7% (cắt lỗ 10%) | +1,9%, KTC90 [−0,8; +4,0] – không chắc chắn |

KTC90 là khoảng tin cậy 90% bootstrap. Phép bootstrap lấy mẫu theo **tin**, không theo coin, vì một tin thường hủy niêm yết nhiều coin cùng lúc và giá các coin đó cùng chiều.

## Hạn chế (đọc kỹ)
- **Mẫu nhỏ**: chỉ có 24 tin hủy niêm yết spot độc lập. Ở giai đoạn 1, khoảng tin cậy vẫn chứa 0.
- **Có lựa chọn sau khi xem dữ liệu**: thời gian giữ 8 giờ và mức cắt lỗ 15% được chọn sau khi đã xem cả hai giai đoạn.
  Các lựa chọn lân cận đều dương: vào sau 30, 60 hoặc 120 phút; giữ 2, 4, 8 hoặc 12 giờ; cắt lỗ 10%, 15% hoặc 20%. Không cắt lỗ thì có lệnh thua rất nặng, vì có coin bị đẩy giá sau tin.
- Thiếu dữ liệu funding của 4 lệnh, vì hợp đồng đã bị hủy sau đó.
- Khi đông người cùng short, funding có thể âm sâu và chi phí vay tăng. Kết quả trên đã trừ funding thật trong quá khứ.

Kết luận: đây là **kịch bản duy nhất** trong toàn bộ nghiên cứu của phần mềm còn dương ở cả hai giai đoạn sau khi trừ chi phí. Lợi thế có điều kiện và mẫu nhỏ, nên chỉ dùng với rủi ro nhỏ (≤1% vốn/lệnh) và luôn đặt cắt lỗ.

Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.
