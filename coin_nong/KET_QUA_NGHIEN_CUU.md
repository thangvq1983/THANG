# Nghiên cứu COIN TĂNG NÓNG trên Binance Futures (USDT-M)

Chạy lại toàn bộ: `python -m coin_nong.nghien_cuu` (cần `numpy`, tải ~700 MB, 10–20 phút) → ghi `coin_nong/thong_ke.json`.

## Dữ liệu và định nghĩa
- **Mọi** cặp USDT perpetual có trên data.binance.vision, **gồm cả cặp đã hủy niêm yết** (tránh lỗi chỉ nhìn coin còn sống), nến 1h 2024-01 → 2026-11.
- **Một lần tăng nóng**: nến 1h đóng cửa cao hơn ≥ 30% so với giá đóng 24 giờ trước; chỉ tính lần đầu trong 72 giờ; coin đã niêm yết ≥ 7 ngày (theo ngày niêm yết thật).
- Kết quả: **4.325 lần tăng nóng của 650 coin**.
- Chi phí khi mô phỏng lệnh: phí taker 0,05% + trượt giá 0,1% mỗi chiều, funding thật theo từng kỳ. Vào lệnh ở giá mở nến kế tiếp; nến chạm cả cắt lỗ và chốt lời thì tính là cắt lỗ; giá nhảy qua cắt lỗ thì khớp ở giá mở.
- Kiểm chứng walk-forward: **trong mẫu** 2024-01..2025-06, **ngoài mẫu** 2025-07..2026-11.

## Sau khi tăng nóng, giá đi đâu? (tính từ giá mở nến kế tiếp)

| Nhóm | Số lần | Thấp hơn sau 24h / 72h / 7 ngày | Trung vị 24h / 72h / 7 ngày | Còn tăng thêm ≥20% / ≥50% trong 72h |
|---|---|---|---|---|
| Tất cả | 4.325 | 65% / 67% / 68% | −5,4% / −8,8% / −11,8% | 42% / 16% |
| Tăng 30–50% | 4.009 | 65% / 66% / 67% | −5,2% / −8,1% / −10,8% | 41% / 16% |
| Tăng 50–100% | 274 | 72% / 76% / 78% | −11,9% / −18,0% / −22,7% | 47% / 21% |
| Tăng ≥100% | 42 | 69% / 81% / 88% | −10,8% / −27,9% / −39,9% | 67% / 38% |

Trung vị giảm rõ, nhưng **trung bình gần 0** vì phần đuôi phải rất dày: cứ 10 lần thì khoảng 4 lần giá còn tăng thêm ≥ 20% trước khi (có thể) giảm. Short với cắt lỗ gần bị quét; short với cắt lỗ xa thì khối lượng phải rất nhỏ.

## Các cách đánh đã kiểm chứng (chốt lời 2R; R = số lần rủi ro; trung bình mỗi lệnh sau chi phí)

| Cách đánh | Trong mẫu | Ngoài mẫu |
|---|---|---|
| Short ngay khi phát hiện | −0,082R | −0,111R (t = −4,6) |
| Short khi cạn đà (gãy cấu trúc 1h) – logic cũ của phần mềm | −0,068R | −0,041R (t = −2,3) |
| Short khi đóng dưới EMA20 1h | −0,115R | −0,009R |
| Long khi hồi về EMA20 1h | −0,052R | −0,096R (t = −3,9) |
| Short trễ 24h nếu đà đã yếu | −0,048R | −0,034R (t = −2,2) |

Chốt lời 1,5R và 3R cho kết quả tương tự (bảng đầy đủ trên trang `/coin-nong`). Đã thử thêm long phá đỉnh, short đỉnh thấp hơn ngày 2 và nhiều bộ lọc: phương án lọc tốt nhất trong mẫu (+0,25R) chỉ còn +0,015R ngoài mẫu – tức là trùng hợp do dò tìm. **Kết luận: không có cách đánh coin nóng nào có lãi ổn định sau chi phí.**

## Điều đứng vững ở cả hai giai đoạn: khi nào KHÔNG short
- **Funding ≥ 0,05%/kỳ** lúc tăng nóng: short giữ 7 ngày lỗ trung bình ở cả hai giai đoạn (đám đông long trả phí cao nhưng giá vẫn bị kéo tiếp).
- **Volume 24h < 20 triệu USDT**: short lỗ trung bình ở cả hai giai đoạn; trượt giá thực tế còn lớn hơn mức giả định.
- Kết quả theo tuổi coin không ổn định giữa hai giai đoạn → chỉ dùng làm cảnh báo (coin < 60 ngày).

## Phần mềm dùng kết quả này thế nào
- Trang **🔥 Coin tăng nóng** (`/coin-nong`, quét mỗi 5 phút): với mỗi coin đang tăng ≥ 30%/24h, tìm nhóm lịch sử giống nhất (độ lớn đợt tăng, funding, thanh khoản, tuổi coin; lùi về nhóm rộng hơn khi < 40 mẫu) và cho xem: tỷ lệ giảm, trung vị, xác suất còn tăng thêm 20% / 50%, xác suất giá chạm mức cắt lỗ short gợi ý (đỉnh 24h + 2 ATR 1h) và giá trị lệnh tối đa để chỉ mất 1% vốn.
- Nhãn: **KHÔNG SHORT** (vi phạm luật trên) hoặc **CHỈ THAM KHẢO**. Phần mềm **không** đưa ra nhãn “đủ điều kiện” cho coin nóng nữa.
- Bộ 6 tiêu chí (`quet6`, cả APK): nhãn cũ “ĐỦ ĐIỀU KIỆN” đổi thành **“CẠN ĐÀ – CHƯA CÓ LỢI THẾ”**; thêm hai luật NGUY HIỂM ở trên.
- Bộ Long/Short (`longshort`, module 5): chặn short coin nóng khi funding ≥ 0,05%/8h hoặc volume 24h < 20 triệu USDT.

Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.
