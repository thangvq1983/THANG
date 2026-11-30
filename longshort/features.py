# -*- coding: utf-8 -*-
"""
Tầng đặc trưng: biến dữ liệu thô thành chỉ số mà các module dùng chung (tính một lần, mọi module đọc cùng con số).
Nến là dict {t,o,h,l,c,v,T,qv,tbq} (tbq = khối lượng USDT mua chủ động), đã đóng, cũ -> mới.
Thuần Python (không cần pandas), mọi hàm là hàm thuần – không gọi mạng.
"""
import bisect

from quet6 import indicators as q6i

pivots = q6i.pivots
structure = q6i.structure
ema = q6i.ema
pct = q6i.pct


def atr(cs, n=14):
    return q6i.atr(cs, n)


def last(a):
    for x in reversed(a or []):
        if x is not None:
            return x
    return None


def adx(cs, n=14):
    """ADX kiểu Wilder. Trả về giá trị cuối (None nếu thiếu dữ liệu)."""
    if len(cs) < 2 * n + 2:
        return None
    tr, pdm, ndm = [], [], []
    for i in range(1, len(cs)):
        h, l, pc = cs[i]["h"], cs[i]["l"], cs[i - 1]["c"]
        up, dn = h - cs[i - 1]["h"], cs[i - 1]["l"] - l
        tr.append(max(h - l, abs(h - pc), abs(l - pc)))
        pdm.append(up if up > dn and up > 0 else 0.0)
        ndm.append(dn if dn > up and dn > 0 else 0.0)
    atr_, p_, n_ = sum(tr[:n]), sum(pdm[:n]), sum(ndm[:n])
    dxs = []
    for i in range(n, len(tr)):
        atr_ = atr_ - atr_ / n + tr[i]
        p_ = p_ - p_ / n + pdm[i]
        n_ = n_ - n_ / n + ndm[i]
        if atr_ <= 0:
            dxs.append(0.0)
            continue
        pdi, ndi = 100 * p_ / atr_, 100 * n_ / atr_
        dxs.append(100 * abs(pdi - ndi) / (pdi + ndi) if pdi + ndi else 0.0)
    if len(dxs) < n:
        return None
    a = sum(dxs[:n]) / n
    for x in dxs[n:]:
        a = (a * (n - 1) + x) / n
    return a


def percentile_rank(values, x):
    """Phân vị của x trong values (0–100), kiểu "mid-rank": giá trị bằng nhau tính một nửa.
    (Funding đứng yên ở 0.01% cả tháng thì mức 0.01% là phân vị 50 – không phải "cao nhất 30 ngày".)"""
    vals = sorted(v for v in values if v is not None)
    if not vals or x is None:
        return None
    lo, hi = bisect.bisect_left(vals, x), bisect.bisect_right(vals, x)
    return (lo + 0.5 * (hi - lo)) / len(vals) * 100


def quantile(values, q):
    vals = sorted(v for v in values if v is not None)
    if not vals:
        return None
    i = min(len(vals) - 1, max(0, int(round(q / 100 * (len(vals) - 1)))))
    return vals[i]


def rvol(cs, n=20, i=-1):
    """Khối lượng nến i chia trung bình n nến trước đó."""
    i = len(cs) + i if i < 0 else i
    if i < n:
        return None
    avg = sum(c["qv"] for c in cs[i - n:i]) / n
    return cs[i]["qv"] / avg if avg else None


def delta(c):
    """Mua chủ động trừ bán chủ động (USDT) của một nến."""
    return 2 * c.get("tbq", 0.0) - c["qv"]


def cvd_change(cs, n):
    """Thay đổi CVD (USDT) trong n nến cuối."""
    return sum(delta(c) for c in cs[-n:]) if len(cs) >= n else None


def trend_frame(cs):
    """Xu hướng một khung theo EMA50/200 và cấu trúc đỉnh-đáy."""
    closes = [c["c"] for c in cs]
    e50, e200 = last(ema(closes, 50)), last(ema(closes, 200))
    st = structure(cs, 3, 3)
    p = closes[-1] if closes else None
    above = p is not None and e50 is not None and p > e50 and (e200 is None or p > e200)
    below = p is not None and e50 is not None and p < e50 and (e200 is None or p < e200)
    return {"gia": p, "ema50": e50, "ema200": e200, "tren": above, "duoi": below, "cau_truc": st["xu_huong"],
            "st": st}


def key_levels(cs, k=3, n=4):
    """Các mức then chốt gần nhất từ đỉnh/đáy swing: (đỉnh gần nhất..., đáy gần nhất...)."""
    hs, ls = pivots(cs, k)
    return [p for _, p in hs[-n:]], [p for _, p in ls[-n:]]


# ---------------------------------------------------------------- bản đồ thanh lý (ước tính)
def liquidation_map(k1h, oi_pts, levs, mmr=0.005, hours=72):
    """Ước tính cụm thanh lý theo tài liệu:
    mỗi giờ lấy phần OI tăng thêm gán vào giá trung bình theo khối lượng (VWAP) của giờ đó, chia cho phe long / short
    theo tỷ lệ mua / bán chủ động; với mỗi mức đòn bẩy giả định tính giá thanh lý; xoá mức giá đã bị quét qua;
    giảm dần các mức cũ khi OI tổng giảm. oi_pts: [(timestamp_ms, oi_coin)]. Trả về [(giá, USDT, 'long'|'short')]."""
    if not k1h or len(oi_pts) < 2:
        return []
    kt = [c["t"] for c in k1h]
    levels = []   # [giá, qty_coin, side]
    oi_pts = sorted(oi_pts)[-hours - 1:]
    for (t0, o0), (t1, o1) in zip(oi_pts[:-1], oi_pts[1:]):
        i = bisect.bisect_right(kt, t0) - 1        # nến 1h chứa khoảng [t0, t1)
        if i < 0 or i >= len(k1h):
            continue
        c = k1h[i]
        d = o1 - o0
        if d > 0 and c["v"] > 0:
            vwap = c["qv"] / c["v"]
            buy = min(1.0, max(0.0, c.get("tbq", 0) / c["qv"])) if c["qv"] else 0.5
            for lev, w in levs.items():
                levels.append([vwap * (1 - 1 / lev + mmr), d * buy * w, "long"])
                levels.append([vwap * (1 + 1 / lev - mmr), d * (1 - buy) * w, "short"])
        elif d < 0 and o0 > 0:
            f = max(0.0, 1 + d / o0)
            for x in levels:
                x[1] *= f
        # xoá mức đã bị quét bởi các nến sau đó
        j = bisect.bisect_right(kt, t1) - 1
        if 0 <= j < len(k1h):
            hi, lo = k1h[j]["h"], k1h[j]["l"]
            levels = [x for x in levels if not ((x[2] == "long" and lo <= x[0]) or (x[2] == "short" and hi >= x[0]))]
    return [(p, q * p, s) for p, q, s in levels if q > 0]


def liq_clusters(levels, price, bucket_pct=0.5):
    """Gộp mức thanh lý thành cụm theo ô giá bucket_pct%. Trả về [(giá giữa ô, USDT, side)] sắp theo giá."""
    if not levels or not price:
        return []
    step = price * bucket_pct / 100
    agg = {}
    for p, usd, s in levels:
        k = (round(p / step), s)
        agg[k] = agg.get(k, 0.0) + usd
    return sorted(((k[0] * step, v, k[1]) for k, v in agg.items()), key=lambda x: x[0])


def big_clusters(clusters, mult=2.0):
    """Cụm 'lớn': USDT >= mult × trung vị các cụm."""
    if not clusters:
        return []
    med = quantile([c[1] for c in clusters], 50) or 0
    return [c for c in clusters if c[1] >= mult * med and c[1] > 0]
