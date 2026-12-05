# -*- coding: utf-8 -*-
import unittest

from coin_nong import luc_mua_ban as L

H = 3_600_000
T = 1_790_000_000_000


def series(fn, n=300, step=300_000):
    return [dict(fn(i), timestamp=T - (n - 1 - i) * step) for i in range(n)]


OI = series(lambda i: {"sumOpenInterest": str(100 + i), "sumOpenInterestValue": str((100 + i) * 2)})
GLOB = series(lambda i: {"longShortRatio": "1.5" if i <= 299 - 288 else "2.5", "longAccount": "0.71"})
TOP = series(lambda i: {"longShortRatio": "1.2"})
TAKER = series(lambda i: {"buySellRatio": "1.3" if i >= 37 else "0.9"}, n=48)


class FakeCli:
    def __init__(self):
        self.calls = 0

    def oi_hist(self, s, p, n):
        self.calls += 1
        return OI

    def global_long_short(self, s, p, n):
        return GLOB

    def top_long_short_position(self, s, p, n):
        return TOP

    def taker_ratio(self, s, p, n):
        return TAKER


class TestLucMuaBan(unittest.TestCase):
    def test_tinh(self):
        c = L.tinh(OI, GLOB, TOP, TAKER)
        self.assertEqual(c["t"], T)
        self.assertAlmostEqual(c["oi24"], 399 / (399 - 288) - 1)
        self.assertAlmostEqual(c["oi4"], 399 / (399 - 48) - 1)
        self.assertAlmostEqual(c["taker1"], (11 * 1.3 + 0.9) / 12)        # 12 bản ghi 5 phút trong 1h (T-1h, T]
        self.assertAlmostEqual(c["glob_d24"], 1.0)
        self.assertAlmostEqual(c["top_d24"], 0.0)
        self.assertIsNone(L.tinh([], [], [], []))

    def test_missing_snapshot(self):
        short = OI[-10:]                                              # không có dữ liệu 24h trước
        c = L.tinh(short, None, None, None)
        self.assertIsNone(c["oi24"])
        self.assertIsNone(c["glob"])

    def test_xep_nhom_and_text(self):
        K = L.load_kiem_chung()
        g = L.xep_nhom({"oi24": 5.0, "glob": 0.1, "taker1": None}, K)
        self.assertEqual(g["oi24"]["nhom"], 5)
        self.assertEqual(g["glob"]["nhom"], 1)
        self.assertNotIn("taker1", g)
        for v in K["chi_so"].values():
            self.assertEqual(len(v["nhom"]), 5)
        txt = " ".join(L.nhan_dinh({"oi24": 0.8, "taker1": 1.3, "glob": 2.4}))
        self.assertIn("OI tăng mạnh", txt)
        self.assertIn("Mua chủ động", txt)
        self.assertIn("LONG", txt)

    def test_cache_and_chart(self):
        cli = FakeCli()
        m = L.LucMuaBan(cli)
        a = m.lay("XUSDT", vol24=1000.0, now=100)
        m.lay("XUSDT", now=200)
        self.assertEqual(cli.calls, 1)                                # bộ đệm 5 phút
        self.assertAlmostEqual(a["oiv_vol"], 798 / 1000.0)
        m.lay("XUSDT", now=500)
        self.assertEqual(cli.calls, 2)
        d = m.bieu_do("XUSDT", "4h")
        self.assertEqual(len(d), 300)
        self.assertTrue(d[0][0] < d[-1][0])


if __name__ == "__main__":
    unittest.main()
