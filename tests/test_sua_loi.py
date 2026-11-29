# -*- coding: utf-8 -*-
"""Test các lỗi đã sửa ở đợt kiểm tra toàn bộ (1.15.1)."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import yaml  # noqa: E402

import notifier  # noqa: E402
import signals  # noqa: E402
import trade_plan  # noqa: E402

CFG = yaml.safe_load(open(os.path.join(ROOT, "config_default.yaml"), encoding="utf-8"))


def kl_trend(n, start, step):
    out = []
    for i in range(n):
        c = start + step * i
        out.append({"o": c - step, "h": max(c, c - step) + 0.2, "l": min(c, c - step) - 0.2, "c": c, "v": 1, "T": i})
    return out


class TestPlanSynthetic(unittest.TestCase):
    def test_no_level_never_passes_gates(self):
        # chuỗi đi một chiều: không có kháng cự / hỗ trợ -> vùng và TP là giả định, không được tính "trong vùng" / "R:R đạt"
        for side, kl in (("short", kl_trend(80, 200, -1)), ("pump", kl_trend(80, 100, 1))):
            m = {"_k1c": kl, "price": kl[-1]["c"], "high_24h": None}
            pl = trade_plan.make_plan(m, CFG, side)
            if pl is None:
                continue
            if not pl["tp_that"]:
                self.assertFalse(pl["good_rr"], side)
            if not pl["vung_that"]:
                self.assertFalse(pl["in_zone"], side)

    def test_tp_never_negative(self):
        kl = kl_trend(80, 10, 0.0)
        for i, k in enumerate(kl):       # biến động cực mạnh: ATR ~ 30% giá
            k["h"], k["l"] = 13.0, 7.0
        pl = trade_plan.make_plan({"_k1c": kl, "price": 1.0, "high_24h": None}, CFG, "short")
        if pl:
            self.assertGreater(pl["tp1"], 0)
            self.assertGreater(pl["tp2"], 0)


class TestDedupeCommit(unittest.TestCase):
    def test_not_marked_until_commit(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "da_bao.json")
        dd = signals.Deduper(p, 4)
        items = [({"symbol": "ABCUSDT"}, "SHORT")]
        self.assertEqual(len(dd.fresh(items, 1000, commit=False)), 1)
        # lượt gửi bị lỗi trước khi commit -> lượt sau vẫn báo
        dd2 = signals.Deduper(p, 4)
        self.assertEqual(len(dd2.fresh(items, 1100, commit=False)), 1)
        dd2.commit(items, 1100)
        self.assertEqual(len(signals.Deduper(p, 4).fresh(items, 1200)), 0)


class TestEnvEncodings(unittest.TestCase):
    def test_utf16_and_override(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, ".env")
        with open(p, "w", encoding="utf-16") as f:       # Notepad "Unicode"
            f.write("TELEGRAM_CHAT_ID=123\n# ghi chú tiếng Việt\n")
        self.assertEqual(notifier.read_env(p)["TELEGRAM_CHAT_ID"], "123")
        os.environ["TELEGRAM_CHAT_ID"] = "cu"
        notifier.load_env(p, override=True, keys=["TELEGRAM_CHAT_ID", "GCAL_URL"])
        self.assertEqual(os.environ["TELEGRAM_CHAT_ID"], "123")
        os.environ.pop("TELEGRAM_CHAT_ID", None)


class TestConfigValues(unittest.TestCase):
    def test_check_values(self):
        import app
        import copy
        self.assertEqual(app.check_values(CFG), [])
        bad = copy.deepcopy(CFG)
        bad["watch"]["interval_min"] = "abc"
        self.assertTrue(app.check_values(bad))
        bad["watch"]["interval_min"] = 0
        self.assertTrue(app.check_values(bad))
        bad = copy.deepcopy(CFG)
        bad["app"]["port"] = "8686"
        self.assertTrue(app.check_values(bad))


class TestMcap(unittest.TestCase):
    def test_multiplier_contract_mcap(self):
        import scoring
        with open(scoring.__file__, encoding="utf-8") as f:
            src = f.read()
        self.assertIn('m["mcap_usd"] = circ * price if circ and price else None', src)


if __name__ == "__main__":
    unittest.main()


class TestFallback451(unittest.TestCase):
    def test_switch_on_451(self):
        from unittest import mock
        import binance_client as bc

        class R:
            def __init__(self, code, url, js=None):
                self.status_code, self.url, self._js, self.headers = code, url, js, {}

            def json(self):
                return self._js
        c = bc.BinanceFutures("https://fapi.binance.com", fallback_url="https://www.binance.com")
        calls = []

        def get(url, params=None, timeout=None):
            calls.append(url)
            return R(451, url) if url.startswith("https://fapi") else R(200, url, {"ok": 1})
        c.session.get = get
        with mock.patch("time.sleep"):
            self.assertEqual(c.get("/fapi/v1/time"), {"ok": 1})
        self.assertTrue(calls[-1].startswith("https://www.binance.com"))
        nofb = bc.BinanceFutures("https://fapi.binance.com")
        nofb.session.get = get
        with self.assertRaises(bc.GeoBlockedError):
            nofb.get("/fapi/v1/time")
