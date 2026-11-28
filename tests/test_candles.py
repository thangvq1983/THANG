# -*- coding: utf-8 -*-
"""Test nhận diện mô hình nến: mỗi mô hình được dựng sau xu hướng phù hợp và phải được nhận đúng tên, hướng, bối cảnh."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import candles as cd  # noqa: E402


def k(o, h, l, c, v=100):
    return {"o": o, "h": h, "l": l, "c": c, "v": v}


def down(n=14, p=100.0):
    out = []
    for _ in range(n):
        c = p * 0.99
        out.append(k(p, p * 1.002, c * 0.998, c))
        p = c
    return out, p


def up(n=14, p=100.0):
    out = []
    for _ in range(n):
        c = p * 1.01
        out.append(k(p, c * 1.002, p * 0.998, c))
        p = c
    return out, p


def names(kl):
    return {(r["en"], r["dir"], r["context"]) for r in cd.detect(kl)}


class BullishReversal(unittest.TestCase):
    def test_hammer(self):
        kl, p = down()
        kl.append(k(p, p * 1.0055, p * 0.98, p * 1.005))
        self.assertIn(("Hammer", 1, True), names(kl))
        self.assertNotIn("Hanging Man", {n[0] for n in names(kl)})

    def test_inverted_hammer(self):
        kl, p = down()
        kl.append(k(p, p * 1.025, p * 0.9997, p * 1.005))
        self.assertIn(("Inverted Hammer", 1, True), names(kl))

    def test_dragonfly(self):
        kl, p = down()
        kl.append(k(p, p * 1.0002, p * 0.98, p * 1.0001))
        self.assertIn(("Dragonfly Doji", 1, True), names(kl))

    def test_engulfing(self):
        kl, p = down()
        kl += [k(p, p * 1.001, p * 0.989, p * 0.99), k(p * 0.989, p * 1.006, p * 0.988, p * 1.005)]
        self.assertIn(("Bullish Engulfing", 1, True), names(kl))

    def test_harami(self):
        kl, p = down()
        kl += [k(p, p * 1.001, p * 0.979, p * 0.98), k(p * 0.984, p * 0.989, p * 0.983, p * 0.988)]
        self.assertIn(("Bullish Harami", 1, True), names(kl))

    def test_piercing(self):
        kl, p = down()
        kl += [k(p, p * 1.001, p * 0.979, p * 0.98), k(p * 0.978, p * 0.993, p * 0.977, p * 0.992)]
        self.assertIn(("Piercing Line", 1, True), names(kl))

    def test_tweezer_bottom(self):
        kl, p = down()
        kl += [k(p, p * 1.001, p * 0.985, p * 0.99), k(p * 0.99, p * 1.004, p * 0.985, p * 1.003)]
        self.assertIn(("Tweezer Bottom", 1, True), names(kl))

    def test_morning_star(self):
        kl, p = down()
        kl += [k(p, p * 1.001, p * 0.979, p * 0.98), k(p * 0.979, p * 0.981, p * 0.976, p * 0.9775),
               k(p * 0.978, p * 0.996, p * 0.977, p * 0.995)]
        self.assertIn(("Morning Star", 1, True), names(kl))

    def test_three_white_soldiers(self):
        kl, p = down()
        b = p
        kl += [k(b, b * 1.0105, b * 0.999, b * 1.01), k(b * 1.005, b * 1.0205, b * 1.004, b * 1.02),
               k(b * 1.015, b * 1.0305, b * 1.014, b * 1.03)]
        self.assertIn(("Three White Soldiers", 1, True), names(kl))

    def test_three_inside_up(self):
        kl, p = down()
        kl += [k(p, p * 1.001, p * 0.979, p * 0.98), k(p * 0.984, p * 0.989, p * 0.983, p * 0.988),
               k(p * 0.988, p * 1.004, p * 0.987, p * 1.003)]
        self.assertIn(("Three Inside Up", 1, True), names(kl))


class BearishReversal(unittest.TestCase):
    def test_shooting_star_and_hanging_man(self):
        kl, p = up()
        kl.append(k(p, p * 1.02, p * 0.9947, p * 0.995))
        self.assertIn(("Shooting Star", -1, True), names(kl))
        kl2, p2 = up()
        kl2.append(k(p2, p2 * 1.0055, p2 * 0.98, p2 * 1.005))          # hình búa sau nhịp tăng
        got = {n[0] for n in names(kl2)}
        self.assertIn("Hanging Man", got)
        self.assertNotIn("Hammer", got)

    def test_gravestone(self):
        kl, p = up()
        kl.append(k(p, p * 1.02, p * 0.9998, p * 0.9999))
        self.assertIn(("Gravestone Doji", -1, True), names(kl))

    def test_engulfing(self):
        kl, p = up()
        kl += [k(p, p * 1.011, p * 0.999, p * 1.01), k(p * 1.011, p * 1.012, p * 0.994, p * 0.995)]
        self.assertIn(("Bearish Engulfing", -1, True), names(kl))

    def test_dark_cloud(self):
        kl, p = up()
        kl += [k(p, p * 1.021, p * 0.999, p * 1.02), k(p * 1.022, p * 1.023, p * 1.007, p * 1.008)]
        self.assertIn(("Dark Cloud Cover", -1, True), names(kl))

    def test_evening_star(self):
        kl, p = up()
        kl += [k(p, p * 1.021, p * 0.999, p * 1.02), k(p * 1.021, p * 1.024, p * 1.019, p * 1.0225),
               k(p * 1.022, p * 1.023, p * 1.004, p * 1.005)]
        self.assertIn(("Evening Star", -1, True), names(kl))

    def test_three_black_crows(self):
        kl, p = up()
        b = p
        kl += [k(b, b * 1.001, b * 0.9895, b * 0.99), k(b * 0.995, b * 0.996, b * 0.9795, b * 0.98),
               k(b * 0.985, b * 0.986, b * 0.9695, b * 0.97)]
        self.assertIn(("Three Black Crows", -1, True), names(kl))

    def test_tweezer_top(self):
        kl, p = up()
        kl += [k(p, p * 1.015, p * 0.999, p * 1.01), k(p * 1.01, p * 1.015, p * 0.996, p * 0.997)]
        self.assertIn(("Tweezer Top", -1, True), names(kl))


class Continuation(unittest.TestCase):
    def test_rising_three(self):
        kl, p = up()
        kl += [k(p, p * 1.031, p * 0.999, p * 1.03), k(p * 1.028, p * 1.029, p * 1.02, p * 1.022),
               k(p * 1.022, p * 1.024, p * 1.015, p * 1.017), k(p * 1.017, p * 1.019, p * 1.01, p * 1.012),
               k(p * 1.012, p * 1.046, p * 1.011, p * 1.045)]
        self.assertIn(("Rising Three Methods", 1, True), names(kl))

    def test_marubozu(self):
        kl, p = up()
        kl.append(k(p, p * 1.03, p, p * 1.03))
        self.assertIn(("Bullish Marubozu", 1, True), names(kl))


class MorePatterns(unittest.TestCase):
    def test_three_outside_down(self):
        kl, p = up()
        kl += [k(p, p * 1.011, p * 0.999, p * 1.01), k(p * 1.011, p * 1.012, p * 0.994, p * 0.995),
               k(p * 0.995, p * 0.996, p * 0.984, p * 0.985)]
        self.assertIn(("Three Outside Down", -1, True), names(kl))

    def test_falling_three(self):
        kl, p = down()
        kl += [k(p, p * 1.001, p * 0.969, p * 0.97), k(p * 0.972, p * 0.98, p * 0.971, p * 0.978),
               k(p * 0.978, p * 0.985, p * 0.976, p * 0.983), k(p * 0.983, p * 0.99, p * 0.981, p * 0.988),
               k(p * 0.988, p * 0.989, p * 0.954, p * 0.955)]
        self.assertIn(("Falling Three Methods", -1, True), names(kl))

    def test_harami_cross(self):
        kl, p = up()
        kl += [k(p, p * 1.021, p * 0.999, p * 1.02), k(p * 1.01, p * 1.013, p * 1.007, p * 1.0101)]
        self.assertIn(("Bearish Harami Cross", -1, True), names(kl))

    def test_morning_doji_star_and_abandoned_baby(self):
        kl, p = down()
        kl += [k(p, p * 1.001, p * 0.979, p * 0.98), k(p * 0.978, p * 0.979, p * 0.976, p * 0.97801),
               k(p * 0.979, p * 0.996, p * 0.978, p * 0.995)]
        self.assertIn(("Morning Doji Star", 1, True), names(kl))
        kl2, p2 = down()
        kl2 += [k(p2, p2 * 1.001, p2 * 0.979, p2 * 0.98), k(p2 * 0.975, p2 * 0.976, p2 * 0.973, p2 * 0.97502),
                k(p2 * 0.978, p2 * 0.996, p2 * 0.977, p2 * 0.995)]
        self.assertIn(("Bullish Abandoned Baby", 1, True), names(kl2))


class Scoring(unittest.TestCase):
    def test_indecision_is_neutral(self):
        kl, p = up()
        kl.append(k(p, p * 1.01, p * 0.99, p * 1.0001))
        pats = cd.detect(kl)
        self.assertTrue(any(r["dir"] == 0 for r in pats))
        self.assertAlmostEqual(cd.score([r for r in pats if r["dir"] == 0]), 0.0)

    def test_wrong_context_weaker(self):
        flat = [k(100, 100.5, 99.5, 100) for _ in range(14)]
        flat.append(k(100, 100.55, 98, 100.5))                           # búa nhưng không có nhịp giảm trước
        h = [r for r in cd.detect(flat) if r["en"] == "Hammer"]
        self.assertTrue(h and not h[0]["context"])
        kl, p = down()
        kl.append(k(p, p * 1.0055, p * 0.98, p * 1.005))
        h2 = [r for r in cd.detect(kl) if r["en"] == "Hammer"]
        self.assertGreater(h2[0]["strength"], h[0]["strength"])

    def test_age_decay_and_volume(self):
        kl, p = down()
        kl.append(k(p, p * 1.0055, p * 0.98, p * 1.005, v=100))
        fresh = [r for r in cd.detect(kl) if r["en"] == "Hammer"][0]["strength"]
        kl_v, _ = down()
        kl_v.append(k(p, p * 1.0055, p * 0.98, p * 1.005, v=500))
        self.assertGreater([r for r in cd.detect(kl_v) if r["en"] == "Hammer"][0]["strength"], fresh)
        kl.append(k(p * 1.005, p * 1.007, p * 1.003, p * 1.006))
        old = [r for r in cd.detect(kl) if r["en"] == "Hammer" and r["ago"] == 1]
        self.assertTrue(old and old[0]["strength"] < fresh)

    def test_score_signs(self):
        kl, p = up()
        kl += [k(p, p * 1.011, p * 0.999, p * 1.01), k(p * 1.011, p * 1.012, p * 0.994, p * 0.995)]
        self.assertLess(cd.score(cd.detect(kl)), 0)
        kl2, p2 = down()
        kl2 += [k(p2, p2 * 1.001, p2 * 0.989, p2 * 0.99), k(p2 * 0.989, p2 * 1.006, p2 * 0.988, p2 * 1.005)]
        self.assertGreater(cd.score(cd.detect(kl2)), 0)

    def test_random_noise_bounded(self):
        random.seed(5)
        p, kl = 100.0, []
        for _ in range(300):
            o = p
            p *= 1 + random.gauss(0, 0.01)
            kl.append(k(o, max(o, p) * (1 + random.random() * 0.005), min(o, p) * (1 - random.random() * 0.005), p))
            s = cd.score(cd.detect(kl[-30:]))
            self.assertTrue(-1 <= s <= 1)


if __name__ == "__main__":
    unittest.main()
