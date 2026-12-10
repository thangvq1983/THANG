# Bẫy lệnh – đặt lệnh chờ bắt đỉnh / bắt đáy (kiểm chứng 12/2026)

Dữ liệu: nến 1h 935 cặp USDT-M Binance (gồm coin đã hủy niêm yết), 2024-01 → 2026-11; chỉ coin có volume 24h ≥ 20 triệu USDT.
Trước 01/07/2025 = giai đoạn tìm quy tắc, từ 01/07/2025 = giai đoạn kiểm tra.

Cách thử: cứ 24 giờ đặt một lệnh chờ, hiệu lực 24 giờ.
- Bắt đáy: mua limit tại (đáy N giờ − a×ATR). Bắt đỉnh: bán limit tại (đỉnh N giờ + a×ATR).
- N ∈ {24, 72, 168}, a ∈ {0; 0,5; 1; 2}, cắt lỗ b×ATR (b = 1, 2), chốt lời 1R hoặc 2R, giữ tối đa 24 giờ.
- Phí: maker 0,02% lúc vào + taker 0,05% lúc ra + trượt giá 0,05%. Nến khớp lệnh mà chạm cắt lỗ thì tính thua.

Kết quả:
- `bay.py`: **0/96** cấu hình có lãi ở giai đoạn kiểm tra.
  - Bắt đáy lỗ nặng: khoảng −0,24R mỗi lệnh.
  - Bắt đỉnh gần hòa vốn nhưng vẫn âm: tốt nhất −0,02 đến −0,04R.
- `bay_xu_huong.py`: chỉ bắt đáy khi giá trên EMA 7 ngày, chỉ bắt đỉnh khi giá dưới EMA 7 ngày. Kết quả **0/16** cấu hình có lãi.

Lý do: lệnh chờ ở đỉnh/đáy dễ khớp nhất đúng lúc giá đang phá vỡ thật (gọi là "lựa chọn bất lợi"). Lần bị "quét rồi quay đầu" và lần phá vỡ thật xảy ra gần ngang nhau, nên sau phí là lỗ.
