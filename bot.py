# -*- coding: utf-8 -*-
"""
Bot tự đặt lệnh SHORT theo kết quả quét "coin tăng mạnh có dấu hiệu suy yếu".

Lệnh:
  python bot.py chay                     chạy bot theo chế độ trong config.yaml (mặc định dry_run)
  python bot.py chay --che-do testnet    ghi đè chế độ (chỉ dry_run/testnet; live CHỈ đặt được trong config.yaml)
  python bot.py chay --xac-nhan-tien-that   bắt buộc thêm khi config ghi mode: live
  python bot.py chay --mot-lan           chạy đúng 1 lượt rồi thoát
  python bot.py dong-tat-ca              đóng vị thế + huỷ lệnh chờ CỦA BOT (live cũng cần --xac-nhan-tien-that)
  python bot.py dong-tat-ca --ca-lenh-tay   đóng MỌI vị thế trong tài khoản Futures, kể cả lệnh bạn tự mở
  python bot.py kiem-tra                 kiểm tra khoá API / tài khoản trước khi chạy
  python bot.py dong-bo                  xem vị thế / lệnh đang có trên sàn và trong nhật ký
  python bot.py bao-cao                  thống kê kết quả giao dịch

Công tắc khẩn cấp: tạo file STOP trong thư mục này -> bot ngừng vào lệnh mới (vẫn canh SL/TP).
"""
import argparse
import logging
import os
import sys
import time
from datetime import datetime, timedelta
from decimal import Decimal

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

import bot_core as bc  # noqa: E402
import report  # noqa: E402
import scanner as sc  # noqa: E402
import scoring  # noqa: E402
from binance_client import BinanceError, GeoBlockedError  # noqa: E402
from bot_store import BotStore  # noqa: E402
from notifier import Telegram, load_env, mask  # noqa: E402
from storage import Store  # noqa: E402
from trader_client import ApiError, FuturesTrader, NetworkUncertain  # noqa: E402

log = logging.getLogger("scanner")
console = report.console
MODES = ("dry_run", "testnet", "live")
STOP_FILE = os.path.join(BASE_DIR, "STOP")
H = 3600 * 1000


class Refused(Exception):
    """Từ chối chạy (thiếu xác nhận, thiếu khoá, cấu hình sai...)."""


# ====================================================================== chế độ & khoá
def resolve_mode(bcfg, cli_mode, confirmed):
    mode = bcfg.get("mode", "dry_run")
    if cli_mode:
        if cli_mode == "live":
            raise Refused("Chế độ live chỉ được bật trong config.yaml (bot: mode: live), không bật từ dòng lệnh.")
        mode = cli_mode
    if mode not in MODES:
        raise Refused(f"bot.mode không hợp lệ: {mode!r} (chỉ nhận {', '.join(MODES)})")
    if mode == "live" and not confirmed:
        raise Refused("TỪ CHỐI CHẠY TIỀN THẬT: config.yaml đang ghi mode: live nhưng thiếu tham số "
                      "--xac-nhan-tien-that trên dòng lệnh.")
    return mode


def keys_for(mode):
    if mode == "testnet":
        return os.environ.get("BINANCE_TESTNET_API_KEY", ""), os.environ.get("BINANCE_TESTNET_API_SECRET", "")
    if mode == "live":
        return os.environ.get("BINANCE_API_KEY", ""), os.environ.get("BINANCE_API_SECRET", "")
    return "", ""


def d2s(x):
    return bc.fmt_num(x)


def local_midnight_ms(now=None):
    now = now or datetime.now()
    return int(datetime(now.year, now.month, now.day).timestamp() * 1000)


def next_midnight_s():
    n = datetime.now()
    return (datetime(n.year, n.month, n.day) + timedelta(days=1)).timestamp()


# ====================================================================== bot
class Bot:
    def __init__(self, cfg, mode, store, trader, notify, scan_client):
        self.cfg, self.b = cfg, cfg["bot"]
        self.mode = mode
        self.store = store
        self.trader = trader          # None khi dry_run
        self.tg = notify
        self.scan_client = scan_client
        self.filters = {}
        self.stop_notified = False

    # ------------------------------------------------------------------ tiện ích
    def say(self, level, kind, msg, symbol=None, telegram=False):
        getattr(log, "error" if level == "loi" else "warning" if level == "canh_bao" else "info")(msg)
        self.store.event(self.mode, level, kind, msg, symbol)
        if telegram:
            self.tg.send(msg)

    def venue(self):
        return self.trader if self.trader else self.scan_client

    def setup(self):
        tag = {"dry_run": "MÔ PHỎNG (dry_run – không đặt lệnh)", "testnet": "TESTNET (tiền ảo)",
               "live": "LIVE – TIỀN THẬT"}[self.mode]
        console.print(f"[bold]Bot SHORT – chế độ: {tag}[/bold]", markup=True)
        if self.trader:
            checks = self.preflight()
            bad = [c for c in checks if c["ok"] is False]
            for c in checks:
                if c["ok"] is None:
                    log.warning("Lưu ý: %s – %s", c["ten"], c["chi_tiet"])
            if bad:
                raise Refused("Bot từ chối chạy vì tài khoản chưa đạt điều kiện an toàn:\n"
                              + "\n".join(f"  ✗ {c['ten']}: {c['chi_tiet']}" for c in bad))
            info = self.trader.exchange_info()
        else:
            info = self.scan_client.exchange_info()
        for s in info["symbols"]:
            if s.get("contractType") == "PERPETUAL" and s.get("quoteAsset") == "USDT" and s.get("status") == "TRADING":
                self.filters[s["symbol"]] = bc.parse_filters(s)
        eq = self.equity()
        self.say("info", "khoi_dong", f"Bot khởi động ({self.mode}). Vốn tính rủi ro: {eq:.2f} USDT. "
                                      f"Rủi ro mỗi lệnh {self.b['rui_ro_moi_lenh_pct']}%, đòn bẩy "
                                      f"{self.b['don_bay']}x {self.b['kieu_ky_quy']}.", telegram=True)

    def preflight(self):
        """Kiểm tra tài khoản trước khi chạy. Mỗi mục: ok=True (đạt) / False (chặn chạy) / None (lưu ý)."""
        out = []

        def add(ok, ten, chi_tiet):
            out.append({"ok": ok, "ten": ten, "chi_tiet": chi_tiet})
        if not self.trader:
            add(True, "Chế độ mô phỏng", "dry_run không cần khoá API, không đặt lệnh thật")
            return out
        try:
            off = self.trader.sync_time()
            add(True, "Kết nối & đồng bộ giờ", f"máy tính lệch {off:+d} ms so với Binance (đã tự bù)")
        except Exception as e:
            add(False, "Kết nối tới Binance", f"không kết nối được: {e}")
            return out
        try:
            acc = self.trader.account()
            wallet = float(acc.get("totalWalletBalance", 0))
            add(wallet > 0, "Khoá API & số dư Futures",
                f"khoá hợp lệ, số dư ví Futures {wallet:.2f} USDT" if wallet > 0 else "ví Futures không có số dư")
        except ApiError as e:
            hint = " (kiểm tra lại khoá trong .env, quyền Futures và danh sách IP được phép)" if e.code in (-2014, -2015) else ""
            add(False, "Khoá API", f"bị từ chối: {e.msg}{hint}")
            return out
        if self.mode == "live":
            try:
                r = self.trader.api_restrictions()
                add(not r.get("enableWithdrawals"), "Khoá KHÔNG có quyền rút tiền",
                    "đúng: quyền rút tiền đang tắt" if not r.get("enableWithdrawals")
                    else "khoá đang BẬT quyền rút tiền – hãy tạo khoá mới chỉ bật Futures")
                add(bool(r.get("enableFutures")), "Khoá có quyền Futures",
                    "đã bật" if r.get("enableFutures") else "chưa bật 'Enable Futures' cho khoá")
                if r.get("permitsUniversalTransfer") or r.get("enableInternalTransfer"):
                    add(None, "Quyền chuyển tiền", "khoá đang bật quyền chuyển tiền nội bộ – nên tắt (bot không dùng)")
                add(True if r.get("ipRestrict") else None, "Giới hạn IP",
                    "khoá chỉ dùng được từ IP tin cậy" if r.get("ipRestrict")
                    else "khoá chưa giới hạn IP – nên bật 'Restrict access to trusted IPs only'")
            except (ApiError, NetworkUncertain) as e:
                add(False, "Đọc quyền của khoá API", f"không đọc được ({e}) – không thể xác nhận khoá không có quyền rút tiền")
        try:
            dual = self.trader.dual_side()
            add(not dual, "Chế độ vị thế One-way", "đúng One-way" if not dual else
                "đang ở Hedge Mode – vào Futures → ⚙ Preferences → Position Mode → One-way (phải đóng hết vị thế trước)")
            if str(self.b.get("kieu_ky_quy", "")).upper() == "ISOLATED":
                multi = self.trader.multi_assets()
                add(not multi, "Multi-Assets Mode tắt", "đúng (Single-Asset)" if not multi else
                    "đang bật Multi-Assets Mode – không dùng được ký quỹ ISOLATED; tắt trong Futures → Preferences")
        except (ApiError, NetworkUncertain) as e:
            add(False, "Đọc cài đặt tài khoản", str(e))
        try:
            pos = self.trader.positions()
            mine = {t["symbol"] for t in self.store.open_trades(self.mode)}
            manual = [p["symbol"] for p in pos if p["symbol"] not in mine]
            add(True if not manual else None, "Vị thế tự mở bằng tay",
                "không có" if not manual else f"{len(manual)} vị thế ({', '.join(manual[:6])}) – bot không động vào, "
                "nhưng tính vào giới hạn số vị thế/ký quỹ và không mở thêm ở các coin này")
        except (ApiError, NetworkUncertain):
            pass
        add(True if self.tg.enabled else None, "Thông báo Telegram",
            "đã cấu hình" if self.tg.enabled else "chưa cấu hình – nên điền để nhận báo khi vào/ra lệnh, lỗi")
        return out

    def equity(self):
        if self.trader:
            a = self.trader.account()
            return min(float(a.get("totalWalletBalance", 0)), float(a.get("totalMarginBalance", 0)))
        return float(self.b["von_gia_dinh_usdt"]) + self.store.realized_since(self.mode, 0)

    # ------------------------------------------------------------------ đồng bộ với sàn
    def reconcile(self):
        """Đọc vị thế/lệnh thật trên sàn, cập nhật nhật ký, đảm bảo mỗi vị thế có SL/TP. Trả về snapshot."""
        if not self.trader:
            return self._reconcile_paper()
        positions = {p["symbol"]: p for p in self.trader.positions()}
        algos = {}
        for o in self.trader.open_algo_orders():
            algos.setdefault(o["symbol"], []).append(o)
        db_open = {t["symbol"]: t for t in self.store.open_trades(self.mode)}
        unreal = 0.0
        for sym, t in db_open.items():
            p = positions.get(sym)
            if not p or float(p["positionAmt"]) == 0:
                self._close_from_exchange(t, algos.get(sym, []))
                continue
            unreal += float(p.get("unRealizedProfit", 0))
            self._ensure_protection(t, p, algos.get(sym, []))
        external = [s for s in positions if s not in db_open]
        for s in external:  # vị thế tay: KHÔNG tính vào lỗ trong ngày của bot
            key = f"ngoai_{self.mode}_{s}"
            if not self.store.get_state(key):
                self.say("canh_bao", "vi_the_ngoai", f"{s}: có vị thế trên sàn không do bot mở (hoặc nhật ký bị mất). "
                                                     "Bot không động vào nhưng tính nó vào giới hạn và không mở thêm ở coin này.",
                         s, telegram=True)
                self.store.set_state(key, True)
        used_margin = sum(float(p.get("positionInitialMargin", 0) or p.get("initialMargin", 0) or 0)
                          for p in positions.values())
        return {"open_symbols": set(positions), "n_open": len(positions), "used_margin": used_margin,
                "unrealized": unreal}

    def _ensure_protection(self, t, pos, algos):
        sym = t["symbol"]
        f = self.filters.get(sym)
        qty = abs(Decimal(pos["positionAmt"]))
        has_sl = any(o.get("orderType", o.get("type")) == "STOP_MARKET" and o.get("side") == "BUY" for o in algos)
        has_tp = any(o.get("orderType", o.get("type")) == "TAKE_PROFIT_MARKET" and o.get("side") == "BUY" for o in algos)
        if not has_sl:
            self.say("canh_bao", "thieu_sl", f"{sym}: vị thế không có stop-loss trên sàn – đặt lại SL {t['sl']}.", sym,
                     telegram=True)
            cid = f"bsl{t['id']}r{int(time.time())}"
            if not self._place_protect(sym, "STOP_MARKET", qty, Decimal(str(t["sl"])), f, cid):
                self._emergency_close(t, qty, "Không đặt lại được stop-loss")
                return
            self.store.update_trade(t["id"], sl_client_id=cid)  # nhớ mã lệnh SL mới để nhận ra khi nó khớp
        if not has_tp and t.get("tp"):
            cid = f"btp{t['id']}r{int(time.time())}"
            if self._place_protect(sym, "TAKE_PROFIT_MARKET", qty, Decimal(str(t["tp"])), f, cid):
                self.store.update_trade(t["id"], tp_client_id=cid)

    def _close_from_exchange(self, t, leftover_algos, forced_reason=None):
        """Vị thế đã đóng trên sàn (chạm SL/TP hoặc đóng tay): tính lãi lỗ, phí, funding và ghi nhật ký."""
        sym = t["symbol"]
        reason = forced_reason or "khong_ro"
        for cid, name in ((t.get("sl_client_id"), "SL"), (t.get("tp_client_id"), "TP")):
            if not cid or forced_reason:
                continue
            try:
                a = self.trader.query_algo(cid)
            except (ApiError, NetworkUncertain):
                a = None
            if a and str(a.get("algoStatus", "")).upper() in ("TRIGGERED", "FINISHED", "FILLED"):
                reason = name
                break
        gross = fees = funding = 0.0
        exit_px, exit_qty = 0.0, 0.0
        try:
            for tr in self.trader.user_trades(sym, t["opened_ms"] - 60000):
                gross += float(tr.get("realizedPnl", 0))
                fees += float(tr.get("commission", 0))
                if tr.get("side") == "BUY":
                    exit_px += float(tr["price"]) * float(tr["qty"])
                    exit_qty += float(tr["qty"])
            for inc in self.trader.income(t["opened_ms"], income_type="FUNDING_FEE", symbol=sym):
                funding += float(inc.get("income", 0))
        except (ApiError, NetworkUncertain) as e:
            self.say("canh_bao", "pnl", f"{sym}: chưa lấy được lịch sử khớp lệnh để tính lãi lỗ ({e}).", sym)
        net = gross - fees + funding
        if reason == "khong_ro" and exit_qty:  # dự phòng: đoán theo giá thoát so với mức SL/TP
            px = exit_px / exit_qty
            if t.get("sl") and px >= float(t["sl"]) * 0.995:
                reason = "SL"
            elif t.get("tp") and px <= float(t["tp"]) * 1.005:
                reason = "TP"
        if reason == "khong_ro":
            reason = "dong_tay"
        self.store.update_trade(t["id"], status="dong", closed_ms=int(time.time() * 1000), exit_reason=reason,
                                exit_price=exit_px / exit_qty if exit_qty else None, pnl_gross=gross, fees=fees,
                                funding=funding, pnl_net=net)
        if leftover_algos:
            self.trader.cancel_all(sym)  # huỷ lệnh SL/TP còn lại
        label = {"SL": "CHẠM STOP-LOSS", "TP": "CHẠM TAKE-PROFIT", "dong_tay": "ĐÃ ĐÓNG (ngoài bot)",
                 "dong_tat_ca": "ĐÃ ĐÓNG (lệnh đóng tất cả)"}.get(reason, reason)
        self.say("info", "dong_lenh", f"{label} {sym}: lãi/lỗ ròng {net:+.2f} USDT (gộp {gross:+.2f}, phí {fees:.2f}, "
                                      f"funding {funding:+.2f}).", sym, telegram=True)

    def _reconcile_paper(self):
        """dry_run: theo dõi SL/TP của lệnh giấy bằng nến 1 phút thật."""
        n_open, used, unreal = 0, 0.0, 0.0
        syms = set()
        fee = float(self.b["phi_taker_pct"]) / 100
        for t in self.store.open_trades(self.mode):
            sym = t["symbol"]
            last = self.store.get_state(f"paper_seen_{t['id']}", t["opened_ms"])
            try:
                kl = self.scan_client.klines(sym, "1m", 500, start_time=last)
            except BinanceError as e:
                log.warning("dry_run: không lấy được giá %s: %s", sym, e)
                syms.add(sym)
                n_open += 1
                continue
            hit = None
            now_ms = int(time.time() * 1000)
            for k in kl:
                if int(k[6]) >= now_ms:
                    break  # nến chưa đóng
                hi, lo = float(k[2]), float(k[3])
                if hi >= t["sl"]:
                    hit = ("SL", t["sl"])  # ưu tiên SL khi cùng nến (thận trọng)
                elif lo <= t["tp"]:
                    hit = ("TP", t["tp"])
                last = int(k[0]) + 60000
                if hit:
                    break
            self.store.set_state(f"paper_seen_{t['id']}", last)
            if hit:
                reason, px = hit
                gross = (t["entry_price"] - px) * t["qty"]
                fees = (t["entry_price"] + px) * t["qty"] * fee
                net = gross - fees
                self.store.update_trade(t["id"], status="dong", closed_ms=now_ms, exit_reason=reason, exit_price=px,
                                        pnl_gross=gross, fees=fees, funding=0.0, pnl_net=net)
                self.say("info", "dong_lenh", f"[MÔ PHỎNG] {'CHẠM STOP-LOSS' if reason == 'SL' else 'CHẠM TAKE-PROFIT'} "
                                              f"{sym} tại {px:.6g}: lãi/lỗ ròng {net:+.2f} USDT", sym, telegram=True)
                continue
            n_open += 1
            syms.add(sym)
            used += t["margin"] or 0
            if kl:
                unreal += (t["entry_price"] - float(kl[-1][4])) * t["qty"]
        return {"open_symbols": syms, "n_open": n_open, "used_margin": used, "unrealized": unreal}

    # ------------------------------------------------------------------ vào lệnh
    def _place_protect(self, sym, otype, qty, trigger, f, cid):
        """Đặt SL/TP reduce-only, thử lại 3 lần. Trả về True nếu thành công."""
        px = bc.round_price(trigger, f, "up" if otype == "STOP_MARKET" else "down")
        for attempt in range(3):
            try:
                self.trader.algo_order(sym, "BUY", otype, d2s(qty), d2s(px), cid, self.b["working_type"])
                return True
            except (ApiError, NetworkUncertain) as e:
                log.warning("%s: đặt %s thất bại lần %d: %s", sym, otype, attempt + 1, e)
                if isinstance(e, ApiError) and e.code == -2021:  # sẽ khớp ngay (giá đã vượt mức kích hoạt)
                    return False
                time.sleep(1 + attempt)
        return False

    def _emergency_close(self, t_or_sym, qty, why):
        sym = t_or_sym["symbol"] if isinstance(t_or_sym, dict) else t_or_sym
        f = self.filters.get(sym)
        q = bc.round_qty(qty, f, market=True) if f else qty
        try:
            self.trader.market_order(sym, "BUY", d2s(q), f"bcl{int(time.time() * 1000)}", reduce_only=True)
            self.trader.cancel_all(sym)
            self.say("loi", "dong_khan_cap", f"LỖI {sym}: {why} → ĐÃ ĐÓNG VỊ THẾ NGAY để không để lệnh không có stop-loss.",
                     sym, telegram=True)
        except (ApiError, NetworkUncertain) as e:
            self.say("loi", "dong_khan_cap", f"LỖI NGHIÊM TRỌNG {sym}: {why} VÀ KHÔNG ĐÓNG ĐƯỢC VỊ THẾ ({e}). "
                                             "HÃY VÀO BINANCE ĐÓNG TAY NGAY!", sym, telegram=True)
        if isinstance(t_or_sym, dict):
            self.store.update_trade(t_or_sym["id"], status="dong", closed_ms=int(time.time() * 1000),
                                    exit_reason="loi_dat_sl", notes=why)

    def try_enter(self, row, snap, equity):
        sym = row["symbol"]
        f = self.filters.get(sym)
        if not f:
            return False, "coin không giao dịch được trên sàn đặt lệnh (" + self.mode + ")"
        if f.tick_size <= 0 or f.market_step_size <= 0:
            return False, "thiếu bộ lọc giá/khối lượng của cặp – không làm tròn được, bỏ qua để an toàn"
        v = self.venue()
        kl = [k for k in scoring.parse_klines(v.klines(sym, "1h", 100)) if k["T"] < time.time() * 1000]
        price = Decimal(str(v.mark_price(sym) if self.trader else float(row["price"])))
        st, why = bc.compute_stop_take(price, kl, self.b)
        if not st:
            return False, why
        lev = int(self.b["don_bay"])
        size = bc.position_size(equity, price, Decimal(str(st["sl"])), lev, f, self.b, Decimal(str(snap["used_margin"])))
        if not size.ok:
            return False, size.reason
        sl_px = bc.round_price(st["sl"], f, "up")
        tp_px = bc.round_price(st["tp"], f, "down")
        plan = (f"SHORT {sym}: bán {d2s(size.qty)} (~{float(size.notional):.2f} USDT, ký quỹ {float(size.margin):.2f}) "
                f"giá ~{float(price):.6g}; SL {d2s(sl_px)} (+{st['sl_pct']:.2f}%, {st['method']}); "
                f"TP {d2s(tp_px)} ({self.b['take_profit_r']}R); rủi ro ~{float(size.risk_usdt):.2f} USDT"
                + (f" [{'; '.join(size.notes)}]" if size.notes else ""))
        sid = self.store.add_signal(self.mode, row, "vao", plan, {"sl": float(sl_px), "tp": float(tp_px)})
        if not self.trader:  # ------------------------------------------- dry_run
            self.store.open_trade(mode=self.mode, symbol=sym, side="SHORT", entry_price=float(price), qty=float(size.qty),
                                  sl=float(sl_px), tp=float(tp_px), leverage=lev, margin=float(size.margin),
                                  risk_usdt=float(size.risk_usdt), signal_id=sid, notes=plan)
            self.say("info", "vao_lenh", "[MÔ PHỎNG – SẼ ĐẶT LỆNH] " + plan, sym, telegram=True)
            return True, plan
        # ------------------------------------------------------------------ testnet / live
        self.trader.set_margin_type(sym, self.b["kieu_ky_quy"])
        self.trader.set_leverage(sym, lev)
        cid = f"bsb{self.mode[0]}{int(time.time() * 1000)}"
        res = self.trader.market_order(sym, "SELL", d2s(size.qty), cid)
        filled = Decimal(str(res.get("executedQty", "0")))
        avg = Decimal(str(res.get("avgPrice", "0") or "0"))
        if filled <= 0:
            self.say("canh_bao", "vao_lenh", f"{sym}: lệnh vào không khớp (trạng thái {res.get('status')}).", sym)
            return False, "lệnh không khớp"
        if avg <= 0:
            avg = price
        tid = self.store.open_trade(mode=self.mode, symbol=sym, side="SHORT", entry_price=float(avg), qty=float(filled),
                                    sl=float(sl_px), tp=None, leverage=lev, margin=float(filled * avg / lev),
                                    risk_usdt=float(filled * (sl_px - avg)), client_order_id=cid, signal_id=sid,
                                    notes=plan)
        if avg >= sl_px:  # trượt giá vượt cả mức SL
            self._emergency_close({"id": tid, "symbol": sym}, filled, f"giá khớp {avg} đã cao hơn mức stop-loss {sl_px}")
            return False, "trượt giá vượt stop-loss"
        risk = sl_px - avg
        tp_px = bc.round_price(avg - Decimal(str(self.b["take_profit_r"])) * risk, f, "down")
        sl_cid, tp_cid = f"bsl{tid}", f"btp{tid}"
        if not self._place_protect(sym, "STOP_MARKET", filled, sl_px, f, sl_cid):
            self._emergency_close({"id": tid, "symbol": sym}, filled, "Đặt stop-loss thất bại")
            return False, "đặt stop-loss thất bại – đã đóng vị thế"
        tp_ok = self._place_protect(sym, "TAKE_PROFIT_MARKET", filled, tp_px, f, tp_cid)
        self.store.update_trade(tid, tp=float(tp_px), sl_client_id=sl_cid, tp_client_id=tp_cid if tp_ok else None)
        msg = (f"ĐÃ VÀO LỆNH SHORT {sym}: {d2s(filled)} @ {avg} | SL {d2s(sl_px)} | TP {d2s(tp_px)}"
               + ("" if tp_ok else " (CHƯA đặt được TP – sẽ thử lại)") + f" | {self.mode}")
        self.say("info", "vao_lenh", msg, sym, telegram=True)
        return True, msg

    # ------------------------------------------------------------------ một lượt
    def cycle(self, do_scan=True):
        snap = self.reconcile()
        if not do_scan:
            return snap
        if os.path.exists(STOP_FILE):
            if not self.stop_notified:
                self.say("canh_bao", "stop", "Có file STOP: bot NGỪNG VÀO LỆNH MỚI (vẫn theo dõi vị thế). "
                                             "Xoá file STOP để chạy lại.", telegram=True)
                self.stop_notified = True
            return snap
        self.stop_notified = False
        equity = self.equity()
        day_pnl = self.store.realized_since(self.mode, local_midnight_ms()) + snap["unrealized"]
        halted = self.store.get_state(f"halt_{self.mode}")
        ok, why, halt_now = bc.limits_check(self.b, equity, snap["n_open"], snap["used_margin"], day_pnl, halted,
                                            time.time())
        if halt_now:
            self.store.set_state(f"halt_{self.mode}", next_midnight_s())
            self.say("canh_bao", "tu_dung", f"BOT TỰ DỪNG VÀO LỆNH đến hết hôm nay: {why}", telegram=True)
            return snap
        if not ok:
            log.info("Không mở lệnh mới: %s", why)
            return snap
        # quét danh sách suy yếu (dùng lại bộ quét hiện có)
        scan_store = Store(sc.resolve(self.cfg["database"]["path"]))
        try:
            results, _, _ = sc.scan_once(self.scan_client, self.cfg, scan_store, ["short"])
        finally:
            scan_store.conn.close()
        rows = sorted(results.get("short", []), key=lambda r: -r["score"])
        cooldown = {}
        for r in rows:
            last = self.store.last_stop_loss_ms(self.mode, r["symbol"])
            if last:
                cooldown[r["symbol"]] = last / 1000 + float(self.b["cam_vao_lai_sau_sl_gio"]) * 3600
        state = {"open_symbols": snap["open_symbols"], "cooldown": cooldown, "now": time.time()}
        for r in rows:
            if r["score"] < self.b["nguong_diem"]:
                break
            ok, why = bc.entry_check(r, self.b, state)
            if not ok:
                self.store.add_signal(self.mode, r, "bo_qua", why)
                log.info("Bỏ qua %s: %s", r["symbol"], why)
                continue
            ok, why, _ = bc.limits_check(self.b, equity, snap["n_open"], snap["used_margin"], day_pnl, None, time.time())
            if not ok:
                self.store.add_signal(self.mode, r, "bo_qua", why)
                break
            try:
                entered, msg = self.try_enter(r, snap, equity)
            except (ApiError, NetworkUncertain, BinanceError) as e:
                self.say("loi", "vao_lenh", f"LỖI khi vào lệnh {r['symbol']}: {e}", r["symbol"], telegram=True)
                continue
            if entered:
                snap = self.reconcile()  # cập nhật số vị thế / ký quỹ
                state["open_symbols"] = snap["open_symbols"] | {r["symbol"]}
            else:
                self.store.add_signal(self.mode, r, "bo_qua", msg)
                log.info("Bỏ qua %s: %s", r["symbol"], msg)
        return snap

    def run(self, once=False, stop_event=None):
        """Vòng chạy. stop_event (threading.Event): khi được bật thì bot dừng sau bước hiện tại (dùng trong app)."""
        self.setup()
        interval = float(self.b["chu_ky_phut"]) * 60
        check = float(self.b["kiem_tra_giay"])
        next_scan = 0.0
        while not (stop_event and stop_event.is_set()):
            try:
                due = time.time() >= next_scan
                self.cycle(do_scan=due)
                if due:
                    next_scan = time.time() + interval
                    log.info("Lượt quét tiếp theo lúc %s", datetime.fromtimestamp(next_scan).strftime("%H:%M:%S"))
            except Refused:
                raise
            except GeoBlockedError as e:
                self.say("loi", "loi", f"LỖI: {e}", telegram=True)
            except Exception as e:  # không để bot chết vì lỗi tạm thời
                self.say("loi", "loi", f"LỖI trong vòng chạy bot: {type(e).__name__}: {e}", telegram=True)
                log.exception("Chi tiết lỗi")
            if once:
                return
            if stop_event:
                stop_event.wait(check)
            else:
                time.sleep(check)
        self.say("info", "dung_bot", f"Bot đã tắt ({self.mode}). Lệnh SL/TP đang có vẫn nằm trên sàn.", telegram=True)

    # ------------------------------------------------------------------ đóng tất cả
    def close_all(self, scope="bot"):
        """scope='bot': chỉ đóng vị thế/lệnh do bot mở (mặc định). scope='all': đóng MỌI vị thế, kể cả lệnh tay."""
        if not self.trader:
            fee = float(self.b["phi_taker_pct"]) / 100
            for t in self.store.open_trades(self.mode):
                px = float(self.scan_client.klines(t["symbol"], "1m", 1)[-1][4])
                gross = (t["entry_price"] - px) * t["qty"]
                fees = (t["entry_price"] + px) * t["qty"] * fee
                self.store.update_trade(t["id"], status="dong", closed_ms=int(time.time() * 1000),
                                        exit_reason="dong_tat_ca", exit_price=px, pnl_gross=gross, fees=fees,
                                        funding=0.0, pnl_net=gross - fees)
            self.say("canh_bao", "dong_tat_ca", "[MÔ PHỎNG] Đã đóng mọi lệnh giấy.", telegram=True)
            return
        self.trader.sync_time()
        info = self.trader.exchange_info()
        self.filters = {s["symbol"]: bc.parse_filters(s) for s in info["symbols"]}
        positions = self.trader.positions()
        if scope == "bot":
            mine = {t["symbol"]: t for t in self.store.open_trades(self.mode)}
            positions = [dict(p, positionAmt=str(-min(abs(Decimal(p["positionAmt"])), Decimal(str(mine[p["symbol"]]["qty"])))))
                         for p in positions if p["symbol"] in mine and Decimal(p["positionAmt"]) < 0]
            symbols = set(mine)
        else:
            symbols = {p["symbol"] for p in positions}
            symbols |= {o["symbol"] for o in self.trader.open_orders()}
            symbols |= {o["symbol"] for o in self.trader.open_algo_orders()}
        for sym in sorted(symbols):
            self.trader.cancel_all(sym)
        closed = []
        for p in positions:
            amt = Decimal(p["positionAmt"])
            side = "BUY" if amt < 0 else "SELL"
            try:
                self.trader.market_order(p["symbol"], side, d2s(abs(amt)), f"bca{int(time.time() * 1000)}",
                                         reduce_only=True)
                closed.append(p["symbol"])
            except (ApiError, NetworkUncertain) as e:
                self.say("loi", "dong_tat_ca", f"KHÔNG ĐÓNG ĐƯỢC {p['symbol']}: {e} – HÃY ĐÓNG TAY TRÊN BINANCE!",
                         p["symbol"], telegram=True)
        time.sleep(1.5)
        for t in self.store.open_trades(self.mode):
            self._close_from_exchange(t, [], forced_reason="dong_tat_ca")
        what = "lệnh của bot" if scope == "bot" else "MỌI vị thế (kể cả lệnh tay)"
        self.say("canh_bao", "dong_tat_ca", f"ĐÃ ĐÓNG {what} ({self.mode}): {len(closed)} vị thế, huỷ lệnh chờ ở "
                                            f"{len(symbols)} cặp.", telegram=True)


# ====================================================================== báo cáo
def report_stats(store, mode=None):
    rows = store.closed_trades(mode)
    out = {"so_lenh": len(rows)}
    if not rows:
        return out
    pnls = [r["pnl_net"] or 0.0 for r in rows]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p <= 0]
    out.update(
        thang=len(wins), thua=len(losses), ty_le_thang=len(wins) / len(rows) * 100,
        lai_lo_rong=sum(pnls), phi=sum(r["fees"] or 0 for r in rows), funding=sum(r["funding"] or 0 for r in rows),
        tb_thang=sum(wins) / len(wins) if wins else 0.0, tb_thua=sum(losses) / len(losses) if losses else 0.0,
        profit_factor=(sum(wins) / -sum(losses)) if losses and sum(losses) < 0 else None,
        sut_giam_lon_nhat=bc.max_drawdown(pnls),
        theo_ly_do={k: sum(1 for r in rows if r["exit_reason"] == k) for k in {r["exit_reason"] for r in rows}})
    return out


def print_report(store):
    from rich.table import Table
    t = Table(title="Báo cáo bot SHORT", show_lines=False)
    for h in ["Chế độ", "Số lệnh", "Thắng/Thua", "Tỷ lệ thắng", "Lãi lỗ ròng", "Phí", "Funding", "TB thắng", "TB thua",
              "Profit factor", "Sụt giảm lớn nhất", "Đang mở"]:
        t.add_column(h, justify="right")
    for mode in MODES:
        s = report_stats(store, mode)
        n_open = len(store.open_trades(mode))
        if not s["so_lenh"] and not n_open:
            continue
        if not s["so_lenh"]:
            t.add_row(mode, "0", "-", "-", "-", "-", "-", "-", "-", "-", "-", str(n_open))
            continue
        pf = "-" if s["profit_factor"] is None else f"{s['profit_factor']:.2f}"
        t.add_row(mode, str(s["so_lenh"]), f"{s['thang']}/{s['thua']}", f"{s['ty_le_thang']:.0f}%",
                  f"{s['lai_lo_rong']:+.2f}", f"{s['phi']:.2f}", f"{s['funding']:+.2f}", f"{s['tb_thang']:+.2f}",
                  f"{s['tb_thua']:+.2f}", pf, f"{s['sut_giam_lon_nhat']:.2f}", str(n_open))
    console.print(t)
    console.print("Đơn vị: USDT. Lãi lỗ ròng đã trừ phí và cộng/trừ funding. Sụt giảm lớn nhất tính trên đường lãi lỗ "
                  "cộng dồn theo thứ tự đóng lệnh. Lệnh dry_run là mô phỏng (phí ước tính, không có funding).",
                  markup=False)


# ====================================================================== main
def build(cfg, mode, store):
    env_path = os.path.join(BASE_DIR, ".env")
    load_env(env_path)
    tg = Telegram(os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID"),
                  prefix={"dry_run": "[MÔ PHỎNG] ", "testnet": "[TESTNET] ", "live": "[TIỀN THẬT] "}[mode])
    trader = None
    if mode != "dry_run":
        key, secret = keys_for(mode)
        if not key or not secret:
            names = "BINANCE_TESTNET_API_KEY / BINANCE_TESTNET_API_SECRET" if mode == "testnet" \
                else "BINANCE_API_KEY / BINANCE_API_SECRET"
            raise Refused(f"Thiếu khoá API cho chế độ {mode}: hãy điền {names} vào file .env "
                          f"(mẫu: .env.example). Hiện tại: key {mask(key)}, secret {mask(secret)}.")
        b = cfg["bot"]
        trader = FuturesTrader(b["testnet_base_url"] if mode == "testnet" else b["live_base_url"], key, secret,
                               recv_window=b["recv_window_ms"],
                               account_base_url=b.get("account_base_url", "https://api.binance.com"))
    scan_client = sc.make_client(cfg)
    return Bot(cfg, mode, store, trader, tg, scan_client)


def main(argv=None):
    sc.setup_console()
    ap = argparse.ArgumentParser(description="Bot tự đặt lệnh SHORT theo kết quả quét Binance Futures")
    ap.add_argument("lenh", nargs="?", default="chay", choices=["chay", "dong-tat-ca", "bao-cao", "dong-bo", "kiem-tra"])
    ap.add_argument("--che-do", choices=list(MODES), help="ghi đè chế độ (chỉ dry_run/testnet)")
    ap.add_argument("--xac-nhan-tien-that", action="store_true", help="bắt buộc khi chạy chế độ live")
    ap.add_argument("--mot-lan", action="store_true", help="chạy 1 lượt rồi thoát")
    ap.add_argument("--ca-lenh-tay", action="store_true",
                    help="(dong-tat-ca) đóng MỌI vị thế, kể cả lệnh bạn tự mở tay; mặc định chỉ đóng lệnh của bot")
    ap.add_argument("--config", default=os.path.join(BASE_DIR, "config.yaml"))
    args = ap.parse_args(argv)
    cfg = sc.load_config(args.config)
    out_dir = report.ensure_dir(sc.resolve(cfg["report"]["output_dir"]))
    sc.setup_logging(out_dir)
    fh = logging.FileHandler(os.path.join(out_dir, "bot.log"), encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(fh)
    store = BotStore(sc.resolve(cfg["database"]["path"]))
    if args.lenh == "bao-cao":
        print_report(store)
        return 0
    try:
        mode = resolve_mode(cfg["bot"], args.che_do, args.xac_nhan_tien_that)
        bot = build(cfg, mode, store)
        if args.lenh == "chay":
            bot.run(once=args.mot_lan)
        elif args.lenh == "dong-tat-ca":
            if not bot.trader:
                bot.setup()
            bot.close_all("all" if args.ca_lenh_tay else "bot")
        elif args.lenh == "kiem-tra":
            for c in bot.preflight():
                mark = {True: "✓", False: "✗", None: "!"}[c["ok"]]
                console.print(f" {mark} {c['ten']}: {c['chi_tiet']}", markup=False,
                              style={True: "green", False: "bold red", None: "yellow"}[c["ok"]])
        elif args.lenh == "dong-bo":
            bot.setup()
            snap = bot.reconcile()
            console.print(f"Vị thế đang mở: {snap['n_open']} {sorted(snap['open_symbols'])}, ký quỹ đang dùng "
                          f"{snap['used_margin']:.2f} USDT, lãi/lỗ chưa chốt {snap['unrealized']:+.2f} USDT", markup=False)
            for t in store.open_trades(mode):
                console.print(f"  #{t['id']} {t['symbol']} SHORT {t['qty']} @ {t['entry_price']} SL {t['sl']} TP {t['tp']}",
                              markup=False)
    except Refused as e:
        console.print(str(e), style="bold red", markup=False)
        log.error(str(e))
        return 2
    except KeyboardInterrupt:
        console.print("Đã dừng bot theo yêu cầu (các lệnh SL/TP vẫn nằm trên sàn).", markup=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
