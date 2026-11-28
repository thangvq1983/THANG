# -*- coding: utf-8 -*-
"""Test soi sổ lệnh & dòng tiền lớn và việc đưa vào kết luận."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import yaml  # noqa: E402

import mtf_analysis as mt  # noqa: E402
import orderflow as of  # noqa: E402

CFG = yaml.safe_load(open(os.path.join(ROOT, "config_default.yaml"), encoding="utf-8"))
P = CFG["phan_tich"]
OF = dict(of.DEFAULT, **P["so_lenh_dong_tien"])


def book(bid_usd=20000, ask_usd=20000, px=100.0, n=60, step=0.001, ask_wall=None, bid_wall=None):
    bids = [[f"{px * (1 - step * i):.4f}", f"{bid_usd / (px * (1 - step * i)):.6f}"] for i in range(1, n)]
    asks = [[f"{px * (1 + step * i):.4f}", f"{ask_usd / (px * (1 + step * i)):.6f}"] for i in range(1, n)]
    if ask_wall:
        i, usd = ask_wall
        asks[i][1] = f"{usd / float(asks[i][0]):.6f}"
    if bid_wall:
        i, usd = bid_wall
        bids[i][1] = f"{usd / float(bids[i][0]):.6f}"
    return {"bids": bids, "asks": asks}


def trades(n=300, small=500, big_buy=0, big_sell=0, big=100000, px=100.0):
    out, t = [], 1_700_000_000_000
    for i in range(n):
        out.append({"p": str(px), "q": str(small / px), "m": i % 2 == 0, "T": t + i * 1000})
    for j in range(big_buy):
        out.append({"p": str(px), "q": str(big / px), "m": False, "T": t + j * 500})
    for j in range(big_sell):
        out.append({"p": str(px), "q": str(big / px), "m": True, "T": t + j * 700})
    return out


def kl(n, buy_frac, step=0.0):
    out, p = [], 100.0
    for i in range(n):
        c = p * (1 + step)
        out.append({"o": p, "h": max(p, c) * 1.001, "l": min(p, c) * 0.999, "c": c, "v": 1000.0,
                    "qv": 1000.0 * c, "tb": 1000.0 * buy_frac, "T": i})
        p = c
    return out


def top(vals):
    return [{"timestamp": str(i), "longShortRatio": str(v)} for i, v in enumerate(vals)]


class OrderBook(unittest.TestCase):
    def test_balanced(self):
        r = of.orderbook(book(), OF)
        self.assertAlmostEqual(r["imb"], 0, places=2)
        self.assertAlmostEqual(r["score"], 0, places=2)
        self.assertFalse(r["bid_walls"] or r["ask_walls"])

    def test_bid_heavy_positive(self):
        r = of.orderbook(book(bid_usd=60000), OF)
        self.assertGreater(r["imb"], 0.4)
        self.assertGreater(r["score"], 0.4)

    def test_ask_wall_negative(self):
        r = of.orderbook(book(ask_wall=(5, 2_000_000)), OF)
        self.assertEqual(len(r["ask_walls"]), 1)
        self.assertAlmostEqual(r["ask_walls"][0]["dist"], 0.6, places=1)
        self.assertLess(r["wall_score"], -0.9)
        self.assertLess(r["score"], 0)

    def test_short_book_marks_band(self):
        r = of.orderbook(book(n=8), OF)                # chỉ phủ ~0.7%: ±0.5% đủ, ±1% thay bằng phạm vi thực, bỏ ±2%
        self.assertEqual([b["du"] for b in r["bands"]], [True, False])
        self.assertAlmostEqual(r["bands"][1]["pct"], 0.7, places=2)

    def test_liquid_coin_tiny_coverage(self):
        r = of.orderbook(book(n=6, step=0.0001), OF)   # coin bước giá nhỏ: chỉ phủ ±0.05%
        self.assertEqual(len(r["bands"]), 1)
        self.assertLess(r["bands"][0]["pct"], 0.1)
        self.assertFalse(r["bands"][0]["du"])

    def test_bad_top_rows_skipped(self):
        rows = top([1.6] * 20 + [1.5] * 9) + [{"longShortRatio": "1.2"}, {"timestamp": "x"}]
        self.assertIsNotNone(of.top_traders(rows))

    def test_empty(self):
        self.assertIsNone(of.orderbook({"bids": [], "asks": []}, OF))
        self.assertIsNone(of.orderbook(None, OF))


class Flow(unittest.TestCase):
    def test_big_sellers(self):
        r = of.big_trades(trades(big_sell=6, big_buy=1), OF)
        self.assertEqual((r["n_big_buy"], r["n_big_sell"]), (1, 6))
        self.assertLess(r["score"], -0.5)

    def test_big_buyers(self):
        self.assertGreater(of.big_trades(trades(big_buy=6), OF)["score"], 0.5)

    def test_no_big_trades_neutral(self):
        r = of.big_trades(trades(), OF)
        self.assertEqual(r["big_buy"] + r["big_sell"], 0)
        self.assertAlmostEqual(r["score"], 0, places=2)

    def test_too_few(self):
        self.assertIsNone(of.big_trades(trades(n=5), OF))

    def test_cvd_sign(self):
        self.assertGreater(of.cvd(kl(120, 0.6), None)["score"], 0.5)
        self.assertLess(of.cvd(kl(120, 0.4), None)["score"], -0.5)
        self.assertIsNotNone(of.cvd(None, kl(30, 0.5)))          # thiếu 15m thì dùng 1h

    def test_top_traders(self):
        self.assertLess(of.top_traders(top([1.6] * 20 + [1.6, 1.5, 1.45, 1.4, 1.35, 1.3, 1.3, 1.3, 1.3]))["score"], -0.5)
        self.assertIsNone(of.top_traders(top([1.5] * 5)))


class Combined(unittest.TestCase):
    def test_bearish_everything(self):
        r = of.analyze(book(ask_usd=60000, ask_wall=(3, 2_000_000)), trades(big_sell=8), kl(120, 0.4, 0.002), None,
                       top([1.6] * 20 + [1.5, 1.4, 1.35, 1.3, 1.25, 1.2, 1.2, 1.2, 1.2]), OF)
        self.assertLess(r["bias"], -60)
        self.assertIn("BÁN", r["label"])
        self.assertTrue(any("Tường BÁN".lower() in x.lower() for x in r["reasons"]))
        self.assertTrue(any("dòng tiền rút ra" in x for x in r["reasons"]))   # giá tăng mà CVD âm

    def test_partial_data(self):
        r = of.analyze(None, trades(big_buy=6), None, None, None, OF)
        self.assertGreater(r["bias"], 30)
        self.assertIsNone(r["ob_score"])
        self.assertIsNone(of.analyze(None, None, None, None, None, OF))


class InConclusion(unittest.TestCase):
    def setUp(self):
        self.up = [{"o": 100 * 1.003 ** i, "h": 100 * 1.003 ** (i + 1) * 1.002, "l": 100 * 1.003 ** i * 0.998,
                    "c": 100 * 1.003 ** (i + 1), "v": 100} for i in range(210)]

    def test_orderflow_changes_score_and_direction(self):
        Pk = dict(P, khung=["1h", "4h"])
        base = mt.analyze("short", {"1h": self.up, "4h": self.up}, 70, False, Pk)
        bear = {"bias": -80.0, "label": "Dòng tiền nghiêng mạnh BÁN", "reasons": []}
        bull = {"bias": 80.0, "label": "Dòng tiền nghiêng mạnh MUA", "reasons": []}
        rb = mt.analyze("short", {"1h": self.up, "4h": self.up}, 70, False, Pk, bear)
        ru = mt.analyze("short", {"1h": self.up, "4h": self.up}, 70, False, Pk, bull)
        self.assertGreater(rb["score"], base["score"])            # bán mạnh -> có lợi cho short
        self.assertLess(ru["score"], base["score"])
        self.assertLess(rb["parts"]["direction"], base["parts"]["direction"])
        self.assertTrue(any(x.startswith("Sổ lệnh & dòng tiền lớn") for x in rb["reasons"]))
        self.assertIsNone(base["parts"]["of_bias"])

    def test_without_orderflow_old_direction_weights(self):
        conf, wy, cb = 40.0, {"dir": -1, "conf": 0.8}, -20.0
        x, _ = mt.tech_direction(conf, wy, cb, P)
        self.assertAlmostEqual(x, round(0.5 * conf + 0.25 * -80 + 0.25 * cb, 1))

    def test_strong_opposite_flow_downgrades_strong_label(self):
        Pk = dict(P, khung=["1h", "4h"], nguong_huong_manh=1000)     # tắt chốt "hướng ngược chiều" để thử riêng
        down = [{"o": 100 * 0.997 ** i, "h": 100 * 0.997 ** i * 1.002, "l": 100 * 0.997 ** (i + 1) * 0.998,
                 "c": 100 * 0.997 ** (i + 1), "v": 100} for i in range(210)]
        r0 = mt.analyze("short", {"1h": down, "4h": down}, 95, False, Pk)
        self.assertEqual(r0["label"], "SHORT MẠNH")
        r1 = mt.analyze("short", {"1h": down, "4h": down}, 95, False, dict(Pk, nguong_huong_manh=40),
                        {"bias": 90.0, "label": "Dòng tiền nghiêng mạnh MUA", "reasons": []})
        self.assertNotEqual(r1["label"], "SHORT MẠNH")


if __name__ == "__main__":
    unittest.main()
