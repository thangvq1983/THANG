# -*- coding: utf-8 -*-
"""
Chấm điểm 6 tiêu chí cho từng coin, tính riêng LONG và SHORT (mỗi tiêu chí 1 điểm, tối đa 6):
  1) Xu hướng: thuận xu hướng 1d và 4h (giá so với EMA50 và EMA200).
  2) Vùng giá: giá trong 1 ATR(4h) quanh kháng cự (SHORT) / hỗ trợ (LONG) gần nhất từ swing 4h + 1d.
  3) OI xác nhận (4h): SHORT khi giá↑ OI↓ hoặc giá↓ OI↑; LONG khi giá↑ OI↑ hoặc giá↓ OI↓.
  4) Funding (quy về 8h): SHORT khi > +0.05%; LONG khi < −0.05%.
  5) Khung 1h có phá cấu trúc hoặc phân kỳ RSI cùng chiều lệnh.
  6) R:R ≥ 1:2 với dừng lỗ đặt sau swing 1h gần nhất + 0.5 ATR(1h), chốt lời ở hỗ trợ/kháng cự kế tiếp.
Cảnh báo SHORT coin tăng nóng (> 30%/24h) và BTC tăng mạnh trong 4h.
Mọi ngưỡng đọc từ config.yaml.
"""
from quet6 import indicators as ind

TIEU_CHI = {1: "Xu hướng 1d/4h", 2: "Sát hỗ trợ/kháng cự", 3: "OI xác nhận", 4: "Funding",
            5: "Phá cấu trúc/phân kỳ 1h", 6: "R:R ≥ 2"}
NGAN = {1: "XH", 2: "S/R", 3: "OI", 4: "FR", 5: "BOS/PK", 6: "RR"}


def trend(fr, side):
    """Giá nằm trên (LONG) / dưới (SHORT) cả EMA50 và EMA200 của khung. EMA200 thiếu dữ liệu thì chỉ xét EMA50."""
    p, e50, e200 = fr.get("gia"), fr.get("ema50"), fr.get("ema200")
    if p is None or e50 is None:
        return False
    emas = [e for e in (e50, e200) if e is not None]
    return all(p > e for e in emas) if side == "LONG" else all(p < e for e in emas)


def trend_label(fr):
    if trend(fr, "LONG"):
        return "TĂNG"
    if trend(fr, "SHORT"):
        return "GIẢM"
    return "LƯNG CHỪNG"


def oi_change(oi_hist, hours):
    """% thay đổi OI (sumOpenInterest) giữa điểm mới nhất và `hours` giờ trước (dữ liệu 1h)."""
    pts = [float(x["sumOpenInterest"]) for x in (oi_hist or []) if x.get("sumOpenInterest") is not None]
    if len(pts) <= hours:
        return ind.pct(pts[-1], pts[0]) if len(pts) >= 2 else None
    return ind.pct(pts[-1], pts[-1 - hours])


def funding_8h(rate, interval_h=8):
    """Funding của một kỳ -> % quy về 8 giờ (cặp có kỳ 4h thì nhân 2)."""
    if rate is None:
        return None
    return float(rate) * 100 * 8 / (interval_h or 8)


def plan(side, price, c1h, atr1h, sup, res, cfg):
    """Kế hoạch lệnh: vùng vào, dừng lỗ, chốt lời 1/2, R:R.
    Dừng lỗ: SHORT – trên đỉnh swing 1h gần nhất (cao hơn giá) + sl_dem_atr×ATR(1h);
             LONG  – dưới đáy swing 1h gần nhất (thấp hơn giá) − sl_dem_atr×ATR(1h).
    Chốt lời: các mức hỗ trợ (SHORT) / kháng cự (LONG) kế tiếp cách điểm vào ≥ tp_xa_toi_thieu_r × rủi ro;
              không có thì lấy tp1_mac_dinh_r / tp2_mac_dinh_r × rủi ro."""
    p = cfg["cham_diem"]
    if not price or not atr1h:
        return None
    k = cfg["chi_bao"]["swing_trai_phai"]
    hs, ls = ind.pivots(c1h, k)
    pad = p["sl_dem_atr"] * atr1h
    if side == "SHORT":
        above = [h for _, h in reversed(hs) if h > price]
        swing = above[0] if above else max(c["h"] for c in c1h[-20:])
        sl = max(swing, price) + pad
        risk = sl - price
        targets = [x for x in sup if price - x >= p["tp_xa_toi_thieu_r"] * risk]
    else:
        below = [l for _, l in reversed(ls) if l < price]
        swing = below[0] if below else min(c["l"] for c in c1h[-20:])
        sl = min(swing, price) - pad
        risk = price - sl
        targets = [x for x in res if x - price >= p["tp_xa_toi_thieu_r"] * risk]
    if risk <= 0:
        return None
    sg = -1 if side == "SHORT" else 1
    tp1 = targets[0] if targets else price + sg * p["tp1_mac_dinh_r"] * risk
    tp2 = targets[1] if len(targets) > 1 else price + sg * max(p["tp2_mac_dinh_r"] * risk, abs(tp1 - price) * 1.5)
    if (tp2 - tp1) * sg <= 0:
        tp2 = tp1 + sg * risk
    if tp1 <= 0:
        return None
    if tp2 <= 0:
        tp2 = tp1 / 2
    w = cfg["cham_diem"].get("vung_vao_atr", 0.25) * atr1h
    zone = (price, price + w) if side == "SHORT" else (price - w, price)
    rr = abs(tp1 - price) / risk
    v = cfg["von"]
    risk_usdt = v["von_usdt"] * v["rui_ro_moi_lenh_pct"] / 100
    qty = risk_usdt / risk
    return {"vao": price, "vung_vao": zone, "sl": sl, "tp1": tp1, "tp2": tp2, "rr": rr, "rr2": abs(tp2 - price) / risk,
            "rui_ro_pct": risk / price * 100, "kl_coin": qty, "kl_usdt": qty * price, "rui_ro_usdt": risk_usdt,
            "tp1_tu_muc": bool(targets), "swing": swing}


def analyze(sym, k, oi_hist, funding_rate, interval_h, ticker, cfg, extra=None):
    """Phân tích một coin.
    k: dict khung -> list nến đã đóng ('15m','1h','4h','1d'); oi_hist: dữ liệu openInterestHist 1h;
    ticker: dòng ticker/24hr. Trả về dict có điểm và chi tiết cho LONG và SHORT."""
    cb, cd = cfg["chi_bao"], cfg["cham_diem"]
    fr = {tf: ind.frame(k[tf], cfg) for tf in ("15m", "1h", "4h", "1d") if k.get(tf)}
    if "1h" not in fr or "4h" not in fr:
        return None
    price = float(ticker.get("lastPrice") or fr["1h"]["gia"])
    c1h, c4h, c1d = k["1h"], k["4h"], k.get("1d") or []
    st1h = ind.structure(c1h, cb["swing_trai_phai"], cb["pha_cau_truc_so_nen"])
    st4h = ind.structure(c4h, cb["swing_trai_phai"], cb["pha_cau_truc_so_nen"])
    dv1h = ind.rsi_divergence(c1h, fr["1h"]["rsi_list"], cb["swing_trai_phai"], cb["phan_ky_so_nen"])
    dv4h = ind.rsi_divergence(c4h, fr["4h"]["rsi_list"], cb["swing_trai_phai"], cb["phan_ky_so_nen"])
    sup, res = ind.levels([c4h, c1d], price, cb["swing_trai_phai"])
    atr4, atr1 = fr["4h"]["atr"], fr["1h"]["atr"]
    h = cd["oi_khung_gio"]
    oi4, oi24 = oi_change(oi_hist, h), oi_change(oi_hist, 24)
    p4 = ind.pct(c1h[-1]["c"], c1h[-1 - h]["c"]) if len(c1h) > h else None
    p24 = float(ticker.get("priceChangePercent", 0.0))
    fund = funding_8h(funding_rate, interval_h)
    out = {"coin": sym, "gia": price, "pct24": p24, "pct4h": p4, "funding": fund, "oi4": oi4, "oi24": oi24,
           "rsi1h": fr["1h"]["rsi"], "rsi4h": fr["4h"]["rsi"], "rsi15m": fr.get("15m", {}).get("rsi"),
           "rsi1d": fr.get("1d", {}).get("rsi"), "atr1h": atr1, "atr4h": atr4,
           "vol_x_1h": fr["1h"]["vol_x"], "vol_x_4h": fr["4h"]["vol_x"],
           "macd_hist_1h": fr["1h"]["macd_hist"], "macd_hist_4h": fr["4h"]["macd_hist"],
           "xu_huong_1d": trend_label(fr["1d"]) if "1d" in fr else "THIẾU DỮ LIỆU", "xu_huong_4h": trend_label(fr["4h"]),
           "cau_truc_1h": st1h, "cau_truc_4h": st4h, "phan_ky_1h": dv1h, "phan_ky_4h": dv4h,
           "ho_tro": sup[0] if sup else None, "khang_cu": res[0] if res else None,
           "volume24h": float(ticker.get("quoteVolume", 0.0)), "side": {}}
    if extra:
        out.update(extra)
    fd, fl = cd["funding_short_pct"], cd["funding_long_pct"]
    po, pp = cd["oi_thay_doi_toi_thieu_pct"], cd["gia_thay_doi_toi_thieu_pct"]
    up = p4 is not None and p4 >= pp
    dn = p4 is not None and p4 <= -pp
    oiu = oi4 is not None and oi4 >= po
    oid = oi4 is not None and oi4 <= -po
    for side in ("LONG", "SHORT"):
        L = side == "LONG"
        tfs = [fr[t] for t in ("1d", "4h") if t in fr]
        if cd.get("xu_huong_can_ca_hai_khung", True):
            c1 = len(tfs) == 2 and all(trend(f, side) for f in tfs)
        else:
            c1 = any(trend(f, side) for f in tfs)
        lvl = (sup[0] if sup else None) if L else (res[0] if res else None)
        c2 = bool(lvl and atr4 and abs(price - lvl) <= cd["vung_atr"] * atr4)
        c3 = ((up and oiu) or (dn and oid)) if L else ((up and oid) or (dn and oiu))
        c4 = fund is not None and (fund < fl if L else fund > fd)
        c5 = (st1h["pha_len"] or dv1h["tang"]) if L else (st1h["pha_xuong"] or dv1h["giam"])
        pl = plan(side, price, c1h, atr1, sup, res, cfg)
        # R:R chỉ tính khi chốt lời 1 là một mức hỗ trợ/kháng cự thật (không tính mức mặc định 2R)
        c6 = bool(pl and pl["tp1_tu_muc"] and pl["rr"] >= cd["rr_toi_thieu"])
        crit = {1: c1, 2: c2, 3: bool(c3), 4: c4, 5: bool(c5), 6: c6}
        why = []
        if c5:
            why.append(("phá cấu trúc 1h" if (st1h["pha_len"] if L else st1h["pha_xuong"]) else "phân kỳ RSI 1h"))
        out["side"][side] = {"diem": sum(crit.values()), "tieu_chi": crit, "ke_hoach": pl, "muc": lvl, "ghi_chu": why}
    return out


def hot_short(a, cfg, btc_4h=None):
    """Nhãn cho việc SHORT coin tăng nóng (> tang_24h_pct %/24h). Trả về None nếu coin không tăng nóng."""
    h = cfg["coin_tang_nong"]
    if a["pct24"] is None or a["pct24"] <= h["tang_24h_pct"]:
        return None
    reasons, warn = [], []
    f, oi24, oi4 = a.get("funding"), a.get("oi24"), a.get("oi4")
    if f is not None and f < h["funding_nguy_hiem_pct"]:
        reasons.append(f"funding {f:+.3f}% < {h['funding_nguy_hiem_pct']}% (phe short đang bị ép trả phí rất cao)")
    if oi24 is not None and oi24 >= h["oi_tang_manh_pct"] and a["pct24"] > 0 and (oi4 is None or oi4 > 0):
        reasons.append(f"OI vẫn tăng mạnh cùng giá (OI 24h {oi24:+.1f}%)")
    broke = a["cau_truc_1h"]["pha_xuong"] or (a["cau_truc_1h"]["lh"] and a["cau_truc_1h"]["ll"])
    if reasons:
        label = "NGUY HIỂM - KHÔNG SHORT"
    elif not broke:
        label = "THEO DÕI"
        reasons.append("chưa phá cấu trúc 1h")
    elif (oi4 is not None and oi4 < 0) and (f is not None and f > 0):
        label = "ĐỦ ĐIỀU KIỆN"
        reasons.append("đã phá cấu trúc 1h, OI giảm, funding dương")
    else:
        label = "THEO DÕI"
        miss = []
        if not (oi4 is not None and oi4 < 0):
            miss.append("OI chưa giảm")
        if not (f is not None and f > 0):
            miss.append("funding chưa dương")
        reasons.append("đã phá cấu trúc 1h nhưng " + ", ".join(miss))
    if btc_4h is not None and btc_4h > h["btc_tang_4h_pct"]:
        warn.append(f"BTC tăng {btc_4h:+.2f}% trong 4h – rủi ro short altcoin cao")
    return {"nhan": label, "ly_do": reasons, "canh_bao": warn}


def rows(analyses, cfg, btc_4h=None):
    """Danh sách dòng kết quả (coin + hướng) từ diem_toi_thieu điểm, sắp xếp điểm giảm dần."""
    out = []
    for a in analyses:
        hot = hot_short(a, cfg, btc_4h)
        for side, s in a["side"].items():
            if s["diem"] < cfg["cham_diem"]["diem_toi_thieu"]:
                continue
            r = {"a": a, "huong": side, "diem": s["diem"], "s": s, "nong": hot if side == "SHORT" else None,
                 "canh_bao": []}
            if side == "SHORT" and btc_4h is not None and btc_4h > cfg["coin_tang_nong"]["btc_tang_4h_pct"]:
                r["canh_bao"].append(f"BTC tăng {btc_4h:+.2f}%/4h")
            pl = s["ke_hoach"]
            if pl and pl["rui_ro_pct"] > cfg["cham_diem"].get("sl_xa_canh_bao_pct", 8):
                r["canh_bao"].append(f"SL xa {pl['rui_ro_pct']:.1f}% giá")
            if pl and not pl["tp1_tu_muc"]:
                r["canh_bao"].append("TP theo bội số R (không có mức S/R phù hợp)")
            if hot and side == "SHORT":
                r["canh_bao"].append(hot["nhan"])
            out.append(r)
    out.sort(key=lambda r: (-r["diem"], -(r["s"]["ke_hoach"] or {}).get("rr", 0), -r["a"]["volume24h"]))
    return out


def btc_context(a):
    if not a:
        return None
    return {"xu_huong_1d": a["xu_huong_1d"], "xu_huong_4h": a["xu_huong_4h"], "funding": a["funding"],
            "oi24": a["oi24"], "oi4": a["oi4"], "gia": a["gia"], "pct24": a["pct24"], "pct4h": a["pct4h"]}
