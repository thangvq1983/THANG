# -*- coding: utf-8 -*-
"""Test phần tính toán của bot: làm tròn, khối lượng, SL/TP, điều kiện vào lệnh, giới hạn rủi ro, an toàn khoá.
Chạy:  python -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import time
import unittest
from decimal import Decimal as D

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bot  # noqa: E402
import bot_core as bc  # noqa: E402
import notifier  # noqa: E402
import trader_client as tc  # noqa: E402

CFG = {
    "nguong_diem": 70, "cho_xac_nhan_pha_day": False, "cam_vao_lai_sau_sl_gio": 12,
    "rui_ro_moi_lenh_pct": 0.5, "don_bay": 3, "kieu_ky_quy": "ISOLATED",
    "stop_loss_kieu": "atr", "atr_chu_ky": 14, "sl_atr_he_so": 2.0, "sl_dinh_so_nen": 24, "sl_dinh_dem_atr": 0.3,
    "sl_toi_thieu_pct": 1.0, "sl_toi_da_pct": 8.0, "take_profit_r": 2.0,
    "so_vi_the_toi_da": 3, "tong_ky_quy_toi_da_pct": 30, "lo_toi_da_ngay_pct": 3, "gia_tri_lenh_toi_da_usdt": 0,
}


def filters(tick="0.01", step="0.001", min_qty="0.001", min_notional="5"):
    return bc.parse_filters({"symbol": "TESTUSDT", "filters": [
        {"filterType": "PRICE_FILTER", "tickSize": tick, "minPrice": "0.01", "maxPrice": "1000000"},
        {"filterType": "LOT_SIZE", "stepSize": step, "minQty": min_qty, "maxQty": "100000"},
        {"filterType": "MARKET_LOT_SIZE", "stepSize": step, "minQty": min_qty, "maxQty": "5000"},
        {"filterType": "MIN_NOTIONAL", "notional": min_notional}]})


def candles(n=60, base=100.0, rng=2.0):
    """Nến 1h giả: dao động đều quanh base, biên độ rng (ATR ~ rng)."""
    out = []
    for i in range(n):
        c = base + (rng / 4 if i % 2 else -rng / 4)
        out.append({"o": base, "h": base + rng / 2, "l": base - rng / 2, "c": c, "v": 1, "T": i})
    return out


class TestRounding(unittest.TestCase):
    def test_round_qty_always_down(self):
        f = filters(step="0.001")
        self.assertEqual(bc.round_qty(D("1.23999"), f), D("1.239"))
        self.assertEqual(bc.round_qty(D("0.0009"), f), D("0.000"))

    def test_round_qty_integer_step(self):
        f = filters(step="1", min_qty="1")
        self.assertEqual(bc.round_qty(D("153.98"), f), D("153"))

    def test_round_price_directions(self):
        f = filters(tick="0.0001")
        self.assertEqual(bc.round_price(D("1.23456"), f, "up"), D("1.2346"))
        self.assertEqual(bc.round_price(D("1.23456"), f, "down"), D("1.2345"))
        self.assertEqual(bc.round_price(D("1.23456"), f, "nearest"), D("1.2346"))
        self.assertEqual(bc.round_price(D("1.23454"), f, "nearest"), D("1.2345"))

    def test_round_price_odd_tick(self):
        f = filters(tick="0.05")
        self.assertEqual(bc.round_price(D("10.03"), f, "up"), D("10.05"))
        self.assertEqual(bc.round_price(D("10.03"), f, "down"), D("10.00"))

    def test_fmt_num_never_scientific(self):
        self.assertEqual(bc.fmt_num(D("0.00000100")), "0.000001")
        self.assertEqual(bc.fmt_num(D("1E+2")), "100")
        self.assertNotIn("E", bc.fmt_num(D("0.00000001")))

    def test_check_qty_limits(self):
        f = filters(min_notional="5")
        self.assertFalse(bc.check_qty(D("0.01"), D("100"), f)[0])      # 1 USDT < 5
        self.assertTrue(bc.check_qty(D("0.06"), D("100"), f)[0])
        self.assertFalse(bc.check_qty(D("6000"), D("1"), f)[0])        # > market max 5000
        self.assertFalse(bc.check_qty(D("0"), D("1"), f)[0])


class TestSizing(unittest.TestCase):
    def test_risk_based_size(self):
        r = bc.position_size(1000, D("100"), D("104"), 3, filters(), CFG)
        self.assertTrue(r.ok, r.reason)
        self.assertEqual(r.qty, D("1.250"))                 # 5 USDT rủi ro / 4 USDT mỗi đơn vị
        self.assertEqual(r.risk_usdt, D("5.000"))
        self.assertAlmostEqual(float(r.margin), 125 / 3, places=6)

    def test_rounding_never_increases_risk(self):
        for eq, entry, sl in [(777, "3.3333", "3.4567"), (1234.5, "0.5432", "0.5601"), (50, "61234.5", "62500")]:
            r = bc.position_size(eq, D(entry), D(sl), 5, filters(tick="0.0001", step="0.001", min_notional="0"), CFG)
            if r.ok:
                self.assertLessEqual(float(r.risk_usdt), eq * 0.005 + 1e-9)

    def test_margin_cap_reduces_size(self):
        cfg = dict(CFG, tong_ky_quy_toi_da_pct=1)           # tối đa 10 USDT ký quỹ
        r = bc.position_size(1000, D("100"), D("101"), 3, filters(), cfg)
        self.assertTrue(r.ok)
        self.assertLessEqual(float(r.margin), 10 + 1e-9)
        self.assertTrue(r.notes)

    def test_margin_cap_already_used(self):
        r = bc.position_size(1000, D("100"), D("104"), 3, filters(), CFG, used_margin=D("300"))
        self.assertFalse(r.ok)

    def test_order_value_cap(self):
        cfg = dict(CFG, gia_tri_lenh_toi_da_usdt=50)
        r = bc.position_size(1000, D("100"), D("101"), 10, filters(), cfg)
        self.assertTrue(r.ok)
        self.assertLessEqual(float(r.notional), 50)

    def test_sl_below_entry_rejected(self):
        self.assertFalse(bc.position_size(1000, D("100"), D("99"), 3, filters(), CFG).ok)

    def test_too_small_rejected(self):
        r = bc.position_size(10, D("100"), D("150"), 3, filters(min_notional="100"), CFG)
        self.assertFalse(r.ok)


class TestStopTake(unittest.TestCase):
    def test_atr_mode(self):
        st, why = bc.compute_stop_take(100, candles(rng=2.0), CFG)
        self.assertIsNotNone(st, why)
        self.assertGreater(st["sl"], 100)
        self.assertAlmostEqual(st["tp"], 100 - 2 * (st["sl"] - 100), places=9)

    def test_swing_high_mode(self):
        kl = candles(rng=1.0)
        kl[-5]["h"] = 103.0                                 # đỉnh rõ ràng 5 nến trước
        cfg = dict(CFG, stop_loss_kieu="dinh_gan_nhat")
        st, why = bc.compute_stop_take(100, kl, cfg)
        self.assertIsNotNone(st, why)
        self.assertGreater(st["sl"], 103.0)

    def test_min_distance_enforced(self):
        st, _ = bc.compute_stop_take(100, candles(rng=0.05), CFG)
        self.assertAlmostEqual(st["sl_pct"], 1.0, places=6)

    def test_max_distance_rejects(self):
        st, why = bc.compute_stop_take(100, candles(rng=10), CFG)
        self.assertIsNone(st)
        self.assertIn("tối đa", why)


class TestEntryAndLimits(unittest.TestCase):
    def row(self, **kw):
        r = {"symbol": "ABCUSDT", "score": 80, "danger": False, "flags": [], "_k1c": candles(), "ket_luan": "CÂN NHẮC SHORT"}
        r.update(kw)
        return r

    def st(self, **kw):
        s = {"open_symbols": set(), "cooldown": {}, "now": time.time()}
        s.update(kw)
        return s

    def test_threshold(self):
        self.assertFalse(bc.entry_check(self.row(score=60), CFG, self.st())[0])
        self.assertTrue(bc.entry_check(self.row(), CFG, self.st())[0])

    def test_warning_flags_block(self):
        for flag in ["Funding âm (rủi ro short squeeze)", "Giá và OI cùng tăng mạnh", "Coin mới list",
                     "Khối lượng 24h thấp"]:
            self.assertFalse(bc.entry_check(self.row(flags=[flag]), CFG, self.st())[0], flag)
        self.assertFalse(bc.entry_check(self.row(danger=True), CFG, self.st())[0])

    def test_info_flags_do_not_block(self):
        self.assertTrue(bc.entry_check(self.row(flags=["Upbit lưu ý: giá biến động mạnh"]), CFG, self.st())[0])

    def test_existing_position_and_cooldown(self):
        self.assertFalse(bc.entry_check(self.row(), CFG, self.st(open_symbols={"ABCUSDT"}))[0])
        now = time.time()
        self.assertFalse(bc.entry_check(self.row(), CFG, self.st(cooldown={"ABCUSDT": now + 3600}, now=now))[0])
        self.assertTrue(bc.entry_check(self.row(), CFG, self.st(cooldown={"ABCUSDT": now - 1}, now=now))[0])

    def test_confirmation_close_below_low(self):
        kl = candles(n=40, rng=1.0)
        for k in kl:
            k["l"] = 99.5
        kl[-6]["l"] = 98.0                                  # đáy gần nhất (pivot low)
        cfg = dict(CFG, cho_xac_nhan_pha_day=True)
        self.assertFalse(bc.entry_check(self.row(_k1c=kl), cfg, self.st())[0])
        kl[-1]["c"] = 97.5                                  # nến vừa đóng dưới đáy
        self.assertTrue(bc.entry_check(self.row(_k1c=kl), cfg, self.st())[0])

    def test_limits(self):
        now = time.time()
        self.assertTrue(bc.limits_check(CFG, 1000, 0, 0, 0, None, now)[0])
        self.assertFalse(bc.limits_check(CFG, 1000, 3, 0, 0, None, now)[0])                # đủ 3 vị thế
        self.assertFalse(bc.limits_check(CFG, 1000, 0, 300, 0, None, now)[0])              # ký quỹ 30%
        ok, why, halt = bc.limits_check(CFG, 1000, 0, 0, -30, None, now)                 # lỗ 3% trong ngày
        self.assertFalse(ok)
        self.assertTrue(halt)
        self.assertFalse(bc.limits_check(CFG, 1000, 0, 0, 0, now + 100, now)[0])          # đang tạm dừng

    def test_max_drawdown(self):
        self.assertAlmostEqual(bc.max_drawdown([10, -5, -10, 20, -3]), 15)
        self.assertEqual(bc.max_drawdown([]), 0)


class TestModesAndSecurity(unittest.TestCase):
    def test_default_and_overrides(self):
        self.assertEqual(bot.resolve_mode({"mode": "dry_run"}, None, False), "dry_run")
        self.assertEqual(bot.resolve_mode({"mode": "dry_run"}, "testnet", False), "testnet")

    def test_live_requires_both(self):
        with self.assertRaises(bot.Refused):
            bot.resolve_mode({"mode": "live"}, None, False)                 # thiếu tham số
        with self.assertRaises(bot.Refused):
            bot.resolve_mode({"mode": "testnet"}, "live", True)              # không bật live từ dòng lệnh
        self.assertEqual(bot.resolve_mode({"mode": "live"}, None, True), "live")

    def test_invalid_mode(self):
        with self.assertRaises(bot.Refused):
            bot.resolve_mode({"mode": "that"}, None, True)

    def test_no_withdraw_or_transfer_endpoints(self):
        for m, p in tc.ALLOWED:
            self.assertTrue(p.startswith("/fapi/"), p)
            self.assertNotRegex(p.lower(), "withdraw|transfer|sapi|capital|/asset")
        # ngoại lệ duy nhất ngoài futures: CHỈ ĐỌC quyền của khoá
        self.assertEqual(tc.READ_ONLY_ACCOUNT, {("GET", "/sapi/v1/account/apiRestrictions")})
        t = tc.FuturesTrader("https://example.invalid", "k", "s")
        with self.assertRaises(PermissionError):
            t._raw("POST", "/sapi/v1/capital/withdraw/apply", {}, signed=True)
        with self.assertRaises(PermissionError):
            t._raw("POST", "/fapi/v1/asset/transfer", {}, signed=True)

    def test_signature_matches_binance_docs_example(self):
        q = ("symbol=BTCUSDT&side=BUY&type=LIMIT&quantity=1&price=9000&timeInForce=GTC"
             "&recvWindow=5000&timestamp=1591702613943")
        secret = "2b5eb11e18796d12d88f13dc27dbbd02c2cc51ff7059765ed9821957d82bb4d9"
        self.assertEqual(tc.sign(q, secret), "3c661234138461fcc7a7d8746c6558c9842d4e10870d2ecbedf7777cad694af9")

    def test_secrets_never_in_repr(self):
        t = tc.FuturesTrader("https://x", "MYKEY123", "MYSECRET456")
        self.assertNotIn("MYKEY123", repr(t))
        self.assertNotIn("MYSECRET456", repr(t))
        tg = notifier.Telegram("123:TOKENXYZ", "42")
        self.assertNotIn("TOKENXYZ", repr(tg))
        self.assertEqual(notifier.mask("abc"), "đã điền")

    def test_network_error_message_has_no_signature(self):
        import requests

        class Boom:
            headers = {}

            def request(self, *a, **k):
                raise requests.ConnectionError("https://x/fapi/v1/order?...&signature=deadbeef")
        t = tc.FuturesTrader("https://x", "KEY", "SECRET")
        t.session = Boom()
        with self.assertRaises(tc.NetworkUncertain) as cm:
            t._raw("POST", "/fapi/v1/order", {"symbol": "A"}, signed=True)
        self.assertNotIn("signature", str(cm.exception))
        self.assertNotIn("SECRET", str(cm.exception))

    def test_env_parsing(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, ".env")
            with open(p, "w", encoding="utf-8") as f:
                f.write("# chú thích\nBINANCE_API_KEY = 'abc'\nBINANCE_API_SECRET=\"x=y\"\n\nTELEGRAM_CHAT_ID=5\n")
            os.environ.pop("BINANCE_API_KEY", None)
            vals = notifier.load_env(p)
            self.assertEqual(vals["BINANCE_API_KEY"], "abc")
            self.assertEqual(vals["BINANCE_API_SECRET"], "x=y")
            self.assertEqual(vals["TELEGRAM_CHAT_ID"], "5")


if __name__ == "__main__":
    unittest.main()
