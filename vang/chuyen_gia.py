# -*- coding: utf-8 -*-
"""
CHUYÊN GIA THƯỜNG TRỰC – đọc số liệu như một trader futures và đưa ra quyết định có điều kiện cho từng tài sản.

Quy tắc "theo xu hướng lớn, vào khi nhịp hồi thất bại" (cùng mã cho chạy trực tiếp, kiểm chứng và bản điện thoại Java):
  1. Xu hướng lớn (nến ngày đã đóng): điểm = 2×(EMA50 > EMA200 ? +1 : −1) + dấu động lực 20 ngày + dấu động lực 60 ngày (−4..+4).
     |điểm| >= 3 -> chiều ưu tiên (LONG / SHORT); còn lại -> ĐỨNG NGOÀI (xu hướng không rõ).
  2. Nến 4 giờ đã đóng so với EMA50 (4 giờ):
       chiều SHORT: nến 4h trước đóng TRÊN EMA50, nến 4h vừa đóng DƯỚI EMA50 -> nhịp hồi thất bại -> ĐÃ KÍCH HOẠT
                   nến 4h vừa đóng TRÊN EMA50 -> đang hồi -> CHỜ KÍCH HOẠT (mức kích hoạt = EMA50 4h)
                   cả hai DƯỚI -> xu hướng đang chạy, không bán đuổi -> CHỜ NHỊP HỒI
       chiều LONG: ngược lại.
  3. Cắt lỗ theo cấu trúc: sau đỉnh (đáy) 24 nến 1h gần nhất + 0,5 ATR(1h), tối thiểu 1 ATR; chốt lời 2R.
     Khối lượng theo % rủi ro (đã trừ phí), đòn bẩy thấp nhất đủ ký quỹ.
  4. Sau khi kích hoạt: giá đã đi > 0,5 ATR theo hướng lệnh -> KHÔNG ĐUỔI; giá chạm cắt lỗ -> HỦY.
  5. Luật thời gian (tin lớn ±3h, cuối tuần với vàng) như các phần khác.
Chỉ dùng nến ĐÃ ĐÓNG. Không gọi mạng trong các hàm phân tích (để kiểm chứng và so khớp với bản Java).
"""
import math

from . import analysis as A

H = A.H
RR = 2.0
SL_BUFFER_ATR = 0.5
SL_MIN_ATR = 1.0
CHASE_ATR = 0.5


def sign(x):
    return 1 if x > 0 else -1 if x < 0 else 0


def trend_score(dcl, e50d, e200d, j):
    """Điểm xu hướng lớn tại nến ngày j (đã đóng): (điểm, thành phần)."""
    if j < 0:
        return 0, {"ema_ngay": 0, "dong_luc_20n": 0, "dong_luc_60n": 0}
    d1 = 0 if j < 199 else (1 if e50d[j] > e200d[j] else -1)
    m20 = 0 if j < 20 else sign(dcl[j] - dcl[j - 20])
    m60 = 0 if j < 60 else sign(dcl[j] - dcl[j - 60])
    parts = {"ema_ngay": 2 * d1, "dong_luc_20n": m20, "dong_luc_60n": m60}
    return sum(parts.values()), parts


def h4_state(h4c, e50h4, j4, primary):
    """Trạng thái nến 4h so với EMA50 (4h) cho chiều ưu tiên: KICH_HOAT / CHO_KICH_HOAT / CHO_NHIP_HOI / None."""
    if not primary or j4 < 51:
        return None
    now_side = sign(h4c[j4] - e50h4[j4])
    prev_side = sign(h4c[j4 - 1] - e50h4[j4 - 1])
    if now_side == primary and prev_side == -primary:
        return "KICH_HOAT"
    if now_side == -primary:
        return "CHO_KICH_HOAT"
    return "CHO_NHIP_HOI"


def struct_stop(k1h, i, direction, atr_v, entry):
    """Cắt lỗ theo cấu trúc: đỉnh (đáy) 24 nến 1h tới i + 0,5 ATR; khoảng cách tối thiểu 1 ATR."""
    win = k1h[max(0, i - 23):i + 1]
    if direction < 0:
        sl = max(x["h"] for x in win) + SL_BUFFER_ATR * atr_v
        return max(sl, entry + SL_MIN_ATR * atr_v)
    sl = min(x["l"] for x in win) - SL_BUFFER_ATR * atr_v
    return min(sl, entry - SL_MIN_ATR * atr_v)


def analyze(sym, k1h, k4h, k1d, price, now_ms, events, rules, risk_cfg, step=0.001, mmr=0.025, name=None):
    """Quyết định cho một tài sản. k1h/k4h/k1d: nến ĐÃ ĐÓNG (dict t,o,h,l,c), tăng dần. price: giá hiện tại."""
    out = {"sym": sym, "ten": name or sym, "gia": price, "time": now_ms, "ghi_chu": [], "canh_bao": []}
    if len(k1h) < 60 or len(k4h) < 60 or len(k1d) < 30:
        out.update(huong=None, trang_thai="THIẾU DỮ LIỆU", ket_luan="Chưa đủ dữ liệu để đánh giá", ke_hoach=None, diem=0)
        return out
    dcl = [x["c"] for x in k1d]
    e50d, e200d = A.ema(dcl, 50), A.ema(dcl, 200)
    score, parts = trend_score(dcl, e50d, e200d, len(k1d) - 1)
    primary = sign(score) if abs(score) >= 3 else 0
    h4c = [x["c"] for x in k4h]
    e50h4 = A.ema(h4c, 50)
    j4 = len(k4h) - 1
    state = h4_state(h4c, e50h4, j4, primary)
    atr_v = A.atr(k1h, 14)[-1]
    out.update(diem=score, thanh_phan=parts, atr_1h=atr_v, ema50_h4=e50h4[j4], nen_h4_dong=h4c[j4],
               nen_h4_luc=k4h[j4]["t"] + 4 * H, huong=("LONG" if primary > 0 else "SHORT") if primary else None,
               dinh_24h=max(x["h"] for x in k1h[-24:]), day_24h=min(x["l"] for x in k1h[-24:]))
    side_txt = "LONG" if primary > 0 else "SHORT"
    below_above = "trên" if primary > 0 else "dưới"
    if not primary:
        out.update(trang_thai="ĐỨNG NGOÀI", ke_hoach=None,
                   ket_luan=f"Xu hướng lớn không rõ (điểm {score:+d}/4) – đứng ngoài")
        return out
    i = len(k1h) - 1
    if state == "KICH_HOAT":
        entry = h4c[j4]
        sl = struct_stop(k1h, i, primary, atr_v, entry)
        plan = plan_sl(primary, entry, sl, risk_cfg, step, mmr)
        move = (price - entry) * primary / atr_v if atr_v else 0
        hit_sl = (price - sl) * primary <= 0
        if hit_sl:
            st, kl = "ĐÃ HỦY", f"{side_txt} đã kích hoạt nhưng giá đã chạm mức cắt lỗ – bỏ"
        elif move > CHASE_ATR:
            st, kl = "ĐÃ CHẠY XA", f"{side_txt} đã kích hoạt, giá đi {move:.1f} ATR – không đuổi lệnh, chờ cơ hội sau"
        else:
            st, kl = "CÓ THỂ VÀO", f"{side_txt} NGAY – nhịp hồi vừa thất bại (nến 4h đóng {below_above} EMA50)"
        out.update(trang_thai=st, ket_luan=kl, ke_hoach=plan, lech_atr=round(move, 2))
    elif state == "CHO_KICH_HOAT":
        trig = e50h4[j4]
        entry = trig
        sl = struct_stop(k1h, i, primary, atr_v, entry)
        plan = plan_sl(primary, entry, sl, risk_cfg, step, mmr)
        out.update(trang_thai="CHỜ KÍCH HOẠT", ke_hoach=plan, kich_hoat=trig,
                   ket_luan=f"{side_txt} khi nến 4h đóng {below_above} {trig:,.6g} (EMA50 4h) – đang có nhịp hồi ngược xu hướng")
        out["ghi_chu"].append(f"Hủy kế hoạch nếu giá vượt {plan['sl']:,.6g} trước khi kích hoạt (nhịp hồi mạnh hơn dự kiến)"
                              if plan else "")
    else:
        out.update(trang_thai="CHỜ NHỊP HỒI", ke_hoach=None,
                   ket_luan=f"Xu hướng {side_txt} đang chạy – không {'mua' if primary > 0 else 'bán'} đuổi; "
                            f"chờ giá hồi qua EMA50 4h ({e50h4[j4]:,.6g}) rồi thất bại")
    why = A.blocked(now_ms, events, rules)
    if why:
        out["canh_bao"] += why
        if out["trang_thai"] == "CÓ THỂ VÀO":
            out["trang_thai"] = "KHÔNG VÀO LÚC NÀY"
    soon = [n for t, n in events if 0 <= t - now_ms <= 72 * H and "FOMC" in n]
    if soon:
        out["canh_bao"].append("FOMC trong 72 giờ tới – giảm khối lượng hoặc đóng lệnh trước giờ công bố")
    out["ghi_chu"] = [x for x in out["ghi_chu"] if x]
    return out


def plan_sl(direction, entry, sl, risk_cfg, step=0.001, mmr=0.025, rr=RR):
    """Phiếu lệnh với cắt lỗ cho trước: khối lượng theo % rủi ro (đã trừ phí), đòn bẩy thấp nhất đủ ký quỹ."""
    dist = abs(entry - sl)
    if not dist or not entry:
        return None
    r = risk_cfg
    cost_pct = 2 * (r["phi_moi_chieu_pct"] + r["truot_gia_pct"]) / 100
    risk_usd = r["von_usdt"] * r["rui_ro_pct"] / 100
    qty = math.floor(risk_usd / (dist + entry * cost_pct) / step + 1e-9) * step
    cap = r["von_usdt"] * r["ky_quy_toi_da_pct_von"] / 100
    lev_max = r["don_bay_toi_da"]
    giam = False
    if qty * entry / lev_max > cap:
        qty = math.floor(cap * lev_max / entry / step + 1e-9) * step
        giam = True
    if qty <= 0:
        return None
    notional = qty * entry
    lev = max(1, min(lev_max, math.ceil(notional / cap - 1e-9)))
    liq = entry * (1 - 1 / lev) / (1 - mmr) if direction > 0 else entry * (1 + 1 / lev) / (1 + mmr)
    tp = entry + direction * rr * dist
    return {"huong": "LONG" if direction > 0 else "SHORT", "vao": entry, "sl": sl, "tp": tp, "rr": rr,
            "rui_ro_pct_gia": dist / entry * 100, "kl": round(qty, 8), "gia_tri_usdt": notional, "don_bay": lev,
            "ky_quy_usdt": notional / lev, "rui_ro_usdt": qty * dist + notional * cost_pct,
            "loi_muc_tieu_usdt": qty * rr * dist - notional * cost_pct, "gia_thanh_ly_uoc_tinh": liq,
            "thanh_ly_an_toan": (liq < sl) if direction > 0 else (liq > sl), "giam_khoi_luong": giam}


RANK = {"CÓ THỂ VÀO": 0, "CHỜ KÍCH HOẠT": 1, "KHÔNG VÀO LÚC NÀY": 2, "ĐÃ CHẠY XA": 3, "CHỜ NHỊP HỒI": 4,
        "ĐÃ HỦY": 5, "ĐỨNG NGOÀI": 6, "THIẾU DỮ LIỆU": 7}


TIN_CAY_RANK = {"TRUNG BÌNH": 0, "THẤP": 1, "CHƯA KIỂM CHỨNG": 2}


def confidence(rows):
    """Độ tin cậy từ kiểm chứng: lãi (TB R > 0) ở MỌI giai đoạn -> TRUNG BÌNH; còn lại THẤP (chưa ai đạt 'CAO':
    không giai đoạn nào có ý nghĩa thống kê)."""
    if not rows:
        return "CHƯA KIỂM CHỨNG"
    return "TRUNG BÌNH" if all((r[1].get("tb_R") or 0) > 0 and r[1].get("so_lenh", 0) >= 10 for r in rows) else "THẤP"


def pick(results):
    """Chọn MỘT lệnh ưu tiên (các tài sản lớn chạy cùng chiều: vào nhiều lệnh = nhân rủi ro):
    trạng thái tốt nhất -> độ tin cậy kiểm chứng cao hơn -> cắt lỗ hẹp hơn (theo % giá)."""
    cands = [r for r in results if r.get("ke_hoach") and r["trang_thai"] in ("CÓ THỂ VÀO", "CHỜ KÍCH HOẠT")]
    if not cands:
        return None
    cands.sort(key=lambda r: (RANK[r["trang_thai"]], TIN_CAY_RANK.get(r.get("do_tin_cay"), 2),
                              r["ke_hoach"]["rui_ro_pct_gia"]))
    return cands[0]["sym"]


def summary(results, picked):
    """Một câu kết luận chung cho cả danh sách."""
    if picked:
        r = next(x for x in results if x["sym"] == picked)
        return f"Ưu tiên: {r['ket_luan']} – chỉ vào MỘT lệnh này (các tài sản khác chạy cùng chiều, tránh nhân rủi ro)"
    if any(r["trang_thai"] == "CHỜ NHỊP HỒI" for r in results):
        return "Chưa có điểm vào: xu hướng đang chạy, chờ nhịp hồi rồi thất bại – không đuổi lệnh"
    return "Đứng ngoài: chưa có tài sản nào đủ điều kiện"


# ---------------------------------------------------------------- kiểm chứng (cùng quy tắc)
def backtest(c, rules, events, funding_h=0.0, start=None, end=None, cost=0.0012):
    """Mô phỏng quy tắc trên nến 1h (khung 4h / ngày dựng lại theo mốc UTC, chỉ dùng nến đã đóng):
    vào ở giá mở nến 1h kế tiếp sau khi nến 4h đóng kích hoạt; SL cấu trúc; TP 2R; trượt SL khi giá nhảy qua;
    đóng cuối tuần (vàng) / tối đa 72 giờ; phí + trượt giá + funding."""
    B = A.build(c)
    h4, d1 = B["h4"], B["d1"]
    dcl = [x["c"] for x in d1]
    e50d, e200d = A.ema(dcl, 50), A.ema(dcl, 200)
    h4c = [x["c"] for x in h4]
    e50h4 = A.ema(h4c, 50)
    a = B["atr"]
    trades, pos = [], None
    for i in range(300, len(c) - 1):
        x = c[i]
        if pos:
            d, e, sl, tp, ti, risk = pos
            hit = None
            if d > 0:
                hit = min(x["o"], sl) if x["l"] <= sl else tp if x["h"] >= tp else None
            else:
                hit = max(x["o"], sl) if x["h"] >= sl else tp if x["l"] <= tp else None
            if hit is None and (A.must_close(x["t"] + H, rules) or i - ti + 1 >= rules["giu_toi_da_gio"]):
                hit = x["c"]
            if hit is not None:
                pnl = d * (hit - e) - e * cost - d * funding_h * (i - ti + 1) * e
                trades.append({"t": c[ti]["t"], "huong": d, "R": pnl / risk})
                pos = None
            continue
        if (x["t"] + H) % (4 * H) or (start and x["t"] < start) or (end and x["t"] >= end):
            continue                                  # chỉ xét lúc một nến 4h vừa đóng
        j4, jd = B["i4"][i], B["id"][i]
        score, _ = trend_score(dcl, e50d, e200d, jd)
        primary = sign(score) if abs(score) >= 3 else 0
        if h4_state(h4c, e50h4, j4, primary) != "KICH_HOAT" or A.blocked(x["t"] + H, events, rules):
            continue
        e = c[i + 1]["o"]
        sl = struct_stop(c, i, primary, a[i], h4c[j4])
        risk = abs(e - sl)
        if (sl - e) * primary >= 0 or risk <= 0:      # giá mở đã vượt mức cắt lỗ: bỏ
            continue
        pos = (primary, e, sl, e + primary * RR * risk, i + 1, risk)
    return trades


def run_backtest():
    """python -m vang.chuyen_gia : kiểm chứng quy tắc chuyên gia trên dữ liệu đã tải bởi vang.backtest."""
    import datetime as dt
    import json
    import os
    from . import backtest as BT
    from .engine import asset_config, load_config
    cfg = load_config()
    cache = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), cfg["luu_tru"]["thu_muc"], "du_lieu_kiem_chung")
    BT.download(cache, [s for s, v in cfg["tai_san"].items() if v.get("loai") == "crypto"])
    ev = BT.fomc_events()
    out = {"tao_luc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "tai_san": {}}
    for sym, v in cfg["tai_san"].items():
        ac = asset_config(cfg, sym)
        if v.get("loai") == "vang":
            sets = [("PAXG 2020–23", BT.load(cache, "paxg"), None, BT.ms(2024)), ("PAXG 2024→", BT.load(cache, "paxg"), BT.ms(2024), None),
                    ("XAUUSDT", BT.load(cache, "xau"), None, None)]
        else:
            c = BT.load(cache, sym.lower())
            sets = [(f"{sym} 2020–23", c, None, BT.ms(2024)), (f"{sym} 2024→", c, BT.ms(2024), None)]
        fh = BT.avg_funding_per_hour(sym)
        rows = []
        for label, c, s0, s1 in sets:
            st = BT.stats(backtest(c, ac["luat"], ev, fh, start=s0, end=s1))
            rows.append([label, st])
            print(f"{sym:8s} {label:14s} {st}")
        out["tai_san"][sym] = rows
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ket_qua_chuyen_gia.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("Đã ghi", p)


if __name__ == "__main__":
    run_backtest()
