# Kết quả kiểm chứng lịch sử (backtest) – 05/2026 → 10/2026

**Cách làm.** Chạy lại đúng code của phần mềm (bản 1.14) trên dữ liệu futures thật của Binance (data.binance.vision):
- 120 coin (top khối lượng hiện tại), mỗi giờ một lượt quét, tổng 72.438 lượt đánh giá.
- Tại mỗi giờ, phần mềm chỉ thấy dữ liệu đã có trước đó: nến 15m/1h/4h/1d, OI, long/short tài khoản và top trader,
  taker, funding.
- Mỗi tín hiệu được mô phỏng 24 giờ bằng nến 15 phút, theo đúng kế hoạch của phần mềm: khớp vùng vào, TP1 chốt 50% rồi
  dời về hòa vốn, TP2, SL. Nếu cùng một nến chạm cả SL và TP thì tính SL.
- Mỗi coin và mỗi chiều chỉ tính 1 lần trong 4 giờ.

**Chưa tính:** phí giao dịch và funding (thực tế còn kém hơn khoảng 0.03–0.05R mỗi lệnh), sổ lệnh và lệnh khớp lịch sử,
sàn khác, tin tức, thanh lý. Danh sách coin là các coin đang phổ biến hiện nay, nên có thiên lệch "coin sống sót".

## Kết luận chính

| Nhóm | Số tín hiệu | Lệnh khớp | Thắng | R trung bình | Giá sau 12h (theo chiều lệnh) |
|---|---|---|---|---|---|
| SHORT – tất cả ứng viên | 2 356 | 1 896 | 37% | −0.07 | −0.42% |
| SHORT – lọc BTC (không short khi BTC tăng mạnh) | 2 011 | 1 585 | 40% | −0.01 | −0.11% |
| SHORT – khi BTC tăng mạnh | 383 | 334 | 27% | **−0.28** | **−2.16%** |
| SHORT – nhãn CÂN NHẮC SHORT | 17 | 10 | 50% | +0.11 | +1.36% (quá ít mẫu) |
| LONG – tất cả ứng viên | 25 539 | 19 560 | 49% | −0.02 | +0.05% |
| LONG – nhãn CÂN NHẮC LONG | 1 001 | 676 | 48% | −0.02 | −0.16% |
| LONG – "đã xác nhận" (quy tắc 1.14) | 10 | 10 | 30% | −0.33 | −1.74% |

1. **Chưa lớp phân tích nào cho lợi thế ổn định.** Chia theo điểm tổng hợp, điểm bộ quét, hướng kỹ thuật, đồng thuận đa
   khung, khung 4h, dòng tiền (CVD + top trader), vùng vào lệnh hay xác nhận nến 1h, R trung bình đều quanh 0. Một số nhóm
   nhỏ có số dương nhưng không lặp lại ở giai đoạn sau.
2. **Thử nhiều bộ quy tắc trên mỗi chiều, rồi kiểm tra ngoài mẫu.** Chọn bộ quy tắc tốt nhất trên tháng 5–7, đạt
   +0.2 đến +0.7R mỗi lệnh. Áp đúng bộ quy tắc đó vào tháng 8–10 thì còn −0.23 đến +0.01R. Đây là dấu hiệu điển hình
   của "khớp quá mức" vào dữ liệu quá khứ, chứ không phải lợi thế thật.
3. **Điều có bằng chứng rõ nhất là lọc BTC cho lệnh SHORT.** Short altcoin khi BTC đang tăng mạnh thì R trung bình
   −0.28 và giá đi ngược trung bình 2–4%. Bộ lọc này đã có sẵn (`loc_btc: true`) và nên luôn bật.
4. **Quy tắc "đã xác nhận" bản 1.14 quá chặt.** Trong 6 tháng chỉ có 10 tín hiệu LONG (thua 7) và 0 tín hiệu SHORT.
   Số mẫu quá ít để đánh giá, và không tốt hơn ngẫu nhiên.

**Ý nghĩa với người dùng.** Phần mềm hữu ích để **lọc và quan sát** thị trường: coin nào đang biến động, OI, funding,
long/short, cấu trúc giá, kế hoạch SL/TP mẫu. Nhưng **tín hiệu của nó chưa được chứng minh là có lợi thế để vào lệnh**.
Nếu vẫn giao dịch theo tín hiệu, chỉ dùng số tiền rất nhỏ, luôn đặt SL, và theo dõi trang **Kiểm chứng** trên chính máy
của bạn.

Tệp chi tiết: `ket_qua_chi_tiet_2026-05_2026-10.txt` (mọi nhóm), `tim_quy_tac_ngoai_mau_2026-05_2026-10.txt`
(bộ quy tắc tốt nhất trong mẫu và kết quả ngoài mẫu).

Chạy lại:
```
python backtest/tai_du_lieu.py --thu-muc /tmp/bt --tu 2026-05 --den 2026-10
python backtest/chay.py --thu-muc /tmp/bt --tu 2026-05-01 --den 2026-11-01 --ra kq.jsonl
python backtest/phan_tich.py kq.jsonl
```
