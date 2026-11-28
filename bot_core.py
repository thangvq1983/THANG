# -*- coding: utf-8 -*-
"""
Phần lõi của bot đặt lệnh SHORT: các hàm thuần (không gọi mạng) để dễ kiểm thử.
  - làm tròn giá / khối lượng theo bộ lọc của từng cặp (PRICE_FILTER, LOT_SIZE, MARKET_LOT_SIZE, MIN_NOTIONAL)
  - tính stop-loss (theo ATR hoặc trên đỉnh gần nhất) và take-profit
  - tính khối lượng theo % vốn chịu rủi ro và khoảng cách stop-loss, có giới hạn ký quỹ
  - điều kiện vào lệnh và các giới hạn rủi ro
Mọi phép tính tiền/giá dùng Decimal để tránh sai số dấu phẩy động.
"""
from dataclasses import dataclass, field
from decimal import ROUND_CEILING, ROUND_DOWN, ROUND_FLOOR, Decimal

import indicators as ind

D = Decimal

# cờ chỉ mang tính thông tin, không chặn vào lệnh
INFO_FLAG_PREFIXES = ("Upbit lưu ý", "OI bằng")


# ---------------------------------------------------------------- bộ lọc của cặp
@dataclass
class SymbolFilters:
    symbol: str
    tick_size: Decimal
    step_size: Decimal          # LOT_SIZE (lệnh giới hạn)
    min_qty: Decimal
    max_qty: Decimal
    market_step_size: Decimal   # MARKET_LOT_SIZE (lệnh thị trường)
    market_min_qty: Decimal
    market_max_qty: Decimal
    min_notional: Decimal
    min_price: Decimal = D("0")
    max_price: Decimal = D("0")


def parse_filters(sym_info):
    """Từ một phần tử symbols[] của GET /fapi/v1/exchangeInfo."""
    f = {x["filterType"]: x for x in sym_info.get("filters", [])}
    pf, lot = f.get("PRICE_FILTER", {}), f.get("LOT_SIZE", {})
    mlot = f.get("MARKET_LOT_SIZE", lot)
    mn = f.get("MIN_NOTIONAL", {})
    return SymbolFilters(
        symbol=sym_info["symbol"],
        tick_size=D(pf.get("tickSize", "0")),
        min_price=D(pf.get("minPrice", "0")),
        max_price=D(pf.get("maxPrice", "0")),
        step_size=D(lot.get("stepSize", "0")),
        min_qty=D(lot.get("minQty", "0")),
        max_qty=D(lot.get("maxQty", "0")),
        market_step_size=D(mlot.get("stepSize", lot.get("stepSize", "0"))),
        market_min_qty=D(mlot.get("minQty", lot.get("minQty", "0"))),
        market_max_qty=D(mlot.get("maxQty", lot.get("maxQty", "0"))),
        min_notional=D(mn.get("notional", mn.get("minNotional", "0"))),
    )


def round_step(value, step, mode=ROUND_DOWN):
    """Làm tròn value về bội số của step (mặc định làm tròn xuống)."""
    value, step = D(str(value)), D(str(step))
    if step <= 0:
        return value
    return (value / step).to_integral_value(rounding=mode) * step


def round_price(price, filters, direction="nearest"):
    """Làm tròn giá theo tickSize. direction: 'down' | 'up' | 'nearest'."""
    tick = filters.tick_size
    if direction == "down":
        p = round_step(price, tick, ROUND_FLOOR)
    elif direction == "up":
        p = round_step(price, tick, ROUND_CEILING)
    else:
        lo = round_step(price, tick, ROUND_FLOOR)
        p = lo if D(str(price)) - lo < tick / 2 else lo + tick
    return p.quantize(tick) if tick > 0 else p


def fmt_num(x):
    """Chuỗi số gửi lên sàn: không dùng dạng khoa học, bỏ số 0 thừa."""
    s = format(D(str(x)).normalize(), "f")
    return s


def round_qty(qty, filters, market=True):
    """Làm tròn khối lượng XUỐNG theo stepSize (không bao giờ làm tăng rủi ro)."""
    step = filters.market_step_size if market else filters.step_size
    q = round_step(qty, step, ROUND_DOWN)
    return q.quantize(step) if step > 0 else q


def check_qty(qty, price, filters, market=True):
    """Trả về (hợp lệ?, lý do)."""
    mn = filters.market_min_qty if market else filters.min_qty
    mx = filters.market_max_qty if market else filters.max_qty
    if qty <= 0:
        return False, "khối lượng bằng 0 sau khi làm tròn"
    if qty < mn:
        return False, f"khối lượng {fmt_num(qty)} < tối thiểu {fmt_num(mn)}"
    if mx > 0 and qty > mx:
        return False, f"khối lượng {fmt_num(qty)} > tối đa {fmt_num(mx)}"
    notional = qty * D(str(price))
    if filters.min_notional > 0 and notional < filters.min_notional:
        return False, f"giá trị lệnh {notional:.2f} USDT < tối thiểu {fmt_num(filters.min_notional)} USDT"
    return True, ""


# ---------------------------------------------------------------- stop-loss / take-profit
def atr(kl, n=14):
    if len(kl) < n + 1:
        return None
    trs = [max(kl[i]["h"] - kl[i]["l"], abs(kl[i]["h"] - kl[i - 1]["c"]), abs(kl[i]["l"] - kl[i - 1]["c"]))
           for i in range(1, len(kl))]
    a = sum(trs[:n]) / n
    for tr in trs[n:]:
        a = (a * (n - 1) + tr) / n
    return a


def recent_swing_high(kl, price, lookback=24):
    """Đỉnh gần nhất phía trên giá: pivot high gần nhất trong `lookback` nến, nếu không có thì đỉnh cao nhất."""
    kl = kl[-lookback:]
    highs = [k["h"] for k in kl]
    piv = [highs[i] for i in ind.pivot_highs(highs, 2, 2) if highs[i] > price]
    if piv:
        return piv[-1]
    above = [h for h in highs if h > price]
    return max(above) if above else None


def compute_stop_take(side_price, kl, cfg):
    """
    Tính SL/TP cho lệnh SHORT tại giá vào dự kiến side_price.
    cfg: mục bot của config. Trả về dict {sl, tp, risk_per_unit, method, atr} hoặc (None, lý do).
    """
    price = float(side_price)
    a = atr(kl, int(cfg["atr_chu_ky"]))
    if not a:
        return None, "không đủ nến để tính ATR"
    method = cfg["stop_loss_kieu"]
    if method == "atr":
        sl = price + float(cfg["sl_atr_he_so"]) * a
        how = f"{cfg['sl_atr_he_so']} x ATR"
    elif method == "dinh_gan_nhat":
        hi = recent_swing_high(kl, price, int(cfg["sl_dinh_so_nen"]))
        if hi is None:
            return None, "không tìm thấy đỉnh gần nhất phía trên giá"
        sl = hi + float(cfg["sl_dinh_dem_atr"]) * a
        how = f"trên đỉnh gần nhất {hi:.6g} + {cfg['sl_dinh_dem_atr']} ATR"
    else:
        return None, f"stop_loss_kieu không hợp lệ: {method}"
    dist_pct = (sl - price) / price * 100
    if dist_pct < float(cfg["sl_toi_thieu_pct"]):
        sl = price * (1 + float(cfg["sl_toi_thieu_pct"]) / 100)
        dist_pct = float(cfg["sl_toi_thieu_pct"])
        how += f" (nâng lên tối thiểu {cfg['sl_toi_thieu_pct']}%)"
    if dist_pct > float(cfg["sl_toi_da_pct"]):
        return None, f"stop-loss cách {dist_pct:.1f}% > tối đa {cfg['sl_toi_da_pct']}% (quá rủi ro)"
    risk = sl - price
    tp = price - float(cfg["take_profit_r"]) * risk
    if tp <= 0:
        return None, "take-profit tính ra <= 0"
    return {"sl": sl, "tp": tp, "risk_per_unit": risk, "sl_pct": dist_pct, "method": how, "atr": a}, ""


# ---------------------------------------------------------------- khối lượng
@dataclass
class SizeResult:
    ok: bool
    qty: Decimal = D("0")
    notional: Decimal = D("0")
    margin: Decimal = D("0")
    risk_usdt: Decimal = D("0")
    reason: str = ""
    notes: list = field(default_factory=list)


def position_size(equity, entry, sl, leverage, filters, cfg, used_margin=D("0")):
    """
    Khối lượng SHORT sao cho nếu dính SL thì mất đúng ~rui_ro_moi_lenh_pct % vốn.
    Giới hạn thêm bởi: tổng ký quỹ tối đa, giá trị lệnh tối đa (nếu đặt). Luôn làm tròn XUỐNG.
    """
    equity, entry, sl = D(str(equity)), D(str(entry)), D(str(sl))
    leverage = D(str(leverage))
    if equity <= 0:
        return SizeResult(False, reason="vốn bằng 0")
    if sl <= entry:
        return SizeResult(False, reason="stop-loss của lệnh SHORT phải cao hơn giá vào")
    risk_budget = equity * D(str(cfg["rui_ro_moi_lenh_pct"])) / 100
    per_unit = sl - entry
    qty = risk_budget / per_unit
    notes = []
    # giới hạn tổng ký quỹ
    margin_cap = equity * D(str(cfg["tong_ky_quy_toi_da_pct"])) / 100 - D(str(used_margin))
    if margin_cap <= 0:
        return SizeResult(False, reason="đã chạm giới hạn tổng ký quỹ")
    max_qty_margin = margin_cap * leverage / entry
    if qty > max_qty_margin:
        qty = max_qty_margin
        notes.append("giảm khối lượng để không vượt tổng ký quỹ tối đa")
    cap = D(str(cfg.get("gia_tri_lenh_toi_da_usdt") or 0))
    if cap > 0 and qty * entry > cap:
        qty = cap / entry
        notes.append(f"giảm khối lượng theo giá trị lệnh tối đa {cap} USDT")
    qty = round_qty(qty, filters, market=True)
    ok, why = check_qty(qty, entry, filters, market=True)
    if not ok:
        return SizeResult(False, qty=qty, reason=why, notes=notes)
    notional = qty * entry
    return SizeResult(True, qty=qty, notional=notional, margin=notional / leverage,
                      risk_usdt=qty * per_unit, notes=notes)


# ---------------------------------------------------------------- điều kiện vào lệnh
def blocking_flags(row):
    """Các cờ cảnh báo chặn vào lệnh (bỏ qua cờ chỉ mang tính thông tin)."""
    return [f for f in row.get("flags", []) if not f.startswith(INFO_FLAG_PREFIXES)]


def closed_below_recent_low(kl, lookback=30):
    """Nến 1h ĐÃ ĐÓNG gần nhất có giá đóng cửa dưới đáy gần nhất (pivot low trước nó) không."""
    if len(kl) < 6:
        return False, None
    prev = kl[:-1][-lookback:]
    lows = [k["l"] for k in prev]
    piv = ind.pivot_lows(lows, 2, 2)
    if not piv:
        return False, None
    low = lows[piv[-1]]
    return kl[-1]["c"] < low, low


def entry_check(row, cfg, state):
    """
    Kiểm tra một coin (dòng kết quả quét danh sách SUY YẾU) có đủ điều kiện vào lệnh SHORT không.
    state: dict có open_symbols (set), cooldown (dict symbol -> thời điểm hết cấm, giây), now (giây).
    Trả về (ok, lý do).
    """
    sym = row["symbol"]
    if row.get("score", 0) < cfg["nguong_diem"]:
        return False, f"điểm {row.get('score', 0):.0f} < ngưỡng {cfg['nguong_diem']}"
    if row.get("danger"):
        return False, "dính cờ đỏ: " + " | ".join(row.get("flags", []))
    need = cfg.get("yeu_cau_ket_luan") or []
    if need and row.get("ket_luan") and row["ket_luan"] not in need:
        return False, f"kết luận phân tích đa khung là \"{row['ket_luan']}\" (cần: {', '.join(need)})"
    bf = blocking_flags(row)
    if bf:
        return False, "dính cờ cảnh báo: " + " | ".join(bf)
    if sym in state.get("open_symbols", set()):
        return False, "đã có vị thế ở coin này"
    until = state.get("cooldown", {}).get(sym)
    if until and state["now"] < until:
        return False, f"vừa bị cắt lỗ, cấm vào lại thêm {(until - state['now']) / 3600:.1f} giờ"
    if cfg.get("cho_xac_nhan_pha_day"):
        ok, low = closed_below_recent_low(row.get("_k1c") or [])
        if not ok:
            return False, ("chưa có xác nhận: nến 1h đã đóng chưa thủng đáy gần nhất"
                           + (f" ({low:.6g})" if low else ""))
    return True, ""


# ---------------------------------------------------------------- giới hạn rủi ro
def limits_check(cfg, equity, n_open, used_margin, day_pnl, halted_until, now):
    """Giới hạn trước khi mở lệnh mới. Trả về (ok, lý do, nên_dừng_hết_ngày)."""
    if halted_until and now < halted_until:
        return False, "bot đang tạm dừng vào lệnh do chạm lỗ tối đa trong ngày", False
    max_loss = D(str(equity)) * D(str(cfg["lo_toi_da_ngay_pct"])) / 100
    if D(str(day_pnl)) <= -max_loss:
        return False, f"lỗ trong ngày {float(day_pnl):.2f} USDT chạm giới hạn {float(max_loss):.2f} USDT", True
    if n_open >= int(cfg["so_vi_the_toi_da"]):
        return False, f"đã có {n_open} vị thế (tối đa {cfg['so_vi_the_toi_da']})", False
    cap = D(str(equity)) * D(str(cfg["tong_ky_quy_toi_da_pct"])) / 100
    if D(str(used_margin)) >= cap:
        return False, f"tổng ký quỹ {float(used_margin):.2f} chạm tối đa {float(cap):.2f} USDT", False
    return True, "", False


def max_drawdown(pnls):
    """Mức sụt giảm lớn nhất của đường lãi lỗ cộng dồn (USDT, số dương)."""
    peak = cum = 0.0
    mdd = 0.0
    for p in pnls:
        cum += p
        peak = max(peak, cum)
        mdd = max(mdd, peak - cum)
    return mdd
