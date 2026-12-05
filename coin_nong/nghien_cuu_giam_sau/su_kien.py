# -*- coding: utf-8 -*-
"""Nghiên cứu COIN GIẢM SÂU: sau khi giảm mạnh trong 24h, giá có hồi mạnh không? Có cách LONG hồi nào có lãi sau phí?
Dữ liệu: nến 1h mọi cặp USDT-M (gồm đã hủy niêm yết) 2024-01 → 2026-11 (thư mục k/ và f/ như coin_nong/nghien_cuu.py).
Chạy:  python su_kien.py <thư mục dữ liệu> <ra.pkl>"""
import os, sys, pickle, glob, json
import numpy as np
from multiprocessing import Pool

H = 3_600_000; D = 24 * H
FEE = 2 * (0.05 + 0.10) / 100
EXCL = {"XAUUSDT", "XAGUSDT", "PAXGUSDT", "XAUTUSDT", "USDCUSDT", "FDUSDUSDT", "BTCDOMUSDT"}
THR = -0.20                      # ghi mọi lần giảm ≥20%/24h; ngưỡng sâu hơn lọc lúc phân tích
DIR = sys.argv[1] if len(sys.argv) > 1 else "."


def ema(x, n):
    k = 2 / (n + 1); out = np.empty_like(x); e = x[0]
    for i, v in enumerate(x):
        e = v if i == 0 else e + k * (v - e); out[i] = e
    return out


def atr(a, n=14):
    h, l, c = a[:, 2], a[:, 3], a[:, 4]
    pc = np.concatenate([[c[0]], c[:-1]])
    return ema(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))), 2 * n - 1)


def fsum(fr, t0, t1):
    if not len(fr): return 0.0
    m = (fr[:, 0] > t0) & (fr[:, 0] <= t1); return float(fr[m, 1].sum())


def sim(a, fr, s, d, sl, tp_r, max_h=72):
    if s >= len(a): return None
    e = a[s, 1]; risk = abs(e - sl)
    if risk <= 0 or (sl - e) * d >= 0: return None
    tp = e + d * tp_r * risk if tp_r else None
    end = min(len(a), s + max_h)
    for j in range(s, end):
        o, h, l, c = a[j, 1:5]
        if d > 0: hit = min(o, sl) if l <= sl else (tp if tp and h >= tp else None)
        else: hit = max(o, sl) if h >= sl else (tp if tp and l <= tp else None)
        if hit is None and j == end - 1: hit = c
        if hit is not None:
            pnl = d * (hit - e) - e * FEE - d * fsum(fr, a[s, 0], a[j, 0] + H) * e
            return pnl / risk
    return None


def one(path):
    sym = os.path.basename(path)[:-4]
    if sym in EXCL: return []
    a = np.load(path)
    if len(a) < 24 * 14: return []
    fp = os.path.join(DIR, "f", sym + ".npy"); fr = np.load(fp) if os.path.exists(fp) else np.zeros((0, 2))
    btc = BTC
    c, t, qv = a[:, 4], a[:, 0], a[:, 5]
    e20 = ema(c, 20); at = atr(a)
    out, last = [], -10**9
    for i in range(24 * 7, len(a) - 1):
        if t[i] - t[i - 24] != D: continue
        r = c[i] / c[i - 24] - 1
        if r > THR or i - last <= 72: continue
        last = i
        v24 = qv[i - 23:i + 1].sum(); prev = qv[max(0, i - 191):i - 23]; vavg = prev.sum() / max(1, len(prev) / 24)
        hi7 = a[max(0, i - 167):i + 1, 2].max(); hi30 = a[max(0, i - 719):i + 1, 2].max(); lo24 = a[i - 23:i + 1, 3].min()
        fl = fr[fr[:, 0] <= t[i], 1] if len(fr) else []
        bi = btc.get(int(t[i]))
        f = {"sym": sym, "t": int(t[i]), "giam24": r, "giam4": c[i] / c[i - 4] - 1, "tu_dinh7": c[i] / hi7 - 1, "tu_dinh30": c[i] / hi30 - 1,
             "cach_day24": c[i] / lo24 - 1, "vol_x": v24 / vavg if vavg else 99, "vol24": v24,
             "taker": a[i - 23:i + 1, 6].sum() / v24 if v24 else 0.5, "taker4": a[i - 3:i + 1, 6].sum() / max(1e-9, qv[i - 3:i + 1].sum()),
             "funding": float(fl[-1]) if len(fl) else 0.0, "tuoi": (t[i] - t[0]) / D,
             "btc24": (BTCC[bi] / BTCC[bi - 24] - 1) if bi is not None and bi >= 24 else 0.0,
             "duoi_ema20": c[i] / e20[i] - 1, "atr_pct": at[i] / c[i],
             "rau_duoi": (min(a[i, 1], c[i]) - a[i, 3]) / max(1e-12, a[i, 2] - a[i, 3])}
        e = a[i + 1, 1]
        da_huy = t[-1] < BTC_END - 2 * D            # coin đã bị hủy niêm yết: lấy giá cuối cùng (không bỏ sót cú rơi cuối)
        f["da_huy"] = bool(da_huy and i + 168 >= len(a))
        for h in (4, 24, 72, 168):
            j = i + h
            f[f"r{h}"] = a[j, 4] / e - 1 if j < len(a) else (a[-1, 4] / e - 1 if da_huy else np.nan)
        w = a[i + 1:i + 73]
        f["max_tang_72"] = w[:, 2].max() / e - 1; f["max_giam_72"] = w[:, 3].min() / e - 1
        w24 = a[i + 1:i + 25]
        f["max_tang_24"] = w24[:, 2].max() / e - 1; f["max_giam_24"] = w24[:, 3].min() / e - 1
        # ---- cách vào lệnh (LONG hồi; SHORT tiếp diễn để so sánh)
        sl_l = lo24 - 1.0 * at[i]
        for tp in (1.5, 2.0, 3.0):
            f[f"L1_ngay@{tp}"] = sim(a, fr, i + 1, 1, min(sl_l, e * 0.999), tp)
        # L2: chờ tối đa 24h tới nến 1h đóng TRÊN EMA20 (đảo chiều), SL dưới đáy thấp nhất từ sự kiện - 1 ATR
        # L3: chờ nến 1h đóng trên đỉnh 3 nến trước (phá cấu trúc giảm)
        for nm, cond in (("L2_tren_ema20", lambda j: c[j] > e20[j]), ("L3_pha_cau_truc", lambda j: c[j] > a[j - 3:j, 2].max())):
            res = {tp: None for tp in (1.5, 2.0, 3.0)}
            for j in range(i + 1, min(len(a) - 1, i + 25)):
                if cond(j):
                    lo = a[i:j + 1, 3].min() - at[j]
                    for tp in res: res[tp] = sim(a, fr, j + 1, 1, lo, tp)
                    break
            for tp, v in res.items(): f[f"{nm}@{tp}"] = v
        # L4: giữ cố định 24h / 72h, không cắt lỗ (R tính trên 10% để dễ so sánh) – đo lãi trung bình thuần
        for hh in (24, 72):
            j = min(len(a) - 1, i + hh)
            f[f"giu{hh}"] = (a[j, 4] - e - e * FEE - fsum(fr, a[i + 1, 0], a[j, 0] + H) * e) / e
        f["L1_giu72_sl"] = sim(a, fr, i + 1, 1, min(sl_l, e * 0.999), None)          # SL dưới đáy 24h - 1 ATR, giữ 72h
        f["L1_giu72_sl20"] = sim(a, fr, i + 1, 1, e * 0.80, None)                     # SL cố định -20%, giữ 72h
        f["L1_giu24_sl"] = sim(a, fr, i + 1, 1, min(sl_l, e * 0.999), None, max_h=24)
        f["sl_pct"] = 1 - min(sl_l, e * 0.999) / e
        for tre in (2, 4, 8, 12, 24):                                                 # vào trễ N giờ sau khi phát hiện
            if i + 1 + tre < len(a):
                e2 = a[i + 1 + tre, 1]
                f[f"tre{tre}_sl20"] = sim(a, fr, i + 1 + tre, 1, e2 * 0.80, None)
        f["S1_short_tiep@2.0"] = sim(a, fr, i + 1, -1, max(e * 1.001, c[i] + 2 * at[i]), 2.0)
        out.append(f)
    return out


def init():
    global BTC, BTCC, BTC_END
    b = np.load(os.path.join(DIR, "k", "BTCUSDT.npy"))
    BTC = {int(x): k for k, x in enumerate(b[:, 0])}; BTCC = b[:, 4]; BTC_END = b[-1, 0]


if __name__ == "__main__":
    files = sorted(glob.glob(os.path.join(DIR, "k", "*.npy")))
    with Pool(4, initializer=init) as p:
        rows = [r for part in p.map(one, files, chunksize=8) for r in part]
    pickle.dump(rows, open(sys.argv[2] if len(sys.argv) > 2 else "giam_sau.pkl", "wb"))
    print(len(rows), "lần giảm ≥20%/24h")
