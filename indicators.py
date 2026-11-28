# -*- coding: utf-8 -*-
"""Các chỉ báo kỹ thuật: RSI, phân kỳ giảm, râu nến trên, phá đáy gần nhất."""


def rsi(closes, period=14):
    """RSI kiểu Wilder. Trả về list cùng độ dài, None cho các nến đầu chưa đủ dữ liệu."""
    n = len(closes)
    out = [None] * n
    if n <= period:
        return out
    gains = losses = 0.0
    for i in range(1, period + 1):
        d = closes[i] - closes[i - 1]
        gains += max(d, 0)
        losses += max(-d, 0)
    avg_g, avg_l = gains / period, losses / period

    def val(g, l):
        if l == 0:
            return 100.0 if g > 0 else 50.0
        return 100 - 100 / (1 + g / l)

    out[period] = val(avg_g, avg_l)
    for i in range(period + 1, n):
        d = closes[i] - closes[i - 1]
        avg_g = (avg_g * (period - 1) + max(d, 0)) / period
        avg_l = (avg_l * (period - 1) + max(-d, 0)) / period
        out[i] = val(avg_g, avg_l)
    return out


def pivot_highs(highs, left=3, right=2):
    idx = []
    for i in range(left, len(highs) - right):
        h = highs[i]
        if all(h >= highs[j] for j in range(i - left, i)) and all(h > highs[j] for j in range(i + 1, i + right + 1)):
            idx.append(i)
    return idx


def pivot_lows(lows, left=2, right=2):
    idx = []
    for i in range(left, len(lows) - right):
        l = lows[i]
        if all(l <= lows[j] for j in range(i - left, i)) and all(l < lows[j] for j in range(i + 1, i + right + 1)):
            idx.append(i)
    return idx


def bearish_divergence(highs, rsi_vals, lookback=40, min_rsi=65, min_gap=2.0, min_sep=3):
    """
    Phân kỳ giảm: giá tạo đỉnh cao hơn nhưng RSI tạo đỉnh thấp hơn.
    Xét các đỉnh (pivot high) trong `lookback` nến gần nhất; nến cuối cùng cũng được coi là
    một đỉnh tiềm năng nếu nó cao nhất trong 3 nến gần đó (để bắt phân kỳ đang hình thành).
    Trả về dict mô tả hoặc None.
    """
    n = len(highs)
    if n < 10:
        return None
    start = max(0, n - lookback)
    cands = [i for i in pivot_highs(highs) if i >= start]
    last = n - 1
    if highs[last] >= max(highs[max(0, last - 3):last]) and (not cands or last - cands[-1] >= min_sep):
        cands.append(last)
    cands = [i for i in cands if rsi_vals[i] is not None]
    if len(cands) < 2:
        return None
    p2 = cands[-1]
    # đỉnh trước: đỉnh có RSI cao nhất trong các đỉnh trước p2 (cách ít nhất min_sep nến)
    best = None
    for p1 in cands[:-1]:
        if p2 - p1 < min_sep:
            continue
        if highs[p2] > highs[p1] and rsi_vals[p1] >= min_rsi and rsi_vals[p2] < rsi_vals[p1] - min_gap:
            if best is None or rsi_vals[p1] > rsi_vals[best]:
                best = p1
    if best is None:
        return None
    return {"p1": best, "p2": p2, "price1": highs[best], "price2": highs[p2],
            "rsi1": rsi_vals[best], "rsi2": rsi_vals[p2], "bars_ago": n - 1 - p2}


def candle_parts(o, h, l, c):
    rng = h - l
    body = abs(c - o)
    upper = h - max(o, c)
    return rng, body, upper


def upper_wick_signal(kl, lookback=3, wick_ratio=0.5, wick_vs_body=1.5, vol_mult=1.5, avg_len=20):
    """
    Tìm trong `lookback` nến đã đóng gần nhất một nến có râu trên dài.
    kl: list nến dạng dict {o,h,l,c,v}. Trả về dict tốt nhất hoặc None.
    """
    best = None
    n = len(kl)
    for i in range(max(0, n - lookback), n):
        k = kl[i]
        rng, body, upper = candle_parts(k["o"], k["h"], k["l"], k["c"])
        if rng <= 0:
            continue
        if upper / rng >= wick_ratio and upper >= wick_vs_body * max(body, 1e-12):
            prev = kl[max(0, i - avg_len):i]
            avg_v = sum(x["v"] for x in prev) / len(prev) if prev else 0
            vr = k["v"] / avg_v if avg_v > 0 else 0
            big_vol = vr >= vol_mult
            cand = {"index": i, "bars_ago": n - 1 - i, "wick_pct_of_range": upper / rng * 100,
                    "vol_ratio": vr, "big_volume": big_vol}
            if best is None or (big_vol, vr) > (best["big_volume"], best["vol_ratio"]):
                best = cand
    return best


def broke_recent_low(kl, current_price, lookback=30):
    """Giá hiện tại có thủng đáy gần nhất (pivot low) trên các nến đã đóng không."""
    lows = [k["l"] for k in kl]
    start = max(0, len(lows) - lookback)
    piv = [i for i in pivot_lows(lows) if i >= start]
    if not piv:
        return None
    i = piv[-1]
    return {"low": lows[i], "bars_ago": len(lows) - 1 - i, "broken": current_price < lows[i]}


def pct(a, b):
    """% thay đổi từ b tới a."""
    if b in (None, 0) or a is None:
        return None
    return (a / b - 1) * 100


def bb_width(closes, n=20, k=2.0):
    """Độ rộng dải Bollinger (% so với đường giữa). None cho các nến đầu."""
    out = [None] * len(closes)
    for i in range(n - 1, len(closes)):
        w = closes[i - n + 1:i + 1]
        mean = sum(w) / n
        sd = (sum((x - mean) ** 2 for x in w) / n) ** 0.5
        out[i] = 2 * k * sd / mean * 100 if mean else None
    return out


def percentile_rank(values, v):
    """v nằm ở mức bao nhiêu % trong values (0 = thấp nhất)."""
    if not values:
        return None
    return sum(1 for x in values if x < v) / len(values) * 100


# ====================================================================== chỉ báo cho phân tích đa khung
def ema(vals, n):
    """EMA cùng độ dài với vals (None cho các phần tử đầu chưa đủ n giá trị)."""
    out = [None] * len(vals)
    if len(vals) < n:
        return out
    k = 2 / (n + 1)
    e = sum(vals[:n]) / n
    out[n - 1] = e
    for i in range(n, len(vals)):
        e = vals[i] * k + e * (1 - k)
        out[i] = e
    return out


def macd(closes, fast=12, slow=26, signal=9):
    """Trả về (macd_line, signal_line, histogram) cùng độ dài, None khi chưa đủ dữ liệu."""
    ef, es = ema(closes, fast), ema(closes, slow)
    line = [a - b if a is not None and b is not None else None for a, b in zip(ef, es)]
    valid = [x for x in line if x is not None]
    sig_v = ema(valid, signal)
    sig = [None] * (len(line) - len(valid)) + sig_v
    hist = [a - b if a is not None and b is not None else None for a, b in zip(line, sig)]
    return line, sig, hist


def stoch_rsi(closes, rsi_n=14, stoch_n=14, k_n=3, d_n=3):
    """Stochastic RSI: (%K, %D) thang 0-100."""
    r = rsi(closes, rsi_n)
    raw = [None] * len(r)
    for i in range(len(r)):
        win = [x for x in r[max(0, i - stoch_n + 1):i + 1] if x is not None]
        if r[i] is None or len(win) < stoch_n:
            continue
        lo, hi = min(win), max(win)
        raw[i] = 50.0 if hi == lo else (r[i] - lo) / (hi - lo) * 100

    def sma(vals, n):
        out = [None] * len(vals)
        for i in range(len(vals)):
            w = vals[max(0, i - n + 1):i + 1]
            if len(w) == n and all(x is not None for x in w):
                out[i] = sum(w) / n
        return out
    k = sma(raw, k_n)
    return k, sma(k, d_n)


def adx(highs, lows, closes, n=14):
    """ADX kiểu Wilder: (adx, +DI, -DI)."""
    L = len(closes)
    out_adx, out_p, out_m = [None] * L, [None] * L, [None] * L
    if L < 2 * n + 1:
        return out_adx, out_p, out_m
    tr, pdm, mdm = [], [], []
    for i in range(1, L):
        up, dn = highs[i] - highs[i - 1], lows[i - 1] - lows[i]
        pdm.append(up if up > dn and up > 0 else 0.0)
        mdm.append(dn if dn > up and dn > 0 else 0.0)
        tr.append(max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1])))
    atr_, p_, m_ = sum(tr[:n]), sum(pdm[:n]), sum(mdm[:n])
    dxs = []
    for i in range(n, len(tr) + 1):
        if i > n:
            atr_ = atr_ - atr_ / n + tr[i - 1]
            p_ = p_ - p_ / n + pdm[i - 1]
            m_ = m_ - m_ / n + mdm[i - 1]
        pdi = 100 * p_ / atr_ if atr_ else 0.0
        mdi = 100 * m_ / atr_ if atr_ else 0.0
        dx = 100 * abs(pdi - mdi) / (pdi + mdi) if pdi + mdi else 0.0
        dxs.append(dx)
        idx = i  # vị trí trong mảng gốc
        out_p[idx], out_m[idx] = pdi, mdi
        if len(dxs) == n:
            a = sum(dxs) / n
            out_adx[idx] = a
        elif len(dxs) > n:
            a = (a * (n - 1) + dx) / n
            out_adx[idx] = a
    return out_adx, out_p, out_m


def obv(closes, volumes):
    out = [0.0] * len(closes)
    for i in range(1, len(closes)):
        out[i] = out[i - 1] + (volumes[i] if closes[i] > closes[i - 1] else -volumes[i] if closes[i] < closes[i - 1] else 0)
    return out


def percent_b(closes, n=20, k=2.0):
    """%B của dải Bollinger: 1 = chạm dải trên, 0 = chạm dải dưới."""
    out = [None] * len(closes)
    for i in range(n - 1, len(closes)):
        w = closes[i - n + 1:i + 1]
        m = sum(w) / n
        sd = (sum((x - m) ** 2 for x in w) / n) ** 0.5
        out[i] = 0.5 if sd == 0 else (closes[i] - (m - k * sd)) / (2 * k * sd)
    return out


def slope_pct(vals, n):
    """% thay đổi trung bình mỗi nến của n giá trị cuối (dùng hồi quy tuyến tính đơn giản)."""
    v = [x for x in vals[-n:] if x is not None]
    if len(v) < 3:
        return None
    xs = list(range(len(v)))
    mx, my = sum(xs) / len(xs), sum(v) / len(v)
    den = sum((x - mx) ** 2 for x in xs)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, v)) / den if den else 0
    return b / abs(my) * 100 if my else None
