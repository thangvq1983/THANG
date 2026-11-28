# -*- coding: utf-8 -*-
"""Test bot nâng cao: LONG, chia TP1/TP2, dời SL hòa vốn, SL bám giá, đóng khi giữ quá lâu, trượt giá,
lệnh tay trên ứng dụng (xem trước / vào lệnh / đóng / hòa vốn), mô phỏng dry_run nhiều bước. Sàn giả lập, không cần mạng."""
import logging
import os
import shutil
import sys
import tempfile
import time
import unittest
from decimal import Decimal as D
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bot  # noqa: E402
import bot_core as bc  # noqa: E402
import mock_exchange as mx  # noqa: E402
import scanner as sc  # noqa: E402
from bot_store import BotStore  # noqa: E402

logging.getLogger("scanner").setLevel(logging.CRITICAL)
CFG = sc.load_config(os.path.join(ROOT, "config_default.yaml"))["bot"]
SYMS = ["AUSDT", "BUSDT", "CUSDT"]


def candles(n=60, base=100.0, rng=2.0):
    return [{"o": base, "h": base + rng / 2, "l": base - rng / 2, "c": base + (rng / 4 if i % 2 else -rng / 4),
             "v": 1, "T": i} for i in range(n)]


def filters(tick="0.01", step="0.001", min_qty="0.001", min_notional="5"):
    return bc.parse_filters({"symbol": "X", "filters": [
        {"filterType": "PRICE_FILTER", "tickSize": tick}, {"filterType": "LOT_SIZE", "stepSize": step, "minQty": min_qty},
        {"filterType": "MARKET_LOT_SIZE", "stepSize": step, "minQty": min_qty, "maxQty": "100000"},
        {"filterType": "MIN_NOTIONAL", "notional": min_notional}]})


# ====================================================================== hàm thuần
class LongMath(unittest.TestCase):
    def test_long_stop_take(self):
        st, why = bc.compute_stop_take(100, candles(), dict(CFG, stop_loss_kieu="atr"), "LONG")
        self.assertIsNotNone(st, why)
        self.assertLess(st["sl"], 100)
        self.assertAlmostEqual(st["tp"], 100 + CFG["take_profit_r"] * (100 - st["sl"]), places=9)
        self.assertAlmostEqual(st["tp1"], 100 + CFG["tp1_r"] * (100 - st["sl"]), places=9)

    def test_long_swing_low(self):
        kl = candles(rng=1.0)
        kl[-5]["l"] = 97.0
        st, _ = bc.compute_stop_take(100, kl, dict(CFG, stop_loss_kieu="dinh_gan_nhat"), "LONG")
        self.assertLess(st["sl"], 97.0)

    def test_long_size(self):
        r = bc.position_size(1000, D("100"), D("96"), 3, filters(), CFG, side="LONG")
        self.assertTrue(r.ok, r.reason)
        self.assertEqual(r.qty, D("1.250"))
        self.assertFalse(bc.position_size(1000, D("100"), D("101"), 3, filters(), CFG, side="LONG").ok)

    def test_custom_risk(self):
        r = bc.position_size(1000, D("100"), D("104"), 3, filters(), CFG, risk_pct=1.0)
        self.assertEqual(r.risk_usdt, D("10.000"))

    def test_split_tp(self):
        q1, q2 = bc.split_tp(D("1.25"), 50, D("100"), filters())
        self.assertEqual((q1, q2), (D("0.625"), D("0.625")))
        self.assertEqual(bc.split_tp(D("0.08"), 50, D("100"), filters()), (D("0"), D("0.08")))   # quá nhỏ: không chia
        self.assertEqual(bc.split_tp(D("1"), 0, D("100"), filters()), (D("0"), D("1")))

    def test_slippage(self):
        book = {"bids": [["99.9", "1"], ["99.8", "1"], ["99.0", "10"]], "asks": [["100.1", "1"], ["100.5", "10"]]}
        slip, spread = bc.slippage_pct(book, "LONG", 2)
        self.assertAlmostEqual(spread, 0.2, places=6)
        self.assertAlmostEqual(slip, (100.3 - 100) / 100 * 100, places=6)
        self.assertEqual(bc.slippage_pct(book, "SHORT", 50)[0], None)                  # sổ lệnh không đủ sâu

    def test_pnl_sign(self):
        self.assertEqual(bc.pnl("SHORT", 100, 90, 2), 20)
        self.assertEqual(bc.pnl("LONG", 100, 90, 2), -20)


class Management(unittest.TestCase):
    def trade(self, **kw):
        t = {"side": "SHORT", "entry_price": 100.0, "sl": 104.0, "tp1_done": 0, "best_price": 100.0,
             "opened_ms": time.time() * 1000}
        t.update(kw)
        return t

    def test_nothing_before_tp1(self):
        self.assertEqual(bc.manage(self.trade(), 99, 1.0, CFG, time.time()), [])

    def test_breakeven_after_tp1(self):
        acts = bc.manage(self.trade(tp1_done=1, best_price=96), 96.5, 1.0, dict(CFG, trailing=False), time.time())
        self.assertEqual(acts[0][0], "sl")
        self.assertAlmostEqual(acts[0][1], bc.breakeven_price("SHORT", 100, CFG["phi_taker_pct"]))
        self.assertLess(acts[0][1], 100)                                       # hòa vốn đã tính phí

    def test_trailing_follows_best(self):
        acts = bc.manage(self.trade(tp1_done=1, best_price=90, sl=99.9), 90.5, 1.0, CFG, time.time())
        self.assertAlmostEqual(acts[0][1], 90 + CFG["trailing_atr"] * 1.0)

    def test_trailing_long(self):
        acts = bc.manage(self.trade(side="LONG", sl=100.1, tp1_done=1, best_price=110), 109, 1.0, CFG, time.time())
        self.assertAlmostEqual(acts[0][1], 110 - CFG["trailing_atr"])

    def test_never_beyond_price(self):
        # giá đã quay lại trên mức hòa vốn: không dời SL (sẽ khớp ngay)
        self.assertEqual(bc.manage(self.trade(tp1_done=1, best_price=97), 100.5, 1.0, CFG, time.time()), [])

    def test_time_exit(self):
        t = self.trade(opened_ms=(time.time() - 25 * 3600) * 1000)
        self.assertEqual(bc.manage(t, 101, 1.0, CFG, time.time())[0][0], "close")
        self.assertEqual(bc.manage(dict(t, tp1_done=1), 101, 1.0, dict(CFG, trailing=False, doi_sl_hoa_von=False),
                                   time.time()), [])

    def test_losing_streak_halts(self):
        self.assertEqual(bc.losing_streak([5, -1, -2, -3]), 3)
        self.assertEqual(bc.losing_streak([-1, 2]), 0)
        ok, why, halt = bc.limits_check(CFG, 1000, 0, 0, 0, None, time.time(), streak=3)
        self.assertFalse(ok)
        self.assertTrue(halt)


class EntryRules(unittest.TestCase):
    CF = dict(CFG, cho_xac_nhan_pha_day=False)

    def row(self, **kw):
        r = {"symbol": "X", "score": 80, "danger": False, "flags": [], "_k1c": candles(), "ket_luan": "CÂN NHẮC LONG"}
        r.update(kw)
        return r

    def st(self, **kw):
        s = {"open_symbols": set(), "cooldown": {}, "now": time.time()}
        s.update(kw)
        return s

    def test_long_conclusion(self):
        self.assertTrue(bc.entry_check(self.row(), self.CF, self.st(), "LONG")[0])
        self.assertFalse(bc.entry_check(self.row(ket_luan="CHỜ XÁC NHẬN"), self.CF, self.st(), "LONG")[0])
        self.assertFalse(bc.entry_check(self.row(), self.CF, self.st(), "SHORT")[0])   # nhãn LONG không cho SHORT

    def test_missing_conclusion_blocks(self):
        r = self.row()
        r.pop("ket_luan")
        self.assertFalse(bc.entry_check(r, self.CF, self.st(), "LONG")[0])

    def test_btc_filter(self):
        self.assertFalse(bc.entry_check(self.row(), self.CF, self.st(btc_regime="down", btc_strong=True), "LONG")[0])
        self.assertTrue(bc.entry_check(self.row(), self.CF, self.st(btc_regime="up", btc_strong=True), "LONG")[0])
        r = self.row(ket_luan="CÂN NHẮC SHORT")
        self.assertFalse(bc.entry_check(r, self.CF, self.st(btc_regime="up", btc_strong=True), "SHORT")[0])

    def test_wait_for_zone(self):
        r = self.row(plan={"in_zone": False, "entry_lo": 1, "entry_hi": 2})
        ok, why = bc.entry_check(r, self.CF, self.st(), "LONG")
        self.assertFalse(ok)
        self.assertIn("vùng vào lệnh", why)

    def test_confirmation_long(self):
        kl = candles(n=40, rng=1.0)
        for k in kl:
            k["h"] = 100.5
        kl[-6]["h"] = 102.0
        cfg = dict(CFG, cho_xac_nhan_pha_day=True)
        self.assertFalse(bc.entry_check(self.row(_k1c=kl), cfg, self.st(), "LONG")[0])
        kl[-1]["c"] = 102.5
        self.assertTrue(bc.entry_check(self.row(_k1c=kl), cfg, self.st(), "LONG")[0])


# ====================================================================== trên sàn giả lập
class ExchangeBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ex, self.srv, url = mx.start(SYMS)
        cfg = sc.load_config(os.path.join(ROOT, "config_default.yaml"))
        cfg["database"]["path"] = os.path.join(self.tmp, "db.sqlite")
        cfg["api"]["base_url"] = url
        cfg["bot"].update(testnet_base_url=url, cho_xac_nhan_pha_day=False, huong=["long"])
        cfg["extras"]["enabled"] = False
        self.cfg = cfg
        k = [{"o": 10, "h": 10.1, "l": 9.9, "c": 10, "v": 1, "T": 0} for _ in range(60)]
        self.rows = [{"symbol": "AUSDT", "score": 85, "danger": False, "flags": [], "price": 10.0, "_k1c": k,
                      "ket_luan": "LONG MẠNH"}]
        os.environ["BINANCE_TESTNET_API_KEY"] = mx.API_KEY
        os.environ["BINANCE_TESTNET_API_SECRET"] = mx.API_SECRET
        patches = [mock.patch.object(sc, "scan_once", side_effect=lambda *a, **kw: ({"pump": self.rows}, 0, {})),
                   mock.patch.object(bot, "STOP_FILE", os.path.join(self.tmp, "STOP")),
                   mock.patch("notifier.Telegram.send", return_value=True)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        self.srv.shutdown()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def new_bot(self):
        store = BotStore(self.cfg["database"]["path"])
        b = bot.build(self.cfg, "testnet", store)
        b.setup()
        return b, store

    def algos(self, sym, typ=None):
        return [a for a in self.ex.algos if a["symbol"] == sym and a["algoStatus"] == "NEW"
                and (typ is None or a["orderType"] == typ)]



class Exchange(ExchangeBase):
    def test_long_lifecycle_tp1_breakeven_trailing(self):
        self.cfg["bot"]["take_profit_r"] = 4.0
        b, store = self.new_bot()
        b.cycle()
        p = dict(self.ex.positions["AUSDT"])
        self.assertGreater(p["amt"], 0)                                         # LONG
        sl = self.algos("AUSDT", "STOP_MARKET")[0]
        self.assertEqual(sl["side"], "SELL")
        self.assertLess(float(sl["triggerPrice"]), p["entry"])
        tps = sorted(self.algos("AUSDT", "TAKE_PROFIT_MARKET"), key=lambda a: float(a["triggerPrice"]))
        self.assertEqual(len(tps), 2)
        t = store.open_trades("testnet")[0]
        self.assertEqual((t["side"], t["source"]), ("LONG", "bot"))
        # giá chạm TP1 -> chốt một phần; lượt sau: SL về hòa vốn (đặt SL mới trước, huỷ SL cũ)
        self.ex.move_price("AUSDT", float(tps[0]["triggerPrice"]) + 0.001)
        left = self.ex.positions["AUSDT"]["amt"]
        self.assertAlmostEqual(left, p["amt"] - float(tps[0]["quantity"]), places=6)
        b.cycle(do_scan=False)
        t = store.open_trades("testnet")[0]
        self.assertEqual(t["tp1_done"], 1)
        sls = self.algos("AUSDT", "STOP_MARKET")
        self.assertEqual(len(sls), 1)
        be = bc.breakeven_price("LONG", t["entry_price"], self.cfg["bot"]["phi_taker_pct"])
        self.assertGreaterEqual(float(sls[0]["triggerPrice"]), be - 0.001)
        self.assertGreater(float(sls[0]["triggerPrice"]), t["entry_price"])
        # giá tăng tiếp -> SL bám giá
        self.ex.move_price("AUSDT", 10.5)
        b.cycle(do_scan=False)
        trail = float(self.algos("AUSDT", "STOP_MARKET")[0]["triggerPrice"])
        self.assertGreater(trail, be + 0.1)
        # giá quay đầu chạm SL bám giá -> đóng có lãi
        self.ex.move_price("AUSDT", trail - 0.01)
        b.cycle(do_scan=False)
        t = store.conn.execute("SELECT * FROM bot_trades WHERE symbol='AUSDT'").fetchone()
        self.assertEqual(t["status"], "dong")
        self.assertEqual(t["exit_reason"], "SL_bam_gia")
        self.assertGreater(t["pnl_net"], 0)
        self.assertEqual(self.algos("AUSDT"), [])                               # không còn lệnh chờ sót lại

    def test_time_exit_live(self):
        b, store = self.new_bot()
        b.cycle()
        t = store.open_trades("testnet")[0]
        store.update_trade(t["id"], opened_ms=int((time.time() - 30 * 3600) * 1000))
        b.cycle(do_scan=False)
        self.assertNotIn("AUSDT", self.ex.positions)
        self.assertEqual(store.get_trade(t["id"])["exit_reason"], "het_gio")
        self.assertEqual(self.algos("AUSDT"), [])

    def test_manual_trade_flow(self):
        b, store = self.new_bot()
        pv = b.preview("BUSDT", "SHORT")
        self.assertTrue(pv["ok"] and pv["can_open"], pv)
        self.assertGreater(pv["plan"]["sl"], pv["plan"]["price"])
        with self.assertRaises(bot.Refused):
            b.manual_enter("BUSDT", "SHORT", risk_pct=5)                         # vượt rủi ro tối đa lệnh tay
        r = b.manual_enter("BUSDT", "SHORT", risk_pct=0.5)
        self.assertTrue(r["ok"])
        t = store.get_trade(r["trade_id"])
        self.assertEqual((t["side"], t["source"]), ("SHORT", "tay"))
        self.assertEqual(len(self.algos("BUSDT", "STOP_MARKET")), 1)
        with self.assertRaises(bot.Refused):
            b.manual_enter("BUSDT", "LONG")                                      # đã có vị thế
        with self.assertRaises(bot.Refused):
            b.breakeven(t["id"])                                                 # giá chưa đi đủ xa
        self.ex.prices["BUSDT"] = 9.8
        b.breakeven(t["id"])
        self.assertLess(store.get_trade(t["id"])["sl"], t["entry_price"])
        view = b.account_view()
        row = next(x for x in view["positions"] if x["symbol"] == "BUSDT")
        self.assertTrue(row["managed"])
        self.assertGreater(row["r_now"], 0)
        b.close_trade(t["id"])
        self.assertNotIn("BUSDT", self.ex.positions)
        self.assertEqual(store.get_trade(t["id"])["exit_reason"], "dong_tren_app")
        self.assertEqual(self.algos("BUSDT"), [])

    def test_manual_respects_daily_loss(self):
        b, store = self.new_bot()
        store.open_trade(mode="testnet", symbol="ZUSDT", side="SHORT", status="dong", closed_ms=int(time.time() * 1000),
                         pnl_net=-40.0, exit_reason="SL")
        self.assertFalse(b.preview("BUSDT", "LONG")["can_open"])
        with self.assertRaises(bot.Refused):
            b.manual_enter("BUSDT", "LONG")

    def test_close_external_only_when_asked(self):
        with self.ex.lock:
            self.ex.fill("CUSDT", "BUY", 5.0, 10.0, False, 1)
        b, store = self.new_bot()
        b.cycle()
        self.assertIn("CUSDT", self.ex.positions)                                # bot không tự động vào
        v = b.account_view()
        self.assertFalse(next(x for x in v["positions"] if x["symbol"] == "CUSDT")["managed"])
        b.close_external("CUSDT")
        self.assertNotIn("CUSDT", self.ex.positions)
        with self.assertRaises(bot.Refused):
            b.close_external("AUSDT")                                            # lệnh của phần mềm: dùng nút Đóng lệnh

    def test_wide_spread_blocks(self):
        self.cfg["bot"]["chenh_gia_toi_da_pct"] = 0.01                           # sổ lệnh giả chênh 0.1%
        b, _ = self.new_bot()
        b.cycle()
        self.assertEqual(self.ex.positions, {})

    def test_manage_only_mode(self):
        self.cfg["bot"]["tu_vao_lenh"] = False
        b, _ = self.new_bot()
        b.cycle()
        self.assertEqual(self.ex.positions, {})


class Robustness(ExchangeBase):
    """Các tình huống lỗi: không bao giờ để vị thế không có SL mà phần mềm bỏ mặc."""

    def setUp(self):
        super().setUp()
        self.cfg["bot"]["huong"] = ["short"]
        self.rows[0]["ket_luan"] = "CÂN NHẮC SHORT"
        self.p2 = mock.patch.object(sc, "scan_once", side_effect=lambda *a, **kw: ({"short": self.rows}, 0, {}))
        self.p2.start()
        self.addCleanup(self.p2.stop)

    def test_lost_entry_reply_is_protected(self):
        self.ex.drop_next_order = True
        self.ex.hide_order_lookup = True                                      # không tra được lệnh -> không chắc khớp
        b, store = self.new_bot()
        b.cycle()
        self.assertIn("AUSDT", self.ex.positions)
        self.assertEqual(len(self.algos("AUSDT", "STOP_MARKET")), 1)          # vẫn có SL
        self.assertEqual(len(store.open_trades("testnet")), 1)
        self.assertEqual(len([o for o in self.ex.orders.values() if o["side"] == "SELL"]), 1)   # không vào trùng

    def test_interrupted_entry_adopted_on_restart(self):
        b, store = self.new_bot()
        store.open_trade(mode="testnet", symbol="BUSDT", side="SHORT", status="cho", entry_price=10.0, qty=5.0,
                         qty_init=5.0, sl=10.3, tp=9.4, tp1=9.7, tp1_qty=2.5, leverage=3, margin=16.7, risk_usdt=1.5)
        with self.ex.lock:
            self.ex.fill("BUSDT", "SELL", 5.0, 10.0, False, 1)                 # lệnh đã khớp nhưng máy tắt trước khi đặt SL
        b.cycle(do_scan=False)
        t = store.open_trades("testnet")[0]
        self.assertEqual((t["symbol"], t["status"]), ("BUSDT", "mo"))
        self.assertEqual(len(self.algos("BUSDT", "STOP_MARKET")), 1)
        self.assertEqual(len(self.algos("BUSDT", "TAKE_PROFIT_MARKET")), 2)
        store.open_trade(mode="testnet", symbol="CUSDT", side="SHORT", status="cho", entry_price=10.0, qty=5.0, sl=10.3)
        b.cycle(do_scan=False)
        self.assertEqual(store.conn.execute("SELECT status FROM bot_trades WHERE symbol='CUSDT'").fetchone()[0], "huy")

    def test_failed_emergency_close_is_retried(self):
        b, store = self.new_bot()
        self.ex.reject_algo.add("AUSDT")
        self.ex.reject_market.add("AUSDT")
        with self.ex.lock:
            self.ex.fill("AUSDT", "SELL", 30.0, 10.0, False, 1)
        tid = store.open_trade(mode="testnet", symbol="AUSDT", side="SHORT", entry_price=10.0, qty=30.0, qty_init=30.0,
                               sl=10.2, tp=9.6, leverage=3, margin=100, risk_usdt=6)
        b.cycle(do_scan=False)                                                # không đặt được SL, không đóng được
        self.assertEqual(store.get_trade(tid)["status"], "mo")                # KHÔNG bị đánh dấu đã đóng
        self.ex.reject_algo.clear()
        self.ex.reject_market.clear()
        b.cycle(do_scan=False)                                                # lượt sau: đặt được SL
        self.assertEqual(len(self.algos("AUSDT", "STOP_MARKET")), 1)

    def test_close_all_keeps_sl_when_close_fails(self):
        b, store = self.new_bot()
        b.cycle()
        self.ex.reject_market.add("AUSDT")
        b.close_all()
        self.assertIn("AUSDT", self.ex.positions)
        self.assertEqual(len(self.algos("AUSDT", "STOP_MARKET")), 1)          # SL vẫn còn
        self.assertEqual([t["symbol"] for t in store.open_trades("testnet")], ["AUSDT"])

    def test_stale_snapshot_rechecked(self):
        b, store = self.new_bot()
        stale = b.reconcile()
        b.manual_enter("AUSDT", "SHORT")                                      # bạn vừa vào lệnh tay trong lúc bot quét
        ok, why = b.try_enter(self.rows[0], stale, b.equity(), "SHORT")
        self.assertFalse(ok)
        self.assertIn("đã có vị thế", why)
        self.assertEqual(len(store.open_trades("testnet")), 1)


class PaperAdvanced(unittest.TestCase):
    def test_partial_breakeven_then_stop(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        cfg = sc.load_config(os.path.join(ROOT, "config_default.yaml"))
        cfg["bot"]["trailing"] = False
        store = BotStore(os.path.join(tmp, "db.sqlite"))

        def k(t, h, l, c):
            return [t, "100", str(h), str(l), str(c), "1", t + 59999, "1", 1, "0", "0", "0"]
        now = int(time.time() * 1000) - 10 * 60000
        scan = mock.Mock()
        scan.klines.return_value = [k(now, 101, 99, 100), k(now + 60000, 99, 95.5, 96),   # chạm TP1 = 96
                                    k(now + 120000, 100.5, 97, 100)]                    # quay lại chạm SL hòa vốn
        b = bot.Bot(cfg, "dry_run", store, None, mock.Mock(), scan)
        b.ready = True
        tid = store.open_trade(mode="dry_run", symbol="XUSDT", side="SHORT", entry_price=100.0, qty=2.0, qty_init=2.0,
                               sl=104.0, tp=92.0, tp1=96.0, tp1_qty=1.0, leverage=3, margin=66.7, risk_usdt=8.0,
                               opened_ms=now, atr=1.0)
        b.reconcile()
        t = store.get_trade(tid)
        self.assertEqual((t["status"], t["exit_reason"], t["tp1_done"]), ("dong", "SL_hoa_von", 1))
        be = bc.breakeven_price("SHORT", 100.0, cfg["bot"]["phi_taker_pct"])
        self.assertAlmostEqual(t["pnl_gross"], 4.0 + (100 - be) * 1.0, places=6)   # 1 phần lãi 4 + phần còn lại ~hòa vốn
        self.assertGreater(t["pnl_net"], 0)


if __name__ == "__main__":
    unittest.main()
