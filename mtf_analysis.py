# -*- coding: utf-8 -*-
"""
Phân tích ĐA KHUNG GIỜ + NHIỀU CHỈ SỐ + MÔ HÌNH WYCKOFF -> KẾT LUẬN CUỐI CÙNG.

1) Mỗi khung (15m, 1h, 4h, 1d) đọc nhiều tín hiệu, mỗi tín hiệu có hướng (+ tăng / − giảm) và độ mạnh:
   xu hướng EMA 20/50/200, cắt EMA20, MACD, RSI + phân kỳ, Stochastic RSI, Bollinger %B, ADX/DMI, OBV, khối lượng.
   -> điểm khung trong [-1, +1].
2) Đồng thuận đa khung = trung bình có trọng số các khung (khung lớn nặng hơn) -> [-100, +100].
3) Wyckoff (quy tắc gần đúng) trên khung 1h và 4h:
   PHÂN PHỐI (sau xu hướng tăng): BC → AR → ST → UTAD → SOW → LPSY → markdown (pha A→E)
   TÍCH LŨY  (sau xu hướng giảm): SC → AR → ST → Spring → SOS → LPS → markup (pha A→E)
4) Kết luận = điểm bộ quét (cũ) + đồng thuận đa khung + Wyckoff, theo trọng số trong config.yaml (mục phan_tich).
Tất cả là hàm thuần (không gọi mạng) để kiểm thử được.
"""
import math

import candles as cdl
import indicators as ind

TF_LABEL = {"15m": "15 phút", "1h": "1 giờ", "4h": "4 giờ", "1d": "1 ngày"}


def _closed(kl):
    return [k for k in kl if k.get("closed", True)]


# ====================================================================== 1) từng khung
def analyze_tf(kl, tf, P):
    """kl: list nến đã đóng {o,h,l,c,v}. Trả về dict {tf, score (-1..1), trend, signals[(dir, strength, text)], metrics}."""
    out = {"tf": tf, "score": 0.0, "trend": "không đủ dữ liệu", "signals": [], "metrics": {},
           "patterns": [], "candle_score": 0.0}
    if len(kl) >= 15:  # mô hình nến chỉ cần ít nến
        out["patterns"] = cdl.detect(kl, int(P.get("nen_gan_nhat", 3)))
        out["candle_score"] = cdl.score(out["patterns"])
    if len(kl) < 60:
        return out
    c = [k["c"] for k in kl]
    h = [k["h"] for k in kl]
    lo = [k["l"] for k in kl]
    v = [k["v"] for k in kl]
    sig = out["signals"]

    def add(d, s, text):
        if s > 0:
            sig.append((d, min(1.0, s), text))

    e20, e50, e200 = ind.ema(c, 20), ind.ema(c, 50), ind.ema(c, 200)
    last = c[-1]
    # --- xu hướng EMA
    pts, n = 0, 0
    for a, b in ((last, e20[-1]), (e20[-1], e50[-1]), (e50[-1], e200[-1])):
        if a is not None and b is not None:
            pts += 1 if a > b else -1
            n += 1
    trend = pts / n if n else 0
    out["trend"] = "TĂNG" if trend >= 0.6 else "GIẢM" if trend <= -0.6 else "ĐI NGANG"
    if trend:
        chain = "50>200" if n == 3 else "50"  # thiếu EMA200 (chưa đủ 200 nến) thì không nhắc tới
        desc = f"EMA20>{chain}, giá trên EMA20" if trend >= 1 else \
            f"EMA20<{chain.replace('>', '<')}, giá dưới EMA20" if trend <= -1 else ("nghiêng tăng" if trend > 0 else "nghiêng giảm")
        add(1 if trend > 0 else -1, abs(trend), f"Xu hướng {out['trend'].lower()} ({desc})")
    # --- cắt EMA20 gần đây
    for i in range(1, 4):
        if e20[-i] is None or e20[-i - 1] is None:
            break
        if c[-i - 1] >= e20[-i - 1] and c[-i] < e20[-i]:
            add(-1, 0.6, f"Giá vừa cắt xuống EMA20 ({i} nến trước)")
            break
        if c[-i - 1] <= e20[-i - 1] and c[-i] > e20[-i]:
            add(1, 0.6, f"Giá vừa cắt lên EMA20 ({i} nến trước)")
            break
    # --- MACD
    ml, ms, mh = ind.macd(c)
    if mh[-1] is not None and mh[-2] is not None:
        out["metrics"]["macd_hist"] = mh[-1]
        crossed = None
        for i in range(1, 4):
            if mh[-i] is not None and mh[-i - 1] is not None and (mh[-i] < 0) != (mh[-i - 1] < 0):
                crossed = (mh[-i] < 0, i)
                break
        if crossed:
            add(-1 if crossed[0] else 1, 0.8, f"MACD vừa cắt {'xuống' if crossed[0] else 'lên'} đường tín hiệu ({crossed[1]} nến trước)")
        elif mh[-1] < 0 and mh[-1] < mh[-2]:
            add(-1, 0.5, "MACD âm và đang giảm thêm")
        elif mh[-1] > 0 and mh[-1] > mh[-2]:
            add(1, 0.5, "MACD dương và đang tăng thêm")
        elif mh[-1] > 0 and mh[-1] < mh[-2]:
            add(-1, 0.3, "MACD dương nhưng đang yếu dần")
        elif mh[-1] < 0 and mh[-1] > mh[-2]:
            add(1, 0.3, "MACD âm nhưng đang hồi dần")
    # --- RSI + phân kỳ
    r = ind.rsi(c)
    if r[-1] is not None:
        out["metrics"]["rsi"] = r[-1]
        if r[-1] >= P["rsi_qua_mua"]:
            add(-1, 0.5, f"RSI quá mua ({r[-1]:.0f})")
        elif r[-1] <= P["rsi_qua_ban"]:
            add(1, 0.5, f"RSI quá bán ({r[-1]:.0f})")
        dv = ind.bearish_divergence(h, r, lookback=40, min_rsi=60)
        if dv and dv["bars_ago"] <= 10:
            add(-1, 1.0, f"Phân kỳ RSI giảm (RSI {dv['rsi1']:.0f}→{dv['rsi2']:.0f} khi giá lập đỉnh cao hơn)")
        neg_r = [100 - x if x is not None else None for x in r]
        bv = ind.bearish_divergence([-x for x in lo], neg_r, lookback=40, min_rsi=60)
        if bv and bv["bars_ago"] <= 10:
            add(1, 1.0, f"Phân kỳ RSI tăng (RSI {100 - bv['rsi1']:.0f}→{100 - bv['rsi2']:.0f} khi giá lập đáy thấp hơn)")
    # --- Stochastic RSI
    k, d = ind.stoch_rsi(c)
    if k[-1] is not None and d[-1] is not None and k[-2] is not None and d[-2] is not None:
        out["metrics"]["stoch_k"] = k[-1]
        if k[-2] >= d[-2] and k[-1] < d[-1] and max(k[-2], d[-2]) >= 80:
            add(-1, 0.7, f"Stoch RSI cắt xuống từ vùng quá mua ({k[-1]:.0f})")
        elif k[-2] <= d[-2] and k[-1] > d[-1] and min(k[-2], d[-2]) <= 20:
            add(1, 0.7, f"Stoch RSI cắt lên từ vùng quá bán ({k[-1]:.0f})")
    # --- Bollinger %B
    pb = ind.percent_b(c)
    if pb[-1] is not None and pb[-2] is not None:
        out["metrics"]["percent_b"] = pb[-1]
        if max(x for x in pb[-4:-1] if x is not None) > 1 and pb[-1] < 1:
            add(-1, 0.6, "Giá vượt dải Bollinger trên rồi quay vào trong (dễ đảo chiều giảm)")
        elif min(x for x in pb[-4:-1] if x is not None) < 0 and pb[-1] > 0:
            add(1, 0.6, "Giá thủng dải Bollinger dưới rồi quay vào trong (dễ bật tăng)")
    # --- ADX / DMI
    a, pdi, mdi = ind.adx(h, lo, c)
    if a[-1] is not None:
        out["metrics"].update(adx=a[-1], pdi=pdi[-1], mdi=mdi[-1])
        if a[-1] >= P["adx_xu_huong"]:
            if mdi[-1] > pdi[-1]:
                add(-1, min(1, a[-1] / 50), f"ADX {a[-1]:.0f}: xu hướng giảm có lực (-DI {mdi[-1]:.0f} > +DI {pdi[-1]:.0f})")
            else:
                add(1, min(1, a[-1] / 50), f"ADX {a[-1]:.0f}: xu hướng tăng có lực (+DI {pdi[-1]:.0f} > -DI {mdi[-1]:.0f})")
    # --- OBV phân kỳ với giá
    ob = ind.obv(c, v)
    ps, os_ = ind.slope_pct(c, 20), ind.slope_pct(ob, 20)
    if ps is not None and os_ is not None:
        if ps > 0.05 and os_ < 0:
            add(-1, 0.6, "OBV giảm trong khi giá tăng (dấu hiệu phân phối ngầm)")
        elif ps < -0.05 and os_ > 0:
            add(1, 0.6, "OBV tăng trong khi giá giảm (dấu hiệu gom hàng ngầm)")
    # --- khối lượng đột biến
    avg = sum(v[-21:-1]) / 20
    if avg > 0 and v[-1] >= 2 * avg:
        red = kl[-1]["c"] < kl[-1]["o"]
        add(-1 if red else 1, 0.5, f"Khối lượng nến cuối gấp {v[-1] / avg:.1f} lần TB20, nến {'đỏ' if red else 'xanh'}")
    raw = sum(dd * s for dd, s, _ in sig)
    out["score"] = math.tanh(raw / P["chuan_hoa"])
    return out


def confluence(per_tf, weights):
    """Đồng thuận có trọng số các khung, trả về (điểm -100..100, số khung giảm, số khung tăng, tổng khung)."""
    tw = sum(weights.get(r["tf"], 0) for r in per_tf if r["signals"] or r["trend"] != "không đủ dữ liệu")
    if not tw:
        return 0.0, 0, 0, 0
    s = sum(weights.get(r["tf"], 0) * r["score"] for r in per_tf) / tw
    down = sum(1 for r in per_tf if r["score"] <= -0.2)
    up = sum(1 for r in per_tf if r["score"] >= 0.2)
    return s * 100, down, up, sum(1 for r in per_tf if r["signals"] or r["trend"] != "không đủ dữ liệu")


# ====================================================================== 3) Wyckoff
def _wyckoff_distribution(kl, P):
    """Tìm cấu trúc PHÂN PHỐI trên nến đã đóng. Trả về dict hoặc None."""
    W, pre = int(P["wy_vung"]), int(P["wy_truoc"])
    if len(kl) < W + pre:
        return None
    seg = kl[-W:]
    before = kl[-W - pre:-W]
    h = [k["h"] for k in seg]
    lo = [k["l"] for k in seg]
    c = [k["c"] for k in seg]
    v = [k["v"] for k in seg]
    vol_avg = sum(k["v"] for k in kl[-W - 20:]) / len(kl[-W - 20:])
    atr = sum(k["h"] - k["l"] for k in seg) / len(seg)
    # xu hướng tăng trước đó
    base = min(k["l"] for k in before)
    # BC = đỉnh cục bộ ĐẦU TIÊN nằm gần đỉnh vùng, có khối lượng cao trào và sau đó giảm đủ sâu (AR).
    # (UTAD về sau có thể vượt BC nên không lấy đỉnh cao nhất cả vùng.)
    top, bottom = max(h), min(lo)
    i_bc = i_bcv = None
    for i in range(len(seg) - 5):
        if h[i] < top - 0.35 * (top - bottom) or h[i] < max(h[max(0, i - 5):i + 6]):
            continue
        near = range(max(0, i - 2), min(len(seg), i + 3))
        j = max(near, key=lambda x: v[x])
        nxt = [lo[x] for x in range(i + 1, min(len(seg), i + 1 + int(P["wy_ar_toi_da"])))]
        if v[j] >= 1.5 * vol_avg and nxt and (h[i] - min(nxt)) / abs(h[i]) * 100 >= P["wy_bien_do_toi_thieu_pct"]:
            i_bc, i_bcv = i, j
            break
    if i_bc is None:
        return None
    if (h[i_bc] - base) / abs(base) * 100 < P["wy_tang_truoc_pct"]:  # (chạy cả với giá lật âm khi tìm tích lũy)
        return None
    ev = []
    bc_hi = h[i_bc]
    ev.append(("BC", i_bc, bc_hi, "Đỉnh cao trào mua (Buying Climax)" +
               (f", KL gấp {v[i_bcv] / vol_avg:.1f} lần TB" if v[i_bcv] >= 1.5 * vol_avg else "")))
    # AR: đáy phản ứng sau BC
    after = range(i_bc + 1, min(len(seg), i_bc + 1 + int(P["wy_ar_toi_da"])))
    if not after:
        return None
    i_ar = min(after, key=lambda i: lo[i])
    sup = lo[i_ar]
    width = (bc_hi - sup) / abs(sup) * 100
    if width < P["wy_bien_do_toi_thieu_pct"]:
        return None
    ev.append(("AR", i_ar, sup, "Phản ứng giảm tự động (Automatic Reaction) – tạo hỗ trợ vùng"))
    tol = max(atr * 0.6, abs(bc_hi) * 0.01)
    phase = "A"
    # ST: quay lại gần đỉnh với khối lượng thấp hơn BC
    i_st = None
    for i in range(i_ar + 2, len(seg)):
        if abs(h[i] - bc_hi) <= tol and v[i] < v[i_bcv]:
            i_st = i
            ev.append(("ST", i, h[i], "Kiểm tra lại đỉnh (Secondary Test) với khối lượng thấp hơn"))
            phase = "B"
            break
    # UTAD: vượt đỉnh rồi đóng cửa quay lại dưới đỉnh
    i_ut = None
    start = (i_st or i_ar) + 1
    for i in range(start, len(seg)):
        if h[i] > bc_hi and (c[i] < bc_hi or (i + 1 < len(seg) and c[i + 1] < bc_hi)):
            i_ut = i
            ev.append(("UTAD", i, h[i], "Bẫy tăng giá (Upthrust After Distribution): vượt đỉnh rồi rơi lại vào vùng"))
            phase = "C"
            break
    # SOW: đóng cửa dưới hỗ trợ
    i_sow = None
    for i in range(max(i_ar + 2, (i_ut or i_st or i_ar) + 1), len(seg)):
        if c[i] < sup:
            i_sow = i
            ev.append(("SOW", i, c[i], "Dấu hiệu yếu (Sign of Weakness): đóng cửa dưới hỗ trợ"
                       + (f", KL gấp {v[i] / vol_avg:.1f} lần TB" if v[i] >= 1.3 * vol_avg else "")))
            phase = "D"
            break
    if i_sow is not None:
        # LPSY: hồi lên nhưng không lấy lại hỗ trợ, khối lượng thấp
        for i in range(i_sow + 1, len(seg) - 1):
            if h[i] >= sup - tol and h[i] <= sup + tol and c[i] < sup and v[i] < vol_avg:
                ev.append(("LPSY", i, h[i], "Điểm cung cuối (Last Point of Supply): hồi lên hỗ trợ cũ thất bại"))
                break
        if c[-1] < sup - atr and c[-1] <= min(c[i_sow:]) + 0.3 * atr:
            phase = "E"
    conf = min(1.0, 0.15 * len(ev) + (0.15 if v[i_bcv] >= 1.5 * vol_avg else 0)
               + (0.1 if i_ut is not None else 0) + (0.1 if i_sow is not None and v[i_sow] >= 1.3 * vol_avg else 0))
    return {"phase": phase, "events": ev, "conf": conf, "support": sup, "resistance": bc_hi, "width_pct": width}


def _mirror(kl):
    return [{"o": -k["o"], "h": -k["l"], "l": -k["h"], "c": -k["c"], "v": k["v"]} for k in kl]


ACC_NAMES = {"BC": ("SC", "Đáy cao trào bán (Selling Climax)"),
             "AR": ("AR", "Phản ứng tăng tự động (Automatic Rally) – tạo kháng cự vùng"),
             "ST": ("ST", "Kiểm tra lại đáy (Secondary Test) với khối lượng thấp hơn"),
             "UTAD": ("Spring", "Rũ bỏ (Spring): thủng đáy rồi quay lại vào vùng"),
             "SOW": ("SOS", "Dấu hiệu mạnh (Sign of Strength): đóng cửa trên kháng cự"),
             "LPSY": ("LPS", "Điểm hỗ trợ cuối (Last Point of Support): lùi về kháng cự cũ và giữ được")}

PHASE_VI = {"A": "pha A (dừng xu hướng cũ)", "B": "pha B (xây dựng vùng giá)", "C": "pha C (kiểm tra – bẫy giá)",
            "D": "pha D (xu hướng mới bắt đầu)", "E": "pha E (xu hướng mới đã chạy)"}


def wyckoff(kl, P, tf=""):
    """Tìm cả cấu trúc phân phối và tích lũy; trả về cấu trúc có độ tin cậy cao hơn (hoặc None)."""
    kl = _closed(kl)
    dist = _wyckoff_distribution(kl, P)
    acc = _wyckoff_distribution(_mirror(kl), P)
    if acc:
        acc["events"] = [(ACC_NAMES[n][0], i, -p, ACC_NAMES[n][1] + (t[t.index(","):] if "," in t and "KL" in t else ""))
                         for n, i, p, t in acc["events"]]
        acc["support"], acc["resistance"] = -acc["resistance"], -acc["support"]
    cands = [(x, k) for x, k in ((dist, "phan_phoi"), (acc, "tich_luy"))
             if x and len(x["events"]) >= 3 and x["conf"] >= P["wy_tin_cay_toi_thieu"]]
    if not cands:
        return None
    best, kind = max(cands, key=lambda t: t[0]["conf"])
    best["kind"] = kind
    best["tf"] = tf
    best["dir"] = -1 if kind == "phan_phoi" else 1
    names = " → ".join(e[0] for e in best["events"])
    best["text"] = (f"Wyckoff {'PHÂN PHỐI' if kind == 'phan_phoi' else 'TÍCH LŨY'} khung {TF_LABEL.get(tf, tf)}, "
                    f"{PHASE_VI[best['phase']]}: {names} (tin cậy {best['conf'] * 100:.0f}%)")
    return best


# ====================================================================== 4) kết luận
PHASE_SCORE = {"A": 58, "B": 62, "C": 85, "D": 92, "E": 68}


def candle_bias(per_tf, weights):
    """Thiên hướng mô hình nến có trọng số các khung, -100..100."""
    tw = sum(weights.get(r["tf"], 0) for r in per_tf)
    return sum(weights.get(r["tf"], 0) * r.get("candle_score", 0.0) for r in per_tf) / tw * 100 if tw else 0.0


HUONG_W = {"da_khung": 0.4, "wyckoff": 0.2, "mo_hinh_nen": 0.2, "so_lenh_dong_tien": 0.2}


def tech_direction(conf, wy, cbias, P, ofb=None):
    """Hướng kỹ thuật độc lập với danh sách: gộp đa khung, Wyckoff, mô hình nến và (nếu có) sổ lệnh + dòng tiền.
    Mặc định 40/20/20/20; thiếu dữ liệu sổ lệnh thì chia lại theo tỉ lệ (50/25/25)."""
    w = dict(HUONG_W, **(P.get("trong_so_huong") or {}))
    wy_v = (wy["dir"] * wy["conf"] * 100) if wy else 0.0
    items = [(conf, w["da_khung"]), (wy_v, w["wyckoff"]), (cbias, w["mo_hinh_nen"])]
    if ofb is not None:
        items.append((ofb, w["so_lenh_dong_tien"]))
    tw = sum(x for _, x in items)
    x = sum(v * k for v, k in items) / tw if tw else 0.0
    th, strong = P.get("nguong_huong", 15), P.get("nguong_huong_manh", 40)
    if x >= th:
        label = "Nghiêng mạnh LONG" if x >= strong else "Nghiêng LONG"
    elif x <= -th:
        label = "Nghiêng mạnh SHORT" if x <= -strong else "Nghiêng SHORT"
    else:
        label = "Trung lập"
    return round(x, 1), label


def pattern_summary(per_tf, limit=4):
    items = []
    for r in per_tf:
        for p in r.get("patterns", []):
            if p["dir"] != 0:
                items.append((p["strength"], r["tf"], p))
    items.sort(key=lambda t: -t[0])
    txt = []
    for _, tf, p in items[:limit]:
        when = "nến vừa đóng" if p["ago"] == 0 else f"{p['ago']} nến trước"
        txt.append(f"{'▲' if p['dir'] > 0 else '▼'} {p['vi']} ({TF_LABEL.get(tf, tf)}, {when}"
                   + ("" if p["context"] else ", chưa đúng bối cảnh") + ")")
    return txt


def conclude(mode, base_score, danger, per_tf, wy, P, of=None):
    """Gộp điểm bộ quét + đồng thuận đa khung + Wyckoff + mô hình nến + sổ lệnh/dòng tiền -> (điểm tổng hợp 0..100, nhãn, ý chính)."""
    short = mode == "short"
    conf, down, up, n = confluence(per_tf, P["trong_so_khung"])
    mtf_part = (-conf + 100) / 2 if short else (conf + 100) / 2        # 0..100, cao = thuận hướng lệnh
    cb = candle_bias(per_tf, P["trong_so_khung"])
    candle_part = (-cb + 100) / 2 if short else (cb + 100) / 2
    ofb = of["bias"] if of else None
    of_part = None if ofb is None else ((-ofb + 100) / 2 if short else (ofb + 100) / 2)
    direction, dir_label = tech_direction(conf, wy, cb, P, ofb)
    wy_part, wy_txt = 50.0, None
    if wy:
        if (wy["dir"] == -1) == short:
            wy_part = 50 + (PHASE_SCORE[wy["phase"]] - 50) * wy["conf"] * 2
        else:
            wy_part = 50 - 35 * wy["conf"]
        wy_part = max(0.0, min(100.0, wy_part))
        wy_txt = wy["text"]
    w = P["trong_so_ket_luan"]
    wy_raw = (wy["dir"] * wy["conf"] * 100) if wy else 0.0
    comp = [("diem_quet", "Điểm bộ quét", base_score, base_score, w["diem_quet"]),
            ("da_khung", "Đồng thuận đa khung", conf, mtf_part, w["da_khung"]),
            ("wyckoff", "Wyckoff", wy_raw, wy_part, w["wyckoff"]),
            ("mo_hinh_nen", "Mô hình nến", cb, candle_part, w.get("mo_hinh_nen", 0))]
    if of_part is not None:
        comp.append(("so_lenh_dong_tien", "Sổ lệnh & dòng tiền", ofb, of_part, w.get("so_lenh_dong_tien", 0)))
    tw = sum(c[4] for c in comp)
    final = sum(c[3] * c[4] for c in comp) / tw
    # bảng điểm minh bạch: giá trị gốc, điểm thuận hướng lệnh (0..100), trọng số đã chuẩn hóa, điểm đóng góp
    breakdown = [{"key": k, "name": nm, "raw": round(raw, 1), "part": round(part, 1), "weight": round(wt / tw, 4),
                  "contrib": round(part * wt / tw, 2)} for k, nm, raw, part, wt in comp]
    side = "SHORT" if short else "LONG"
    agree = down if short else up
    reasons = [f"Đa khung: {agree}/{n} khung {'giảm' if short else 'tăng'} "
               f"(đồng thuận {conf:+.0f}; " + ", ".join(f"{TF_LABEL.get(r['tf'], r['tf'])} {r['score']:+.2f}" for r in per_tf) + ")"]
    if wy_txt:
        reasons.append(wy_txt)
    pats = pattern_summary(per_tf)
    if pats:
        reasons.append("Mô hình nến: " + "; ".join(pats))
    if of:
        reasons.append(f"Sổ lệnh & dòng tiền lớn: {of['label']} ({ofb:+.0f})")
    reasons.append(f"Hướng kỹ thuật: {dir_label} ({direction:+.0f})")
    reasons.append(f"Điểm bộ quét {base_score:.0f}")
    # hướng kỹ thuật nghiêng ngược chiều lệnh (từ ngưỡng "nghiêng", mặc định 15) -> không cho nhãn MẠNH / CÂN NHẮC
    opp = P.get("nguong_huong", 15)
    against = (direction >= opp) if short else (direction <= -opp)
    if danger:
        final = min(final, 30.0)
        label = f"KHÔNG {side}"
        reasons.insert(0, "Có cờ đỏ của bộ quét")
    elif against and final >= P["nguong_cho"]:
        label = "CHỜ XÁC NHẬN"  # kỹ thuật nghiêng mạnh về phía ngược lại: không vội vào lệnh
        reasons.insert(0, f"Hướng kỹ thuật ngược chiều ({dir_label}) nên chưa vào lệnh")
    elif final >= P["nguong_manh"] and mtf_part >= 55 and agree >= 2:
        label = f"{side} MẠNH"
    elif final >= P["nguong_can_nhac"]:
        label = f"CÂN NHẮC {side}"
    elif final >= P["nguong_cho"]:
        label = "CHỜ XÁC NHẬN"
    else:
        label = f"KHÔNG {side}"
    strong = P.get("nguong_huong_manh", 40)
    if ofb is not None and label == f"{side} MẠNH" and (ofb >= strong if short else ofb <= -strong):
        label = f"CÂN NHẮC {side}"  # dòng tiền/sổ lệnh đang nghiêng mạnh ngược chiều: hạ một bậc
        reasons.insert(0, f"Dòng tiền ngược chiều ({of['label']}) nên hạ xuống CÂN NHẮC")
    return round(final, 1), label, reasons, {"confluence": conf, "mtf_part": mtf_part, "wy_part": wy_part,
                                             "candle_bias": cb, "candle_part": candle_part, "of_bias": ofb, "of_part": of_part,
                                             "direction": direction,
                                             "direction_label": dir_label, "agree": agree, "n_tf": n,
                                             "breakdown": breakdown}


def analyze(mode, klines_by_tf, base_score, danger, P, of=None):
    """Phân tích đầy đủ cho một coin. klines_by_tf: {'15m': [...], '1h': [...], ...} nến đã đóng."""
    per_tf = [analyze_tf(_closed(klines_by_tf[tf]), tf, P) for tf in P["khung"] if klines_by_tf.get(tf)]
    wys = [w for w in (wyckoff(klines_by_tf.get(tf) or [], P, tf) for tf in P["wyckoff_khung"]) if w]
    wy = max(wys, key=lambda w: w["conf"]) if wys else None
    final, label, reasons, parts = conclude(mode, base_score, danger, per_tf, wy, P, of)
    return {"score": final, "label": label, "reasons": reasons, "parts": parts, "per_tf": per_tf, "wyckoff": wy,
            "orderflow": of}
