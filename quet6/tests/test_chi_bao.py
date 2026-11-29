# -*- coding: utf-8 -*-
"""Test chỉ báo của công cụ quét 6 tiêu chí (so với giá trị tính tay / tính chất đã biết)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from quet6 import indicators as ind  # noqa: E402


def candles(closes, spread=0.5, vols=None):
    out = []
    for i, c in enumerate(closes):
        o = closes[i - 1] if i else c
        out.append({"o": o, "h": max(o, c) + spread, "l": min(o, c) - spread, "c": c, "v": (vols or [100] * len(closes))[i]})
    return out


def zigzag(points, step=1.0):
    """Nối các điểm bằng đường thẳng -> chuỗi giá có đỉnh/đáy rõ ràng."""
    out = [points[0]]
    for a, b in zip(points[:-1], points[1:]):
        n = max(int(abs(b - a) / step), 1)
        out += [a + (b - a) * (i + 1) / n for i in range(n)]
    return out


class TestEmaRsiMacdAtr(unittest.TestCase):
    def test_ema_constant_and_seed(self):
        e = ind.ema([5.0] * 30, 10)
        self.assertIsNone(e[8])
        self.assertAlmostEqual(e[9], 5.0)
        self.assertAlmostEqual(e[-1], 5.0)

    def test_ema_known_values(self):
        e = ind.ema([1, 2, 3, 4, 5], 3)     # mồi SMA(1,2,3)=2; k=0.5 -> 3, 4
        self.assertEqual(e[2:], [2.0, 3.0, 4.0])

    def test_rsi_extremes(self):
        self.assertAlmostEqual(ind.rsi(list(range(1, 40)), 14)[-1], 100.0)
        self.assertAlmostEqual(ind.rsi(list(range(40, 1, -1)), 14)[-1], 0.0)
        self.assertAlmostEqual(ind.rsi([10.0] * 30, 14)[-1], 50.0)

    def test_rsi_wilder_reference(self):
        # chuỗi ví dụ kinh điển của Wilder: RSI(14) tại điểm thứ 15 ≈ 70.53
        x = [44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84, 46.08, 45.89, 46.03, 45.61, 46.28, 46.28]
        self.assertAlmostEqual(ind.rsi(x, 14)[-1], 70.53, delta=0.1)

    def test_macd_sign(self):
        up = [100 + i for i in range(80)]
        m, s, h = ind.macd(up)
        self.assertGreater(m[-1], 0)
        self.assertIsNotNone(s[-1])
        dn = [200 - i for i in range(80)]
        self.assertLess(ind.macd(dn)[0][-1], 0)

    def test_atr_constant_range(self):
        cs = [{"o": 10, "h": 11, "l": 9, "c": 10, "v": 1} for _ in range(40)]
        self.assertAlmostEqual(ind.atr(cs, 14)[-1], 2.0)

    def test_vol_ratio(self):
        cs = candles([10] * 21, vols=[100] * 20 + [300])
        self.assertAlmostEqual(ind.vol_ratio(cs, 20), 3.0)


class TestStructure(unittest.TestCase):
    def test_pivots(self):
        cs = candles(zigzag([10, 20, 12, 25, 15], 1.0), spread=0)
        hs, ls = ind.pivots(cs, 3)
        self.assertEqual([round(p) for _, p in hs], [20, 25])
        self.assertEqual([round(p) for _, p in ls], [12])

    def test_uptrend_hh_hl(self):
        cs = candles(zigzag([10, 20, 14, 26, 18, 30, 27], 1.0), spread=0)
        st = ind.structure(cs, 3, 3)
        self.assertTrue(st["hh"] and st["hl"])
        self.assertEqual(st["xu_huong"], "tang")

    def test_downtrend_lh_ll(self):
        cs = candles(zigzag([30, 20, 26, 15, 22, 10, 13], 1.0), spread=0)
        st = ind.structure(cs, 3, 3)
        self.assertTrue(st["lh"] and st["ll"])
        self.assertEqual(st["xu_huong"], "giam")

    def test_break_down(self):
        # đáy swing gần nhất 14; 2 nến cuối đóng cửa thủng 14 -> phá cấu trúc giảm
        cs = candles(zigzag([10, 20, 14, 24, 18], 1.0) + [16, 13], spread=0)
        st = ind.structure(cs, 3, 3)
        self.assertTrue(st["pha_xuong"])
        self.assertFalse(st["pha_len"])

    def test_break_up(self):
        cs = candles(zigzag([30, 20, 26, 16, 22], 1.0) + [24, 27], spread=0)
        st = ind.structure(cs, 3, 3)
        self.assertTrue(st["pha_len"])
        self.assertFalse(st["pha_xuong"])

    def test_old_break_not_counted(self):
        cs = candles(zigzag([10, 20, 14, 24, 18], 1.0) + [16, 13] + [13] * 10, spread=0)
        self.assertFalse(ind.structure(cs, 3, 3)["pha_xuong"])


class TestDivergenceLevels(unittest.TestCase):
    def test_bearish_divergence(self):
        # đỉnh sau cao hơn nhưng lên chậm (RSI thấp hơn)
        x = zigzag([10, 30], 1.0) + zigzag([30, 20], 1.0)[1:] + zigzag([20, 31], 0.25)[1:] + zigzag([31, 25], 1.0)[1:]
        cs = candles(x, spread=0)
        d = ind.rsi_divergence(cs, ind.rsi([c["c"] for c in cs], 14), 3, 200)
        self.assertTrue(d["giam"])
        self.assertFalse(d["tang"])

    def test_bullish_divergence(self):
        x = zigzag([40, 20], 1.0) + zigzag([20, 30], 1.0)[1:] + zigzag([30, 19], 0.25)[1:] + zigzag([19, 25], 1.0)[1:]
        cs = candles(x, spread=0)
        d = ind.rsi_divergence(cs, ind.rsi([c["c"] for c in cs], 14), 3, 200)
        self.assertTrue(d["tang"])
        self.assertFalse(d["giam"])

    def test_levels(self):
        cs = candles(zigzag([10, 20, 12, 25, 15, 18], 1.0), spread=0)
        sup, res = ind.levels([cs], 16.5, 3)
        self.assertEqual(round(sup[0]), 15)
        self.assertEqual(round(res[0]), 20)
        self.assertTrue(all(s < 16.5 for s in sup) and all(r > 16.5 for r in res))

    def test_pct(self):
        self.assertAlmostEqual(ind.pct(110, 100), 10.0)
        self.assertIsNone(ind.pct(1, 0))


if __name__ == "__main__":
    unittest.main()
