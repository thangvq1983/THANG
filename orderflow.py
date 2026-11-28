# -*- coding: utf-8 -*-
"""Soi sổ lệnh (orderbook) và dòng tiền lớn.

Đầu vào (đều là dữ liệu công khai của Binance USDⓈ-M Futures):
- depth: GET /fapi/v1/depth (bids/asks) – ảnh chụp sổ lệnh tại thời điểm quét;
- trades: GET /fapi/v1/aggTrades (p, q, m, T) – các giao dịch khớp gần nhất; m=True nghĩa là bên MUA là bên
  đặt lệnh chờ, tức lệnh khớp do người BÁN chủ động;
- nến 15m/1h đã đóng (có taker buy volume) – tính CVD (chênh lệch mua/bán chủ động cộng dồn);
- top_ls: tỉ lệ long/short vị thế của top trader (nhóm tài khoản lớn).

Quy ước: điểm dương = nghiêng MUA (có lợi cho LONG), âm = nghiêng BÁN (có lợi cho SHORT).
Đây là ảnh chụp ngắn hạn; tường lệnh có thể bị rút (spoofing) nên trọng số sổ lệnh thấp hơn dòng tiền khớp thật.
"""
import math
import statistics

DEFAULT = {
    "dai_pct": [0.5, 1, 2], "trong_so_dai": [0.5, 0.3, 0.2], "tuong_he_so": 5, "tuong_toi_thieu_usd": 30000,
    "lenh_lon_usd": 20000, "lenh_lon_he_so": 10, "trong_so": {"so_lenh": 0.35, "dong_tien": 0.65},
    "cvd_lech_pct": 2,
}


def _usd(x):
    a = abs(x)
    s = f"{a / 1e6:.2f}M" if a >= 1e6 else f"{a / 1e3:.0f}K" if a >= 1e3 else f"{a:.0f}"
    return ("−" if x < 0 else "") + s


def _pct(x, d=1):
    """Phần trăm có dấu, không in '-0.0%'."""
    r = round(x, d) + 0.0
    return f"{r:+.{d}f}%" if r else f"{0:.{d}f}%"


def _fp(p):
    return f"{p:.6g}"


def orderbook(depth, P):
    """Chênh lệch mua/bán theo dải giá và các 'tường' lệnh lớn. Trả về dict hoặc None."""
    if not depth:
        return None
    bids = [(float(p), float(q)) for p, q in depth.get("bids") or []]
    asks = [(float(p), float(q)) for p, q in depth.get("asks") or []]
    if not bids or not asks:
        return None
    bids.sort(key=lambda x: -x[0])
    asks.sort(key=lambda x: x[0])
    mid = (bids[0][0] + asks[0][0]) / 2
    if mid <= 0:
        return None
    spread_bps = (asks[0][0] - bids[0][0]) / mid * 1e4
    cover = min((mid - bids[-1][0]) / mid * 100, (asks[-1][0] - mid) / mid * 100)  # sổ lệnh lấy về phủ được bao xa
    bands, imb_sum, w_sum = [], 0.0, 0.0
    for b, w in zip(P["dai_pct"], P["trong_so_dai"]):
        full = b <= cover + 1e-9
        if not full and bands and cover <= bands[-1]["pct"] * 1.2:
            break  # phần phủ thêm quá ít so với dải trước: bỏ, không lặp lại gần như cùng số liệu
        bw = b if full else cover    # dải đầu tiên mà vẫn thiếu dữ liệu: dùng đúng phạm vi đang có và ghi rõ
        lo, hi = mid * (1 - bw / 100) * (1 - 1e-9), mid * (1 + bw / 100) * (1 + 1e-9)  # dung sai làm tròn ở biên
        bid = sum(p * q for p, q in bids if p >= lo)
        ask = sum(p * q for p, q in asks if p <= hi)
        if bid + ask <= 0:
            continue
        imb = (bid - ask) / (bid + ask)
        bands.append({"pct": round(bw, 3) if not full else b, "bid": bid, "ask": ask, "imb": imb, "du": full})
        imb_sum += imb * w
        w_sum += w
        if not full:
            break
    if not bands:
        return None
    imb_w = imb_sum / w_sum if w_sum else 0.0
    levels = [p * q for p, q in bids + asks]
    thr = max(P["tuong_toi_thieu_usd"], P["tuong_he_so"] * statistics.median(levels))

    def walls(side, sign):
        out = [{"price": p, "usd": p * q, "dist": sign * (p - mid) / mid * 100} for p, q in side if p * q >= thr]
        return sorted(out, key=lambda x: -x["usd"])[:3]

    bw_, aw_ = walls(bids, 1), walls(asks, 1)
    sb = sum(w["usd"] / (abs(w["dist"]) + 0.25) for w in bw_)
    sa = sum(w["usd"] / (abs(w["dist"]) + 0.25) for w in aw_)
    wall_score = (sb - sa) / (sb + sa) if sb + sa > 0 else 0.0
    score = 0.6 * math.tanh(imb_w / 0.25) + 0.4 * wall_score
    return {"mid": mid, "spread_bps": spread_bps, "cover_pct": cover, "bands": bands, "imb": imb_w,
            "bid_walls": bw_, "ask_walls": aw_, "wall_score": wall_score, "score": max(-1.0, min(1.0, score))}


def big_trades(trades, P):
    """Lệnh khớp lớn: mua chủ động vs bán chủ động trong các giao dịch gần nhất."""
    rows = []
    for t in trades or []:
        try:
            rows.append((float(t["p"]) * float(t["q"]), not t["m"], int(t["T"])))
        except (KeyError, TypeError, ValueError):
            continue
    if len(rows) < 20:
        return None
    med = statistics.median(r[0] for r in rows)
    thr = max(P["lenh_lon_usd"], P["lenh_lon_he_so"] * med)
    buy = sum(r[0] for r in rows if r[1])
    sell = sum(r[0] for r in rows if not r[1])
    bb = sum(r[0] for r in rows if r[1] and r[0] >= thr)
    bs = sum(r[0] for r in rows if not r[1] and r[0] >= thr)
    nb = sum(1 for r in rows if r[1] and r[0] >= thr)
    ns = sum(1 for r in rows if not r[1] and r[0] >= thr)
    tot = buy + sell
    net_all = (buy - sell) / tot if tot else 0.0
    net_big = (bb - bs) / (bb + bs) if bb + bs else 0.0
    share = (bb + bs) / tot if tot else 0.0
    score = 0.3 * math.tanh(net_all / 0.2)
    if bb + bs:
        score += 0.7 * math.tanh(net_big / 0.3) * min(1.0, share / 0.2)
    minutes = (max(r[2] for r in rows) - min(r[2] for r in rows)) / 60000
    return {"thr": thr, "buy": buy, "sell": sell, "big_buy": bb, "big_sell": bs, "n_big_buy": nb, "n_big_sell": ns,
            "net_all": net_all, "net_big": net_big, "share": share, "minutes": minutes, "n": len(rows),
            "score": max(-1.0, min(1.0, score))}


def _cvd(kl, n):
    seg = [k for k in kl[-n:] if k.get("tb") is not None and k["v"] > 0 and k.get("qv")]
    if len(seg) < max(3, n // 2):
        return None
    tot = sum(k["qv"] for k in seg)
    delta = sum((2 * k["tb"] / k["v"] - 1) * k["qv"] for k in seg)
    return {"ratio": delta / tot if tot else 0.0, "delta": delta, "price_chg": (seg[-1]["c"] / seg[0]["o"] - 1) * 100}


def cvd(kl15, kl1h):
    """CVD 4h và 24h (ưu tiên nến 15m, thiếu thì dùng 1h)."""
    if kl15 and len(kl15) >= 96:
        c4, c24 = _cvd(kl15, 16), _cvd(kl15, 96)
    elif kl1h:
        c4, c24 = _cvd(kl1h, 4), _cvd(kl1h, 24)
    else:
        return None
    if not c4 and not c24:
        return None
    s = 0.0
    if c4:
        s += 0.55 * math.tanh(c4["ratio"] / 0.08)
    if c24:
        s += 0.45 * math.tanh(c24["ratio"] / 0.05)
    return {"h4": c4, "h24": c24, "score": max(-1.0, min(1.0, s))}


def top_traders(top_ls, hours=8):
    rows = []
    for r in top_ls or []:
        try:
            rows.append((int(r["timestamp"]), float(r["longShortRatio"])))
        except (KeyError, TypeError, ValueError):
            continue  # bỏ dòng lỗi, không bỏ cả phần dòng tiền
    vals = [v for _, v in sorted(rows)]
    if len(vals) < hours + 1 or vals[-hours - 1] <= 0:
        return None
    a, b = vals[-hours - 1], vals[-1]
    chg = b / a - 1
    return {"from": a, "to": b, "chg": chg, "hours": hours, "score": math.tanh(chg / 0.1)}


def label(bias, th=15, strong=40):
    if bias >= strong:
        return "Dòng tiền nghiêng mạnh MUA"
    if bias >= th:
        return "Dòng tiền nghiêng MUA"
    if bias <= -strong:
        return "Dòng tiền nghiêng mạnh BÁN"
    if bias <= -th:
        return "Dòng tiền nghiêng BÁN"
    return "Dòng tiền trung lập"


def analyze(depth, trades, kl15, kl1h, top_ls, P=None, th=15, strong=40):
    """Gộp sổ lệnh + lệnh lớn + CVD + top trader -> {'bias': -100..100, 'label', 'reasons', ...} hoặc None."""
    P = dict(DEFAULT, **(P or {}))
    ob = orderbook(depth, P)
    bt = big_trades(trades, P)
    cv = cvd(kl15, kl1h)
    tt = top_traders(top_ls)
    parts = [(x["score"], w) for x, w in ((bt, 0.4), (cv, 0.35), (tt, 0.25)) if x]
    flow = sum(s * w for s, w in parts) / sum(w for _, w in parts) if parts else None
    if ob is None and flow is None:
        return None
    W = P["trong_so"]
    num = (W["so_lenh"] * ob["score"] if ob else 0) + (W["dong_tien"] * flow if flow is not None else 0)
    den = (W["so_lenh"] if ob else 0) + (W["dong_tien"] if flow is not None else 0)
    bias = 100 * num / den
    reasons = []
    if ob:
        bands = ", ".join(f"±{b['pct']:g}% mua {(1 + b['imb']) / 2 * 100:.0f}%" + ("" if b["du"] else "*") for b in ob["bands"])
        t = f"Sổ lệnh: {bands}"
        if ob["ask_walls"]:
            w = ob["ask_walls"][0]
            t += f"; tường BÁN {_usd(w['usd'])} ở {_fp(w['price'])} (+{w['dist']:.1f}%)"
        if ob["bid_walls"]:
            w = ob["bid_walls"][0]
            t += f"; tường MUA {_usd(w['usd'])} ở {_fp(w['price'])} ({w['dist']:.1f}%)"
        reasons.append(t)
    if bt:
        reasons.append(f"Lệnh lớn (≥{_usd(bt['thr'])}) trong {bt['minutes']:.0f} phút gần nhất: mua chủ động "
                       f"{_usd(bt['big_buy'])} ({bt['n_big_buy']} lệnh) / bán chủ động {_usd(bt['big_sell'])} "
                       f"({bt['n_big_sell']} lệnh), ròng {_usd(bt['big_buy'] - bt['big_sell'])}")
    if cv:
        seg = []
        for key, name in (("h4", "4h"), ("h24", "24h")):
            c = cv[key]
            if c:
                seg.append(f"{name} {_pct(c['ratio'] * 100)} (giá {_pct(c['price_chg'])})")
        t = "CVD (mua − bán chủ động / tổng KL): " + ", ".join(seg)
        c = cv["h4"] or cv["h24"]
        lim = P["cvd_lech_pct"]
        if c and c["price_chg"] >= lim and c["ratio"] < -0.02:
            t += " → giá tăng nhưng bán chủ động áp đảo (dòng tiền rút ra)"
        elif c and c["price_chg"] <= -lim and c["ratio"] > 0.02:
            t += " → giá giảm nhưng mua chủ động áp đảo (có lực hấp thụ)"
        reasons.append(t)
    if tt:
        reasons.append(f"Top trader: long/short vị thế {tt['from']:.2f}→{tt['to']:.2f} ({tt['hours']}h, {tt['chg'] * 100:+.0f}%)")
    return {"bias": bias, "label": label(bias, th, strong), "ob": ob, "big": bt, "cvd": cv, "top": tt,
            "ob_score": ob["score"] if ob else None, "flow_score": flow, "reasons": reasons}
