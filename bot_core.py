# -*- coding: utf-8 -*-
"""
Phần lõi của bot đặt lệnh (SHORT và LONG): các hàm thuần (không gọi mạng) để dễ kiểm thử.
  - làm tròn giá / khối lượng theo bộ lọc của từng cặp (PRICE_FILTER, LOT_SIZE, MARKET_LOT_SIZE, MIN_NOTIONAL)
  - tính stop-loss (theo ATR hoặc trên đỉnh gần nhất) và take-profit
  - tính khối lượng theo % vốn chịu rủi ro và khoảng cách stop-loss, có giới hạn ký quỹ
  - điều kiện vào lệnh và các giới hạn rủi ro
  - quản lý lệnh: chia TP1/TP2, dời SL về hòa vốn, SL bám giá (trailing), đóng khi giữ lệnh quá lâu
  - ước tính trượt giá từ sổ lệnh
Mọi phép tính tiền/giá dùng Decimal để tránh sai số dấu phẩy động.
"""
from dataclasses import dataclass, field
from decimal import ROUND_CEILING, ROUND_DOWN, ROUND_FLOOR, Decimal

import indicators as ind

D = Decimal

# cờ chỉ mang tính thông tin, không chặn vào lệnh
INFO_FLAG_PREFIXES = ("Upbit lưu ý", "OI bằng")

# chiều lệnh: lệnh mở, lệnh đóng, dấu (lãi khi giá đi theo dấu này)
SIDES = {"SHORT": {"open": "SELL", "close": "BUY", "sign": -1, "list": "short"},
         "LONG": {"open": "BUY", "close": "SELL", "sign": 1, "list": "pump"}}


def side_of_list(mode):
    """Danh sách quét -> chiều lệnh: short (suy yếu) -> SHORT, pump (sắp tăng) -> LONG."""
    return "SHORT" if mode == "short" else "LONG"


def pnl(side, entry, exit_, qty):
    """Lãi lỗ gộp (chưa phí) của một lệnh."""
    return (exit_ - entry) * qty * SIDES[side]["sign"]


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


def recent_swing_low(kl, price, lookback=24):
    """Đáy gần nhất phía dưới giá (pivot low gần nhất, nếu không có thì đáy thấp nhất)."""
    kl = kl[-lookback:]
    lows = [k["l"] for k in kl]
    piv = [lows[i] for i in ind.pivot_lows(lows, 2, 2) if lows[i] < price]
    if piv:
        return piv[-1]
    below = [x for x in lows if x < price]
    return min(below) if below else None


def compute_stop_take(side_price, kl, cfg, side="SHORT"):
    """
    Tính SL/TP cho lệnh SHORT hoặc LONG tại giá vào dự kiến side_price.
    cfg: mục bot của config. Trả về ({sl, tp, tp1, risk_per_unit, sl_pct, method, atr}, "") hoặc (None, lý do).
    SHORT: SL phía trên (đỉnh gần nhất / ATR), TP phía dưới. LONG: ngược lại.
    """
    price = float(side_price)
    sg = SIDES[side]["sign"]
    a = atr(kl, int(cfg["atr_chu_ky"]))
    if not a:
        return None, "không đủ nến để tính ATR"
    method = cfg["stop_loss_kieu"]
    if method == "atr":
        sl = price - sg * float(cfg["sl_atr_he_so"]) * a
        how = f"{cfg['sl_atr_he_so']} x ATR"
    elif method == "dinh_gan_nhat":
        n = int(cfg["sl_dinh_so_nen"])
        lvl = recent_swing_high(kl, price, n) if side == "SHORT" else recent_swing_low(kl, price, n)
        if lvl is None:
            return None, "không tìm thấy " + ("đỉnh gần nhất phía trên giá" if side == "SHORT" else "đáy gần nhất phía dưới giá")
        sl = lvl - sg * float(cfg["sl_dinh_dem_atr"]) * a
        how = f"{'trên đỉnh' if side == 'SHORT' else 'dưới đáy'} gần nhất {lvl:.6g} {'+' if side == 'SHORT' else '−'} {cfg['sl_dinh_dem_atr']} ATR"
    else:
        return None, f"stop_loss_kieu không hợp lệ: {method}"
    dist_pct = abs(sl - price) / price * 100
    if dist_pct < float(cfg["sl_toi_thieu_pct"]):
        sl = price * (1 - sg * float(cfg["sl_toi_thieu_pct"]) / 100)
        dist_pct = float(cfg["sl_toi_thieu_pct"])
        how += f" (nới ra tối thiểu {cfg['sl_toi_thieu_pct']}%)"
    if dist_pct > float(cfg["sl_toi_da_pct"]):
        return None, f"stop-loss cách {dist_pct:.1f}% > tối đa {cfg['sl_toi_da_pct']}% (quá rủi ro)"
    risk = abs(sl - price)
    tp = price + sg * float(cfg["take_profit_r"]) * risk
    tp1 = price + sg * float(cfg.get("tp1_r", 1.0)) * risk
    if tp <= 0 or tp1 <= 0:
        return None, "take-profit tính ra <= 0"
    return {"sl": sl, "tp": tp, "tp1": tp1, "risk_per_unit": risk, "sl_pct": dist_pct, "method": how, "atr": a}, ""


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


def position_size(equity, entry, sl, leverage, filters, cfg, used_margin=D("0"), side="SHORT", risk_pct=None):
    """
    Khối lượng lệnh (SHORT/LONG) sao cho nếu dính SL thì mất đúng ~rui_ro_moi_lenh_pct % vốn.
    Giới hạn thêm bởi: tổng ký quỹ tối đa, giá trị lệnh tối đa (nếu đặt). Luôn làm tròn XUỐNG.
    """
    equity, entry, sl = D(str(equity)), D(str(entry)), D(str(sl))
    leverage = D(str(leverage))
    if equity <= 0:
        return SizeResult(False, reason="vốn bằng 0")
    if side == "SHORT" and sl <= entry:
        return SizeResult(False, reason="stop-loss của lệnh SHORT phải cao hơn giá vào")
    if side == "LONG" and sl >= entry:
        return SizeResult(False, reason="stop-loss của lệnh LONG phải thấp hơn giá vào")
    rp = D(str(cfg["rui_ro_moi_lenh_pct"] if risk_pct is None else risk_pct))
    risk_budget = equity * rp / 100
    per_unit = abs(sl - entry)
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


def split_tp(qty, frac_pct, price, filters):
    """Chia khối lượng thành (phần chốt ở TP1, phần còn lại cho TP2). Không chia được (quá nhỏ) -> (0, qty)."""
    qty = D(str(qty))
    frac = D(str(frac_pct or 0)) / 100
    if frac <= 0 or frac >= 1:
        return D("0"), qty
    q1 = round_qty(qty * frac, filters, market=True)
    q2 = qty - q1
    if not (check_qty(q1, price, filters)[0] and check_qty(q2, price, filters)[0]):
        return D("0"), qty
    return q1, q2


def slippage_pct(depth, side, qty):
    """Ước tính trượt giá (%) khi khớp `qty` bằng lệnh thị trường theo sổ lệnh, so với giá giữa.
    Trả về (trượt_giá_%, chênh_giá_%) hoặc (None, None) nếu sổ lệnh không đủ sâu."""
    try:
        bids = [(float(p), float(q)) for p, q in depth["bids"]]
        asks = [(float(p), float(q)) for p, q in depth["asks"]]
        mid = (bids[0][0] + asks[0][0]) / 2
        spread = (asks[0][0] - bids[0][0]) / mid * 100
    except (KeyError, IndexError, TypeError, ValueError):
        return None, None
    book = asks if SIDES[side]["open"] == "BUY" else bids
    need, cost = float(qty), 0.0
    for p, q in book:
        take = min(need, q)
        cost += take * p
        need -= take
        if need <= 1e-12:
            break
    if need > 1e-12:
        return None, spread
    avg = cost / float(qty)
    return abs(avg - mid) / mid * 100, spread


# ---------------------------------------------------------------- quản lý lệnh đang mở
def breakeven_price(side, entry, fee_pct):
    """Giá hòa vốn đã tính phí 2 chiều (SHORT: thấp hơn giá vào một chút; LONG: cao hơn)."""
    e = float(entry)
    return e * (1 + SIDES[side]["sign"] * 2 * float(fee_pct) / 100)


def better(side, a, b):
    """Mức SL a có "tốt hơn" (khóa lời nhiều hơn) b không."""
    return a < b if side == "SHORT" else a > b


def manage(trade, mark, atr_val, cfg, now_s):
    """
    Quyết định quản lý một lệnh đang mở (hàm thuần). trade: dict có side, entry_price, sl, tp1_done, best_price,
    opened_ms. Trả về list hành động: ("sl", giá_mới, lý_do) hoặc ("close", lý_do).
    - Sau TP1: dời SL về hòa vốn (doi_sl_hoa_von).
    - Sau TP1: SL bám giá cách giá tốt nhất trailing_atr x ATR (trailing), chỉ dời theo chiều có lợi.
    - Giữ lệnh quá gio_giu_lenh_toi_da giờ mà chưa chạm TP1 -> đóng.
    """
    side, sl = trade["side"], float(trade["sl"])
    acts = []
    hours = float(cfg.get("gio_giu_lenh_toi_da") or 0)
    if hours > 0 and not trade.get("tp1_done") and now_s - trade["opened_ms"] / 1000 >= hours * 3600:
        return [("close", f"giữ lệnh quá {hours:g} giờ chưa chạm TP1")]
    if not trade.get("tp1_done"):
        return acts
    new = sl
    if cfg.get("doi_sl_hoa_von", True):
        be = breakeven_price(side, trade["entry_price"], cfg.get("phi_taker_pct", 0.05))
        if better(side, be, new):
            new, why = be, "dời SL về hòa vốn sau TP1"
    if cfg.get("trailing", True) and atr_val:
        best = float(trade.get("best_price") or mark)
        best = min(best, mark) if side == "SHORT" else max(best, mark)
        trail = best - SIDES[side]["sign"] * float(cfg.get("trailing_atr", 1.5)) * atr_val
        if better(side, trail, new) and abs(trail - sl) >= 0.25 * atr_val:   # tránh dời liên tục từng chút
            new, why = trail, f"SL bám giá ({cfg.get('trailing_atr', 1.5)} ATR sau giá tốt nhất {best:.6g})"
    # SL mới không được vượt qua giá hiện tại (sẽ khớp ngay)
    if new != sl and better(side, new, sl) and (new > mark if side == "SHORT" else new < mark):
        acts.append(("sl", new, why))
    return acts


def losing_streak(pnls):
    """Số lệnh thua liên tiếp gần nhất (pnls theo thứ tự đóng lệnh)."""
    n = 0
    for p in reversed(pnls):
        if p is None or p > 0:
            break
        n += 1
    return n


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


def closed_above_recent_high(kl, lookback=30):
    """Nến 1h ĐÃ ĐÓNG gần nhất có giá đóng cửa trên đỉnh gần nhất (pivot high trước nó) không (xác nhận LONG)."""
    if len(kl) < 6:
        return False, None
    prev = kl[:-1][-lookback:]
    highs = [k["h"] for k in prev]
    piv = ind.pivot_highs(highs, 2, 2)
    if not piv:
        return False, None
    high = highs[piv[-1]]
    return kl[-1]["c"] > high, high


def entry_check(row, cfg, state, side="SHORT"):
    """
    Kiểm tra một coin có đủ điều kiện vào lệnh không (SHORT: danh sách SUY YẾU; LONG: danh sách SẮP TĂNG).
    state: dict có open_symbols (set), cooldown (dict symbol -> thời điểm hết cấm, giây), now (giây),
           btc_regime ('up'/'down'/'flat'/None), btc_strong (bool).
    Trả về (ok, lý do).
    """
    sym = row["symbol"]
    if row.get("score", 0) < cfg["nguong_diem"]:
        return False, f"điểm {row.get('score', 0):.0f} < ngưỡng {cfg['nguong_diem']}"
    if row.get("danger"):
        return False, "dính cờ đỏ: " + " | ".join(row.get("flags", []))
    need = (cfg.get("yeu_cau_ket_luan") if side == "SHORT" else cfg.get("yeu_cau_ket_luan_long")) or []
    if need:
        if not row.get("ket_luan"):
            return False, "chưa có kết luận phân tích (phân tích đa khung lỗi hoặc đang tắt)"
        if row["ket_luan"] not in need:
            return False, f"kết luận phân tích là \"{row['ket_luan']}\" (cần: {', '.join(need)})"
    bf = blocking_flags(row)
    if bf:
        return False, "dính cờ cảnh báo: " + " | ".join(bf)
    if sym in state.get("open_symbols", set()):
        return False, "đã có vị thế ở coin này"
    until = state.get("cooldown", {}).get(sym)
    if until and state["now"] < until:
        return False, f"vừa bị cắt lỗ, cấm vào lại thêm {(until - state['now']) / 3600:.1f} giờ"
    if cfg.get("loc_btc", True) and state.get("btc_strong"):
        if side == "SHORT" and state.get("btc_regime") == "up":
            return False, "BTC đang tăng mạnh – không short altcoin"
        if side == "LONG" and state.get("btc_regime") == "down":
            return False, "BTC đang giảm mạnh – không long altcoin"
    if cfg.get("chi_vao_trong_vung", True):
        pl = row.get("plan")
        if pl and not pl.get("in_zone"):
            return False, (f"giá chưa vào vùng vào lệnh của kế hoạch ({pl.get('entry_lo', 0):.6g} – "
                           f"{pl.get('entry_hi', 0):.6g}) – chờ lượt sau")
    if cfg.get("cho_xac_nhan_pha_day"):
        if side == "SHORT":
            ok, lvl = closed_below_recent_low(row.get("_k1c") or [])
            what = "nến 1h đã đóng chưa thủng đáy gần nhất"
        else:
            ok, lvl = closed_above_recent_high(row.get("_k1c") or [])
            what = "nến 1h đã đóng chưa vượt đỉnh gần nhất"
        if not ok:
            return False, "chưa có xác nhận: " + what + (f" ({lvl:.6g})" if lvl else "")
    return True, ""


# ---------------------------------------------------------------- giới hạn rủi ro
def limits_check(cfg, equity, n_open, used_margin, day_pnl, halted_until, now, streak=0):
    """Giới hạn trước khi mở lệnh mới. Trả về (ok, lý do, nên_dừng_hết_ngày)."""
    if halted_until and now < halted_until:
        return False, "bot đang tạm dừng vào lệnh (chạm lỗ tối đa trong ngày hoặc thua liên tiếp)", False
    mx = int(cfg.get("thua_lien_tiep_toi_da") or 0)
    if mx and streak >= mx:
        return False, f"thua liên tiếp {streak} lệnh (tối đa {mx})", True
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
