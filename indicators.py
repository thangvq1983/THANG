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
