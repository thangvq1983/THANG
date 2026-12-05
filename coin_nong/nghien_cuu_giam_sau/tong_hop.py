# Tạo coin_nong/giam_sau_kiem_chung.json từ giam_sau.pkl (su_kien.py).
import json, pickle, sys, numpy as np, pandas as pd
df = pd.DataFrame(pickle.load(open(sys.argv[1], 'rb')))
SPLIT = 1751328000000
IS = (df.t < SPLIT).values; OOS = ~IS
day = pd.to_datetime(df.t, unit='ms').dt.floor('D')
def boot(y, keep, n=2000):
    d = pd.DataFrame({'y': y[keep], 'd': day[keep].values}).dropna(); g = d.groupby('d').y.agg(['sum', 'count'])
    idx = np.random.default_rng(1).integers(0, len(g), (n, len(g))); m = g['sum'].values[idx].sum(1) / g['count'].values[idx].sum(1)
    return [round(float(x), 3) for x in np.percentile(m, [5, 95])]
def st(col, m):
    y = df[col].values.astype(float); k = m & ~np.isnan(y)
    dd = pd.Series(y[k]).groupby(day[k].values).mean()
    return {"n": int(k.sum()), "so_ngay": int(dd.size), "tb": round(float(y[k].mean()), 3), "ci90": boot(y, k),
            "tb_theo_ngay": round(float(dd.mean()), 3), "ngay_duong": round(float((dd > 0).mean()), 2), "thang": round(float((y[k] > 0).mean()), 2)}
def mo_ta(m):
    g = df[m]
    return {"n": int(m.sum()), "hoi20_72h": round(float((g.max_tang_72 >= .2).mean()), 3), "hoi10_24h": round(float((g.max_tang_24 >= .1).mean()), 3),
            "cao_hon_72h": round(float((g.r72 > 0).mean()), 3), "trungvi_72h": round(float(g.r72.median()), 3),
            "giam_them20_72h": round(float((g.max_giam_72 <= -.2).mean()), 3), "cham_sl20_72h": round(float((g.max_giam_72 <= -.2).mean()), 3)}
sap = (df.btc24 < -0.03).values
NHOM = {"thi_truong_sap": sap, "rieng_coin": ~sap}
out = {"so_su_kien": int(len(df)), "so_coin": int(df.sym.nunique()), "chia": "2025-07-01",
       "dinh_nghia": "Nến 1h đóng cửa thấp hơn ≥20% so với 24 giờ trước; chỉ tính lần đầu trong 72 giờ; coin đã niêm yết ≥7 ngày. "
                     "Mọi cặp USDT-M kể cả coin đã hủy niêm yết (giá thanh lý cuối cùng được tính).",
       "nhom": {}, "chien_luoc": [], "tre": [], "ngay_lon": []}
for k, m in NHOM.items():
    out["nhom"][k] = {"tat_ca": mo_ta(m), "trong_mau": mo_ta(m & IS), "ngoai_mau": mo_ta(m & OOS),
                      "theo_do_sau": {lab: mo_ta(m & f) for lab, f in (("20-30", (df.giam24 > -0.30).values), ("30+", (df.giam24 <= -0.30).values))}}
CL = [("LONG hồi: vào ngay, giữ 72h, cắt lỗ −20% (R)", "L1_giu72_sl20", "R"),
      ("LONG hồi: vào ngay, giữ 72h, không cắt lỗ (% lãi/lỗ)", "giu72", "%"),
      ("LONG hồi: vào ngay, cắt lỗ dưới đáy 24h − 1 ATR, giữ 72h (R)", "L1_giu72_sl", "R"),
      ("LONG khi nến 1h đóng trên EMA20, chốt 2R (R)", "L2_tren_ema20@2.0", "R"),
      ("LONG khi phá đỉnh 3 nến, chốt 2R (R)", "L3_pha_cau_truc@2.0", "R"),
      ("SHORT tiếp diễn ngay, chốt 2R (R)", "S1_short_tiep@2.0", "R")]
for ten, col, dv in CL:
    out["chien_luoc"].append({"ten": ten, "don_vi": dv, "huong": "SHORT" if "SHORT" in ten else "LONG",
                              **{f"{g}_{p}": st(col, NHOM[g] & pm) for g in NHOM for p, pm in (("trong_mau", IS), ("ngoai_mau", OOS))}})
for tre, col in ((0, "L1_giu72_sl20"), (2, "tre2_sl20"), (4, "tre4_sl20"), (8, "tre8_sl20"), (12, "tre12_sl20"), (24, "tre24_sl20")):
    out["tre"].append({"gio": tre, "trong_mau": st(col, sap & IS), "ngoai_mau": st(col, sap & OOS)})
c = df[sap].assign(ngay=day[sap].dt.strftime('%Y-%m-%d'))
g = c.groupby('ngay').agg(n=('giu72', 'size'), tb=('giu72', 'mean'), btc=('btc24', 'mean')).sort_values('n', ascending=False).head(6)
out["ngay_lon"] = [{"ngay": i, "so_coin": int(r.n), "tb_giu72": round(float(r.tb), 3), "btc24": round(float(r.btc), 3)} for i, r in g.iterrows()]
m1 = ~c.ngay.isin(g.index[:1])
out["bo_ngay_lon_nhat"] = {"trong_mau": round(float(c[m1 & (c.t < SPLIT)].giu72.mean()), 3), "ngoai_mau": round(float(c[m1 & (c.t >= SPLIT)].giu72.mean()), 3)}
out["quy_tac"] = {"btc24_toi_da": -0.03, "vao_trong_gio": 2, "sl_pct": 20, "giu_gio": 72, "nguong_giam": -0.20}
json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ("nhom", "bo_ngay_lon_nhat")}, ensure_ascii=False)[:1500])
