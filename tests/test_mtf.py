# -*- coding: utf-8 -*-
"""Test phân tích đa khung, chỉ báo mới và nhận diện Wyckoff."""
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import yaml  # noqa: E402

import indicators as ind  # noqa: E402
import mtf_analysis as mt  # noqa: E402

P = yaml.safe_load(open(os.path.join(ROOT, "config_default.yaml"), encoding="utf-8"))["phan_tich"]


def k(o, h, l, c, v=100):
    return {"o": o, "h": h, "l": l, "c": c, "v": v}


def trend(n, start, step, vol=0.004, seed=1):
    random.seed(seed)
    out, p = [], start
    for _ in range(n):
        o = p
        p *= (1 + step + random.gauss(0, vol))
        out.append(k(o, max(o, p) * 1.003, min(o, p) * 0.997, p, 100 + random.random() * 20))
    return out


def distribution(stage):
    """Cấu trúc phân phối dựng tay: tăng mạnh -> BC -> AR -> ST -> (UTAD) -> (SOW -> LPSY)."""
    kl, p = [], 100.0
    for _ in range(60):
        o = p
        p *= 1.006
        kl.append(k(o, p * 1.004, o * 0.996, p))
    seg = [k(p, p * 1.05, p * 0.99, p * 1.03, 400)]
    top, c = p * 1.05, p * 1.03
    for t in [0.97, 0.94, 0.92, 0.91, 0.92]:
        seg.append(k(c, c * 1.005, top * t * 0.995, top * t, 150))
        c = top * t
    for t in [0.94, 0.96, 0.98, 0.995]:
        seg.append(k(c, top * t, c * 0.995, top * t * 0.995, 80))
        c = top * t * 0.995
    for _ in range(15):
        seg.append(k(c, c * 1.01, c * 0.99, c, 90))
    if stage >= 3:
        seg.append(k(c, top * 1.02, c * 0.99, top * 0.97, 260))
        c = top * 0.97
    if stage >= 4:
        for t in [0.95, 0.93, 0.92]:
            seg.append(k(c, c * 1.003, top * t * 0.995, top * t, 120))
            c = top * t
        seg.append(k(c, c * 1.002, top * 0.88, top * 0.885, 300))
        c = top * 0.885
        seg.append(k(c, top * 0.905, c * 0.995, top * 0.895, 60))
        c = top * 0.895
    while len(seg) < 60:
        seg.append(k(c, c * 1.006, c * 0.994, c, 90))
    return kl + seg


def flip(kl):
    return [k(200 - x["o"], 200 - x["l"], 200 - x["h"], 200 - x["c"], x["v"]) for x in kl]


class TestIndicators(unittest.TestCase):
    def test_constant_series(self):
        self.assertEqual(ind.ema([5.0] * 30, 10)[-1], 5.0)
        self.assertEqual(ind.macd([5.0] * 60)[2][-1], 0.0)
        self.assertEqual(ind.percent_b([5.0] * 30)[-1], 0.5)

    def test_ema_known_value(self):
        # EMA3 của 1..5: khởi tạo SMA(1,2,3)=2, rồi 2*0.5+4*0.5=3, 3*0.5+5*0.5=4
        self.assertEqual(ind.ema([1, 2, 3, 4, 5], 3), [None, None, 2.0, 3.0, 4.0])

    def test_adx_direction(self):
        up = trend(120, 100, 0.01, vol=0.002)
        a, p, m = ind.adx([x["h"] for x in up], [x["l"] for x in up], [x["c"] for x in up])
        self.assertGreater(p[-1], m[-1])
        self.assertGreater(a[-1], 25)

    def test_stoch_rsi_range(self):
        kk, dd = ind.stoch_rsi([x["c"] for x in trend(200, 100, 0.0, vol=0.01)])
        vals = [x for x in kk + dd if x is not None]
        self.assertTrue(all(0 <= x <= 100 for x in vals))


class TestTimeframes(unittest.TestCase):
    def test_downtrend_negative(self):
        r = mt.analyze_tf(trend(210, 100, -0.004), "1h", P)
        self.assertLess(r["score"], -0.3)
        self.assertEqual(r["trend"], "GIẢM")

    def test_uptrend_positive(self):
        r = mt.analyze_tf(trend(210, 100, 0.004), "4h", P)
        self.assertGreater(r["score"], 0.3)
        self.assertEqual(r["trend"], "TĂNG")

    def test_no_ema200_text_without_200_candles(self):
        r = mt.analyze_tf(trend(120, 100, 0.006), "1d", P)
        txt = " ".join(t for _, _, t in r["signals"])
        self.assertNotIn("200", txt.replace("EMA20", ""))

    def test_short_history(self):
        self.assertEqual(mt.analyze_tf(trend(30, 100, 0), "1d", P)["score"], 0.0)

    def test_confluence_weights(self):
        per = [{"tf": "15m", "score": 1.0, "signals": [1], "trend": "TĂNG"},
               {"tf": "1d", "score": -1.0, "signals": [1], "trend": "GIẢM"}]
        conf, down, up, n = mt.confluence(per, P["trong_so_khung"])
        self.assertLess(conf, 0)                        # khung ngày nặng hơn khung 15 phút
        self.assertEqual((down, up, n), (1, 1, 2))


class TestWyckoff(unittest.TestCase):
    def test_phases(self):
        exp = {2: ("B", ["BC", "AR", "ST"]), 3: ("C", ["BC", "AR", "ST", "UTAD"]),
               4: ("D", ["BC", "AR", "ST", "UTAD", "SOW", "LPSY"])}
        for stage, (phase, names) in exp.items():
            w = mt.wyckoff(distribution(stage), P, "1h")
            self.assertIsNotNone(w, stage)
            self.assertEqual(w["kind"], "phan_phoi")
            self.assertEqual(w["phase"], phase)
            self.assertEqual([e[0] for e in w["events"]], names)

    def test_accumulation_mirror(self):
        w = mt.wyckoff(flip(distribution(4)), P, "4h")
        self.assertEqual(w["kind"], "tich_luy")
        self.assertEqual([e[0] for e in w["events"]], ["SC", "AR", "ST", "Spring", "SOS", "LPS"])
        self.assertLess(w["support"], w["resistance"])

    def test_few_false_positives_on_random_walk(self):
        hits = 0
        for sd in range(150):
            random.seed(sd)
            p, kl = 100.0, []
            for _ in range(210):
                o = p
                p *= 1 + random.gauss(0, 0.01)
                kl.append(k(o, max(o, p) * 1.003, min(o, p) * 0.997, p, 100 + random.random() * 80))
            hits += mt.wyckoff(kl, P, "1h") is not None
        self.assertLessEqual(hits, 3)                    # <= 2% báo nhầm


class TestConclusion(unittest.TestCase):
    def test_danger_forces_no(self):
        res = mt.analyze("short", {"1h": distribution(4), "4h": distribution(4)}, 90, True, dict(P, khung=["1h", "4h"]))
        self.assertTrue(res["label"].startswith("KHÔNG"))
        self.assertLessEqual(res["score"], 30)

    def test_distribution_supports_short(self):
        d = distribution(4)
        res = mt.analyze("short", {"1h": d, "4h": d}, 70, False, dict(P, khung=["1h", "4h"]))
        self.assertIn(res["label"], ("SHORT MẠNH", "CÂN NHẮC SHORT"))
        self.assertGreater(res["parts"]["wy_part"], 60)

    def test_accumulation_against_short(self):
        a = flip(distribution(4))
        res = mt.analyze("short", {"1h": a, "4h": a}, 70, False, dict(P, khung=["1h", "4h"]))
        self.assertLess(res["parts"]["wy_part"], 50)

    def test_candles_in_conclusion(self):
        d = distribution(4)
        last = d[-1]["c"]
        bear = d[:-2] + [k(last, last * 1.011, last * 0.999, last * 1.01),
                         k(last * 1.011, last * 1.012, last * 0.994, last * 0.995)]   # nhấn chìm giảm ở cuối
        res = mt.analyze("short", {"1h": bear, "4h": bear}, 70, False, dict(P, khung=["1h", "4h"]))
        self.assertIn("candle_bias", res["parts"])
        self.assertTrue(any(r.startswith("Mô hình nến") for r in res["reasons"]))
        self.assertTrue(any(r.startswith("Hướng kỹ thuật") for r in res["reasons"]))

    def test_strong_opposite_direction_caps_label(self):
        up_ = [k(100 * 1.01 ** i, 100 * 1.01 ** i * 1.012, 100 * 1.01 ** i * 0.999, 100 * 1.01 ** (i + 1)) for i in range(210)]
        res = mt.analyze("short", {"1h": up_, "4h": up_, "1d": up_}, 95, False, dict(P, khung=["1h", "4h", "1d"]))
        self.assertIn("LONG", res["parts"]["direction_label"])
        self.assertNotIn(res["label"], ("SHORT MẠNH", "CÂN NHẮC SHORT"))


class NoContradiction(unittest.TestCase):
    def test_long_label_never_with_short_lean(self):
        """Điểm bộ quét cao nhưng xu hướng các khung đang GIẢM: không được ra nhãn LONG MẠNH / CÂN NHẮC LONG."""
        for step in (-0.002, -0.004, -0.006):
            d = trend(210, 100, step)
            res = mt.analyze("pump", {"1h": d, "4h": d, "1d": d}, 95, False, dict(P, khung=["1h", "4h", "1d"]))
            if res["parts"]["direction"] <= -P["nguong_huong"]:
                self.assertNotIn(res["label"], ("LONG MẠNH", "CÂN NHẮC LONG"), (step, res["parts"]["direction"]))

    def test_short_label_never_with_long_lean(self):
        for step in (0.002, 0.004, 0.006):
            u = trend(210, 100, step)
            res = mt.analyze("short", {"1h": u, "4h": u, "1d": u}, 95, False, dict(P, khung=["1h", "4h", "1d"]))
            if res["parts"]["direction"] >= P["nguong_huong"]:
                self.assertNotIn(res["label"], ("SHORT MẠNH", "CÂN NHẮC SHORT"), (step, res["parts"]["direction"]))


if __name__ == "__main__":
    unittest.main()
