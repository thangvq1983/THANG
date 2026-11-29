# -*- coding: utf-8 -*-
"""Test tải dữ liệu: thử lại khi 429, chuyển địa chỉ khi 451, bộ nhớ đệm, chỉ giữ nến đã đóng."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from quet6 import data  # noqa: E402
from quet6.main import load_config  # noqa: E402

CFG = load_config()


class R:
    def __init__(self, code, js=None, headers=None):
        self.status_code, self._js, self.headers, self.text = code, js, headers or {}, ""

    def json(self):
        return self._js


class TestDuLieu(unittest.TestCase):
    def make(self, responses):
        dl = data.DuLieu(CFG)
        dl.pause = 0
        calls = []

        def get(url, params=None, timeout=None):
            calls.append(url)
            return responses.pop(0)
        dl.s.get = get
        return dl, calls

    @mock.patch("time.sleep")
    def test_retry_429_with_retry_after(self, sl):
        dl, calls = self.make([R(429, headers={"Retry-After": "3"}), R(200, [1])])
        self.assertEqual(dl.get("/fapi/v1/x"), [1])
        self.assertEqual(len(calls), 2)
        self.assertTrue(any(abs(c.args[0] - 3) < 0.5 for c in sl.call_args_list))

    @mock.patch("time.sleep")
    def test_451_switch_base(self, sl):
        dl, calls = self.make([R(451), R(200, {"ok": 1})])
        self.assertEqual(dl.get("/fapi/v1/x"), {"ok": 1})
        self.assertTrue(calls[0].startswith("https://fapi.binance.com"))
        self.assertTrue(calls[1].startswith("https://www.binance.com"))

    @mock.patch("time.sleep")
    def test_cache(self, sl):
        dl, calls = self.make([R(200, {"symbols": []})])
        dl.exchange_info()
        dl.exchange_info()
        self.assertEqual(len(calls), 1)

    @mock.patch("time.sleep")
    def test_gives_up(self, sl):
        dl, calls = self.make([R(500)] * 10)
        with self.assertRaises(data.BinanceLoi):
            dl.get("/fapi/v1/x")
        self.assertEqual(len(calls), CFG["api"]["thu_lai_toi_da"])

    def test_no_api_key_header(self):
        dl = data.DuLieu(CFG)
        self.assertNotIn("X-MBX-APIKEY", dl.s.headers)

    def test_parse_klines_drops_open_candle(self):
        raw = [[0, "1", "2", "0.5", "1.5", "10", 999, "15"], [1000, "1.5", "2", "1", "1.8", "5", 1999, "9"]]
        out = data.parse_klines(raw, now_ms=1500)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["c"], 1.5)


if __name__ == "__main__":
    unittest.main()
