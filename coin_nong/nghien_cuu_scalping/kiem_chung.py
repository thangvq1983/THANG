# -*- coding: utf-8 -*-
"""Kiểm chứng scalping trên nến 1 phút futures của MỘT coin (mặc định EVAAUSDT).
Dữ liệu: data.binance.vision (nến 1m tháng/ngày) + API cho phần còn thiếu, lưu thành .npy cột
  t, o, h, l, c, quote_volume, so_giao_dich, taker_buy_quote_volume.
Chạy:  python kiem_chung.py <file.npy> <SYM> <ra.json>

4 kiểu scalping kinh điển × khung 1m / 5m / 15m; vào ở giá mở nến kế tiếp, cắt lỗ/chốt lời theo ATR, thoát theo thời gian.
Chi phí: lệnh thị trường 0,05%×2 + trượt 0,02%×2 = 0,14% khứ hồi; vào limit (maker 0,02%) + thoát thị trường = 0,09%.
Chia giai đoạn: trước 01/07/2026 (trong mẫu) · 01/07/2026 → trước đợt bơm-sập 27/11/2026 (ngoài mẫu) · từ 27/11/2026 (bơm-sập)."""
import sys, json, datetime as dt
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

A = np.load(sys.argv[1]); SYM = sys.argv[2]
SPLIT = dt.datetime(2026, 7, 1, tzinfo=dt.timezone.utc).timestamp() * 1000
CRASH = dt.datetime(2026, 11, 27, tzinfo=dt.timezone.utc).timestamp() * 1000
TAKER, LIMIT = 0.0014, 0.0009


def agg(m):
    n = len(A) // m * m; x = A[:n].reshape(-1, m, 8)
    return np.stack([x[:, 0, 0], x[:, 0, 1], x[:, :, 2].max(1), x[:, :, 3].min(1), x[:, -1, 4], x[:, :, 5].sum(1), x[:, :, 6].sum(1), x[:, :, 7].sum(1)], 1)


def ema(x, n):
    k = 2 / (n + 1); out = np.empty_like(x); e = x[0]
    for i, v in enumerate(x):
        e = e + k * (v - e); out[i] = e
    return out


def roll(x, n, f):
    out = np.full_like(x, np.nan); out[n - 1:] = f(sw(x, n), axis=1); return out


def mot_khung(m, W, MB):
    a = A if m == 1 else agg(m); t, o, h, l, c, qv, nt, tb = a.T; N = len(a)
    pc = np.r_[c[0], c[:-1]]; atr = ema(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))), 27)
    tp_ = (h + l + c) / 3; vwap = roll(tp_ * qv, W, np.sum) / np.maximum(roll(qv, W, np.sum), 1e-9); dev = roll(c, W, np.std)
    hh = roll(h, 20, np.max); ll = roll(l, 20, np.min); vavg = roll(qv, W, np.mean); tbr = tb / np.maximum(qv, 1e-9)
    d = np.diff(c, prepend=c[0]); rsi = 100 - 100 / (1 + ema(np.maximum(d, 0), 13) / np.maximum(ema(np.maximum(-d, 0), 13), 1e-12))
    e20, e50 = ema(c, 20), ema(c, 50)

    def sim(sig, sl, tpd):
        res, busy = [], -1
        for i, dr in sig:
            if i <= busy or i + 1 >= N: continue
            e = o[i + 1]; s = e - dr * sl[i]; tq = e + dr * tpd[i]
            for j in range(i + 1, min(N, i + 1 + MB)):
                if dr > 0:
                    if l[j] <= s: ex = min(o[j], s); break
                    if h[j] >= tq: ex = tq; break
                else:
                    if h[j] >= s: ex = max(o[j], s); break
                    if l[j] <= tq: ex = tq; break
            else:
                j = min(N - 1, i + MB); ex = c[j]
            res.append((t[i], dr * (ex - e) / e)); busy = j
        return res

    def st(res):
        out = {}
        for lab, f in (("trong_mau", lambda x: x < SPLIT), ("ngoai_mau", lambda x: SPLIT <= x < CRASH), ("bom_sap", lambda x: x >= CRASH)):
            r = np.array([g for tt, g in res if f(tt)])
            if len(r) < 20:
                out[lab] = {"n": int(len(r))}; continue
            out[lab] = {"n": int(len(r)), "gop": round(float(r.mean() * 100), 3), "rong_taker": round(float((r - TAKER).mean() * 100), 3),
                        "rong_limit": round(float((r - LIMIT).mean() * 100), 3), "thang_taker": round(float(((r - TAKER) > 0).mean() * 100), 1)}
        return out
    ok = ~np.isnan(hh)
    z = (c - vwap) / np.maximum(dev, 1e-12)
    S = {
        "Phá đỉnh/đáy 20 nến + volume gấp 3": sorted([(i, 1) for i in np.where(ok & (c > np.r_[np.nan, hh[:-1]]) & (qv > 3 * vavg) & (tbr > 0.6))[0]]
                                                     + [(i, -1) for i in np.where(ok & (c < np.r_[np.nan, ll[:-1]]) & (qv > 3 * vavg) & (tbr < 0.4))[0]]),
        "Đánh ngược khi lệch VWAP 2,5σ": sorted([(i, -1) for i in np.where(z > 2.5)[0]] + [(i, 1) for i in np.where(z < -2.5)[0]]),
        "Theo xu hướng: hồi về EMA20": sorted([(i, 1) for i in np.where((e20 > e50) & (l <= e20) & (c > e20) & (c > o))[0]]
                                               + [(i, -1) for i in np.where((e20 < e50) & (h >= e20) & (c < e20) & (c < o))[0]]),
        "RSI cực đoan + ngoài dải 2σ": sorted([(i, 1) for i in np.where((rsi < 20) & (c < vwap - 2 * dev))[0]]
                                              + [(i, -1) for i in np.where((rsi > 80) & (c > vwap + 2 * dev))[0]]),
    }
    TPSL = {"Phá đỉnh/đáy 20 nến + volume gấp 3": (1, 1.5), "Đánh ngược khi lệch VWAP 2,5σ": (1.5, 1),
            "Theo xu hướng: hồi về EMA20": (1, 1.5), "RSI cực đoan + ngoài dải 2σ": (1, 1)}
    rows = [{"khung": f"{m}m", "kieu": k, "cat_lo_atr": TPSL[k][0], "chot_loi_atr": TPSL[k][1], "giu_toi_da_nen": MB,
             **st(sim(v, TPSL[k][0] * atr, TPSL[k][1] * atr))} for k, v in S.items()]
    return rows, float(np.nanmedian(atr / c) * 100)


out = {"sym": SYM, "tu": int(A[0, 0]), "den": int(A[-1, 0]), "so_nen_1m": int(len(A)),
       "chi_phi": {"taker_khu_hoi_pct": TAKER * 100, "limit_khu_hoi_pct": LIMIT * 100},
       "giai_doan": {"trong_mau": "trước 01/07/2026", "ngoai_mau": "01/07/2026 → 26/11/2026", "bom_sap": "từ 27/11/2026 (đợt bơm rồi sập)"},
       "ket_qua": [], "atr_pct": {}}
for m, W, MB in ((1, 60, 30), (5, 48, 12), (15, 32, 8)):
    r, a = mot_khung(m, W, MB); out["ket_qua"] += r; out["atr_pct"][f"{m}m"] = round(a, 3)
# biến động theo giờ trong ngày (giờ Việt Nam): biên độ nến 1m trung bình
t = A[:, 0]; rng = (A[:, 2] - A[:, 3]) / A[:, 4]
gio = ((t // 3_600_000) + 7) % 24
out["bien_do_theo_gio"] = [round(float(np.median(rng[gio == g]) * 100), 3) for g in range(24)]
ok_taker = [r for r in out["ket_qua"] if all(r[p].get("rong_taker", -1) > 0 for p in ("trong_mau", "ngoai_mau"))]
ok_limit = [r for r in out["ket_qua"] if all(r[p].get("rong_limit", -1) > 0 for p in ("trong_mau", "ngoai_mau"))]
out["ket_luan"] = ("Không có kiểu scalping nào có lãi sau phí ở CẢ HAI giai đoạn – kể cả khi vào bằng lệnh limit. "
                   "Lãi gộp (trước phí) quanh 0: biến động ngắn hạn của coin này gần như ngẫu nhiên, phí sàn là khoản lỗ chắc chắn."
                   if not ok_taker and not ok_limit else
                   "Có kiểu đạt lãi sau phí ở cả hai giai đoạn: " + ", ".join(f"{r['kieu']} ({r['khung']})" for r in ok_taker + ok_limit))
json.dump(out, open(sys.argv[3], "w"), ensure_ascii=False, indent=1)
print(out["ket_luan"]); print(out["atr_pct"]); print(out["bien_do_theo_gio"])
