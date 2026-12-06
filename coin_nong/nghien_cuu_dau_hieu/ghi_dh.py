# Ghi coin_nong/dau_hieu_kiem_chung.json từ obs2.pkl + fund4.pkl + kq_dh.pkl
import pickle, json, numpy as np, pandas as pd
cols, rows = pickle.load(open("obs2.pkl","rb")); d = pd.DataFrame(rows, columns=cols)
F4, _ = pickle.load(open("fund4.pkl","rb"))
d["ngay"] = d.t // 86_400_000; CUT = pd.Timestamp("2025-07-01").value // 1_000_000; d["gd"] = np.where(d.t < CUT, "A", "B")
d["ret4"] = d.c4/d.ent-1; d["short4"] = -d.ret4 - 0.0030 + F4   # phí 2 chiều + trượt giá thực tế 0,30%
for k in ["r24","vsurge","f"]: d["p_"+k] = d.groupby("t")[k].rank(pct=True)
rng = np.random.default_rng(3)
def ci(x, g, B=1000):
    s = pd.DataFrame({"x": x, "g": g}).groupby("g").x.agg(["sum","count"]); S, N = s["sum"].values, s["count"].values; n=len(S)
    bs=[S[j].sum()/N[j].sum() for j in (rng.integers(0,n,n) for _ in range(B))]; return [round(float(v)*100, 2) for v in np.percentile(bs,[2.5,97.5])]
def tk(m):
    o = {}
    for g, ten in (("A","truoc"),("B","sau")):
        x = d[m & (d.gd==g)]
        o[ten] = {"n": int(len(x)), "giam4": round(float((x.ret4<0).mean()), 3), "tb4": round(float(x.ret4.mean())*100, 2), "ci4": ci(x.ret4.values, x.ngay.values),
                  "short": round(float(x.short4.mean())*100, 2), "ci_short": ci(x.short4.values, x.ngay.values)}
    return o
s1 = d.p_r24 >= 0.9; s2 = d.p_vsurge >= 0.9; s3 = d.p_f <= 0.1; dem = s1.astype(int)+s2.astype(int)+s3.astype(int)
kq = pickle.load(open("kq_dh.pkl","rb"))
def nhat(r):
    o = {"ten": r["ten"]}
    for g, ten in (("A","truoc"),("B","sau")):
        o[ten] = {"n": r[g]["n"], **{f"len{h}": round(r[g][h]["up"], 3) for h in (4,24,72)}}
    s = []
    for h in (4,24,72):
        a, b = r["A"][h]["eci"], r["B"][h]["eci"]
        sa = 1 if a[0] > 0 else -1 if a[1] < 0 else 0; sb = 1 if b[0] > 0 else -1 if b[1] < 0 else 0
        if sa == sb != 0: s.append(f"{h}h {'mạnh hơn' if sa > 0 else 'yếu hơn'} thị trường")
    o["on_dinh"] = s
    return o
J = {
 "dinh_nghia": "Lúc 00:00 và 12:00 UTC mỗi ngày, mọi coin USDT vĩnh cửu Binance có volume 24h ≥ 20 triệu USDT (2024-01 → 2026-11, gồm coin đã hủy niêm yết). Xếp hạng so với các coin khác cùng thời điểm. Đo giá sau 4h, 24h, 72h.",
 "so_quan_sat": int(len(d)), "so_coin": int(d.sym.nunique()),
 "giai_doan": "trước = 2024-01 → 2025-06 (phần lớn thị trường tăng) · sau = 2025-07 → 2026-11 (phần lớn thị trường giảm)",
 "chi_phi": "Lệnh short thử: vào ngay, đóng sau 4 giờ, trừ phí + trượt giá 0,30% (2 chiều) và funding THẬT trong 4 giờ đó.",
 "moc": {"ten": "Mọi coin (mốc so sánh)", **tk(d.ent > 0)},
 "dau_hieu": [
   {"ma": "tang24", "ten": "Tăng mạnh nhất 24h", "dk": "thay đổi 24h thuộc 10% coin tăng mạnh nhất", **tk(s1)},
   {"ma": "vol", "ten": "Volume đột biến", "dk": "volume 24h so với trung bình 7 ngày trước thuộc 10% cao nhất", **tk(s2)},
   {"ma": "fund", "ten": "Funding âm nhất", "dk": "funding thuộc 10% thấp nhất (đám đông short nặng nhất)", **tk(s3)}],
 "muc": [{"ma": "2", "ten": "Có 2/3 dấu hiệu", **tk(dem == 2)}, {"ma": "3", "ten": "Đủ 3/3 dấu hiệu", **tk(dem == 3)}, {"ma": "≥2", "ten": "Từ 2 dấu hiệu", **tk(dem >= 2)}],
 "da_thu": [nhat(r) for r in kq[1:]],
 "so_da_thu": len(kq) - 1,
 "sap_tang": "Đã thử 40 điều kiện (giá, đà, EMA, RSI, mua/bán chủ động, volume, đỉnh/đáy 7 và 30 ngày, biến động, funding). KHÔNG điều kiện nào cho giá cao hơn ổn định ở cả hai giai đoạn. Vì vậy phần mềm KHÔNG báo \"sắp tăng\" (trừ tín hiệu long hồi khi cả thị trường sập đã có từ 2.2).",
 "ket_luan": "Ba dấu hiệu báo trước giá GIẢM trong 4 giờ tới ở cả hai giai đoạn: coin tăng mạnh nhất 24h, volume đột biến, funding âm nhất. Có từ 2 dấu hiệu: khoảng 58–59% số lần giá thấp hơn sau 4h (bình thường 53%); đủ 3: 61–67%. Nhưng mức giảm nhỏ (0,3–1%) và funding âm làm người short phải trả phí, nên short theo dấu hiệu này CHƯA có lãi chắc chắn sau phí + funding. Dùng để CẢNH BÁO (đừng long đuổi, cân nhắc chốt lời lệnh long), không phải lệnh short. Lưu ý: ba dấu hiệu được chọn sau khi xem kết quả của 40 điều kiện, nên có thể bị thổi phồng."
}
json.dump(J, open("/home/user/thang/coin_nong/dau_hieu_kiem_chung.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(J["muc"], ensure_ascii=False)); print(json.dumps(J["moc"], ensure_ascii=False))
