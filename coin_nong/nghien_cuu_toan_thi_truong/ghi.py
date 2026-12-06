# Gộp kết quả thành coin_nong/tong_hop_kiem_chung.json (phần mềm đọc file này để hiện trang Kiểm chứng)
import json, pickle
cols, rows = pickle.load(open("/tmp/claude-0/all/obs.pkl", "rb"))
q = json.load(open("/tmp/claude-0/all/kq_quy_tac.json")); ph = json.load(open("/tmp/claude-0/all/kq_phieu.json")); hl = json.load(open("/tmp/claude-0/all/kq_hl.json"))
TEN = {
 "Mốc: LONG mọi coin": "Mốc so sánh: LONG mọi coin", "Mốc: SHORT mọi coin": "Mốc so sánh: SHORT mọi coin",
 "A Xu hướng: giá>EMA20d & r7>0 → LONG": "Theo xu hướng: giá trên EMA 20 ngày và tăng 7 ngày → LONG",
 "A Xu hướng: giá<EMA20d & r7<0 → SHORT": "Theo xu hướng: giá dưới EMA 20 ngày và giảm 7 ngày → SHORT",
 "B Đà 7d: top 10% → LONG": "Theo đà: 10% coin tăng mạnh nhất 7 ngày → LONG",
 "B Đà 7d: đáy 10% → SHORT": "Theo đà: 10% coin giảm mạnh nhất 7 ngày → SHORT",
 "B' Đảo 7d: đáy 10% → LONG": "Bắt đáy: 10% coin giảm mạnh nhất 7 ngày → LONG",
 "B' Đảo 7d: top 10% → SHORT": "Bắt đỉnh: 10% coin tăng mạnh nhất 7 ngày → SHORT",
 "C Đảo 1d: đáy 10% → LONG": "Bắt đáy: 10% coin giảm mạnh nhất 24h → LONG",
 "C Đảo 1d: top 10% → SHORT": "Bắt đỉnh: 10% coin tăng mạnh nhất 24h → SHORT",
 "D Funding ≤ -0,05% → LONG": "Funding ≤ −0,05% (đám đông short) → LONG",
 "D Funding ≥ +0,05% → SHORT": "Funding ≥ +0,05% (đám đông long) → SHORT",
 "D' Funding thấp 10% → LONG": "10% coin funding thấp nhất → LONG",
 "D' Funding cao 10% → SHORT": "10% coin funding cao nhất → SHORT",
 "E Taker mua cao 10% → LONG": "10% coin mua chủ động mạnh nhất → LONG",
 "E Taker mua thấp 10% → SHORT": "10% coin bán chủ động mạnh nhất → SHORT",
 "F Vol x3 & r1>0 → LONG": "Khối lượng gấp 3 và giá tăng 24h → LONG",
 "F Vol x3 & r1<0 → SHORT": "Khối lượng gấp 3 và giá giảm 24h → SHORT",
 "G Đỉnh 30d (pos30≥0,98) → LONG": "Giá ở đỉnh 30 ngày → LONG",
 "G Đáy 30d (pos30≤0,02) → SHORT": "Giá ở đáy 30 ngày → SHORT",
 "H Thị trường: độ rộng>60% & BTC>EMA → LONG": "Thị trường tăng (>60% coin trên EMA, BTC trên EMA) → LONG mọi coin",
 "H Thị trường: độ rộng<40% & BTC<EMA → SHORT": "Thị trường giảm (<40% coin trên EMA, BTC dưới EMA) → SHORT mọi coin",
 "H BTC thôi: BTC>EMA → LONG BTC": "BTC trên EMA 20 ngày → LONG BTC", "H BTC<EMA → SHORT BTC": "BTC dưới EMA 20 ngày → SHORT BTC"}
for r in q:
    r["ten"] = TEN.get(r["ten"], r["ten"])
for r in ph:
    r["ten"] = r["ten"].replace("Phiếu", "Tổng phiếu")
on = lambda r: r.get("IS") and r.get("OOS") and r["IS"]["ci"][0] > 0 and r["OOS"]["ci"][0] > 0
on2 = lambda r: r.get("A") and r.get("B") and r["A"]["ci"][0] > 0 and r["B"]["ci"][0] > 0
qt = [r for r in q if not r["ten"].startswith("Mốc")]
out = {
    "dinh_nghia": "Mỗi ngày lúc 00:00 UTC, với mọi coin có volume 24h ≥ 20 triệu USDT: áp dụng quy tắc, giữ lệnh 24 giờ.",
    "chi_phi": "Đã trừ phí + trượt giá 0,12% mỗi lệnh và funding thật trong lúc giữ lệnh. Khoảng tin cậy 95% tính theo NGÀY (gộp các lệnh cùng ngày) để không bị thổi phồng.",
    "giai_doan": "trong mẫu 2024-01 → 2025-06 · ngoài mẫu 2025-07 → 2026-11",
    "so_quan_sat": len(rows), "so_coin": len(set(r[0] for r in rows)), "so_ngay": len(set(r[1] for r in rows)),
    "moc": [r for r in q if r["ten"].startswith("Mốc")],
    "quy_tac": qt,
    "so_dat": sum(1 for r in qt if on(r)),
    "phieu": {"ket_qua": ph, "so_dat": sum(1 for r in ph if on(r)),
              "tom_tat": "gộp phiếu không có lãi ổn định qua kiểm chứng (lỗ trước 07/2025, chỉ lãi sau đó)"},
    "san_khac": {"giai_doan": f"03/2026 → 11/2026, {hl['so_coin']} coin có ở cả Binance và Hyperliquid, {hl['n']:,} lần quyết định",
                 "ket_qua": hl["ket_qua"], "so_dat": sum(1 for r in hl["ket_qua"] if on2(r)),
                 "tom_tat": "Chỉ Hyperliquid cho tải lịch sử funding đủ dài. Không cách nào có lãi chắc chắn ở cả hai nửa giai đoạn – "
                            "số liệu các sàn khác trong phần mềm để MÔ TẢ thị trường, không phải tín hiệu."},
}
out["ket_luan"] = (f"{out['so_dat']}/{len(qt)} quy tắc và {out['phieu']['so_dat']}/{len(ph)} cách gộp phiếu có lãi chắc chắn (khoảng tin cậy > 0) ở cả hai giai đoạn. "
                   "Vì vậy với coin không có tín hiệu riêng, quyết định cuối là CHỜ – phiếu tổng hợp chỉ để tham khảo. "
                   "LONG / SHORT chỉ đến từ: tín hiệu SHORT coin nóng gãy đà, tin hủy niêm yết spot, long hồi khi cả thị trường sập.")
json.dump(out, open("/home/user/thang/coin_nong/tong_hop_kiem_chung.json", "w"), ensure_ascii=False, indent=1)
print(out["ket_luan"]); print(out["san_khac"]["giai_doan"], out["san_khac"]["so_dat"])
