# -*- coding: utf-8 -*-
"""
Bot đặt lệnh Binance USDⓈ-M Futures (SHORT và LONG) theo kết quả quét, và bộ máy giao dịch dùng chung cho
các lệnh bạn tự vào trên ứng dụng.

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

Mỗi lệnh (của bot hay lệnh tay trên ứng dụng) đều được bảo vệ như nhau:
  SL (STOP_MARKET reduce-only) đặt ngay sau khi khớp – đặt SL thất bại thì ĐÓNG VỊ THẾ NGAY;
  TP1 chốt một phần, TP2 phần còn lại; sau TP1 dời SL về hòa vốn rồi SL bám giá; giữ quá lâu thì đóng.
Công tắc khẩn cấp: tạo file STOP trong thư mục này -> bot ngừng vào lệnh mới (vẫn canh SL/TP).
"""
import argparse
import logging
import os
import sys
import threading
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
# Một khoá cho mọi thao tác đặt/sửa/đóng lệnh trong tiến trình (bot chạy nền + lệnh tay trên ứng dụng
# không bao giờ cùng lúc sửa một vị thế -> không đặt trùng SL/TP, không đóng hai lần).
TRADE_LOCK = threading.RLock()
EXIT_LABEL = {"SL": "CHẠM STOP-LOSS", "SL_hoa_von": "CHẠM SL HÒA VỐN (sau TP1)", "SL_bam_gia": "CHẠM SL BÁM GIÁ (sau TP1)",
              "TP": "CHẠM TAKE-PROFIT", "het_gio": "ĐÓNG DO GIỮ LỆNH QUÁ LÂU", "dong_tay": "ĐÃ ĐÓNG (ngoài bot)",
              "dong_tren_app": "ĐÃ ĐÓNG TRÊN ỨNG DỤNG", "dong_tat_ca": "ĐÃ ĐÓNG (lệnh đóng tất cả)",
              "loi_dat_sl": "ĐÓNG DO LỖI ĐẶT SL"}


class Refused(Exception):
    """Từ chối chạy / từ chối đặt lệnh (thiếu xác nhận, thiếu khoá, vượt giới hạn rủi ro...)."""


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


def sides_of(bcfg):
    """Chiều bot được phép TỰ vào lệnh: ['SHORT'], ['LONG'] hoặc cả hai."""
    raw = bcfg.get("huong") or ["short"]
    raw = [raw] if isinstance(raw, str) else raw
    out = [s for s in ("SHORT", "LONG") if s.lower() in {str(x).lower() for x in raw}]
    return out or ["SHORT"]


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
        self.ready = False

    # ------------------------------------------------------------------ tiện ích
    def say(self, level, kind, msg, symbol=None, telegram=False):
        getattr(log, "error" if level == "loi" else "warning" if level == "canh_bao" else "info")(msg)
        self.store.event(self.mode, level, kind, msg, symbol)
        if telegram:
            self.tg.send(msg)

    def venue(self):
        return self.trader if self.trader else self.scan_client

    def tag(self):
        return {"dry_run": "[MÔ PHỎNG] ", "testnet": "", "live": ""}[self.mode]

    def setup(self, quiet=False):
        tag = {"dry_run": "MÔ PHỎNG (dry_run – không đặt lệnh)", "testnet": "TESTNET (tiền ảo)",
               "live": "LIVE – TIỀN THẬT"}[self.mode]
        if not quiet:
            console.print(f"[bold]Bot {'/'.join(sides_of(self.b))} – chế độ: {tag}[/bold]", markup=True)
        if self.trader:
            checks = self.preflight()
            bad = [c for c in checks if c["ok"] is False]
            for c in checks:
                if c["ok"] is None:
                    log.warning("Lưu ý: %s – %s", c["ten"], c["chi_tiet"])
            if bad:
                raise Refused("Từ chối vì tài khoản chưa đạt điều kiện an toàn:\n"
                              + "\n".join(f"  ✗ {c['ten']}: {c['chi_tiet']}" for c in bad))
            info = self.trader.exchange_info()
        else:
            info = self.scan_client.exchange_info()
        for s in info["symbols"]:
            if s.get("contractType") == "PERPETUAL" and s.get("quoteAsset") == "USDT" and s.get("status") == "TRADING":
                self.filters[s["symbol"]] = bc.parse_filters(s)
        self.ready = True
        if not quiet:
            eq = self.equity()
            self.say("info", "khoi_dong", f"Bot khởi động ({self.mode}, chiều {'/'.join(sides_of(self.b))}"
                                          f"{'' if self.b.get('tu_vao_lenh', True) else ', CHỈ QUẢN LÝ LỆNH'}). "
                                          f"Vốn tính rủi ro: {eq:.2f} USDT. Rủi ro mỗi lệnh {self.b['rui_ro_moi_lenh_pct']}%, "
                                          f"đòn bẩy {self.b['don_bay']}x {self.b['kieu_ky_quy']}.", telegram=True)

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
            add(True if not manual else None, "Vị thế mở bên ngoài phần mềm",
                "không có" if not manual else f"{len(manual)} vị thế ({', '.join(manual[:6])}) – bot không tự động vào, "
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

    def _filters(self, sym):
        if not self.ready:
            try:
                self.setup(quiet=True)
            except Refused:
                raise
            except Exception as e:
                log.warning("Chưa tải được bộ lọc giá/khối lượng: %s", e)
        return self.filters.get(sym)

    # ------------------------------------------------------------------ đồng bộ với sàn
    def reconcile(self):
        """Đọc vị thế/lệnh thật trên sàn, cập nhật nhật ký, bảo vệ + quản lý từng lệnh. Trả về snapshot."""
        with TRADE_LOCK:
            return self._reconcile_live() if self.trader else self._reconcile_paper()

    def _reconcile_live(self):
        algos = {}
        for o in self.trader.open_algo_orders():   # đọc lệnh chờ TRƯỚC vị thế: TP1 khớp giữa hai lần đọc vẫn được nhận ra
            algos.setdefault(o["symbol"], []).append(o)
        positions = {p["symbol"]: p for p in self.trader.positions()}
        for t in self.store.pending_trades(self.mode):   # lệnh vào bị gián đoạn giữa chừng (mất mạng, tắt máy)
            p = positions.get(t["symbol"])
            amt = float(p["positionAmt"]) if p else 0.0
            if amt and (amt > 0) == (t["side"] == "LONG"):
                q = abs(amt)
                self.store.update_trade(t["id"], status="mo", qty=q, qty_init=q, entry_price=float(p["entryPrice"]),
                                        tp1_qty=t["tp1_qty"] if t.get("tp1_qty") and t["tp1_qty"] < q else None)
                self.say("canh_bao", "nhan_lai", f"{t['symbol']}: nhận lại vị thế từ lệnh vào bị gián đoạn – đặt SL/TP ngay.",
                         t["symbol"], telegram=True)
            else:
                self.store.update_trade(t["id"], status="huy", closed_ms=int(time.time() * 1000),
                                        notes="lệnh vào không khớp (kiểm tra lại khi đồng bộ)")
        db_open = {t["symbol"]: t for t in self.store.open_trades(self.mode)}
        unreal = 0.0
        for sym, t in db_open.items():
            p = positions.get(sym)
            amt = float(p["positionAmt"]) if p else 0.0
            if amt == 0 or (amt > 0) != (t["side"] == "LONG"):
                self._close_from_exchange(t, algos.get(sym, []))
                continue
            unreal += float(p.get("unRealizedProfit", 0))
            try:
                self._manage_live(t, p, algos.get(sym, []))
            except Exception as e:  # lỗi ở một lệnh không được làm dừng việc bảo vệ các lệnh khác
                self.say("loi", "quan_ly", f"{sym}: lỗi khi quản lý lệnh ({type(e).__name__}: {e}) – thử lại ở lượt sau.",
                         sym)
        for s in positions:
            if s in db_open:
                continue
            key = f"ngoai_{self.mode}_{s}"
            if not self.store.get_state(key):
                self.say("canh_bao", "vi_the_ngoai", f"{s}: có vị thế trên sàn không do phần mềm mở. Bot không động vào "
                                                     "nhưng tính nó vào giới hạn và không mở thêm ở coin này.",
                         s, telegram=True)
                self.store.set_state(key, True)
        used_margin = sum(float(p.get("positionInitialMargin", 0) or p.get("initialMargin", 0) or 0)
                          for p in positions.values())
        return {"open_symbols": set(positions), "n_open": len(positions), "used_margin": used_margin,
                "unrealized": unreal, "positions": positions}

    def _manage_live(self, t, pos, algos):
        """Bảo vệ và quản lý một lệnh đang mở: SL/TP đủ, phát hiện TP1, dời SL hòa vốn / bám giá, hết giờ."""
        sym, side = t["symbol"], t["side"]
        close = bc.SIDES[side]["close"]
        f = self._filters(sym)
        qty = abs(Decimal(pos["positionAmt"]))
        mark = float(pos.get("markPrice") or 0) or self.trader.mark_price(sym)
        open_ids = {o.get("clientAlgoId") for o in algos}
        # 1) TP1 đã khớp? (khối lượng còn lại đã giảm đúng phần TP1)
        if t.get("tp1_qty") and not t.get("tp1_done") and t.get("qty_init"):
            left = Decimal(str(t["qty_init"])) - Decimal(str(t["tp1_qty"]))
            if qty <= left + (f.market_step_size / 2 if f else 0):
                t["tp1_done"] = 1
                self.store.update_trade(t["id"], tp1_done=1)
                self.say("info", "tp1", f"{self.tag()}CHẠM TP1 {side} {sym}: đã chốt {t['tp1_qty']} @ ~{t['tp1']}. "
                                        f"Còn {d2s(qty)} chờ TP2 {t['tp']}.", sym, telegram=True)
        # 2) giá tốt nhất từ khi vào lệnh (cho SL bám giá)
        best = float(t.get("best_price") or t["entry_price"])
        nb = min(best, mark) if side == "SHORT" else max(best, mark)
        if nb != best:
            t["best_price"] = nb
            self.store.update_trade(t["id"], best_price=nb)
        # 3) luôn có stop-loss
        has_sl = any(o.get("orderType", o.get("type")) == "STOP_MARKET" and o.get("side") == close for o in algos)
        if not has_sl:
            self.say("canh_bao", "thieu_sl", f"{sym}: vị thế không có stop-loss trên sàn – đặt lại SL {t['sl']}.", sym,
                     telegram=True)
            ver = int(t.get("sl_version") or 0) + 1
            cid = f"bsl{t['id']}v{ver}"
            if not self._place_protect(sym, side, "STOP_MARKET", qty, Decimal(str(t["sl"])), f, cid):
                self._emergency_close(t, qty, "Không đặt lại được stop-loss")
                return
            self.store.update_trade(t["id"], sl_client_id=cid, sl_version=ver)
            t.update(sl_client_id=cid, sl_version=ver)
        # 4) chốt lời: TP1 (nếu chưa khớp) và TP2
        stamp = int(time.time())
        if t.get("tp1_qty") and not t.get("tp1_done") and t.get("tp1") and t.get("tp1_client_id") not in open_ids \
                and not self._algo_done(t.get("tp1_client_id")):
            cid = f"bt1{t['id']}r{stamp}"
            if self._place_protect(sym, side, "TAKE_PROFIT_MARKET", Decimal(str(t["tp1_qty"])), Decimal(str(t["tp1"])), f, cid):
                self.store.update_trade(t["id"], tp1_client_id=cid)
        if t.get("tp") and t.get("tp_client_id") not in open_ids and not self._algo_done(t.get("tp_client_id")):
            q2 = qty - (Decimal(str(t["tp1_qty"])) if t.get("tp1_qty") and not t.get("tp1_done") else 0)
            if q2 > 0:
                cid = f"btp{t['id']}r{stamp}"
                if self._place_protect(sym, side, "TAKE_PROFIT_MARKET", q2, Decimal(str(t["tp"])), f, cid):
                    self.store.update_trade(t["id"], tp_client_id=cid)
        # 5) dời SL / đóng khi hết giờ
        for act in bc.manage(t, mark, t.get("atr"), self.b, time.time()):
            if act[0] == "close":
                self._close_trade_market(t, qty, "het_gio", act[1])
                return
            self._replace_sl(t, act[1], qty, act[2])

    def _algo_done(self, cid):
        """Lệnh điều kiện cid đã kích hoạt/khớp chưa (để không đặt lại TP vừa khớp trong lúc vị thế chưa cập nhật)."""
        if not cid:
            return False
        try:
            a = self.trader.query_algo(cid)
        except (ApiError, NetworkUncertain):
            return True   # không chắc -> không đặt lại ở lượt này (an toàn hơn đặt trùng)
        return bool(a) and str(a.get("algoStatus", "")).upper() in ("TRIGGERED", "TRIGGERING", "FINISHED", "FILLED")

    def _replace_sl(self, t, new_sl, qty, why):
        """Đặt SL mới TRƯỚC rồi mới huỷ SL cũ (không lúc nào vị thế trần không có SL)."""
        sym, side = t["symbol"], t["side"]
        f = self._filters(sym)
        px = bc.round_price(new_sl, f, "down" if side == "SHORT" else "up") if f else Decimal(str(round(new_sl, 10)))
        if float(px) == float(t["sl"]):
            return False
        ver = int(t.get("sl_version") or 0) + 1
        cid = f"bsl{t['id']}v{ver}"
        if self.trader:
            if not self._place_protect(sym, side, "STOP_MARKET", qty, px, f, cid, exact=True):
                log.warning("%s: không dời được SL tới %s (%s) – giữ SL cũ %s.", sym, px, why, t["sl"])
                return False
            if t.get("sl_client_id"):
                try:
                    self.trader.cancel_algo(client_algo_id=t["sl_client_id"])
                except (ApiError, NetworkUncertain) as e:
                    log.warning("%s: chưa huỷ được SL cũ (%s) – SL cũ là reduce-only, không mở thêm vị thế.", sym, e)
        self.store.update_trade(t["id"], sl=float(px), sl_client_id=cid if self.trader else t.get("sl_client_id"),
                                sl_version=ver)
        old = t["sl"]
        t.update(sl=float(px), sl_client_id=cid, sl_version=ver)
        self.say("info", "doi_sl", f"{self.tag()}{sym}: {why}: SL {old} → {d2s(px)}.", sym, telegram=True)
        return True

    def _close_from_exchange(self, t, leftover_algos, forced_reason=None):
        """Vị thế đã đóng trên sàn (chạm SL/TP hoặc đóng tay): tính lãi lỗ, phí, funding và ghi nhật ký."""
        sym, side = t["symbol"], t["side"]
        close = bc.SIDES[side]["close"]
        reason = forced_reason or "khong_ro"
        if not forced_reason:
            for cid, name in ((t.get("sl_client_id"), "SL"), (t.get("tp_client_id"), "TP")):
                if not cid:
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
                if tr.get("side") == close:
                    exit_px += float(tr["price"]) * float(tr["qty"])
                    exit_qty += float(tr["qty"])
            for inc in self.trader.income(t["opened_ms"], income_type="FUNDING_FEE", symbol=sym):
                funding += float(inc.get("income", 0))
        except (ApiError, NetworkUncertain) as e:
            self.say("canh_bao", "pnl", f"{sym}: chưa lấy được lịch sử khớp lệnh để tính lãi lỗ ({e}).", sym)
        net = gross - fees + funding
        sg = bc.SIDES[side]["sign"]
        if reason == "khong_ro" and exit_qty:  # dự phòng: đoán theo giá thoát so với mức SL/TP
            px = exit_px / exit_qty
            if t.get("sl") and (px - float(t["sl"])) * sg <= abs(float(t["sl"])) * 0.005:
                reason = "SL"
            elif t.get("tp") and (px - float(t["tp"])) * sg >= -abs(float(t["tp"])) * 0.005:
                reason = "TP"
        if reason == "khong_ro":
            reason = "dong_tay"
        if reason == "SL":
            reason = self._sl_kind(t)
        self.store.update_trade(t["id"], status="dong", closed_ms=int(time.time() * 1000), exit_reason=reason,
                                exit_price=exit_px / exit_qty if exit_qty else None, pnl_gross=gross, fees=fees,
                                funding=funding, pnl_net=net)
        if leftover_algos:
            self._cancel_own(t)
        self.say("info", "dong_lenh", f"{EXIT_LABEL.get(reason, reason)} {side} {sym}: lãi/lỗ ròng {net:+.2f} USDT "
                                      f"(gộp {gross:+.2f}, phí {fees:.2f}, funding {funding:+.2f}).", sym, telegram=True)

    def _sl_kind(self, t):
        """Phân loại lần chạm SL: SL gốc / SL hòa vốn / SL bám giá (theo vị trí SL so với giá hòa vốn)."""
        be = bc.breakeven_price(t["side"], t["entry_price"], self.b.get("phi_taker_pct", 0.05))
        sl = float(t["sl"])
        if abs(sl - be) <= abs(be) * 0.002:
            return "SL_hoa_von"
        return "SL_bam_gia" if bc.better(t["side"], sl, be) else "SL"

    def _cancel_own(self, t):
        """Huỷ các lệnh SL/TP của lệnh này (không động vào lệnh chờ khác bạn đặt tay ở cùng coin)."""
        for cid in (t.get("sl_client_id"), t.get("tp1_client_id"), t.get("tp_client_id")):
            if cid:
                try:
                    self.trader.cancel_algo(client_algo_id=cid)
                except (ApiError, NetworkUncertain):
                    pass
        try:  # SL/TP cũ (trước khi dời) có mã bắt đầu bằng bsl{id}/bt1{id}/btp{id}
            for o in self.trader.open_algo_orders(t["symbol"]):
                c = str(o.get("clientAlgoId", ""))
                if any(c.startswith(f"{p}{t['id']}") and not c[len(p) + len(str(t['id'])):][:1].isdigit()
                       for p in ("bsl", "bt1", "btp")):
                    self.trader.cancel_algo(client_algo_id=c)
        except (ApiError, NetworkUncertain):
            pass

    # ------------------------------------------------------------------ mô phỏng (dry_run)
    def _reconcile_paper(self):
        """dry_run: theo dõi lệnh giấy bằng nến 1 phút thật: SL, TP1 (chốt một phần), hòa vốn, bám giá, TP2, hết giờ."""
        n_open, used, unreal = 0, 0.0, 0.0
        syms = set()
        positions = {}
        fee = float(self.b["phi_taker_pct"]) / 100
        for t in self.store.open_trades(self.mode):
            sym, side = t["symbol"], t["side"]
            sg = bc.SIDES[side]["sign"]
            last = self.store.get_state(f"paper_seen_{t['id']}", t["opened_ms"])
            left = self.store.get_state(f"paper_left_{t['id']}", t["qty"])
            realized = self.store.get_state(f"paper_real_{t['id']}", 0.0)
            vol = self.store.get_state(f"paper_vol_{t['id']}", t["entry_price"] * t["qty"])   # tổng giá trị khớp (tính phí)
            try:
                kl = self.scan_client.klines(sym, "1m", 500, start_time=last)
            except BinanceError as e:
                log.warning("dry_run: không lấy được giá %s: %s", sym, e)
                syms.add(sym)
                n_open += 1
                continue
            now_ms = int(time.time() * 1000)
            done = None
            mark = None
            for k in kl:
                if int(k[6]) >= now_ms:
                    break  # nến chưa đóng
                hi, lo, cl = float(k[2]), float(k[3]), float(k[4])
                adverse, fav = (hi, lo) if side == "SHORT" else (lo, hi)
                last = int(k[0]) + 60000
                mark = cl
                if (adverse - t["sl"]) * sg <= 0:          # chạm SL (ưu tiên SL khi cùng nến – thận trọng)
                    realized += (t["sl"] - t["entry_price"]) * left * sg
                    vol += t["sl"] * left
                    done = ("SL", t["sl"])
                    break
                if t.get("tp1_qty") and not t.get("tp1_done") and (fav - t["tp1"]) * sg >= 0:
                    q1 = min(t["tp1_qty"], left)
                    realized += (t["tp1"] - t["entry_price"]) * q1 * sg
                    vol += t["tp1"] * q1
                    left -= q1
                    t["tp1_done"] = 1
                    self.store.update_trade(t["id"], tp1_done=1)
                    self.say("info", "tp1", f"[MÔ PHỎNG] CHẠM TP1 {side} {sym} tại {t['tp1']:.6g}: chốt {q1:g}, "
                                            f"còn {left:g}.", sym, telegram=True)
                if t.get("tp") and (fav - t["tp"]) * sg >= 0:
                    realized += (t["tp"] - t["entry_price"]) * left * sg
                    vol += t["tp"] * left
                    done = ("TP", t["tp"])
                    break
                best = float(t.get("best_price") or t["entry_price"])
                t["best_price"] = min(best, fav) if side == "SHORT" else max(best, fav)
                for act in bc.manage(t, cl, t.get("atr"), self.b, int(k[6]) / 1000):
                    if act[0] == "close":
                        realized += (cl - t["entry_price"]) * left * sg
                        vol += cl * left
                        done = ("het_gio", cl)
                        break
                    self._replace_sl(t, act[1], left, act[2])
                if done:
                    break
            self.store.set_state(f"paper_seen_{t['id']}", last)
            if t.get("best_price"):
                self.store.update_trade(t["id"], best_price=t["best_price"])
            if done:
                reason, px = done
                if reason == "SL":
                    reason = self._sl_kind(t)
                fees = vol * fee
                net = realized - fees
                self.store.update_trade(t["id"], status="dong", closed_ms=now_ms, exit_reason=reason, exit_price=px,
                                        pnl_gross=realized, fees=fees, funding=0.0, pnl_net=net)
                self.say("info", "dong_lenh", f"[MÔ PHỎNG] {EXIT_LABEL.get(reason, reason)} {side} {sym} tại {px:.6g}: "
                                              f"lãi/lỗ ròng {net:+.2f} USDT", sym, telegram=True)
                continue
            self.store.set_state(f"paper_left_{t['id']}", left)
            self.store.set_state(f"paper_real_{t['id']}", realized)
            self.store.set_state(f"paper_vol_{t['id']}", vol)
            n_open += 1
            syms.add(sym)
            used += (t["margin"] or 0) * (left / t["qty"] if t["qty"] else 1)
            if mark is None and kl:
                mark = float(kl[-1][4])
            if mark is not None:
                unreal += (mark - t["entry_price"]) * left * sg
            positions[sym] = {"symbol": sym, "positionAmt": str(left * sg), "entryPrice": str(t["entry_price"]),
                              "markPrice": str(mark if mark is not None else t["entry_price"]),
                              "unRealizedProfit": str(((mark or t["entry_price"]) - t["entry_price"]) * left * sg),
                              "positionInitialMargin": str(t["margin"] or 0)}
        return {"open_symbols": syms, "n_open": n_open, "used_margin": used, "unrealized": unreal, "positions": positions}

    # ------------------------------------------------------------------ đặt lệnh bảo vệ
    def _place_protect(self, sym, side, otype, qty, trigger, f, cid, exact=False):
        """Đặt SL/TP reduce-only cho lệnh `side`, thử lại 3 lần. Trả về True nếu thành công.
        Làm tròn giá kích hoạt về phía an toàn (SL: xa giá hơn một chút; TP: gần giá hơn một chút) trừ khi exact."""
        close = bc.SIDES[side]["close"]
        if exact or not f:
            px = trigger
        elif otype == "STOP_MARKET":
            px = bc.round_price(trigger, f, "up" if side == "SHORT" else "down")
        else:
            px = bc.round_price(trigger, f, "down" if side == "SHORT" else "up")
        q = bc.round_qty(qty, f, market=True) if f else qty
        for attempt in range(3):
            try:
                self.trader.algo_order(sym, close, otype, d2s(q), d2s(px), cid, self.b["working_type"])
                return True
            except (ApiError, NetworkUncertain) as e:
                log.warning("%s: đặt %s thất bại lần %d: %s", sym, otype, attempt + 1, e)
                if isinstance(e, ApiError) and e.code in (-2021, -4045, -1111, -4003):
                    return False   # sẽ khớp ngay / quá số lệnh / sai độ chính xác: thử lại cũng không được
                time.sleep(1 + attempt)
        return False

    def _emergency_close(self, t_or_sym, qty, why, side=None):
        """Đóng ngay vị thế không đặt được SL. Chỉ ghi "đã đóng" khi lệnh đóng thành công; nếu không, lệnh vẫn ở trạng
        thái mở để lượt đồng bộ sau thử đặt SL / đóng lại."""
        sym = t_or_sym["symbol"] if isinstance(t_or_sym, dict) else t_or_sym
        t = self.store.get_trade(t_or_sym["id"]) if isinstance(t_or_sym, dict) and t_or_sym.get("id") else None
        side = (t or (t_or_sym if isinstance(t_or_sym, dict) else {})).get("side") or side or "SHORT"
        f = self.filters.get(sym)
        q = bc.round_qty(qty, f, market=True) if f else qty
        try:
            self.trader.market_order(sym, bc.SIDES[side]["close"], d2s(q), f"bcl{int(time.time() * 1000)}",
                                     reduce_only=True)
        except (ApiError, NetworkUncertain) as e:
            self.say("loi", "dong_khan_cap", f"LỖI NGHIÊM TRỌNG {sym}: {why} VÀ KHÔNG ĐÓNG ĐƯỢC VỊ THẾ ({e}). "
                                             "Bot sẽ thử lại ở lượt sau – HÃY VÀO BINANCE KIỂM TRA / ĐÓNG TAY NGAY!",
                     sym, telegram=True)
            return False
        self.say("loi", "dong_khan_cap", f"LỖI {sym}: {why} → ĐÃ ĐÓNG VỊ THẾ NGAY để không để lệnh không có stop-loss.",
                 sym, telegram=True)
        if t:
            self._cancel_own(t)
            time.sleep(0.5)
            self._close_from_exchange(t, [], forced_reason="loi_dat_sl")   # ghi lãi lỗ thật (tính vào lỗ ngày)
            self.store.update_trade(t["id"], notes=why)
        return True

    def _close_trade_market(self, t, qty, reason, why=""):
        """Đóng một lệnh của phần mềm bằng lệnh thị trường reduce-only, huỷ SL/TP của nó, ghi lãi lỗ."""
        sym, side = t["symbol"], t["side"]
        f = self._filters(sym)
        q = bc.round_qty(qty, f, market=True) if f else Decimal(str(qty))
        self.trader.market_order(sym, bc.SIDES[side]["close"], d2s(q), f"bcx{t['id']}r{int(time.time() * 1000)}",
                                 reduce_only=True)
        self._cancel_own(t)
        if why:
            self.say("canh_bao", "dong_lenh", f"{sym}: {why} → đóng lệnh.", sym)
        time.sleep(0.5)
        self._close_from_exchange(t, [], forced_reason=reason)

    # ------------------------------------------------------------------ lập kế hoạch & vào lệnh
    def plan_trade(self, sym, side, equity, used_margin, risk_pct=None):
        """Tính kế hoạch (không đặt lệnh): giá, SL, TP1, TP2, khối lượng, trượt giá. Trả về (plan, lý do lỗi)."""
        f = self._filters(sym)
        if not f:
            return None, "coin không giao dịch được trên sàn đặt lệnh (" + self.mode + ")"
        if f.tick_size <= 0 or f.market_step_size <= 0:
            return None, "thiếu bộ lọc giá/khối lượng của cặp – không làm tròn được, bỏ qua để an toàn"
        v = self.venue()
        kl = [k for k in scoring.parse_klines(v.klines(sym, "1h", 100)) if k["T"] < time.time() * 1000]
        price = Decimal(str(v.mark_price(sym) if self.trader else float(kl[-1]["c"]) if kl else 0))
        if price <= 0:
            return None, "không lấy được giá"
        st, why = bc.compute_stop_take(price, kl, self.b, side)
        if not st:
            return None, why
        lev = int(self.b["don_bay"])
        size = bc.position_size(equity, price, Decimal(str(st["sl"])), lev, f, self.b, Decimal(str(used_margin)),
                                side=side, risk_pct=risk_pct)
        if not size.ok:
            return None, size.reason
        sl_dir, tp_dir = ("up", "down") if side == "SHORT" else ("down", "up")
        q1, q2 = bc.split_tp(size.qty, self.b.get("chot_loi_mot_phan_pct", 0), price, f)
        slip = spread = None
        try:
            slip, spread = bc.slippage_pct(v.depth(sym, 50), side, size.qty)
        except Exception as e:  # sổ lệnh chỉ để kiểm tra thêm, không chặn nếu lỗi đọc
            log.warning("%s: không đọc được sổ lệnh để ước tính trượt giá (%s)", sym, e)
        return {"symbol": sym, "side": side, "price": price, "qty": size.qty, "notional": size.notional,
                "margin": size.margin, "risk_usdt": size.risk_usdt, "leverage": lev, "notes": size.notes,
                "sl": bc.round_price(st["sl"], f, sl_dir), "tp": bc.round_price(st["tp"], f, tp_dir),
                "tp1": bc.round_price(st["tp1"], f, tp_dir), "tp1_qty": q1, "tp2_qty": q2, "sl_pct": st["sl_pct"],
                "method": st["method"], "atr": st["atr"], "slippage_pct": slip, "spread_pct": spread,
                "risk_pct": float(self.b["rui_ro_moi_lenh_pct"] if risk_pct is None else risk_pct)}, ""

    def plan_text(self, p):
        tp = (f"TP1 {d2s(p['tp1'])} ({self.b.get('tp1_r', 1)}R, chốt {d2s(p['tp1_qty'])}) · TP2 {d2s(p['tp'])} "
              f"({self.b['take_profit_r']}R)") if p["tp1_qty"] > 0 else f"TP {d2s(p['tp'])} ({self.b['take_profit_r']}R)"
        return (f"{p['side']} {p['symbol']}: {'bán' if p['side'] == 'SHORT' else 'mua'} {d2s(p['qty'])} "
                f"(~{float(p['notional']):.2f} USDT, ký quỹ {float(p['margin']):.2f}, {p['leverage']}x) giá ~{float(p['price']):.6g}; "
                f"SL {d2s(p['sl'])} ({p['sl_pct']:.2f}%, {p['method']}); {tp}; rủi ro ~{float(p['risk_usdt']):.2f} USDT"
                + (f"; trượt giá ước tính {p['slippage_pct']:.2f}%" if p.get("slippage_pct") is not None else "")
                + (f" [{'; '.join(p['notes'])}]" if p["notes"] else ""))

    def market_checks(self, p):
        """Chặn vào lệnh khi thị trường quá mỏng: trượt giá / chênh giá vượt ngưỡng."""
        mx_slip, mx_spr = float(self.b.get("truot_gia_toi_da_pct") or 0), float(self.b.get("chenh_gia_toi_da_pct") or 0)
        if mx_spr and p.get("spread_pct") is not None and p["spread_pct"] > mx_spr:
            return False, f"chênh giá mua/bán {p['spread_pct']:.2f}% > tối đa {mx_spr}%"
        if mx_slip and p.get("slippage_pct") is not None and p["slippage_pct"] > mx_slip:
            return False, f"trượt giá ước tính {p['slippage_pct']:.2f}% > tối đa {mx_slip}% (sổ lệnh mỏng)"
        return True, ""

    def execute(self, p, source="bot", signal_id=None):
        """Đặt lệnh theo kế hoạch p, kèm SL (bắt buộc), TP1/TP2. Trả về (ok, thông báo, trade_id)."""
        sym, side = p["symbol"], p["side"]
        f = self._filters(sym)
        plan = self.plan_text(p)
        common = dict(mode=self.mode, symbol=sym, side=side, leverage=p["leverage"], signal_id=signal_id, notes=plan,
                      source=source, atr=p["atr"], tp1=float(p["tp1"]) if p["tp1_qty"] > 0 else None,
                      tp1_qty=float(p["tp1_qty"]) if p["tp1_qty"] > 0 else None)
        if not self.trader:  # ------------------------------------------- dry_run
            tid = self.store.open_trade(entry_price=float(p["price"]), qty=float(p["qty"]), qty_init=float(p["qty"]),
                                        sl=float(p["sl"]), tp=float(p["tp"]), margin=float(p["margin"]),
                                        risk_usdt=float(p["risk_usdt"]), best_price=float(p["price"]), **common)
            self.say("info", "vao_lenh", f"[MÔ PHỎNG – {'LỆNH TAY' if source == 'tay' else 'BOT'}] " + plan, sym, telegram=True)
            return True, plan, tid
        # ------------------------------------------------------------------ testnet / live
        open_side = bc.SIDES[side]["open"]
        self.trader.set_margin_type(sym, self.b["kieu_ky_quy"])
        self.trader.set_leverage(sym, p["leverage"])
        cid = f"b{'t' if source == 'tay' else 'b'}{self.mode[0]}{int(time.time() * 1000)}"
        sl_px = p["sl"]
        # Ghi lệnh "chờ" TRƯỚC khi gửi: nếu mất kết nối / tắt máy giữa chừng, lượt đồng bộ sau vẫn nhận ra vị thế
        # này là của phần mềm và đặt SL cho nó (không bị coi là "vị thế ngoài" và bỏ mặc).
        tid = self.store.open_trade(status="cho", entry_price=float(p["price"]), qty=float(p["qty"]),
                                    qty_init=float(p["qty"]), sl=float(sl_px), tp=float(p["tp"]), margin=float(p["margin"]),
                                    risk_usdt=float(p["risk_usdt"]), client_order_id=cid, best_price=float(p["price"]),
                                    **common)
        uncertain = None
        try:
            res = self.trader.market_order(sym, open_side, d2s(p["qty"]), cid)
        except (NetworkUncertain, ApiError) as e:
            # kể cả lỗi "từ chối" (vd -4116 trùng mã lệnh khi gửi lại) vẫn có thể lệnh đầu đã khớp -> luôn hỏi lại vị thế
            res, uncertain = {}, e
        filled = Decimal(str(res.get("executedQty", "0") or "0"))
        avg = Decimal(str(res.get("avgPrice", "0") or "0"))
        if filled <= 0:
            # không chắc lệnh đã khớp chưa: hỏi lại vị thế thật; nếu lệnh còn treo thì huỷ rồi hỏi lại lần nữa
            time.sleep(1)
            filled, avg = self._position_fill(sym, side)
            if filled <= 0:
                try:
                    self.trader.cancel_order(sym, cid)
                except (ApiError, NetworkUncertain) as e:
                    log.warning("%s: không huỷ được lệnh vào %s: %s", sym, cid, e)
                filled, avg = self._position_fill(sym, side)
            if filled <= 0:
                self.store.update_trade(tid, status="huy", closed_ms=int(time.time() * 1000),
                                        notes=f"lệnh vào không khớp ({res.get('status') or uncertain})")
                self.say("canh_bao", "vao_lenh", f"{sym}: lệnh vào không khớp ({res.get('status') or uncertain}).", sym)
                if uncertain:
                    raise uncertain
                return False, "lệnh không khớp", None
        if avg <= 0:
            avg = p["price"]
        self.store.update_trade(tid, status="mo", entry_price=float(avg), qty=float(filled), qty_init=float(filled),
                                tp=None, margin=float(filled * avg / p["leverage"]),
                                risk_usdt=float(filled * abs(sl_px - avg)), best_price=float(avg))
        if (sl_px - avg) * bc.SIDES[side]["sign"] >= 0:  # trượt giá vượt cả mức SL
            self._emergency_close({"id": tid, "symbol": sym, "side": side}, filled,
                                  f"giá khớp {avg} đã vượt mức stop-loss {sl_px}")
            return False, "trượt giá vượt stop-loss", tid
        # SL/TP tính lại theo giá khớp thật (giữ đúng R)
        risk = abs(sl_px - avg)
        sg = Decimal(bc.SIDES[side]["sign"])
        tp_dir = "down" if side == "SHORT" else "up"
        tp_px = bc.round_price(avg + sg * Decimal(str(self.b["take_profit_r"])) * risk, f, tp_dir)
        tp1_px = bc.round_price(avg + sg * Decimal(str(self.b.get("tp1_r", 1.0))) * risk, f, tp_dir)
        q1, q2 = bc.split_tp(filled, self.b.get("chot_loi_mot_phan_pct", 0), avg, f)
        sl_cid, tp1_cid, tp_cid = f"bsl{tid}v1", f"bt1{tid}", f"btp{tid}"
        if not self._place_protect(sym, side, "STOP_MARKET", filled, sl_px, f, sl_cid, exact=True):
            done = self._emergency_close({"id": tid, "symbol": sym, "side": side}, filled, "Đặt stop-loss thất bại")
            return False, ("đặt stop-loss thất bại – đã đóng vị thế" if done else
                           "đặt stop-loss thất bại và CHƯA đóng được vị thế – bot sẽ thử lại, hãy kiểm tra trên Binance"), tid
        tp1_ok = q1 > 0 and self._place_protect(sym, side, "TAKE_PROFIT_MARKET", q1, tp1_px, f, tp1_cid, exact=True)
        tp_ok = self._place_protect(sym, side, "TAKE_PROFIT_MARKET", q2 if q1 > 0 else filled, tp_px, f, tp_cid, exact=True)
        self.store.update_trade(tid, tp=float(tp_px), sl_client_id=sl_cid, sl_version=1,
                                tp1=float(tp1_px) if q1 > 0 else None, tp1_qty=float(q1) if q1 > 0 else None,
                                tp1_client_id=tp1_cid if tp1_ok else None, tp_client_id=tp_cid if tp_ok else None)
        msg = (f"ĐÃ VÀO LỆNH {side} {sym} ({'lệnh tay trên ứng dụng' if source == 'tay' else 'bot'}): {d2s(filled)} @ {avg}"
               f" | SL {d2s(sl_px)}" + (f" | TP1 {d2s(tp1_px)} ({d2s(q1)})" if q1 > 0 else "") + f" | TP2 {d2s(tp_px)}"
               + ("" if tp_ok and (tp1_ok or q1 == 0) else " (CHƯA đặt đủ TP – sẽ thử lại)") + f" | {self.mode}")
        self.say("info", "vao_lenh", msg, sym, telegram=True)
        return True, msg, tid

    def _position_fill(self, sym, side):
        """Khối lượng và giá vào của vị thế đang có ở sym theo đúng chiều (0 nếu không có)."""
        try:
            pos = {x["symbol"]: x for x in self.trader.positions()}.get(sym)
        except (ApiError, NetworkUncertain) as e:
            log.warning("%s: chưa đọc được vị thế (%s)", sym, e)
            return Decimal("0"), Decimal("0")
        if not pos:
            return Decimal("0"), Decimal("0")
        amt = Decimal(pos["positionAmt"])
        if (amt > 0) != (side == "LONG"):
            return Decimal("0"), Decimal("0")
        return abs(amt), Decimal(str(pos.get("entryPrice") or "0"))

    def try_enter(self, row, snap, equity, side="SHORT"):
        """Bot tự vào lệnh theo một dòng kết quả quét (đã qua entry_check)."""
        with TRADE_LOCK:
            # đồng bộ lại ngay trước khi vào: trong lúc bot quét, bạn có thể vừa vào lệnh tay trên ứng dụng
            snap = self.reconcile()
            if row["symbol"] in snap["open_symbols"]:
                return False, "đã có vị thế ở coin này"
            ok, why = self._guard(snap, equity)
            if not ok:
                return False, why
            p, why = self.plan_trade(row["symbol"], side, equity, snap["used_margin"])
            if not p:
                return False, why
            ok, why = self.market_checks(p)
            if not ok:
                return False, why
            sid = self.store.add_signal(self.mode, row, "vao", self.plan_text(p),
                                        {"side": side, "sl": float(p["sl"]), "tp": float(p["tp"])})
            ok, msg, _ = self.execute(p, "bot", sid)
            return ok, msg

    # ------------------------------------------------------------------ giao dịch trên ứng dụng (lệnh tay)
    def _guard(self, snap, equity):
        """Giới hạn rủi ro áp dụng cho CẢ lệnh tay trên ứng dụng: lỗ tối đa ngày, số vị thế, tổng ký quỹ."""
        day_pnl = self.store.realized_since(self.mode, local_midnight_ms()) + snap["unrealized"]
        halted = self.store.get_state(f"halt_{self.mode}")
        ok, why, _ = bc.limits_check(self.b, equity, snap["n_open"], snap["used_margin"], day_pnl, halted, time.time())
        return ok, why

    def preview(self, sym, side, risk_pct=None):
        """Xem trước lệnh tay: không đặt lệnh. Trả về dict cho giao diện (ok, plan, cảnh báo)."""
        side = side.upper()
        if side not in bc.SIDES:
            raise Refused("Chiều lệnh không hợp lệ")
        rp = self._risk_pct(risk_pct)
        with TRADE_LOCK:
            snap = self.reconcile()
            equity = self.equity()
            p, why = self.plan_trade(sym, side, equity, snap["used_margin"], rp)
        if not p:
            return {"ok": False, "msg": why}
        warn = []
        ok, w = self._guard(snap, equity)
        if not ok:
            warn.append("Bị chặn: " + w)
        if sym in snap["open_symbols"]:
            warn.append("Bị chặn: đã có vị thế ở coin này")
        ok2, w2 = self.market_checks(p)
        if not ok2:
            warn.append("Bị chặn: " + w2)
        blocked = any(x.startswith("Bị chặn") for x in warn)
        return {"ok": True, "can_open": not blocked, "warnings": warn, "text": self.plan_text(p), "mode": self.mode,
                "plan": {k: (float(v) if isinstance(v, Decimal) else v) for k, v in p.items() if k != "notes"},
                "equity": equity}

    def _risk_pct(self, risk_pct):
        mx = float(self.b.get("rui_ro_lenh_tay_toi_da_pct") or self.b["rui_ro_moi_lenh_pct"])
        rp = float(self.b["rui_ro_moi_lenh_pct"]) if risk_pct in (None, "") else float(risk_pct)
        if not 0 < rp <= mx:
            raise Refused(f"Rủi ro mỗi lệnh phải trong khoảng (0; {mx}]% vốn (đặt ở bot.rui_ro_lenh_tay_toi_da_pct)")
        return rp

    def manual_enter(self, sym, side, risk_pct=None):
        """Vào lệnh tay từ ứng dụng: cùng quy trình bảo vệ như bot (SL bắt buộc, TP1/TP2, giới hạn rủi ro)."""
        side = side.upper()
        if side not in bc.SIDES:
            raise Refused("Chiều lệnh không hợp lệ")
        rp = self._risk_pct(risk_pct)
        with TRADE_LOCK:
            snap = self.reconcile()
            if sym in snap["open_symbols"]:
                raise Refused("Đã có vị thế ở coin này – đóng vị thế cũ trước")
            equity = self.equity()
            ok, why = self._guard(snap, equity)
            if not ok:
                raise Refused(why)
            p, why = self.plan_trade(sym, side, equity, snap["used_margin"], rp)
            if not p:
                raise Refused(why)
            ok, why = self.market_checks(p)
            if not ok:
                raise Refused(why)
            sid = self.store.add_signal(self.mode, {"symbol": sym, "price": float(p["price"])}, "vao_tay",
                                        self.plan_text(p), {"side": side, "risk_pct": rp})
            ok, msg, tid = self.execute(p, "tay", sid)
            if not ok:
                raise Refused(msg)
            return {"ok": True, "msg": msg, "trade_id": tid}

    def close_trade(self, trade_id):
        """Đóng một lệnh của phần mềm (bot hoặc lệnh tay) theo giá thị trường."""
        with TRADE_LOCK:
            t = self.store.get_trade(int(trade_id))
            if not t or t["mode"] != self.mode or t["status"] != "mo":
                raise Refused("Không tìm thấy lệnh đang mở này")
            if not self.trader:
                kl = self.scan_client.klines(t["symbol"], "1m", 1)
                px = float(kl[-1][4])
                left = self.store.get_state(f"paper_left_{t['id']}", t["qty"])
                realized = self.store.get_state(f"paper_real_{t['id']}", 0.0) + bc.pnl(t["side"], t["entry_price"], px, left)
                vol = self.store.get_state(f"paper_vol_{t['id']}", t["entry_price"] * t["qty"]) + px * left
                fees = vol * float(self.b["phi_taker_pct"]) / 100
                self.store.update_trade(t["id"], status="dong", closed_ms=int(time.time() * 1000), exit_reason="dong_tren_app",
                                        exit_price=px, pnl_gross=realized, fees=fees, funding=0.0, pnl_net=realized - fees)
                self.say("info", "dong_lenh", f"[MÔ PHỎNG] ĐÃ ĐÓNG TRÊN ỨNG DỤNG {t['side']} {t['symbol']} tại {px:.6g}: "
                                              f"lãi/lỗ ròng {realized - fees:+.2f} USDT", t["symbol"], telegram=True)
                return {"ok": True}
            pos = {p["symbol"]: p for p in self.trader.positions()}.get(t["symbol"])
            if not pos:
                self._cancel_own(t)
                self._close_from_exchange(t, [])
                return {"ok": True, "msg": "Vị thế đã đóng trên sàn"}
            self._close_trade_market(t, abs(Decimal(pos["positionAmt"])), "dong_tren_app")
            return {"ok": True}

    def breakeven(self, trade_id):
        """Dời SL về giá hòa vốn ngay (khi giá đã đi đủ xa theo chiều có lợi)."""
        with TRADE_LOCK:
            t = self.store.get_trade(int(trade_id))
            if not t or t["mode"] != self.mode or t["status"] != "mo":
                raise Refused("Không tìm thấy lệnh đang mở này")
            be = bc.breakeven_price(t["side"], t["entry_price"], self.b.get("phi_taker_pct", 0.05))
            v = self.venue()
            mark = v.mark_price(t["symbol"]) if self.trader else float(self.scan_client.klines(t["symbol"], "1m", 1)[-1][4])
            if not bc.better(t["side"], be, float(t["sl"])):
                raise Refused("SL hiện tại đã tốt hơn mức hòa vốn")
            if (mark - be) * bc.SIDES[t["side"]]["sign"] <= 0:
                raise Refused(f"Giá hiện tại {mark:.6g} chưa vượt mức hòa vốn {be:.6g} – dời SL lúc này sẽ khớp ngay")
            if self.trader:
                pos = {p["symbol"]: p for p in self.trader.positions()}.get(t["symbol"])
                if not pos:
                    raise Refused("Vị thế đã đóng trên sàn")
                qty = abs(Decimal(pos["positionAmt"]))
            else:
                qty = Decimal(str(self.store.get_state(f"paper_left_{t['id']}", t["qty"])))
            if not self._replace_sl(t, be, qty, "dời SL về hòa vốn (lệnh trên ứng dụng)"):
                raise Refused("Không dời được SL – giữ SL cũ")
            return {"ok": True}

    def close_external(self, sym):
        """Đóng một vị thế mở BÊN NGOÀI phần mềm (theo yêu cầu rõ ràng của người dùng trên ứng dụng)."""
        if not self.trader:
            raise Refused("Chế độ mô phỏng không có vị thế ngoài")
        with TRADE_LOCK:
            if any(t["symbol"] == sym for t in self.store.open_trades(self.mode)):
                raise Refused("Vị thế này do phần mềm quản lý – dùng nút Đóng của lệnh đó")
            pos = {p["symbol"]: p for p in self.trader.positions()}.get(sym)
            if not pos:
                raise Refused("Không còn vị thế ở coin này")
            amt = Decimal(pos["positionAmt"])
            self.trader.market_order(sym, "BUY" if amt < 0 else "SELL", d2s(abs(amt)), f"bxe{int(time.time() * 1000)}",
                                     reduce_only=True)
            self.say("canh_bao", "dong_lenh", f"ĐÃ ĐÓNG vị thế ngoài {sym} ({d2s(amt)}) theo yêu cầu trên ứng dụng.", sym,
                     telegram=True)
            return {"ok": True}

    def account_view(self):
        """Tài khoản + vị thế cho giao diện (gồm cả vị thế ngoài phần mềm)."""
        with TRADE_LOCK:
            snap = self.reconcile()
            trades = {t["symbol"]: t for t in self.store.open_trades(self.mode)}
            if self.trader:
                a = self.trader.account()
                acc = {"wallet": float(a.get("totalWalletBalance", 0)), "margin_balance": float(a.get("totalMarginBalance", 0)),
                       "available": float(a.get("availableBalance", a.get("maxWithdrawAmount", 0)) or 0),
                       "unrealized": float(a.get("totalUnrealizedProfit", snap["unrealized"]) or 0)}
            else:
                eq = self.equity()
                acc = {"wallet": eq, "margin_balance": eq + snap["unrealized"], "available": eq - snap["used_margin"],
                       "unrealized": snap["unrealized"]}
        rows = []
        for sym, p in sorted(snap.get("positions", {}).items()):
            amt = float(p["positionAmt"])
            t = trades.get(sym)
            mark, entry = float(p.get("markPrice") or 0), float(p.get("entryPrice") or 0)
            margin = float(p.get("positionInitialMargin") or p.get("initialMargin") or 0)
            pnl_ = float(p.get("unRealizedProfit") or 0)
            rows.append({"symbol": sym, "side": "LONG" if amt > 0 else "SHORT", "qty": abs(amt), "entry": entry, "mark": mark,
                         "pnl": pnl_, "roe": pnl_ / margin * 100 if margin else None,
                         "liq": float(p["liquidationPrice"]) if p.get("liquidationPrice") not in (None, "", "0") else None,
                         "managed": bool(t), "trade_id": t["id"] if t else None, "source": t.get("source") if t else "ngoai",
                         "sl": t["sl"] if t else None, "tp1": t.get("tp1") if t else None, "tp": t["tp"] if t else None,
                         "tp1_done": bool(t.get("tp1_done")) if t else False, "opened_ms": t["opened_ms"] if t else None,
                         # lãi/lỗ hiện tại tính theo R (1R = mức rủi ro ban đầu của lệnh)
                         "r_now": bc.pnl(t["side"], t["entry_price"], mark, 1) / (t["risk_usdt"] / (t.get("qty_init") or t["qty"]))
                         if t and t.get("risk_usdt") and t.get("qty") else None})
        day = self.store.realized_since(self.mode, local_midnight_ms())
        return {"mode": self.mode, "account": acc, "positions": rows, "day_realized": day,
                "halted_until": self.store.get_state(f"halt_{self.mode}")}

    # ------------------------------------------------------------------ một lượt của bot
    def cycle(self, do_scan=True):
        snap = self.reconcile()
        if not do_scan or not self.b.get("tu_vao_lenh", True):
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
        streak = bc.losing_streak([t["pnl_net"] for t in self.store.closed_trades(self.mode, local_midnight_ms())
                                   if (t.get("source") or "bot") == "bot"])
        ok, why, halt_now = bc.limits_check(self.b, equity, snap["n_open"], snap["used_margin"], day_pnl, halted,
                                            time.time(), streak)
        if halt_now:
            self.store.set_state(f"halt_{self.mode}", next_midnight_s())
            self.say("canh_bao", "tu_dung", f"BOT TỰ DỪNG VÀO LỆNH đến hết hôm nay: {why}", telegram=True)
            return snap
        if not ok:
            log.info("Không mở lệnh mới: %s", why)
            return snap
        sides = sides_of(self.b)
        lists = [bc.SIDES[s]["list"] for s in sides]
        scan_store = Store(sc.resolve(self.cfg["database"]["path"]))
        try:
            results, _, ctx = sc.scan_once(self.scan_client, self.cfg, scan_store, lists)
        finally:
            scan_store.conn.close()
        ctx = ctx or {}
        cands = sorted(((r, s) for s in sides for r in results.get(bc.SIDES[s]["list"], [])), key=lambda x: -x[0]["score"])
        cooldown = {}
        for r, _ in cands:
            last = self.store.last_stop_loss_ms(self.mode, r["symbol"])
            if last:
                cooldown[r["symbol"]] = last / 1000 + float(self.b["cam_vao_lai_sau_sl_gio"]) * 3600
        state = {"open_symbols": snap["open_symbols"], "cooldown": cooldown, "now": time.time(),
                 "btc_regime": ctx.get("btc_regime"), "btc_strong": ctx.get("btc_strong")}
        for r, side in cands:
            if r["score"] < self.b["nguong_diem"]:
                continue
            ok, why = bc.entry_check(r, self.b, state, side)
            if not ok:
                self.store.add_signal(self.mode, r, "bo_qua", f"{side}: {why}")
                log.info("Bỏ qua %s %s: %s", side, r["symbol"], why)
                continue
            ok, why, _ = bc.limits_check(self.b, equity, snap["n_open"], snap["used_margin"], day_pnl, None, time.time())
            if not ok:
                self.store.add_signal(self.mode, r, "bo_qua", why)
                break
            try:
                entered, msg = self.try_enter(r, snap, equity, side)
            except NetworkUncertain as e:   # mạng chập chờn: dừng vào lệnh ở lượt này, lượt sau đồng bộ lại
                self.say("loi", "vao_lenh", f"LỖI MẠNG khi vào lệnh {side} {r['symbol']}: {e} – dừng vào lệnh ở lượt này.",
                         r["symbol"], telegram=True)
                break
            except (ApiError, BinanceError) as e:
                self.say("loi", "vao_lenh", f"LỖI khi vào lệnh {side} {r['symbol']}: {e}", r["symbol"], telegram=True)
                continue
            if entered:
                snap = self.reconcile()  # cập nhật số vị thế / ký quỹ
                state["open_symbols"] = snap["open_symbols"] | {r["symbol"]}
            else:
                self.store.add_signal(self.mode, r, "bo_qua", f"{side}: {msg}")
                log.info("Bỏ qua %s %s: %s", side, r["symbol"], msg)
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
        """scope='bot': chỉ đóng vị thế/lệnh do phần mềm mở (mặc định). scope='all': đóng MỌI vị thế, kể cả lệnh ngoài."""
        with TRADE_LOCK:
            if not self.trader:
                for t in self.store.open_trades(self.mode):
                    self.close_trade(t["id"])
                self.say("canh_bao", "dong_tat_ca", "[MÔ PHỎNG] Đã đóng mọi lệnh giấy.", telegram=True)
                return
            self.trader.sync_time()
            info = self.trader.exchange_info()
            self.filters = {s["symbol"]: bc.parse_filters(s) for s in info["symbols"]}
            self.ready = True
            positions = self.trader.positions()
            mine = {t["symbol"]: t for t in self.store.open_trades(self.mode)}
            if scope == "bot":
                todo = []
                for p in positions:
                    t = mine.get(p["symbol"])
                    amt = Decimal(p["positionAmt"])
                    if t and (amt > 0) == (t["side"] == "LONG"):
                        q = min(abs(amt), Decimal(str(t["qty_init"] or t["qty"])))
                        todo.append(dict(p, positionAmt=str(q if amt > 0 else -q)))
                positions = todo
            # ĐÓNG VỊ THẾ TRƯỚC, huỷ SL/TP SAU: vị thế nào đóng thất bại vẫn giữ nguyên SL/TP trên sàn
            closed, failed = [], []
            for p in positions:
                amt = Decimal(p["positionAmt"])
                side = "BUY" if amt < 0 else "SELL"
                try:
                    self.trader.market_order(p["symbol"], side, d2s(abs(amt)), f"bca{int(time.time() * 1000)}",
                                             reduce_only=True)
                    closed.append(p["symbol"])
                except (ApiError, NetworkUncertain) as e:
                    failed.append(p["symbol"])
                    self.say("loi", "dong_tat_ca", f"KHÔNG ĐÓNG ĐƯỢC {p['symbol']}: {e} – SL/TP của nó được giữ nguyên. "
                                                   "HÃY ĐÓNG TAY TRÊN BINANCE!", p["symbol"], telegram=True)
            time.sleep(1.5)
            still = {p["symbol"] for p in self.trader.positions()}
            if scope == "bot":
                for t in mine.values():
                    if t["symbol"] not in still:
                        self._cancel_own(t)
                n_sym = len(mine)
            else:
                symbols = {p["symbol"] for p in positions}
                symbols |= {o["symbol"] for o in self.trader.open_orders()}
                symbols |= {o["symbol"] for o in self.trader.open_algo_orders()}
                for sym in sorted(symbols - still):
                    self.trader.cancel_all(sym)
                n_sym = len(symbols - still)
            for t in self.store.open_trades(self.mode):
                if t["symbol"] not in still:
                    self._close_from_exchange(t, [], forced_reason="dong_tat_ca")
            what = "lệnh của phần mềm" if scope == "bot" else "MỌI vị thế (kể cả lệnh ngoài)"
            self.say("canh_bao", "dong_tat_ca", f"ĐÃ ĐÓNG {what} ({self.mode}): {len(closed)} vị thế, huỷ lệnh chờ ở "
                                                f"{n_sym} cặp" + (f"; KHÔNG đóng được: {', '.join(failed)}" if failed else "")
                                                + ".", telegram=True)


# ====================================================================== báo cáo
def report_stats(store, mode=None):
    rows = store.closed_trades(mode)
    out = {"so_lenh": len(rows)}
    if not rows:
        return out
    pnls = [r["pnl_net"] or 0.0 for r in rows]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p <= 0]
    rs = [(r["pnl_net"] or 0) / r["risk_usdt"] for r in rows if r.get("risk_usdt")]
    out.update(
        thang=len(wins), thua=len(losses), ty_le_thang=len(wins) / len(rows) * 100,
        lai_lo_rong=sum(pnls), phi=sum(r["fees"] or 0 for r in rows), funding=sum(r["funding"] or 0 for r in rows),
        tb_thang=sum(wins) / len(wins) if wins else 0.0, tb_thua=sum(losses) / len(losses) if losses else 0.0,
        profit_factor=(sum(wins) / -sum(losses)) if losses and sum(losses) < 0 else None,
        tb_r=sum(rs) / len(rs) if rs else None,
        sut_giam_lon_nhat=bc.max_drawdown(pnls),
        theo_chieu={s: sum(1 for r in rows if r["side"] == s) for s in ("SHORT", "LONG")},
        theo_nguon={s: sum(1 for r in rows if (r.get("source") or "bot") == s) for s in ("bot", "tay")},
        theo_ly_do={k: sum(1 for r in rows if r["exit_reason"] == k) for k in {r["exit_reason"] for r in rows}})
    return out


def print_report(store):
    from rich.table import Table
    t = Table(title="Báo cáo giao dịch (bot + lệnh tay trên ứng dụng)", show_lines=False)
    for h in ["Chế độ", "Số lệnh", "Thắng/Thua", "Tỷ lệ thắng", "Lãi lỗ ròng", "TB R", "Phí", "Funding", "TB thắng",
              "TB thua", "Profit factor", "Sụt giảm lớn nhất", "Đang mở"]:
        t.add_column(h, justify="right")
    for mode in MODES:
        s = report_stats(store, mode)
        n_open = len(store.open_trades(mode))
        if not s["so_lenh"] and not n_open:
            continue
        if not s["so_lenh"]:
            t.add_row(mode, "0", "-", "-", "-", "-", "-", "-", "-", "-", "-", "-", str(n_open))
            continue
        pf = "-" if s["profit_factor"] is None else f"{s['profit_factor']:.2f}"
        t.add_row(mode, str(s["so_lenh"]), f"{s['thang']}/{s['thua']}", f"{s['ty_le_thang']:.0f}%",
                  f"{s['lai_lo_rong']:+.2f}", "-" if s["tb_r"] is None else f"{s['tb_r']:+.2f}R", f"{s['phi']:.2f}",
                  f"{s['funding']:+.2f}", f"{s['tb_thang']:+.2f}", f"{s['tb_thua']:+.2f}", pf,
                  f"{s['sut_giam_lon_nhat']:.2f}", str(n_open))
    console.print(t)
    console.print("Đơn vị: USDT. Lãi lỗ ròng đã trừ phí và cộng/trừ funding. TB R = lãi lỗ ròng trung bình tính theo "
                  "mức rủi ro ban đầu của từng lệnh. Lệnh dry_run là mô phỏng (phí ước tính, không có funding).",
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
            raise Refused(f"Thiếu khoá API cho chế độ {mode}: bấm nút \"Khoá API\" trên ứng dụng (hoặc điền {names} "
                          f"vào file .env). Hiện tại: key {mask(key)}, secret {mask(secret)}.")
        b = cfg["bot"]
        trader = FuturesTrader(b["testnet_base_url"] if mode == "testnet" else b["live_base_url"], key, secret,
                               recv_window=b["recv_window_ms"],
                               account_base_url=b.get("account_base_url", "https://api.binance.com"))
    scan_client = sc.make_client(cfg)
    return Bot(cfg, mode, store, trader, tg, scan_client)


def main(argv=None):
    sc.setup_console()
    ap = argparse.ArgumentParser(description="Bot tự đặt lệnh SHORT/LONG theo kết quả quét Binance Futures")
    ap.add_argument("lenh", nargs="?", default="chay", choices=["chay", "dong-tat-ca", "bao-cao", "dong-bo", "kiem-tra"])
    ap.add_argument("--che-do", choices=list(MODES), help="ghi đè chế độ (chỉ dry_run/testnet)")
    ap.add_argument("--xac-nhan-tien-that", action="store_true", help="bắt buộc khi chạy chế độ live")
    ap.add_argument("--mot-lan", action="store_true", help="chạy 1 lượt rồi thoát")
    ap.add_argument("--ca-lenh-tay", action="store_true",
                    help="(dong-tat-ca) đóng MỌI vị thế, kể cả lệnh bạn tự mở ngoài phần mềm; mặc định chỉ đóng lệnh của phần mềm")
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
                console.print(f"  #{t['id']} {t['symbol']} {t['side']} {t['qty']} @ {t['entry_price']} SL {t['sl']} "
                              f"TP1 {t.get('tp1')} TP2 {t['tp']}{' (đã chốt TP1)' if t.get('tp1_done') else ''}",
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
