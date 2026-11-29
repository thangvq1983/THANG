# -*- coding: utf-8 -*-
"""
Chỉ báo kỹ thuật thuần Python (không cần numpy/pandas): EMA, RSI, MACD, ATR, đỉnh/đáy swing,
cấu trúc thị trường (LH/HL, phá cấu trúc), phân kỳ RSI, hỗ trợ/kháng cự gần nhất, thay đổi %, volume tương đối.
Đầu vào là danh sách nến dict {o,h,l,c,v} đã đóng, cũ -> mới.
"""


def ema(vals, n):
    """EMA chuẩn, mồi bằng SMA n giá trị đầu. Trả về list cùng độ dài (None khi chưa đủ dữ liệu)."""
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


def rsi(closes, n=14):
    """RSI kiểu Wilder."""
    out = [None] * len(closes)
    if len(closes) <= n:
        return out
    g = l = 0.0
    for i in range(1, n + 1):
        d = closes[i] - closes[i - 1]
        g += max(d, 0)
        l += max(-d, 0)
    ag, al = g / n, l / n

    def val(a, b):
        if b == 0:
            return 100.0 if a > 0 else 50.0
        return 100 - 100 / (1 + a / b)
    out[n] = val(ag, al)
    for i in range(n + 1, len(closes)):
        d = closes[i] - closes[i - 1]
        ag = (ag * (n - 1) + max(d, 0)) / n
        al = (al * (n - 1) + max(-d, 0)) / n
        out[i] = val(ag, al)
    return out


def macd(closes, fast=12, slow=26, signal=9):
    """Trả về (macd, signal, histogram) – list cùng độ dài."""
    ef, es = ema(closes, fast), ema(closes, slow)
    m = [None if a is None or b is None else a - b for a, b in zip(ef, es)]
    first = next((i for i, x in enumerate(m) if x is not None), None)
    sig = [None] * len(m)
    if first is not None:
        s = ema(m[first:], signal)
        sig[first:] = s
    hist = [None if a is None or b is None else a - b for a, b in zip(m, sig)]
    return m, sig, hist


def atr(candles, n=14):
    """ATR kiểu Wilder."""
    out = [None] * len(candles)
    if len(candles) <= n:
        return out
    tr = [candles[0]["h"] - candles[0]["l"]]
    for i in range(1, len(candles)):
        h, l, pc = candles[i]["h"], candles[i]["l"], candles[i - 1]["c"]
        tr.append(max(h - l, abs(h - pc), abs(l - pc)))
    a = sum(tr[1:n + 1]) / n
    out[n] = a
    for i in range(n + 1, len(candles)):
        a = (a * (n - 1) + tr[i]) / n
        out[i] = a
    return out


def pivots(candles, k=3):
    """Đỉnh/đáy swing: nến có high (low) cao (thấp) nhất trong k nến mỗi bên.
    Trả về (highs, lows) – mỗi phần tử (index, giá). Nến cuối k nến chưa xác nhận nên không tính."""
    hs, ls = [], []
    for i in range(k, len(candles) - k):
        h = candles[i]["h"]
        l = candles[i]["l"]
        win = candles[i - k:i + k + 1]
        if h >= max(c["h"] for c in win) and all(c["h"] < h for c in candles[i - k:i]):
            hs.append((i, h))
        if l <= min(c["l"] for c in win) and all(c["l"] > l for c in candles[i - k:i]):
            ls.append((i, l))
    return hs, ls


def structure(candles, k=3, recent=3):
    """Cấu trúc đỉnh-đáy.
    - xu_huong: 'tang' (HH+HL), 'giam' (LH+LL) hoặc 'di_ngang';
    - lh: đỉnh gần nhất thấp hơn đỉnh trước; hl: đáy gần nhất cao hơn đáy trước;
    - pha_xuong: một trong `recent` nến đã đóng gần nhất đóng cửa DƯỚI đáy swing gần nhất (phá cấu trúc giảm);
    - pha_len: đóng cửa TRÊN đỉnh swing gần nhất (phá cấu trúc tăng)."""
    hs, ls = pivots(candles, k)
    res = {"xu_huong": "di_ngang", "lh": False, "hl": False, "hh": False, "ll": False,
           "pha_len": False, "pha_xuong": False, "dinh_gan": hs[-1][1] if hs else None,
           "day_gan": ls[-1][1] if ls else None}
    if len(hs) >= 2:
        res["lh"] = hs[-1][1] < hs[-2][1]
        res["hh"] = hs[-1][1] > hs[-2][1]
    if len(ls) >= 2:
        res["hl"] = ls[-1][1] > ls[-2][1]
        res["ll"] = ls[-1][1] < ls[-2][1]
    if res["hh"] and res["hl"]:
        res["xu_huong"] = "tang"
    elif res["lh"] and res["ll"]:
        res["xu_huong"] = "giam"
    n = len(candles)
    for j in range(max(n - recent, 1), n):
        c = candles[j]["c"]
        prev_c = candles[j - 1]["c"]
        # mức swing đã xác nhận TRƯỚC nến j
        hh = [p for p in hs if p[0] < j]
        ll = [p for p in ls if p[0] < j]
        if ll and c < ll[-1][1] <= prev_c:
            res["pha_xuong"] = True
        if hh and c > hh[-1][1] >= prev_c:
            res["pha_len"] = True
    return res


def rsi_divergence(candles, rsis, k=3, lookback=60):
    """Phân kỳ RSI trong `lookback` nến gần nhất, so 2 đỉnh (đáy) swing gần nhất:
    - giam (bearish): giá đỉnh sau cao hơn, RSI đỉnh sau thấp hơn;
    - tang (bullish): giá đáy sau thấp hơn, RSI đáy sau cao hơn."""
    start = max(0, len(candles) - lookback)
    hs, ls = pivots(candles, k)
    hs = [p for p in hs if p[0] >= start and rsis[p[0]] is not None]
    ls = [p for p in ls if p[0] >= start and rsis[p[0]] is not None]
    bear = bull = False
    if len(hs) >= 2:
        (i1, p1), (i2, p2) = hs[-2], hs[-1]
        bear = p2 > p1 and rsis[i2] < rsis[i1]
    if len(ls) >= 2:
        (i1, p1), (i2, p2) = ls[-2], ls[-1]
        bull = p2 < p1 and rsis[i2] > rsis[i1]
    return {"giam": bear, "tang": bull}


def levels(candle_sets, price, k=3):
    """Hỗ trợ (dưới giá) và kháng cự (trên giá) từ đỉnh/đáy swing của nhiều khung (vd 4h, 1d).
    Trả về (hỗ trợ giảm dần – gần nhất trước, kháng cự tăng dần – gần nhất trước)."""
    pts = []
    for cs in candle_sets:
        hs, ls = pivots(cs, k)
        pts += [p for _, p in hs] + [p for _, p in ls]
    sup = sorted({p for p in pts if p < price}, reverse=True)
    res = sorted({p for p in pts if p > price})
    return sup, res


def pct(a, b):
    """% thay đổi từ b tới a."""
    if not b:
        return None
    return (a / b - 1) * 100


def vol_ratio(candles, n=20):
    """Volume nến đã đóng gần nhất so với trung bình n nến trước nó."""
    if len(candles) < n + 1:
        return None
    avg = sum(c["v"] for c in candles[-n - 1:-1]) / n
    return candles[-1]["v"] / avg if avg else None


def frame(candles, cfg):
    """Tóm tắt một khung: giá, EMA20/50/200, RSI, MACD, ATR, volume tương đối."""
    p = cfg["chi_bao"]
    closes = [c["c"] for c in candles]
    e20, e50, e200 = ema(closes, 20), ema(closes, 50), ema(closes, 200)
    r = rsi(closes, p["rsi"])
    m, s, h = macd(closes, *p["macd"])
    a = atr(candles, p["atr"])
    return {"gia": closes[-1] if closes else None, "ema20": e20[-1] if e20 else None,
            "ema50": e50[-1] if e50 else None, "ema200": e200[-1] if e200 else None,
            "rsi": r[-1] if r else None, "rsi_list": r, "macd": m[-1] if m else None,
            "macd_sig": s[-1] if s else None, "macd_hist": h[-1] if h else None,
            "atr": a[-1] if a else None, "vol_x": vol_ratio(candles, p["khoi_luong_tb"]), "n": len(candles)}
