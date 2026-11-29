# -*- coding: utf-8 -*-
"""
Kế hoạch vào lệnh theo quy tắc (không phải dự đoán chắc chắn):
  SHORT: chờ giá hồi lên vùng kháng cự gần nhất (đỉnh 1h gần đây / đỉnh 24h), SL trên kháng cự + đệm ATR,
         TP1 = hỗ trợ gần nhất bên dưới, TP2 = theo bội số rủi ro (R).
  LONG : nếu vừa phá đỉnh -> chờ giá về test lại vùng vừa phá; nếu không -> chờ về hỗ trợ gần nhất / EMA20 1h.
         SL dưới hỗ trợ - đệm ATR, TP1 = kháng cự gần nhất bên trên, TP2 = theo bội số R.
ATR = biên độ dao động trung bình 14 nến 1h.
"""
import indicators as ind


def atr(kl, n=14):
    if len(kl) < n + 1:
        return None
    trs = []
    for i in range(1, len(kl)):
        h, l, pc = kl[i]["h"], kl[i]["l"], kl[i - 1]["c"]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    a = sum(trs[:n]) / n
    for tr in trs[n:]:
        a = (a * (n - 1) + tr) / n
    return a


def ema(vals, n):
    if not vals:
        return None
    k = 2 / (n + 1)
    e = vals[0]
    for v in vals[1:]:
        e = v * k + e * (1 - k)
    return e


def _levels(kl, lookback):
    kl = kl[-lookback:]
    highs = [k["h"] for k in kl]
    lows = [k["l"] for k in kl]
    ph = [highs[i] for i in ind.pivot_highs(highs, 2, 2)]
    pl = [lows[i] for i in ind.pivot_lows(lows, 2, 2)]
    return ph, pl


def _tp2(entry, risk, tp1, levels, tp2_r, d):
    """TP2: mức hỗ trợ/kháng cự tiếp theo gần nhất nằm xa hơn TP1 ít nhất 0.5R và không xa quá tp2_r*R;
    nếu không có thì lấy entry ± tp2_r*R (luôn xa hơn TP1 ít nhất 0.5R)."""
    far = entry + d * tp2_r * risk
    for x in levels:  # levels đã sắp từ gần tới xa
        if d * (x - tp1) >= 0.5 * risk and d * (far - x) >= 0:
            return x
    if d * (far - tp1) < 0.5 * risk:
        far = tp1 + d * risk
    return far


def make_plan(m, cfg, side):
    P = cfg["plan"]
    kl = m.get("_k1c") or []
    price = m.get("price")
    a = atr(kl, P["atr_period"])
    if not price or not a or len(kl) < 30:
        return None
    ph, pl = _levels(kl, P["lookback_candles"])
    e20 = ema([k["c"] for k in kl], 20)
    hi24 = m.get("high_24h")
    buf = P["sl_buffer_atr"] * a
    out = {"side": side, "atr": a, "price": price}
    real_zone = True    # vùng vào dựa trên mức giá thật (kháng cự / hỗ trợ / đỉnh vừa phá)

    if side == "short":
        res = sorted(x for x in ph + ([hi24] if hi24 else []) if x > price)
        r1 = next((x for x in res if x - price <= P["max_zone_atr"] * a), None)
        if r1:
            hi, lo = r1, max(price, r1 - P["zone_width_atr"] * a)
            basis = "kháng cự " + ("đỉnh 24h" if hi24 and abs(r1 - hi24) < 1e-12 else "đỉnh 1h gần nhất")
        else:
            lo, hi = price, price + P["zone_width_atr"] * a
            basis = "nhịp hồi nhỏ, không có kháng cự gần"
            real_zone = False
        entry = price if lo <= price <= hi else (lo + hi) / 2  # đã trong vùng: vào ngay
        sl = max(hi + buf, entry * (1 + P["min_sl_pct"] / 100))
        if hi24 and hi <= hi24 <= hi + 1.5 * a:
            sl = max(sl, hi24 + 0.3 * a)  # đặt SL trên đỉnh 24h
        risk = sl - entry
        # TP phải nằm dưới cả giá vào lẫn giá hiện tại (lệnh chờ ở trên giá hiện tại)
        sup = sorted((x for x in pl + ([e20] if e20 and e20 < price else []) if x < min(entry - 0.5 * risk, price)),
                     reverse=True)
        tp1 = sup[0] if sup else min(entry - P["tp1_r"] * risk, price - 0.5 * risk)
        real_tp = bool(sup)
        tp2 = _tp2(entry, risk, tp1, sup[1:], P["tp2_r"], -1)
        reward1 = entry - tp1
    else:
        if m.get("breakout_1h"):
            lvl = max(k["h"] for k in kl[-P["breakout_lookback"] - 1:-1])
            lo, hi = lvl, min(price, lvl + P["zone_width_atr"] * a)
            basis = "test lại đỉnh vừa phá"
        else:
            sups = sorted((x for x in pl + ([e20] if e20 else []) if x < price), reverse=True)
            s1 = next((x for x in sups if price - x <= P["max_zone_atr"] * a), None)
            if s1:
                lo, hi = s1, min(price, s1 + P["zone_width_atr"] * a)
                basis = "hỗ trợ " + ("EMA20 1h" if e20 and abs(s1 - e20) < 1e-12 else "đáy 1h gần nhất")
            else:
                lo, hi = price - P["zone_width_atr"] * a, price
                basis = "nhịp điều chỉnh nhỏ, không có hỗ trợ gần"
                real_zone = False
        if hi < lo:
            lo, hi = hi, lo
        entry = price if lo <= price <= hi else (lo + hi) / 2  # đã trong vùng: vào ngay
        sl = min(lo - buf, entry * (1 - P["min_sl_pct"] / 100))
        risk = entry - sl
        # TP phải nằm trên cả giá vào lẫn giá hiện tại (vd giá đang ở đúng đỉnh 24h)
        res = sorted(x for x in ph + ([hi24] if hi24 else []) if x > max(entry + 0.5 * risk, price))
        tp1 = res[0] if res else max(entry + P["tp1_r"] * risk, price + 0.5 * risk)
        real_tp = bool(res)
        tp2 = _tp2(entry, risk, tp1, res[1:], P["tp2_r"], 1)
        reward1 = tp1 - entry
    if risk <= 0 or tp1 <= 0:
        return None
    if tp2 <= 0:          # SL quá xa (coin biến động cực mạnh): TP2 không được âm
        tp2 = tp1 / 2
    out.update(entry_lo=lo, entry_hi=hi, entry=entry, sl=sl, tp1=tp1, tp2=tp2, basis=basis,
               rr1=reward1 / risk, rr2=abs(tp2 - entry) / risk, sl_pct=risk / entry * 100,
               in_zone=real_zone and lo <= price <= hi, vung_that=real_zone, tp_that=real_tp)
    # R:R chỉ "đạt" khi TP1 là mức giá thật (không tính TP mặc định theo bội số R); 1e-9: tránh sai số làm tròn
    out["good_rr"] = real_tp and out["rr1"] >= P["min_rr"] - 1e-9
    return out


def _p(x):
    return f"{x:.6g}"


def plan_text(pl):
    if not pl:
        return "Chưa đủ dữ liệu để lập kế hoạch"
    short = pl["side"] == "short"
    sign = -1 if short else 1
    pct = lambda x: (x / pl["entry"] - 1) * 100  # noqa: E731
    if pl["in_zone"]:
        where = (f"giá đang trong vùng {_p(pl['entry_lo'])}–{_p(pl['entry_hi'])} ({pl['basis']}), "
                 f"có thể vào ngay quanh {_p(pl['entry'])}")
    else:
        where = (f"{'chờ giá hồi lên' if short else 'chờ giá lùi về'} vùng {_p(pl['entry_lo'])}–{_p(pl['entry_hi'])} "
                 f"({pl['basis']}), đặt lệnh chờ ở {_p(pl['entry'])}")
    s = (f"{'SHORT' if short else 'LONG'}: {where}; "
         f"SL {_p(pl['sl'])} ({'+' if short else '−'}{pl['sl_pct']:.1f}%); "
         f"TP1 {_p(pl['tp1'])} ({pct(pl['tp1']):+.1f}%), TP2 {_p(pl['tp2'])} ({pct(pl['tp2']):+.1f}%); "
         f"R:R {pl['rr1']:.1f} / {pl['rr2']:.1f}")
    if not pl["good_rr"]:
        s += " – ⚠ tỷ lệ lời/lỗ thấp, không nên vào"
    _ = sign
    return s


def simulate(plan, kl, ts):
    """
    Mô phỏng kế hoạch trên nến 5 phút trong 24h sau lúc quét, cách quản lý lệnh phổ biến:
      - vào lệnh tại giá entry: nếu lúc quét giá đã trong vùng thì vào ngay (khớp luôn),
        ngược lại là lệnh chờ ở giữa vùng (khớp khi giá chạm tới);
      - chạm TP1: chốt 50%, dời SL phần còn lại về giá vào (hòa vốn);
      - phần còn lại chốt ở TP2, hoặc thoát ở hòa vốn, hoặc tính theo giá cuối 24h nếu vẫn mở.
    Thận trọng: cùng một nến chạm cả SL và TP thì tính SL; nến khớp lệnh chỉ xét SL.
    Trả về (khớp?, kết quả, R) – R = lời/lỗ tính theo bội số rủi ro ban đầu.
    """
    short = plan["side"] == "short"
    entry, sl, tp1, tp2 = plan["entry"], plan["sl"], plan["tp1"], plan["tp2"]
    risk = abs(sl - entry)
    r1, r2 = abs(tp1 - entry) / risk, abs(tp2 - entry) / risk
    filled = bool(plan.get("in_zone"))  # giá đã trong vùng lúc quét: vào ngay theo giá thị trường
    half = False
    last_close = None
    for k in kl:
        o_t, h, l, c = int(k[0]), float(k[2]), float(k[3]), float(k[4])
        if o_t < ts:  # chỉ dùng nến bắt đầu sau lúc quét (tránh giá trước tín hiệu)
            continue
        last_close = c
        if not filled:
            if (short and h >= entry) or (not short and l <= entry):
                filled = True
                # nến khớp lệnh: không biết thứ tự giá trong nến -> chỉ xét SL (thận trọng), chưa tính TP
                if (short and h >= sl) or (not short and l <= sl):
                    return True, "SL", -1.0
                continue
            elif (short and l <= tp1) or (not short and h >= tp1):
                return False, "Không khớp (giá chạy trước)", None
            else:
                continue
        stop = sl if not half else entry
        if (short and h >= stop) or (not short and l <= stop):
            return (True, "SL", -1.0) if not half else (True, "TP1 rồi hòa vốn", 0.5 * r1)
        if (short and l <= tp2) or (not short and h >= tp2):
            return True, "TP2", 0.5 * r1 + 0.5 * r2  # chạm TP2 nghĩa là đã qua TP1 (chốt 50% ở mỗi mức)
        if not half and ((short and l <= tp1) or (not short and h >= tp1)):
            half = True
    if not filled:
        return False, "Không khớp", None
    mark = ((entry - last_close) if short else (last_close - entry)) / risk if last_close else 0.0
    if half:
        return True, "TP1, còn mở", 0.5 * r1 + 0.5 * mark
    return True, "Đang mở", mark
