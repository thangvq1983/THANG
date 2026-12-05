# Tạo coin_nong/ket_luan_kiem_chung.json: số liệu cho bộ Kết luận Long/Short.
# Dữ liệu vào: feat.pkl (4.321 lần tăng nóng + chỉ số OI, tạo bởi coin_nong/nghien_cuu_oi/an.py).
import json, pickle, sys, numpy as np, pandas as pd
df = pd.DataFrame(pickle.load(open(sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-0/oi/feat.pkl', 'rb')))
SPLIT = 1751328000000
IS, OOS = (df.t < SPLIT).values, (df.t >= SPLIT).values
day = pd.to_datetime(df.t, unit='ms').dt.floor('D')
def boot(y, keep, n=2000):
    d = pd.DataFrame({'y': y[keep], 'd': day[keep].values}).dropna(); g = d.groupby('d').y.agg(['sum', 'count'])
    idx = np.random.default_rng(1).integers(0, len(g), (n, len(g)))
    m = g['sum'].values[idx].sum(1) / g['count'].values[idx].sum(1)
    return [round(float(x), 3) for x in np.percentile(m, [5, 95])]
def st(col, m):
    y = df[col].values.astype(float); k = m & ~np.isnan(y)
    return {"n": int(k.sum()), "tbR": round(float(y[k].mean()), 3), "ci90": boot(y, k)}
TEN = {"S1_short_ngay": "Short ngay khi nóng", "S2_short_can_da": "Short khi gãy cấu trúc 1h",
       "S3_short_duoi_ema20": "Short khi đóng dưới EMA20 1h", "S4_long_pha_dinh": "Long phá đỉnh 24h",
       "S5_long_hoi_ema20": "Long khi hồi về EMA20 1h"}
cl = [{"ten": v, "huong": "SHORT" if "short" in k else "LONG", "trong_mau": st(k + "@2.0", IS), "ngoai_mau": st(k + "@2.0", OOS)}
      for k, v in TEN.items()]
r72 = df.r72.values.astype(float); ok = ~np.isnan(r72)
co_so = {p: {"n": int((m & ok).sum()), "giam72": round(float(np.mean(r72[m & ok] < 0)), 3),
             "trungvi72": round(float(np.median(r72[m & ok])), 3),
             "squeeze20": round(float(np.mean(df.max_tang_72.values[m] >= 0.2)), 3)} for p, m in (("trong_mau", IS), ("ngoai_mau", OOS))}
out = {"so_su_kien": int(len(df)), "chia": "2025-07-01", "co_so": co_so, "chien_luoc": cl,
       "gop_chi_so": {"mo_ta": "Gộp 20 chỉ số (mức tăng, khối lượng, cách đỉnh, funding, tuổi coin, BTC, OI 4h/24h, OI/khối lượng, "
                               "mua/bán chủ động, long/short tài khoản & top trader) thành điểm, chọn 20% điểm cao nhất để short.",
                      "trong_mau_tbR": [0.37, 0.50], "ngoai_mau_tbR": [-0.01, 0.02],
                      "may_hoc_ngoai_mau_tbR": [-0.08, 0.10],
                      "ket_luan": "Điểm gộp đẹp trên dữ liệu dò tìm (+0,37…+0,50R/lệnh) nhưng về ≈0 trên dữ liệu mới: không phải lợi thế thật."}}
json.dump(out, open(sys.argv[2] if len(sys.argv) > 2 else '../ket_luan_kiem_chung.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False)[:1500])
