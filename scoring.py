# -*- coding: utf-8 -*-
"""
Tính các chỉ số và chấm điểm cho từng coin, theo 2 chế độ:
  - "short": coin đã tăng mạnh, điểm cao = nhiều dấu hiệu SUY YẾU (cân nhắc short)
  - "pump" : coin chưa tăng nhiều, điểm cao = nhiều dấu hiệu SẮP TĂNG MẠNH (cân nhắc long)
Đây KHÔNG phải tín hiệu giao dịch chắc chắn.
"""
import re
import time
from datetime import datetime

import indicators as ind

H = 3600 * 1000


def _f(x, default=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def parse_klines(raw):
    out = []
    for k in raw:
        out.append({"t": int(k[0]), "o": float(k[1]), "h": float(k[2]), "l": float(k[3]), "c": float(k[4]),
                    "v": float(k[5]), "T": int(k[6]), "qv": float(k[7]),
                    "tb": float(k[9]) if len(k) > 9 else None})
    return out


def value_near(series, target_ms, key, ts_key="timestamp"):
    """Lấy giá trị trong chuỗi có thời điểm gần target nhất (cho phép lệch tối đa 90 phút)."""
    best, best_d = None, None
    for row in series:
        d = abs(int(row[ts_key]) - target_ms)
        if best_d is None or d < best_d:
            best, best_d = row, d
    if best is None or best_d > 90 * 60 * 1000:
        return None
    return _f(best[key])


def fmt_pct(x, digits=1, plus=True):
    if x is None:
        return "-"
    return f"{x:+.{digits}f}%" if plus else f"{x:.{digits}f}%"


def compute_metrics(sym, raw, now_ms=None):
    """
    Từ dữ liệu thô của một coin, tính các chỉ số. Chỉ bắt buộc có "ticker" và "k1h";
    các dữ liệu khác thiếu thì chỉ số tương ứng là None (dùng cho tầng lọc sơ bộ).
    """
    now_ms = now_ms or int(time.time() * 1000)
    t = raw["ticker"]
    price = _f(t["lastPrice"])
    m = {
        "symbol": sym,
        "price": price,
        "change_24h": _f(t["priceChangePercent"]),
        "quote_volume_24h": _f(t["quoteVolume"]),
        "high_24h": _f(t["highPrice"]),
    }
    m["dist_from_high_pct"] = (m["high_24h"] - price) / m["high_24h"] * 100 if m["high_24h"] else None

    # --- Funding ---
    interval_h = raw.get("funding_interval_h") or 8
    to8h = 8.0 / interval_h
    m["funding_interval_h"] = interval_h
    cur = _f((raw.get("premium") or {}).get("lastFundingRate"))
    hist = sorted(raw.get("funding_hist") or [], key=lambda r: int(r["fundingTime"]))[-3:]
    hist_rates = [_f(r["fundingRate"], 0.0) for r in hist]
    m["funding_pct"] = cur * 100 if cur is not None else None
    m["funding_8h_pct"] = cur * 100 * to8h if cur is not None else None
    m["funding_hist_pct"] = [r * 100 for r in hist_rates]
    m["funding_hist_8h_pct"] = [r * 100 * to8h for r in hist_rates]

    # --- Nến ---
    k1 = parse_klines(raw["k1h"])
    k4 = parse_klines(raw.get("k4h") or [])
    k1c = [k for k in k1 if k["T"] < now_ms]  # nến đã đóng
    k4c = [k for k in k4 if k["T"] < now_ms]

    def price_at(hours_ago):
        rows = [{"timestamp": k["T"], "c": k["c"]} for k in k1c]
        return value_near(rows, now_ms - hours_ago * 3600 * 1000, "c")

    m["price_chg_4h"] = ind.pct(price, price_at(4))
    m["price_chg_8h"] = ind.pct(price, price_at(8))

    r1 = ind.rsi([k["c"] for k in k1])
    r4 = ind.rsi([k["c"] for k in k4])
    m["rsi_1h"] = r1[-1] if r1 else None
    m["rsi_4h"] = r4[-1] if r4 else None
    m["rsi_1h_3ago"] = r1[-4] if len(r1) >= 4 else None
    r1c = ind.rsi([k["c"] for k in k1c])
    r4c = ind.rsi([k["c"] for k in k4c])
    m["_k1c"], m["_k4c"], m["_r1c"], m["_r4c"] = k1c, k4c, r1c, r4c

    for lbl, kc in (("1h", k1c), ("4h", k4c)):
        if len(kc) >= 21:
            avg20 = sum(k["v"] for k in kc[-21:-1]) / 20
            m[f"vol_vs_avg20_{lbl}"] = kc[-1]["v"] / avg20 if avg20 > 0 else None
        else:
            m[f"vol_vs_avg20_{lbl}"] = None
        # độ rộng Bollinger (20,2) và thứ hạng phần trăm trong ~80 nến gần nhất
        bw = [x for x in ind.bb_width([k["c"] for k in kc]) if x is not None]
        m[f"bb_width_{lbl}"] = bw[-1] if bw else None
        m[f"bb_rank_{lbl}"] = ind.percentile_rank(bw[-80:], bw[-1]) if len(bw) >= 30 else None

    # --- Open Interest (số hợp đồng, không phụ thuộc giá) ---
    oih = sorted(raw.get("oi_hist") or [], key=lambda r: int(r["timestamp"]))
    oi_now = _f((raw.get("oi_now") or {}).get("openInterest"))
    series = list(oih)
    if oi_now is not None and series:
        series.append({"timestamp": now_ms, "sumOpenInterest": oi_now})
    oi_last = _f(series[-1]["sumOpenInterest"]) if series else None
    m["oi_now"] = oi_last
    for h in (4, 8, 24):
        m[f"oi_chg_{h}h"] = ind.pct(oi_last, value_near(series, now_ms - h * 3600 * 1000, "sumOpenInterest")) \
            if series else None

    # --- Long/Short ---
    gls = sorted(raw.get("global_ls") or [], key=lambda r: int(r["timestamp"]))
    tls = sorted(raw.get("top_ls") or [], key=lambda r: int(r["timestamp"]))
    m["ls_global"] = _f(gls[-1]["longShortRatio"]) if gls else None
    m["long_pct_global"] = _f(gls[-1]["longAccount"]) * 100 if gls else None
    m["ls_top"] = _f(tls[-1]["longShortRatio"]) if tls else None
    m["_tls_series"] = [_f(r["longShortRatio"]) for r in tls]
    m["_gls_series"] = [_f(r["longShortRatio"]) for r in gls]

    # --- Taker buy/sell: từ endpoint riêng, nếu không có thì suy ra từ nến 1h ---
    tk = sorted(raw.get("taker") or [], key=lambda r: int(r["timestamp"]))
    if tk:
        m["_taker_series"] = [_f(r["buySellRatio"]) for r in tk]
    else:
        m["_taker_series"] = [k["tb"] / (k["v"] - k["tb"]) if k["tb"] is not None and k["v"] > k["tb"] else None
                              for k in k1c[-30:]]
    m["taker_last"] = m["_taker_series"][-1] if m["_taker_series"] else None

    onboard = raw.get("onboard_ms")
    m["days_listed"] = (now_ms - onboard) / 86400000 if onboard else None
    return m


class Card:
    """Phiếu chấm điểm: cộng điểm theo trọng số (quy về thang 100), trừ điểm phạt, gắn cờ."""

    def __init__(self, weights, penalties, bonus=None, bonus_penalties=None):
        self.W, self.P = weights, dict(penalties)
        self.B = bonus or {}
        self.P.update(bonus_penalties or {})
        self.scale = 100.0 / (sum(weights.values()) or 1)
        self.points = self.pen = 0.0
        self.plus, self.minus, self.flags = [], [], []
        self.danger = False

    def add(self, key, sub, text):
        sub = clamp(sub)
        if sub <= 0 or self.W.get(key, 0) <= 0:
            return
        pts = self.W[key] * sub * self.scale
        self.points += pts
        self.plus.append((pts, text))

    def bonus(self, key, sub, text):
        """Điểm cộng thêm từ nguồn bổ sung: cộng thẳng trọng số (không quy đổi thang 100)."""
        sub = clamp(sub)
        if sub <= 0 or self.B.get(key, 0) <= 0:
            return
        pts = self.B[key] * sub
        self.points += pts
        self.plus.append((pts, text))

    def info(self, text):
        self.flags.append(text)

    def penalize(self, key, sub, text, is_danger=False):
        sub = clamp(sub)
        if sub <= 0:
            return
        pts = self.P.get(key, 0) * sub
        self.pen += pts
        self.minus.append((pts, text))
        self.flags.append(text.split(" (")[0])
        if is_danger:
            self.danger = True

    def result(self):
        score = clamp(self.points - self.pen, 0, 100)
        self.plus.sort(key=lambda x: -x[0])
        self.minus.sort(key=lambda x: -x[0])
        return round(score, 1), self.plus, self.minus, self.flags, self.danger


def _common_penalties(card, m, S):
    if m["quote_volume_24h"] is not None and m["quote_volume_24h"] < S["low_volume_usdt"]:
        card.penalize("low_volume", 1.0, f"Khối lượng 24h thấp ({m['quote_volume_24h'] / 1e6:.0f}M USDT)")
    if m["days_listed"] is not None and m["days_listed"] < S["min_listing_days"]:
        card.penalize("new_listing", 1.0, f"Coin mới list ({m['days_listed']:.0f} ngày)", True)


def _taker_change(m, k):
    tk = [x for x in m["_taker_series"] if x is not None]
    if len(tk) < 2 * k:
        return None
    recent = sum(tk[-k:]) / k
    prev = sum(tk[-2 * k:-k]) / k
    return prev, recent


# =====================================================================  SHORT
def score_short(m, cfg):
    """Chế độ short. Trả về (điểm 0-100, lý do cộng, lý do trừ, cờ cảnh báo, có nguy hiểm không)."""
    S = cfg["scoring"]["params"]
    X = cfg.get("extras") or {}
    c = Card(cfg["scoring"]["weights"], cfg["scoring"]["penalties"], X.get("short_bonus"), X.get("short_penalties"))

    # 1) Funding dương cao
    f_now = m["funding_8h_pct"] or 0.0
    hist8 = m["funding_hist_8h_pct"]
    f_eff = 0.6 * f_now + 0.4 * (sum(hist8) / len(hist8)) if hist8 else f_now
    lo, hi = S["funding_min_pct"], S["funding_high_pct"]
    if f_eff > lo:
        hist_txt = ", ".join(f"{x:.3f}" for x in m["funding_hist_pct"])
        fsub = (f_eff - lo) / (hi - lo)
        level = "cao" if fsub >= 0.5 else "nhẹ"
        c.add("funding_high", fsub,
              f"Funding dương {level} "
              f"{'?' if m['funding_pct'] is None else format(m['funding_pct'], '.4f')}%/{m['funding_interval_h']}h "
              f"(~{f_now:.3f}%/8h; 3 kỳ trước: {hist_txt}%)"
              + (" – phe long đông và đang trả phí" if fsub >= 0.5 else ""))

    # 2) Giá tăng/đi ngang nhưng OI giảm 4-8h
    tol = S["flat_price_tolerance_pct"]
    best = None
    for h in (4, 8):
        pc, oc = m.get(f"price_chg_{h}h"), m.get(f"oi_chg_{h}h")
        if pc is None or oc is None:
            continue
        if pc >= -tol and oc < 0:
            sub = -oc / S["oi_drop_full_pct"]
            if best is None or sub > best[0]:
                best = (sub, h, pc, oc)
    if best:
        sub, h, pc, oc = best
        trend = "vẫn tăng" if pc > tol else "đi ngang"
        c.add("oi_divergence", sub, f"Giá {trend} ({fmt_pct(pc)} / {h}h) nhưng OI giảm {fmt_pct(oc)} – vị thế đang rút ra")

    # 3) Nhỏ lẻ nghiêng long, top trader giảm long
    g = m["ls_global"]
    ts = [x for x in m["_tls_series"] if x is not None]
    lb = int(S["top_lookback_h"])
    if g is not None and len(ts) >= 3:
        retail = clamp((g - 1) / (S["retail_long_ratio"] - 1)) if g > 1 else 0
        window = ts[-(lb + 1):]
        peak = max(window[:-1])
        drop = (peak - ts[-1]) / peak * 100 if peak > 0 else 0
        top = clamp(drop / S["top_drop_full_pct"]) if drop > 0 else 0
        if retail > 0 and top > 0:
            c.add("retail_vs_top", retail * top ** 0.5,
                  f"Nhỏ lẻ nghiêng long (L/S tài khoản {g:.2f}, {m['long_pct_global']:.0f}% long) "
                  f"trong khi top trader giảm long {drop:.1f}% so với đỉnh {lb}h ({peak:.2f}→{ts[-1]:.2f})")

    # 4) Taker buy ratio giảm dần ở vùng đỉnh
    k = int(S["taker_recent_h"])
    tc = _taker_change(m, k)
    if tc:
        prev, recent = tc
        drop = (prev - recent) / prev * 100 if prev > 0 else 0
        if drop > 0:
            near = m["dist_from_high_pct"] is not None and m["dist_from_high_pct"] <= S["near_high_pct"]
            sub = drop / S["taker_drop_full_pct"] * (1.0 if near else 0.5)
            if recent < 1:
                sub += 0.15
            where = "sát đỉnh 24h" if near else "đã rời xa đỉnh"
            c.add("taker_fading", sub,
                  f"Lực mua chủ động yếu dần: taker buy/sell {prev:.2f}→{recent:.2f} ({k}h gần nhất, {where})")

    # 5) RSI quá mua
    th = S["rsi_overbought"]
    r1, r4 = m["rsi_1h"], m["rsi_4h"]
    sub = (0.5 if r1 is not None and r1 >= th else 0) + (0.5 if r4 is not None and r4 >= th else 0)
    if sub > 0:
        parts = []
        if r1 is not None and r1 >= th:
            parts.append(f"1h={r1:.0f}")
        if r4 is not None and r4 >= th:
            parts.append(f"4h={r4:.0f}")
        c.add("rsi_overbought", sub, f"RSI quá mua ({', '.join(parts)} ≥ {th})")

    # 6) Phân kỳ RSI giảm
    d1 = ind.bearish_divergence([k["h"] for k in m["_k1c"]], m["_r1c"],
                                lookback=S["divergence_lookback"], min_rsi=S["divergence_min_rsi"])
    d4 = ind.bearish_divergence([k["h"] for k in m["_k4c"]], m["_r4c"],
                                lookback=S["divergence_lookback"], min_rsi=S["divergence_min_rsi"])
    m["div_1h"], m["div_4h"] = bool(d1), bool(d4)
    if d1 or d4:
        txt = []
        if d1:
            txt.append(f"1h (RSI {d1['rsi1']:.0f}→{d1['rsi2']:.0f} khi giá lập đỉnh mới)")
        if d4:
            txt.append(f"4h (RSI {d4['rsi1']:.0f}→{d4['rsi2']:.0f})")
        c.add("rsi_divergence", (0.7 if d1 else 0) + (0.6 if d4 else 0), "Phân kỳ RSI giảm " + ", ".join(txt))

    # 7) Râu nến trên dài + khối lượng lớn
    wk = None
    for label, kl in (("1h", m["_k1c"]), ("4h", m["_k4c"])):
        w = ind.upper_wick_signal(kl, lookback=S["wick_lookback_candles"], wick_ratio=S["wick_ratio"],
                                  wick_vs_body=S["wick_vs_body"], vol_mult=S["wick_volume_mult"])
        if w and (wk is None or (w["big_volume"], w["vol_ratio"]) > (wk[1]["big_volume"], wk[1]["vol_ratio"])):
            wk = (label, w)
    m["upper_wick"] = None
    if wk:
        label, w = wk
        m["upper_wick"] = f"{label}: râu {w['wick_pct_of_range']:.0f}%, KL x{w['vol_ratio']:.1f}"
        vol_txt = f"khối lượng gấp {w['vol_ratio']:.1f} lần TB20" if w["big_volume"] else "nhưng khối lượng chưa lớn"
        c.add("upper_wick_volume", 1.0 if w["big_volume"] else 0.4,
              f"Nến {label} râu trên dài (râu chiếm {w['wick_pct_of_range']:.0f}% biên độ nến, "
              f"{'nến vừa đóng' if w['bars_ago'] == 0 else str(w['bars_ago']) + ' nến trước'}), {vol_txt}")

    # 8) Phá đáy gần nhất khung 1h
    bl = ind.broke_recent_low(m["_k1c"], m["price"])
    m["broke_low_1h"] = bool(bl and bl["broken"])
    if bl and bl["broken"]:
        c.add("break_low_1h", 1.0, f"Giá đã thủng đáy gần nhất khung 1h ({bl['low']:.6g})")

    # ---------- Trừ điểm / cảnh báo ----------
    if m["funding_8h_pct"] is not None and f_now < 0:
        c.penalize("funding_negative", f_now / S["funding_negative_full_pct"] + 0.3,
                   f"Funding âm (rủi ro short squeeze) ({m['funding_pct']:.4f}%/{m['funding_interval_h']}h)", True)
    pc4, oc4 = m.get("price_chg_4h"), m.get("oi_chg_4h")
    pp, op = S["price_oi_up_price_pct"], S["price_oi_up_oi_pct"]
    if pc4 is not None and oc4 is not None and pc4 > 0 and oc4 > 0:
        r = min(pc4 / pp, oc4 / op)
        if r >= 0.5:
            c.penalize("price_oi_rising", r,
                       f"Giá và OI cùng tăng mạnh (giá {fmt_pct(pc4)}, OI {fmt_pct(oc4)} trong 4h – dòng tiền mới vẫn vào)",
                       True)
    _common_penalties(c, m, S)
    if m.get("_ext"):
        _extras(c, m, cfg, "short")
    return c.result()


score_coin = score_short  # tên cũ


# =====================================================================  PUMP
def score_pump(m, cfg):
    """
    Chế độ "sắp tăng mạnh". Trả về giống score_short.
    Dữ liệu nào thiếu (vd ở tầng lọc sơ bộ chỉ có nến 1h) thì tiêu chí đó được 0 điểm.
    """
    S = cfg["pump"]["params"]
    X = cfg.get("extras") or {}
    c = Card(cfg["pump"]["weights"], cfg["pump"]["penalties"], X.get("pump_bonus"), X.get("pump_penalties"))

    # 1) OI tăng trong khi giá đi ngang -> tích lũy vị thế
    best = None
    for h in (4, 8):
        pc, oc = m.get(f"price_chg_{h}h"), m.get(f"oi_chg_{h}h")
        if pc is None or oc is None or oc <= 0:
            continue
        if -S["flat_price_pct"] <= pc <= S["early_move_pct"]:
            sub = oc / S["oi_rise_full_pct"] * (1.0 if abs(pc) <= S["flat_price_pct"] else 0.6)
            if best is None or sub > best[0]:
                best = (sub, h, pc, oc)
    if best:
        sub, h, pc, oc = best
        state = "gần như đi ngang" if abs(pc) <= S["flat_price_pct"] else "mới nhích nhẹ"
        c.add("oi_build", sub, f"OI tăng {fmt_pct(oc)} trong {h}h khi giá {state} ({fmt_pct(pc)}) – vị thế mới đang tích lũy")

    # 2) Phe short đông -> nhiên liệu cho short squeeze
    f8 = m["funding_8h_pct"]
    g = m["ls_global"]
    fp = clamp(-f8 / S["funding_neg_full_pct"]) if f8 is not None and f8 < 0 else 0
    rp = clamp((1 - g) / (1 - S["retail_short_ratio"])) if g is not None and g < 1 else 0
    if fp > 0 or rp > 0:
        parts = []
        if fp > 0:
            parts.append(f"funding âm {m['funding_pct']:.4f}%/{m['funding_interval_h']}h")
        if rp > 0:
            parts.append(f"nhỏ lẻ nghiêng short (L/S tài khoản {g:.2f})")
        c.add("short_fuel", max(fp, rp) + 0.3 * min(fp, rp),
              "Phe short đông: " + ", ".join(parts) + " – nhiên liệu cho short squeeze nếu giá bật lên")

    # 3) Top trader tăng long
    ts = [x for x in m["_tls_series"] if x is not None]
    lb = int(S["top_lookback_h"])
    if len(ts) >= 3:
        window = ts[-(lb + 1):]
        trough = min(window[:-1])
        rise = (ts[-1] - trough) / trough * 100 if trough > 0 else 0
        if rise > 0:
            extra = " trong khi nhỏ lẻ nghiêng short" if g is not None and g < 1 else ""
            c.add("top_long_rising", rise / S["top_rise_full_pct"],
                  f"Top trader tăng long +{rise:.1f}% so với đáy {lb}h ({trough:.2f}→{ts[-1]:.2f}){extra}")

    # 4) Lực mua chủ động tăng
    k = int(S["taker_recent_h"])
    tc = _taker_change(m, k)
    if tc:
        prev, recent = tc
        rise = (recent - prev) / prev * 100 if prev > 0 else 0
        if rise > 0 and recent >= 1:
            sub = rise / S["taker_rise_full_pct"] + (0.15 if recent >= 1.1 else 0)
            c.add("taker_buy_rising", sub, f"Lực mua chủ động tăng: taker buy/sell {prev:.2f}→{recent:.2f} ({k}h gần nhất)")

    # 5) Khối lượng đột biến (nến xanh)
    k1c = m["_k1c"]
    bestv = None
    for i in range(max(21, len(k1c) - 3), len(k1c)):
        avg = sum(x["v"] for x in k1c[i - 20:i]) / 20
        if avg <= 0:
            continue
        vr = k1c[i]["v"] / avg
        if vr >= S["vol_surge_min"] and (bestv is None or vr > bestv[0]):
            bestv = (vr, k1c[i]["c"] >= k1c[i]["o"], len(k1c) - 1 - i)
    if bestv:
        vr, green, ago = bestv
        sub = (vr - 1) / (S["vol_surge_full"] - 1) * (1.0 if green else 0.3)
        when = "nến vừa đóng" if ago == 0 else f"{ago} nến trước"
        c.add("volume_surge", sub,
              f"Khối lượng 1h đột biến gấp {vr:.1f} lần TB20 ({when}, nến {'xanh' if green else 'đỏ – có thể là bán ra'})")

    # 6) Biên độ co hẹp (Bollinger squeeze)
    sq = []
    for lbl, wgt in (("4h", 1.0), ("1h", 0.8)):
        rk = m.get(f"bb_rank_{lbl}")
        if rk is not None and rk <= S["squeeze_pct"]:
            sq.append((wgt * (1 - rk / S["squeeze_pct"] * 0.7), lbl, rk))
    if sq:
        sub, lbl, rk = max(sq)
        c.add("compression", sub,
              f"Biên độ khung {lbl} co hẹp (độ rộng Bollinger thuộc nhóm {rk:.0f}% thấp nhất ~80 nến) – "
              f"đang nén trước biến động lớn")

    # 7) Phá đỉnh vùng tích lũy
    lbk = int(S["breakout_lookback"])
    m["breakout_1h"] = False
    if len(k1c) > lbk + 1:
        last = k1c[-1]
        level = max(x["h"] for x in k1c[-lbk - 1:-1])
        if last["c"] > level and m["price"] >= level:
            avg = sum(x["v"] for x in k1c[-21:-1]) / 20
            vr = last["v"] / avg if avg > 0 else 0
            m["breakout_1h"] = True
            c.add("breakout", 1.0 if vr >= S["breakout_vol_mult"] else 0.5,
                  f"Nến 1h vừa đóng phá đỉnh {lbk}h ({level:.6g}) với khối lượng x{vr:.1f}"
                  + ("" if vr >= S["breakout_vol_mult"] else " (khối lượng chưa xác nhận)"))

    # 8) Động lượng RSI
    r1, r1p, r4 = m["rsi_1h"], m["rsi_1h_3ago"], m["rsi_4h"]
    if r1 is not None and r1p is not None and 50 <= r1 <= S["rsi_max"] and r1 - r1p >= S["rsi_rise_min"]:
        room = r4 is None or r4 < S["rsi_max"]
        c.add("rsi_momentum", 1.0 if room else 0.5,
              f"RSI 1h tăng {r1p:.0f}→{r1:.0f}, chưa quá mua" + (f" (RSI 4h={r4:.0f})" if r4 is not None else ""))

    # ---------- Trừ điểm / cảnh báo (nguy hiểm cho lệnh long) ----------
    if f8 is not None and f8 >= S["funding_crowded_pct"]:
        c.penalize("crowded_long", f8 / S["funding_crowded_pct"] - 0.5,
                   f"Funding dương cao – phe long đã đông ({m['funding_pct']:.4f}%/{m['funding_interval_h']}h)", True)
    pc4, oc4 = m.get("price_chg_4h"), m.get("oi_chg_4h")
    if pc4 is not None and oc4 is not None and pc4 <= -S["dump_price_pct"] and oc4 >= S["dump_oi_pct"]:
        c.penalize("dump_oi_up", 1.0,
                   f"Giá giảm trong khi OI tăng – phe short đang ép giá (giá {fmt_pct(pc4)}, OI {fmt_pct(oc4)} trong 4h)",
                   True)
    if pc4 is not None and pc4 >= S["late_move_pct"]:
        c.penalize("already_moved", clamp(pc4 / S["late_move_pct"] - 0.5),
                   f"Giá đã chạy {fmt_pct(pc4)} trong 4h – dễ mua đuổi đỉnh")
    if (r4 is not None and r4 >= S["rsi_overbought"]) or (r1 is not None and r1 >= S["rsi_overbought"] + 5):
        c.penalize("rsi_overbought", 1.0, "RSI quá mua (1h=%s, 4h=%s)" % (
            "-" if r1 is None else f"{r1:.0f}", "-" if r4 is None else f"{r4:.0f}"))
    _common_penalties(c, m, S)
    if m.get("_ext"):
        _extras(c, m, cfg, "pump")
    return c.result()


SCORERS = {"short": score_short, "pump": score_pump}


# =====================================================================  NGUỒN BỔ SUNG
def compute_extra_metrics(m, raw, shared, now_ms=None):
    """Thêm chỉ số từ nguồn bổ sung vào m. shared: dữ liệu dùng chung của lượt quét."""
    now_ms = now_ms or int(time.time() * 1000)
    base, nb = raw.get("base"), raw.get("norm_base")
    price = m["price"]
    m["_ext"] = True
    m["_ctx"] = shared.get("ctx") or {}

    # basis: giá mark so với giá chỉ số
    p = raw.get("premium") or {}
    mark, index = _f(p.get("markPrice")), _f(p.get("indexPrice"))
    m["basis_pct"] = (mark / index - 1) * 100 if mark and index else None

    # OI so với vốn hóa lưu hành
    oih = sorted(raw.get("oi_hist") or [], key=lambda r: int(r["timestamp"]))
    circ = _f(oih[-1].get("CMCCirculatingSupply")) if oih else None
    # hợp đồng 1000PEPE, 1MBABYDOGE...: giá hợp đồng = giá coin x hệ số, còn lượng lưu hành tính theo coin
    mult = re.match(r"^(1000000|100000|10000|1000|1M)(?=[A-Z])", (base or "").upper())
    mult = (1e6 if mult.group(1) == "1M" else float(mult.group(1))) if mult else 1.0
    m["mcap_usd"] = circ * price / mult if circ and price else None
    m["oi_usd"] = m["oi_now"] * price if m.get("oi_now") and price else None
    m["oi_mcap_pct"] = m["oi_usd"] / m["mcap_usd"] * 100 if m["oi_usd"] and m["mcap_usd"] else None

    # sổ lệnh futures: tổng giá trị lệnh mua/bán trong ±depth_pct quanh giá
    m["ob_imbalance"] = None
    d = raw.get("depth")
    if d and price:
        rng = shared["cfg"]["extras"]["params"]["depth_pct"] / 100
        try:  # sổ lệnh lấy về có thể không phủ hết ±depth_pct (coin bước giá nhỏ): chỉ xét phần thực có
            cover = min(price - min(float(px) for px, _ in d["bids"]), max(float(px) for px, _ in d["asks"]) - price) / price
            rng = max(min(rng, cover), 0.0)
        except (KeyError, ValueError):
            pass
        m["ob_range_pct"] = rng * 100
        bid = sum(float(q) * float(px) for px, q in d.get("bids", []) if float(px) >= price * (1 - rng))
        ask = sum(float(q) * float(px) for px, q in d.get("asks", []) if float(px) <= price * (1 + rng))
        if bid + ask > 0:
            m["ob_bid_usd"], m["ob_ask_usd"] = bid, ask
            m["ob_imbalance"] = (ask - bid) / (ask + bid)  # dương = bên bán dày hơn

    # spot
    st = (shared.get("spot_tickers") or {}).get(raw.get("spot_symbol") or "")
    m["has_spot"] = st is not None if shared.get("spot_tickers") else None
    m["spot_vs_fut_vol"] = _f(st["quoteVolume"]) / m["quote_volume_24h"] if st and m["quote_volume_24h"] else None
    m["spot_taker_prev"] = m["spot_taker_recent"] = None
    sk = [k for k in parse_klines(raw.get("spot_k1h") or []) if k["T"] < now_ms]
    ratios = [k["tb"] / (k["v"] - k["tb"]) for k in sk if k["tb"] is not None and k["v"] > k["tb"]]
    if len(ratios) >= 6:
        m["spot_taker_prev"] = sum(ratios[-6:-3]) / 3
        m["spot_taker_recent"] = sum(ratios[-3:]) / 3

    # sàn khác
    ox = (shared.get("other_ex") or {}).get(nb) or {}
    m["okx_f8"], m["bybit_f8"] = ox.get("okx_f8"), ox.get("bybit_f8")
    fs = [x for x in (m["okx_f8"], m["bybit_f8"]) if x is not None]
    m["other_f8_avg"] = sum(fs) / len(fs) if fs else None
    m["other_oi_usd"] = (ox.get("okx_oi_usd") or 0) + (ox.get("bybit_oi_usd") or 0) or None

    # thanh lý
    lq = shared.get("liq")
    if lq is not None:
        snap = lq.snapshot(m["symbol"], shared["cfg"]["extras"]["params"]["liq_window_h"])
        m["liq_long_usd"], m["liq_short_usd"], m["liq_window_min"] = snap["long_usd"], snap["short_usd"], snap["window_min"]
    else:
        m["liq_long_usd"] = m["liq_short_usd"] = m["liq_window_min"] = None

    # sự kiện
    m["_ann"] = (shared.get("ann") or {}).get(nb, []) + ((shared.get("ann") or {}).get(base, []) if base != nb else [])
    m["_upbit"] = (shared.get("upbit") or {}).get(nb)
    m["_unlocks"] = (shared.get("unlocks") or {}).get(nb, [])
    return m


def _fmt_usd(x):
    return f"{x / 1e6:.2f}M" if x >= 1e6 else f"{x / 1e3:.0f}K"


def _extras(c, m, cfg, mode):
    X = cfg["extras"]["params"]
    short = mode == "short"
    ctx = m.get("_ctx") or {}

    # --- xu hướng BTC
    reg, strong = ctx.get("btc_regime"), ctx.get("btc_strong")
    chg = ctx.get("btc_chg24")
    if reg in ("up", "down"):
        txt = f"BTC đang {'tăng' if reg == 'up' else 'giảm'}{' mạnh' if strong else ''} ({chg:+.1f}%/24h)"
        if short:
            if reg == "down":
                c.bonus("btc_weak", 1.0 if strong else 0.6, txt + " – thuận lợi cho short altcoin")
            else:
                c.penalize("btc_strong_up", 1.0 if strong else 0.4, txt + " – altcoin dễ bị kéo theo")
        else:
            if reg == "up":
                c.bonus("btc_strong", 1.0 if strong else 0.6, txt + " – thuận lợi cho long altcoin")
            else:
                c.penalize("btc_weak", 1.0 if strong else 0.4, txt + " – altcoin dễ bị kéo xuống")

    # --- spot so với futures
    svf, tp, tr = m.get("spot_vs_fut_vol"), m.get("spot_taker_prev"), m.get("spot_taker_recent")
    if short:
        if m.get("has_spot") is False:
            c.bonus("perp_led", 0.7, "Coin không có cặp spot USDT trên Binance – giá chỉ do futures quyết định")
        elif svf is not None:
            a = clamp(1 - svf / X["perp_led_ratio"])
            b = clamp((tp - tr) / tp / 0.2) if tp and tr is not None and tp > tr else 0
            if a > 0 or b > 0:
                parts = []
                if a > 0:
                    parts.append(f"KL spot chỉ bằng {svf * 100:.0f}% KL futures")
                if b > 0:
                    parts.append(f"lực mua chủ động trên spot giảm {tp:.2f}→{tr:.2f}")
                c.bonus("perp_led", 0.6 * a + 0.4 * b, "Cú tăng chủ yếu do futures: " + ", ".join(parts))
    else:
        if svf is not None and tp and tr is not None and tr > tp and tr >= 1.0:
            a = clamp((tr - tp) / tp / 0.2)
            b = clamp(svf / X["spot_led_ratio"])
            c.bonus("spot_led", 0.6 * a + 0.4 * b,
                    f"Spot mua thật: lực mua chủ động trên spot tăng {tp:.2f}→{tr:.2f}, KL spot = {svf * 100:.0f}% futures")

    # --- funding sàn khác
    of = m.get("other_f8_avg")
    if of is not None:
        src = ", ".join(f"{n} {v:.3f}%" for n, v in (("OKX", m.get("okx_f8")), ("Bybit", m.get("bybit_f8"))) if v is not None)
        if short:
            lo, hi = cfg["scoring"]["params"]["funding_min_pct"], cfg["scoring"]["params"]["funding_high_pct"]
            if of > lo:
                c.bonus("multi_ex_funding", (of - lo) / (hi - lo), f"Funding sàn khác cũng dương cao ({src}/8h)")
        elif of < 0:
            c.bonus("multi_ex_short_fuel", -of / cfg["pump"]["params"]["funding_neg_full_pct"],
                    f"Funding sàn khác cũng âm ({src}/8h) – phe short đông trên nhiều sàn")

    # --- sổ lệnh
    ob = m.get("ob_imbalance")
    if ob is not None:
        v = ob if short else -ob
        if v >= X["ob_imbalance_min"]:
            side = "bán" if short else "mua"
            c.bonus("orderbook_ask_heavy" if short else "orderbook_bid_heavy", v / X["ob_imbalance_full"],
                    f"Sổ lệnh lệch về phía {side} trong ±{m.get('ob_range_pct', X['depth_pct']):.2g}% (mua {_fmt_usd(m['ob_bid_usd'])} / "
                    f"bán {_fmt_usd(m['ob_ask_usd'])})")

    # --- basis
    bs = m.get("basis_pct")
    if bs is not None:
        if short and bs >= X["basis_min_pct"]:
            c.bonus("basis_premium", bs / X["basis_full_pct"], f"Giá futures cao hơn giá chỉ số {bs:.2f}% – futures bị đẩy quá đà")
        elif not short and bs <= -X["basis_min_pct"]:
            c.bonus("basis_discount", -bs / X["basis_full_pct"], f"Giá futures thấp hơn giá chỉ số {bs:.2f}% – phe short đang ép")

    # --- OI so với vốn hóa
    om = m.get("oi_mcap_pct")
    f8 = m.get("funding_8h_pct")
    if om is not None and om >= X["oi_mcap_high_pct"] and f8 is not None:
        sub = om / (2 * X["oi_mcap_high_pct"])
        if short and f8 > 0:
            c.bonus("leverage_crowd", sub, f"OI bằng {om:.0f}% vốn hóa lưu hành và funding dương – đòn bẩy long dày, dễ bị quét")
        elif not short and f8 < 0:
            c.bonus("leverage_crowd", sub, f"OI bằng {om:.0f}% vốn hóa lưu hành và funding âm – đòn bẩy short dày, dễ squeeze")
        else:
            c.info(f"OI bằng {om:.0f}% vốn hóa – đòn bẩy cao, biến động mạnh hai chiều")

    # --- thanh lý
    lu, su, wm = m.get("liq_long_usd"), m.get("liq_short_usd"), m.get("liq_window_min")
    if lu is not None and wm and wm >= 1:
        win = f"{wm:.0f} phút qua" if wm < 60 else f"{wm / 60:.0f}h qua"
        if lu >= X["liq_min_usd"] and lu >= 2 * su:
            t = f"Long bị thanh lý {_fmt_usd(lu)} (short {_fmt_usd(su)}) trong {win}"
            if short:
                c.bonus("long_liquidations", lu / X["liq_full_usd"], t + " – phe long đang vỡ")
            else:
                c.penalize("long_liquidations_live", 1.0, t + " – giá đang bị xả")
        elif su >= X["liq_min_usd"] and su >= 2 * lu:
            t = f"Short bị thanh lý {_fmt_usd(su)} (long {_fmt_usd(lu)}) trong {win}"
            if short:
                c.penalize("short_squeeze_live", 1.0, "Đang có short squeeze (" + t + ")", True)
            else:
                c.bonus("short_liquidations", su / X["liq_full_usd"], t + " – short squeeze đang bắt đầu")

    # --- sự kiện xấu: mở khóa, hủy niêm yết, Monitoring, cảnh báo Upbit
    bad, good = [], []
    for u in m.get("_unlocks") or []:
        if u["pct"] >= X["unlock_min_pct"]:
            when = "hôm nay" if u["days"] == 0 else (f"{u['days']} ngày nữa" if u["days"] > 0 else "hôm qua")
            bad.append((clamp(u["pct"] / X["unlock_full_pct"]),
                        f"Mở khóa {u['pct']:g}% lượng lưu hành {when} ({u['date']:%d/%m}){' – ' + u['note'] if u['note'] else ''}"))
    for a in m.get("_ann") or []:
        d = datetime.fromtimestamp(a["ts"] / 1000).strftime("%d/%m")
        (bad if a["kind"] == "bear" else good).append((1.0, f"Thông báo Binance {d}: {a['title']}"))
    up = m.get("_upbit")
    if up:
        if up["warning"]:
            bad.append((1.0, "Upbit gắn nhãn CẢNH BÁO đầu tư"))
        if "lượng nạp lên sàn tăng đột biến" in up["cautions"]:
            bad.append((0.7, "Upbit: lượng nạp coin lên sàn tăng đột biến (dễ có áp lực bán)"))
        others = [x for x in up["cautions"] if x != "lượng nạp lên sàn tăng đột biến"]
        if others:
            c.info("Upbit lưu ý: " + ", ".join(others))
        if up.get("new_krw_ms"):
            h = (time.time() * 1000 - up["new_krw_ms"]) / H
            good.append((1.0, f"Upbit vừa mở giao dịch KRW (~{h:.0f}h trước)"))
    if bad:
        sub = max(x for x, _ in bad)
        txt = "; ".join(t for _, t in bad)
        if short:
            c.bonus("bearish_event", sub, "Sự kiện bất lợi: " + txt)
        else:
            c.penalize("bearish_event", sub, "Sự kiện bất lợi cho long (" + txt + ")", True)
    if good:
        sub = max(x for x, _ in good)
        txt = "; ".join(t for _, t in good)
        if short:
            c.penalize("bullish_event", sub, "Có tin tốt – nguy hiểm cho short (" + txt + ")", True)
        else:
            c.bonus("bullish_event", sub, "Tin tốt: " + txt)


def explain(plus, minus):
    parts = [f"+{p:.0f} {t}" for p, t in plus] + [f"−{p:.0f} {t}" for p, t in minus]
    return "; ".join(parts) if parts else "Chưa thấy dấu hiệu rõ ràng"
