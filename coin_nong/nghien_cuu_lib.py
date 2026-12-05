# -*- coding: utf-8 -*-
"""Thư viện nghiên cứu coin tăng nóng (dùng bởi coin_nong/nghien_cuu.py): nạp dữ liệu, sự kiện, đặc trưng, mô phỏng lệnh."""
import glob, math, os, statistics as st
import numpy as np

H = 3_600_000
D = 24 * H
FEE_SLIP = 2 * (0.05 + 0.10) / 100          # phí taker + trượt giá 0,1%/chiều (coin nóng mỏng)
SPLIT = 1751328000000                       # 2025-07-01: trước = TRONG MẪU, sau = NGOÀI MẪU
EXCLUDE = {"XAUUSDT", "XAGUSDT", "PAXGUSDT", "XAUTUSDT", "USDCUSDT", "FDUSDUSDT", "BTCDOMUSDT"}


def load(root="."):
    data = {}
    for f in glob.glob(os.path.join(root, "k", "*.npy")):
        sym = os.path.basename(f)[:-4]
        a = np.load(f)
        if len(a) < 24 * 10 or sym in EXCLUDE:
            continue
        fp = os.path.join(root, "f", f"{sym}.npy")
        fr = np.load(fp) if os.path.exists(fp) else np.zeros((0, 2))
        data[sym] = (a, fr)
    return data


def ema(x, n):
    k = 2 / (n + 1); out = np.empty_like(x); e = x[0]
    for i, v in enumerate(x):
        e = v if i == 0 else e + k * (v - e); out[i] = e
    return out


def atr(a, n=14):
    h, l, c = a[:, 2], a[:, 3], a[:, 4]
    pc = np.concatenate([[c[0]], c[:-1]])
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return ema(tr, 2 * n - 1)


def events(data, thr=0.30, gap_h=72, min_age_d=7):
    """(sym, i) – nến 1h i vừa đóng có tăng 24h >= thr; lần đầu trong gap_h giờ; coin đã niêm yết >= min_age_d ngày."""
    ev = []
    for sym, (a, _) in data.items():
        c, t = a[:, 4], a[:, 0]
        last = -10**9
        for i in range(max(24, min_age_d * 24), len(a) - 1):
            if t[i] - t[i - 24] != 24 * H:          # khoảng trống dữ liệu
                continue
            r = c[i] / c[i - 24] - 1
            if r >= thr and i - last > gap_h:
                ev.append((sym, i))
                last = i
    return ev


def funding_sum(fr, t0, t1):
    if not len(fr):
        return 0.0
    m = (fr[:, 0] > t0) & (fr[:, 0] <= t1)
    return float(fr[m, 1].sum())


def features(data, sym, i, btc):
    a, fr = data[sym]
    c, qv, t = a[:, 4], a[:, 5], a[:, 0]
    v24 = qv[i - 23:i + 1].sum()
    prev = qv[max(0, i - 24 * 8 + 1):i - 23]
    vavg = prev.sum() / max(1, len(prev) / 24)
    hi24 = a[i - 23:i + 1, 2].max()
    lo7 = a[max(0, i - 24 * 7):i + 1, 3].min()
    f_last = fr[fr[:, 0] <= t[i], 1][-1] if len(fr) and (fr[:, 0] <= t[i]).any() else 0.0
    tb = a[i - 23:i + 1, 6].sum() / v24 if v24 else 0.5
    age = (t[i] - t[0]) / D
    bi = btc.get(int(t[i]))
    b24 = (btc_c[bi] / btc_c[bi - 24] - 1) if bi is not None and bi >= 24 else 0.0
    return {"tang24": c[i] / c[i - 24] - 1, "r7d_tu_day": c[i] / lo7 - 1, "vol_x": v24 / vavg if vavg else 99,
            "cach_dinh24": c[i] / hi24 - 1, "funding": f_last, "taker_mua": tb, "tuoi_ngay": age, "btc24": b24,
            "vol24_usdt": v24, "gio": int((t[i] // H) % 24)}


def forward(a, i):
    """Lợi nhuận (giá mở nến i+1 -> đóng sau N giờ) và đỉnh/đáy tối đa trong 72h."""
    e = a[i + 1, 1]
    out = {}
    for h in (4, 24, 72, 168):
        j = i + h
        out[f"r{h}"] = a[j, 4] / e - 1 if j < len(a) else None
    w = a[i + 1:i + 73]
    out["max_tang_72"] = w[:, 2].max() / e - 1 if len(w) else None
    out["max_giam_72"] = w[:, 3].min() / e - 1 if len(w) else None
    return out


def sim(a, fr, start, direction, sl, tp_r, max_h=72):
    """Một lệnh: vào ở giá mở nến start; SL/TP cố định; cùng nến chạm cả hai = SL; nhảy qua SL -> khớp giá mở;
    phí + trượt; funding thật (LONG trả khi dương). Trả R hoặc None."""
    if start >= len(a):
        return None
    e = a[start, 1]
    risk = abs(e - sl)
    if risk <= 0 or (sl - e) * direction >= 0:
        return None
    tp = e + direction * tp_r * risk
    for j in range(start, min(len(a), start + max_h)):
        o, h, l, c = a[j, 1], a[j, 2], a[j, 3], a[j, 4]
        if direction > 0:
            hit = min(o, sl) if l <= sl else tp if h >= tp else None
        else:
            hit = max(o, sl) if h >= sl else tp if l <= tp else None
        if hit is None and j == min(len(a), start + max_h) - 1:
            hit = c
        if hit is not None:
            fund = funding_sum(fr, a[start, 0], a[j, 0] + H)
            pnl = direction * (hit - e) - e * FEE_SLIP - direction * fund * e
            return pnl / risk
    return None


def stats(R):
    R = [r for r in R if r is not None and math.isfinite(r)]
    if not R:
        return {"n": 0}
    m, s = st.mean(R), st.pstdev(R) or 1
    return {"n": len(R), "thang": round(sum(r > 0 for r in R) / len(R) * 100, 1), "tbR": round(m, 3),
            "t": round(m / (s / math.sqrt(len(R))), 2), "tongR": round(sum(R), 1), "trungvi": round(st.median(R), 3)}


btc_c = None
