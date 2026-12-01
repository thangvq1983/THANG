# -*- coding: utf-8 -*-
"""
Chỉ số tính sẵn cho mỗi coin – hàm thuần (chỉ nhận list/dict, không gọi mạng, không đọc DB) để test bằng dữ liệu mẫu.

Quy ước dữ liệu vào (giống các dòng trong DB):
  nến:      {"ts": giờ mở (ms), "close_time", "o","h","l","c","v","qv","taker_buy_qv"} tăng dần theo ts
  OI hist:  {"ts", "oi"} (oi = số hợp đồng) tăng dần
  funding:  {"ts", "rate"} tăng dần
  thanh lý: {"ts", "long_usd", "short_usd"} – các ô 5 phút
Mọi kết quả % là phần trăm (5.0 = 5%). Không đủ dữ liệu -> None (không đoán).
"""
import math

H = 3_600_000
D = 24 * H


def _f(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def pct(a, b):
    """% thay đổi từ b lên a."""
    a, b = _f(a), _f(b)
    if a is None or not b:
        return None
    return (a / b - 1) * 100


def price_at(candles, t_ms):
    """Giá tại thời điểm t: giá mở của nến chứa t (sai số tối đa = độ dài một nến). Ngoài phạm vi -> None."""
    if not candles or t_ms < candles[0]["ts"]:
        return None
    lo, hi = 0, len(candles) - 1
    while lo < hi:                       # nến cuối cùng có ts <= t
        mid = (lo + hi + 1) // 2
        if candles[mid]["ts"] <= t_ms:
            lo = mid
        else:
            hi = mid - 1
    c = candles[lo]
    if c.get("close_time") is not None and t_ms > c["close_time"] + 1:
        return None                      # khoảng trống dữ liệu: không lấy nến khác thay thế
    return c["o"]


def price_changes(price_now, now_ms, k15m, k1h, pct24_ticker=None):
    """% thay đổi giá. 1h, 4h, 24h từ nến 15m (giá mở của nến chứa mốc – sai số mốc <= 15 phút), 7d từ nến 1h (<= 1 giờ).
    24h: ưu tiên số rolling chính xác của Binance (ticker/24hr priceChangePercent) khi có."""
    out = {}
    for name, hrs, src in (("1h", 1, k15m), ("4h", 4, k15m), ("24h", 24, k15m), ("7d", 168, k1h)):
        ref = price_at(src, now_ms - hrs * H)
        if ref is None and src is k15m:
            ref = price_at(k1h, now_ms - hrs * H)          # thiếu 15m thì dùng 1h (sai số <= 1 giờ)
        out[name] = pct(price_now, ref)
    if _f(pct24_ticker) is not None:
        out["24h"] = _f(pct24_ticker)
    return out


def range_distance(price_now, now_ms, k1h, k1d):
    """Đỉnh/đáy 7 ngày (nến 1h) và 30 ngày (nến 1d, gồm nến ngày hiện tại) + khoảng cách % từ giá hiện tại."""
    out = {}
    for name, src, ms in (("7d", k1h, 7 * D), ("30d", k1d, 30 * D)):
        win = [c for c in src or [] if c.get("close_time", c["ts"]) >= now_ms - ms]
        if not win or (src[0]["ts"] > now_ms - ms + (H if name == "7d" else D)):
            out[name] = None                                 # lịch sử chưa đủ dài
            continue
        hi = max(c["h"] for c in win)
        lo = min(c["l"] for c in win)
        if price_now is not None:
            hi, lo = max(hi, price_now), min(lo, price_now)
        out[name] = {"dinh": hi, "day": lo, "cach_dinh_pct": pct(price_now, hi), "cach_day_pct": pct(price_now, lo)}
    return out


def value_at(series, t_ms, key, tol_ms):
    """Giá trị gần nhất tại/ trước t (trong dung sai tol_ms). Không có -> None."""
    best = None
    for r in series or []:
        if r["ts"] <= t_ms:
            best = r
        else:
            break
    if best is None or t_ms - best["ts"] > tol_ms:
        return None
    return _f(best[key])


def oi_changes(oi_now, now_ms, oi5m, oi1h):
    """% thay đổi OI (số hợp đồng) 1h, 4h (từ OI hist 5m) và 24h (từ OI hist 1h). oi_now: OI hiện tại."""
    out = {}
    for name, hrs, src, tol in (("1h", 1, oi5m, 10 * 60_000), ("4h", 4, oi5m, 10 * 60_000), ("24h", 24, oi1h, 2 * H)):
        ref = value_at(src, now_ms - hrs * H, "oi", tol)
        if ref is None and src is oi5m:
            ref = value_at(oi1h, now_ms - hrs * H, "oi", 2 * H)
        out[name] = pct(oi_now, ref)
    return out


def oi_to_volume(oi_contracts, mark, quote_volume_24h):
    oi_contracts, mark, qv = _f(oi_contracts), _f(mark), _f(quote_volume_24h)
    if oi_contracts is None or mark is None or not qv:
        return None
    return oi_contracts * mark / qv


def funding_stats(current, history, now_ms, interval_h=8.0):
    """Funding hiện tại, trung bình 7 ngày, quy năm (%/năm) = funding × số kỳ/ngày × 365 × 100."""
    current = _f(current)
    interval_h = _f(interval_h) or 8.0
    per_year = 24 / interval_h * 365
    last7 = [_f(r["rate"]) for r in history or [] if r["ts"] >= now_ms - 7 * D and _f(r["rate"]) is not None]
    avg7 = sum(last7) / len(last7) if last7 else None
    return {"hien_tai": current, "tb_7d": avg7, "so_ky_7d": len(last7), "ky_gio": interval_h,
            "quy_nam_pct": current * per_year * 100 if current is not None else None,
            "tb_7d_quy_nam_pct": avg7 * per_year * 100 if avg7 is not None else None,
            "quy_ve_8h": current * 8 / interval_h if current is not None else None}


def volume_spike(quote_volume_24h, k1d, now_ms):
    """Volume 24h / trung bình volume (USDT) của 7 ngày ĐÃ ĐÓNG trước đó."""
    days = [c for c in k1d or [] if c.get("close_time", c["ts"] + D - 1) < now_ms][-7:]
    qv = _f(quote_volume_24h)
    if len(days) < 7 or qv is None:
        return {"he_so": None, "tb_7d_usdt": None}
    avg = sum(c["qv"] for c in days) / 7
    return {"he_so": qv / avg if avg else None, "tb_7d_usdt": avg}


def cvd(k15m, now_ms, hours):
    """CVD (USDT) trong N giờ gần nhất từ cột taker buy của nến 15m: Σ(mua chủ động − bán chủ động) = Σ(2·taker_buy_qv − qv).
    Gồm cả nến đang chạy. Trả thêm % so với tổng volume cùng kỳ."""
    win = [c for c in k15m or [] if c["ts"] >= now_ms - hours * H]
    if not win or k15m[0]["ts"] > now_ms - hours * H:
        return None
    delta = sum(2 * c["taker_buy_qv"] - c["qv"] for c in win)
    vol = sum(c["qv"] for c in win)
    return {"usdt": delta, "pct_volume": delta / vol * 100 if vol else None, "so_nen": len(win)}


def liquidation_totals(buckets, now_ms, hours, alive_minutes=None):
    """Tổng thanh lý long/short trong N giờ từ các ô 5 phút. S=SELL (lệnh bán cưỡng bức) = LONG bị thanh lý.
    alive_minutes: số phút luồng WebSocket đang chạy trong cửa sổ -> độ phủ % (dưới 100% = thiếu dữ liệu)."""
    since = now_ms - hours * H
    win = [b for b in buckets or [] if b["ts"] >= since]
    lu = sum(b["long_usd"] or 0 for b in win)
    su = sum(b["short_usd"] or 0 for b in win)
    cover = None if alive_minutes is None else min(100.0, alive_minutes / (hours * 60) * 100)
    return {"long_usd": lu, "short_usd": su, "tong_usd": lu + su, "do_phu_pct": cover}


def depth_stats(bids, asks, bands=(1, 2)):
    """Tổng giá trị (USDT) bid/ask trong ±x% quanh giá giữa. bids/asks: [[giá, khối lượng], ...] (chuỗi hoặc số).
    phu_*_pct: sổ lệnh lấy về phủ tới bao xa – nếu nhỏ hơn biên thì tổng ở biên đó CHƯA ĐỦ (ghi rõ, không ngoại suy)."""
    b = [(float(p), float(q)) for p, q in bids or []]
    a = [(float(p), float(q)) for p, q in asks or []]
    if not b or not a:
        return None
    best_b, best_a = b[0][0], a[0][0]
    mid = (best_b + best_a) / 2
    out = {"mid": mid, "spread_pct": (best_a - best_b) / mid * 100,
           "phu_bid_pct": (mid - b[-1][0]) / mid * 100, "phu_ask_pct": (a[-1][0] - mid) / mid * 100}
    for x in bands:
        lo, hi = mid * (1 - x / 100), mid * (1 + x / 100)
        out[f"bid_{x}"] = sum(p * q for p, q in b if p >= lo)
        out[f"ask_{x}"] = sum(p * q for p, q in a if p <= hi)
        tot = out[f"bid_{x}"] + out[f"ask_{x}"]
        out[f"lech_{x}"] = (out[f"bid_{x}"] - out[f"ask_{x}"]) / tot if tot else None   # +: bên mua dày hơn
        out[f"du_{x}"] = out["phu_bid_pct"] >= x and out["phu_ask_pct"] >= x
    return out


def pump_flag(chg24, chg7d, oi24, funding_8h, cfg):
    """Cờ pump: (tăng > X% 24h HOẶC > Y% 7d) VÀ OI 24h tăng >= Z% VÀ funding (quy về 8h) >= W."""
    c = cfg
    price_ok = (chg24 is not None and chg24 > c["tang_24h_pct"]) or (chg7d is not None and chg7d > c["tang_7d_pct"])
    oi_ok = oi24 is not None and oi24 >= c["oi_24h_tang_pct"]
    fu_ok = funding_8h is not None and funding_8h >= c["funding_toi_thieu"]
    return {"pump": bool(price_ok and oi_ok and fu_ok), "gia": bool(price_ok), "oi": bool(oi_ok), "funding": bool(fu_ok)}


def is_stale(fetched_at, now_ms, cycle_min, factor=2):
    """Cũ quá N chu kỳ -> stale. Chưa từng lấy -> stale."""
    if not fetched_at:
        return True
    return now_ms - fetched_at > factor * cycle_min * 60_000
