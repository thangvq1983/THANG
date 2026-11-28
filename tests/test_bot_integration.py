# -*- coding: utf-8 -*-
"""Test tích hợp: chạy bot ở chế độ testnet trên sàn GIẢ LẬP (tests/mock_exchange.py), không cần mạng.
Kiểm tra trọn quy trình: vào lệnh kèm SL/TP reduce-only, khởi động lại không đặt trùng, tự đặt lại SL bị mất,
đặt SL thất bại thì đóng vị thế, chạm SL thì ghi lãi lỗ + cấm vào lại, file STOP, lỗ tối đa ngày, đóng tất cả,
rớt mạng khi đặt lệnh, lệch giờ máy chủ.
"""
import logging
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bot  # noqa: E402
import mock_exchange as mx  # noqa: E402
import scanner as sc  # noqa: E402
from bot_store import BotStore  # noqa: E402

logging.getLogger("scanner").setLevel(logging.CRITICAL)
SYMS = ["AUSDT", "BUSDT", "CUSDT", "DUSDT", "EUSDT"]


def fake_rows():
    k = [{"o": 10, "h": 10.1, "l": 9.9, "c": 10, "v": 1, "T": 0} for _ in range(60)]
    base = {"danger": False, "flags": [], "price": 10.0, "_k1c": k, "ket_luan": "CÂN NHẮC SHORT"}
    return [dict(base, symbol="AUSDT", score=85), dict(base, symbol="BUSDT", score=80),
            dict(base, symbol="CUSDT", score=90, danger=True, flags=["Funding âm (rủi ro short squeeze)"]),
            dict(base, symbol="DUSDT", score=40)]


class BotIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ex, self.srv, url = mx.start(SYMS)
        cfg = sc.load_config(os.path.join(ROOT, "config_default.yaml"))
        cfg["database"]["path"] = os.path.join(self.tmp, "db.sqlite")
        cfg["api"]["base_url"] = url
        cfg["bot"].update(testnet_base_url=url, cho_xac_nhan_pha_day=False, nguong_diem=70, so_vi_the_toi_da=3)
        cfg["extras"]["enabled"] = False
        self.cfg = cfg
        self.rows = fake_rows()
        os.environ["BINANCE_TESTNET_API_KEY"] = mx.API_KEY
        os.environ["BINANCE_TESTNET_API_SECRET"] = mx.API_SECRET
        self.p_scan = mock.patch.object(sc, "scan_once", side_effect=lambda *a, **k: ({"short": self.rows}, 0, {}))
        self.p_stop = mock.patch.object(bot, "STOP_FILE", os.path.join(self.tmp, "STOP"))
        self.p_tg = mock.patch("notifier.Telegram.send", return_value=True)
        self.tg = self.p_tg.start()
        self.p_scan.start()
        self.p_stop.start()

    def tearDown(self):
        self.p_scan.stop()
        self.p_stop.stop()
        self.p_tg.stop()
        self.srv.shutdown()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def new_bot(self):
        store = BotStore(self.cfg["database"]["path"])
        b = bot.build(self.cfg, "testnet", store)
        b.setup()
        return b, store

    def open_algos(self, sym):
        return [a for a in self.ex.algos if a["symbol"] == sym and a["algoStatus"] == "NEW"]

    # ------------------------------------------------------------------
    def test_full_flow(self):
        b, store = self.new_bot()
        b.cycle()
        # vào lệnh A và B; bỏ C (cờ đỏ) và D (điểm thấp)
        self.assertEqual(set(self.ex.positions), {"AUSDT", "BUSDT"})
        for s in ("AUSDT", "BUSDT"):
            p = self.ex.positions[s]
            self.assertLess(p["amt"], 0)                                  # SHORT
            algos = self.open_algos(s)
            types = sorted(a["orderType"] for a in algos)
            self.assertEqual(types, ["STOP_MARKET", "TAKE_PROFIT_MARKET", "TAKE_PROFIT_MARKET"])   # SL + TP1 + TP2
            sl = next(a for a in algos if a["orderType"] == "STOP_MARKET")
            tps = sorted((a for a in algos if a["orderType"] == "TAKE_PROFIT_MARKET"), key=lambda a: -float(a["triggerPrice"]))
            tp = tps[0]
            self.assertAlmostEqual(float(tps[0]["quantity"]) + float(tps[1]["quantity"]), abs(p["amt"]), places=6)
            self.assertAlmostEqual(float(sl["quantity"]), abs(p["amt"]), places=6)
            self.assertGreater(float(sl["triggerPrice"]), p["entry"])
            self.assertLess(float(tp["triggerPrice"]), p["entry"])
            self.assertTrue(sl["reduceOnly"] and tp["reduceOnly"])
            # rủi ro ~0.5% vốn 1000 = 5 USDT
            risk = (float(sl["triggerPrice"]) - p["entry"]) * abs(p["amt"])
            self.assertLessEqual(risk, 5.0 + 0.05)
            self.assertGreater(risk, 4.0)
            # ký quỹ isolated và đòn bẩy đặt TRƯỚC lệnh vào
            calls = [(m, pth) for m, pth, sym in self.ex.calls if sym == s]
            self.assertLess(calls.index(("POST", "/fapi/v1/marginType")), calls.index(("POST", "/fapi/v1/order")))
            self.assertLess(calls.index(("POST", "/fapi/v1/leverage")), calls.index(("POST", "/fapi/v1/order")))
        self.assertEqual(self.ex.margin_type["AUSDT"], "ISOLATED")
        sig = {r["symbol"]: r["decision"] for r in store.conn.execute("SELECT symbol, decision FROM bot_signals")}
        self.assertEqual(sig["CUSDT"], "bo_qua")

        # khởi động lại: không đặt trùng
        n_orders, n_algos = len(self.ex.orders), len(self.ex.algos)
        b2, store2 = self.new_bot()
        b2.cycle()
        self.assertEqual(len(self.ex.orders), n_orders)
        self.assertEqual(len(self.ex.algos), n_algos)

        # SL bị huỷ trên sàn -> bot đặt lại
        for a in self.open_algos("AUSDT"):
            if a["orderType"] == "STOP_MARKET":
                a["algoStatus"] = "CANCELED"
        b2.reconcile()
        self.assertTrue(any(a["orderType"] == "STOP_MARKET" for a in self.open_algos("AUSDT")))

        # chạm SL -> ghi lãi lỗ, đóng lệnh, cấm vào lại
        self.ex.trigger_stop("AUSDT")
        self.ex.prices["AUSDT"] = 10.0
        b2.cycle()
        t = store2.conn.execute("SELECT * FROM bot_trades WHERE symbol='AUSDT' ORDER BY id").fetchone()
        self.assertEqual(t["status"], "dong")
        self.assertEqual(t["exit_reason"], "SL")
        self.assertLess(t["pnl_net"], 0)
        exp_fee = (t["entry_price"] + t["exit_price"]) * t["qty"] * mx.FEE   # phí 2 chiều của sàn giả lập
        self.assertAlmostEqual(t["fees"], exp_fee, places=6)
        self.assertAlmostEqual(t["funding"], -0.01, places=6)
        self.assertAlmostEqual(t["pnl_net"], t["pnl_gross"] - t["fees"] + t["funding"], places=6)
        self.assertNotIn("AUSDT", self.ex.positions)                       # không vào lại ngay
        self.assertTrue(any("vừa bị cắt lỗ" in r["reason"] for r in store2.conn.execute(
            "SELECT reason FROM bot_signals WHERE symbol='AUSDT' AND decision='bo_qua'")))

        # báo cáo
        s = bot.report_stats(store2, "testnet")
        self.assertEqual(s["so_lenh"], 1)
        self.assertEqual(s["thua"], 1)

        # đóng tất cả
        b2.close_all()
        self.assertEqual(self.ex.positions, {})
        self.assertEqual([a for a in self.ex.algos if a["algoStatus"] == "NEW"], [])
        self.assertEqual(store2.open_trades("testnet"), [])

    def test_stop_loss_failure_closes_position(self):
        self.ex.reject_algo.add("AUSDT")
        self.rows = [r for r in fake_rows() if r["symbol"] == "AUSDT"]
        b, store = self.new_bot()
        b.cycle()
        self.assertNotIn("AUSDT", self.ex.positions)                      # đã đóng ngay
        t = store.conn.execute("SELECT * FROM bot_trades WHERE symbol='AUSDT'").fetchone()
        self.assertEqual(t["exit_reason"], "loi_dat_sl")
        self.assertTrue(any("ĐÃ ĐÓNG VỊ THẾ NGAY" in str(c.args[0]) for c in self.tg.call_args_list))

    def test_stop_file_blocks_entries(self):
        open(bot.STOP_FILE, "w").close()
        b, _ = self.new_bot()
        b.cycle()
        self.assertEqual(self.ex.positions, {})

    def test_daily_loss_halts(self):
        b, store = self.new_bot()
        store.open_trade(mode="testnet", symbol="ZUSDT", side="SHORT", status="dong", closed_ms=int(time.time() * 1000),
                         pnl_net=-40.0, exit_reason="SL")                   # lỗ 4% > 3%
        b.cycle()
        self.assertEqual(self.ex.positions, {})
        self.assertIsNotNone(store.get_state("halt_testnet"))
        b.cycle()                                                          # vẫn dừng
        self.assertEqual(self.ex.positions, {})

    def test_max_positions(self):
        self.cfg["bot"]["so_vi_the_toi_da"] = 1
        b, _ = self.new_bot()
        b.cycle()
        self.assertEqual(len(self.ex.positions), 1)

    def test_network_drop_no_duplicate(self):
        self.rows = [r for r in fake_rows() if r["symbol"] == "AUSDT"]
        self.ex.drop_next_order = True
        b, _ = self.new_bot()
        b.cycle()
        entries = [o for o in self.ex.orders.values() if o["side"] == "SELL"]
        self.assertEqual(len(entries), 1)                                  # không đặt trùng
        self.assertIn("AUSDT", self.ex.positions)
        self.assertEqual(len(self.open_algos("AUSDT")), 3)

    def test_clock_skew_resync(self):
        b, _ = self.new_bot()
        self.ex.skew_ms = 20000                                             # máy chủ nhanh 20 giây
        b.cycle()
        self.assertIn("AUSDT", self.ex.positions)

    def test_live_refused_without_flag(self):
        self.assertEqual(bot.main(["chay", "--config", self._cfg_file("live"), "--mot-lan"]), 2)
        self.assertEqual(self.ex.orders, {})

    def _cfg_file(self, mode):
        p = os.path.join(self.tmp, "config.yaml")
        with open(p, "w", encoding="utf-8") as f:
            f.write(f"bot:\n  mode: {mode}\ndatabase:\n  path: {os.path.join(self.tmp, 'x.db')}\n")
        return p


if __name__ == "__main__":
    unittest.main()


class PaperMode(unittest.TestCase):
    """dry_run: không gọi API đặt lệnh; theo dõi SL/TP của lệnh giấy bằng nến 1 phút."""

    def make(self, klines_1m):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        cfg = sc.load_config(os.path.join(ROOT, "config_default.yaml"))
        store = BotStore(os.path.join(tmp, "db.sqlite"))
        scan = mock.Mock()
        scan.klines.return_value = klines_1m
        b = bot.Bot(cfg, "dry_run", store, None, mock.Mock(), scan)
        tid = store.open_trade(mode="dry_run", symbol="XUSDT", side="SHORT", entry_price=100.0, qty=2.0, sl=104.0,
                               tp=92.0, leverage=3, margin=66.7, risk_usdt=8.0, opened_ms=0)
        return b, store, tid

    @staticmethod
    def k(t, h, l, c=100):
        return [t, "100", str(h), str(l), str(c), "1", t + 59999, "1", 1, "0", "0", "0"]

    def test_take_profit_hit(self):
        b, store, tid = self.make([self.k(0, 101, 99), self.k(60000, 99, 91.5)])
        snap = b.reconcile()
        t = store.conn.execute("SELECT * FROM bot_trades WHERE id=?", (tid,)).fetchone()
        self.assertEqual((t["status"], t["exit_reason"], t["exit_price"]), ("dong", "TP", 92.0))
        self.assertAlmostEqual(t["pnl_gross"], 16.0)
        self.assertEqual(snap["n_open"], 0)

    def test_stop_loss_first_when_same_candle(self):
        b, store, tid = self.make([self.k(0, 105, 91)])           # cùng nến chạm cả SL và TP -> tính SL
        b.reconcile()
        t = store.conn.execute("SELECT * FROM bot_trades WHERE id=?", (tid,)).fetchone()
        self.assertEqual(t["exit_reason"], "SL")
        self.assertLess(t["pnl_net"], -8.0)

    def test_still_open(self):
        b, store, tid = self.make([self.k(0, 101, 99, 98)])
        snap = b.reconcile()
        self.assertEqual(snap["n_open"], 1)
        self.assertAlmostEqual(snap["unrealized"], 4.0)


class LiveSafety(BotIntegration):
    """Chế độ live (trên sàn giả lập): kiểm tra tài khoản trước khi chạy, đóng tất cả không đụng lệnh tay."""

    def setUp(self):
        super().setUp()
        url = self.cfg["bot"]["testnet_base_url"]
        self.cfg["bot"].update(live_base_url=url, account_base_url=url)
        os.environ["BINANCE_API_KEY"] = mx.API_KEY
        os.environ["BINANCE_API_SECRET"] = mx.API_SECRET

    def live_bot(self):
        store = BotStore(self.cfg["database"]["path"])
        return bot.build(self.cfg, "live", store), store

    def test_preflight_ok(self):
        b, _ = self.live_bot()
        checks = b.preflight()
        self.assertFalse([c for c in checks if c["ok"] is False], checks)
        b.setup()                                                             # không bị từ chối

    def test_refuse_withdraw_permission(self):
        self.ex.restrictions["enableWithdrawals"] = True
        b, _ = self.live_bot()
        with self.assertRaises(bot.Refused) as cm:
            b.setup()
        self.assertIn("rút tiền", str(cm.exception))

    def test_refuse_multi_assets_and_hedge(self):
        self.ex.multi_assets = True
        b, _ = self.live_bot()
        with self.assertRaises(bot.Refused):
            b.setup()

    def test_refuse_without_futures_permission(self):
        self.ex.restrictions["enableFutures"] = False
        b, _ = self.live_bot()
        with self.assertRaises(bot.Refused):
            b.setup()

    def test_close_all_keeps_manual_positions(self):
        with self.ex.lock:                                                    # lệnh tay của người dùng
            self.ex.fill("EUSDT", "BUY", 5.0, 10.0, False, 1)
        b, store = self.live_bot()
        b.setup()
        b.cycle()
        self.assertIn("AUSDT", self.ex.positions)
        self.assertNotIn("EUSDT", {t["symbol"] for t in store.open_trades("live")})
        b.close_all()                                                         # mặc định: chỉ lệnh của bot
        self.assertNotIn("AUSDT", self.ex.positions)
        self.assertIn("EUSDT", self.ex.positions)                             # lệnh tay còn nguyên
        b.close_all("all")
        self.assertEqual(self.ex.positions, {})

    def test_manual_loss_does_not_halt_bot(self):
        with self.ex.lock:
            self.ex.leverage["EUSDT"] = 20                                    # ký quỹ nhỏ, không chạm giới hạn ký quỹ
            self.ex.fill("EUSDT", "SELL", 50.0, 10.0, False, 1)              # short tay 500 USDT
        self.ex.prices["EUSDT"] = 11.0                                        # lỗ tay 50 USDT (5% vốn)
        b, store = self.live_bot()
        b.setup()
        b.cycle()
        self.assertIsNone(store.get_state("halt_live"))
        self.assertIn("AUSDT", self.ex.positions)
