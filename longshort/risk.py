# -*- coding: utf-8 -*-
"""
Quản lý rủi ro: điểm vào, điểm sai (stop), mục tiêu, R:R sau phí + funding, khối lượng, đòn bẩy, giới hạn.
  Khối lượng = Vốn × Rủi ro mỗi lệnh / |Giá vào − Giá stop|   (coin tăng nóng: giảm một nửa)
  Đòn bẩy   = mức THẤP NHẤT đủ ký quỹ cho khối lượng trên, kiểm tra giá thanh lý xa hơn stop ít nhất 2 ATR
  R:R       = (lời tới mục tiêu − chi phí) / (lỗ tới stop + chi phí); chi phí = phí 2 chiều + trượt giá + funding dự kiến
"""
import math

from longshort import features as F


def plan(direction, snap, wy, liq_clusters, cfg, hot=False):
    """Phương án lệnh. direction: 1 Long, -1 Short. Trả về dict hoặc None (không có điểm sai/mục tiêu hợp lệ)."""
    R = cfg["rui_ro"]
    k1h = snap["k1h"]
    price = k1h[-1]["c"]
    atr1 = F.last(F.atr(k1h, 14))
    if not atr1:
        return None
    wd = (wy or {}).get("chi_tiet") or {}
    lo, hi = wd.get("bien_duoi"), wd.get("bien_tren")
    hs, ls = F.key_levels(k1h, 3, 6)
    # điểm sai: đáy Spring / đỉnh UTAD nếu nằm đúng phía; không có thì đáy/đỉnh swing H1 gần nhất
    inv = wd.get("diem_sai")
    if direction > 0:
        cands = [x for x in ([inv] if inv else []) + ls[::-1] if x is not None and x < price]
        if not cands:
            return None
        invalid = cands[0]
        stop = invalid - R["dem_stop_atr"] * atr1
    else:
        cands = [x for x in ([inv] if inv else []) + hs[::-1] if x is not None and x > price]
        if not cands:
            return None
        invalid = cands[0]
        stop = invalid + R["dem_stop_atr"] * atr1
    risk = abs(price - stop)
    if risk <= 0:
        return None
    # mục tiêu (theo tài liệu): biên đối diện của vùng đi ngang, hoặc cụm thanh lý lớn gần nhất theo hướng lệnh.
    # Chỉ khi không có hai loại này mới dùng đỉnh/đáy swing H4 rồi D1 gần nhất (ghi rõ nguồn mục tiêu).
    min_d = 0.5 * risk
    liq_t = [p for p, usd, sd in F.big_clusters(liq_clusters)
             if (direction > 0 and sd == "short" and p > price + min_d) or (direction < 0 and sd == "long" and p < price - min_d)]
    liq_t.sort(key=lambda p: abs(p - price))
    if direction > 0:
        edge = hi if hi and hi > price + min_d else None
    else:
        edge = lo if lo and lo < price - min_d else None
    targets = []
    if edge is not None:
        targets.append((edge, "biên đối diện vùng Wyckoff"))
    elif liq_t:
        targets.append((liq_t[0], "cụm thanh lý ước tính gần nhất"))
    else:
        for cs, name in ((snap["k4h"], "H4"), (snap["k1d"], "D1")):
            hs4, ls4 = F.key_levels(cs, 3, 8)
            lv = sorted((p for p in hs4 if p > price + min_d)) if direction > 0 else \
                sorted((p for p in ls4 if p < price - min_d), reverse=True)
            if lv:
                targets.append((lv[0], f"{'đỉnh' if direction > 0 else 'đáy'} swing {name} gần nhất"))
                break
    if not targets:
        return None
    target, t_src = targets[0]
    # chi phí: phí 2 chiều + trượt giá (coin volume thấp: gấp đôi) + funding dự kiến trong thời gian giữ lệnh
    slip = R["truot_gia_pct"] * (2 if (snap.get("ticker") or {}).get("vol24", 1e12) < 50e6 else 1)
    fund = snap.get("funding_now") or 0.0
    fund_cost = direction * fund * R["giu_lenh_gio_uoc_tinh"] / 8          # % (long trả khi funding dương)
    cost_pct = 2 * (R["phi_moi_chieu_pct"] + slip) + max(0.0, fund_cost)
    cost = price * cost_pct / 100
    reward = abs(target - price)
    rr = (reward - cost) / (risk + cost)
    # khối lượng + đòn bẩy
    risk_usdt = R["von_usdt"] * R["rui_ro_pct"] / 100 * (R["nong_giam_khoi_luong"] if hot else 1.0)
    qty = risk_usdt / (risk + cost)                       # lỗ thật ở stop (gồm phí, trượt giá, funding) = rủi ro đã đặt
    notional = qty * price
    lev = max(1, math.ceil(notional / (R["von_usdt"] * R["ky_quy_toi_da_pct_von"] / 100)))
    lev = min(lev, R["don_bay_toi_da"])
    mmr = R["ty_le_ky_quy_duy_tri"]
    # giá thanh lý ký quỹ riêng (isolated), một vị thế – công thức Binance: LONG EP(1−1/L)/(1−MMR), SHORT EP(1+1/L)/(1+MMR)
    liq = price * (1 - 1 / lev) / (1 - mmr) if direction > 0 else price * (1 + 1 / lev) / (1 + mmr)
    liq_ok = (stop - liq) >= R["thanh_ly_cach_stop_atr"] * atr1 if direction > 0 else \
        (liq - stop) >= R["thanh_ly_cach_stop_atr"] * atr1
    zone = (min(price, invalid + 0.25 * atr1), price) if direction > 0 else (price, max(price, invalid - 0.25 * atr1))
    return {"huong": "LONG" if direction > 0 else "SHORT", "vao": price, "vung_vao": zone, "diem_sai": invalid,
            "stop": stop, "muc_tieu": target, "nguon_muc_tieu": t_src, "rr": rr, "rr_tho": reward / risk,
            "chi_phi_pct": cost_pct, "rui_ro_pct": risk / price * 100, "kl_coin": qty, "kl_usdt": notional,
            "rui_ro_usdt": risk_usdt, "don_bay": lev, "ky_quy": notional / lev, "gia_thanh_ly": liq,
            "thanh_ly_an_toan": liq_ok, "atr1h": atr1, "nong_giam_nua": hot}


def limits_veto(journal_ctx, cfg):
    """Giới hạn đồng thời / lỗ trong ngày (từ nhật ký người dùng). Trả về lý do phủ quyết hoặc None."""
    R = cfg["rui_ro"]
    if not journal_ctx:
        return None
    if journal_ctx.get("dang_mo", 0) >= R["vi_the_toi_da"]:
        return f"đã có {journal_ctx['dang_mo']} vị thế mở (tối đa {R['vi_the_toi_da']})"
    lo = journal_ctx.get("lo_hom_nay_pct", 0.0)
    if lo >= R["lo_ngay_toi_da_pct"]:
        return f"đã lỗ {lo:.1f}% vốn hôm nay (giới hạn {R['lo_ngay_toi_da_pct']}%) – đứng ngoài tới ngày mai"
    return None
