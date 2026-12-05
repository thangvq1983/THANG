# -*- coding: utf-8 -*-
import unittest

from coin_nong import phan_tich as P

try:                                    # chỉ cần cho phần nghiên cứu (bản cài không kèm numpy)
    import numpy as np
    from coin_nong import nghien_cuu_lib as R
except ImportError:
    np = None

H = 3_600_000
STATS = P.load_stats()


def k1h(n=60, start=1.0, pump=0.0, qv=2e6):
    """Nến 1h: giá phẳng rồi tăng `pump` trong 24 nến cuối."""
    out = []
    for i in range(n):
        c = start * (1 + pump * max(0, i - (n - 25)) / 24)
        out.append({"t": i * H, "o": c, "h": c * 1.01, "l": c * 0.99, "c": c, "qv": qv})
    return out


class TestStats(unittest.TestCase):
    def test_file_shape(self):
        self.assertGreater(STATS["so_su_kien"], 1000)
        self.assertIn("", STATS["bang"])
        for c in STATS["bang"].values():
            self.assertTrue(c["n"] >= 40 or c is STATS["bang"][""])
            self.assertEqual(c["max_tang_72"], sorted(c["max_tang_72"]))
        # kết luận nghiên cứu: không chiến lược nào dương ở cả hai giai đoạn với TP2
        for name, v in STATS["chien_luoc"].items():
            a, b = v["TP2.0"]["trong_mau"], v["TP2.0"]["ngoai_mau"]
            self.assertFalse(a["tbR"] > 0 and b["tbR"] > 0, name)

    def test_buckets_match_stats_file(self):
        self.assertEqual([list(x) for x in P.LEVELS[:-1]], STATS["cap"])
        self.assertEqual((P.b_pump(0.49), P.b_pump(0.5), P.b_pump(1.0)), ("30-50", "50-100", "100+"))
        self.assertEqual((P.b_fund(-1e-9), P.b_fund(0.00049), P.b_fund(0.0005)), ("am", "0-0.05", "0.05+"))
        self.assertEqual((P.b_age(59.9), P.b_age(60), P.b_age(365)), ("<60", "60-365", "365+"))
        for k in STATS["bang"]:                # mọi khóa trong file đều tạo được từ các hàm nhóm hiện tại
            for part in filter(None, k.split("|")):
                d, v = part.split("=")
                self.assertIn(v, {"pump": ("30-50", "50-100", "100+"), "fund": ("am", "0-0.05", "0.05+"),
                                  "liq": ("<20M", "20M+"), "age": ("<60", "60-365", "365+")}[d])


class TestLookup(unittest.TestCase):
    def test_backoff_and_prob(self):
        f = {"tang24": 0.4, "funding": 0.0001, "vol24_usdt": 50e6, "tuoi_ngay": 500}
        key, cell = P.lookup(STATS, f)
        self.assertTrue(key.startswith("pump=30-50"))
        self.assertGreaterEqual(cell["n"], 40)
        s = cell["max_tang_72"]
        self.assertAlmostEqual(P.prob_ge(s, -10), 1.0)
        self.assertAlmostEqual(P.prob_ge(s, 100), 0.0)
        self.assertGreaterEqual(P.prob_ge(s, 0.2), P.prob_ge(s, 0.5))
        self.assertIsNone(P.prob_ge([], 0.1))


class TestAnalyze(unittest.TestCase):
    def f(self, **kw):
        f = P.features(k1h(pump=0.45, qv=3e6), 0.0001, 0, 200 * 86_400_000)
        f.update(kw)
        return f

    def test_features_from_closed_candles(self):
        f = self.f()
        self.assertAlmostEqual(f["tang24"], 0.45, places=6)
        self.assertAlmostEqual(f["vol24_usdt"], 72e6)
        self.assertAlmostEqual(f["tuoi_ngay"], 200)
        self.assertIsNone(P.features(k1h(n=20), 0, 0, 0))

    def test_reference_only_never_eligible(self):
        r = P.analyze("XUSDT", self.f(), STATS)
        self.assertEqual(r["ket_luan"], "CHỈ THAM KHẢO")
        self.assertFalse(r["co_cam"])
        s = r["neu_short"]
        self.assertGreater(s["sl"], self.f()["dinh24"])
        self.assertTrue(0 <= s["xac_suat_cham_sl_72h"] <= 1)
        # rủi ro 1% của 1000 USDT: lỗ khi chạm SL (gồm phí) = 10 USDT
        self.assertAlmostEqual(s["gia_tri_lenh_usdt"] * (s["sl_pct"] / 100 + 0.003), 10.0, places=6)

    def test_avoid_rules(self):
        self.assertEqual(P.analyze("X", self.f(funding=0.0006), STATS)["ket_luan"], "KHÔNG SHORT")
        self.assertEqual(P.analyze("X", self.f(vol24_usdt=10e6), STATS)["ket_luan"], "KHÔNG SHORT")
        self.assertIn("CHƯA ĐỦ", P.analyze("X", self.f(tang24=0.27), STATS)["ket_luan"])
        self.assertTrue(P.analyze("X", self.f(tuoi_ngay=20), STATS)["canh_bao"])


class FakeCli:
    def exchange_info(self):
        return {"symbols": [{"symbol": s, "contractType": "PERPETUAL", "quoteAsset": "USDT", "status": "TRADING", "onboardDate": 0}
                            for s in ("HOTUSDT", "CALMUSDT")]}

    def ticker_24h(self):
        return [{"symbol": "HOTUSDT", "priceChangePercent": "48", "lastPrice": "1.5"},
                {"symbol": "CALMUSDT", "priceChangePercent": "2", "lastPrice": "1"}]

    def premium_index_all(self):
        return [{"symbol": "HOTUSDT", "lastFundingRate": "0.0001"}]

    def klines(self, s, iv, limit=200):
        return [[x["t"], x["o"], x["h"], x["l"], x["c"], 0, x["t"] + H - 1, x["qv"]] for x in k1h(pump=0.48, qv=3e6)] + \
               [[60 * H, 1.5, 1.5, 1.5, 1.5, 0, 61 * H - 1, 1e9]]        # nến đang chạy – phải bị bỏ


class TestScan(unittest.TestCase):
    def test_scan_skips_open_candle(self):
        out = P.scan(FakeCli(), STATS, now_ms=60 * H + 10)
        self.assertEqual([c["sym"] for c in out["coin"]], ["HOTUSDT"])
        self.assertAlmostEqual(out["coin"][0]["dac_trung"]["vol24_usdt"], 72e6)
        self.assertFalse(out["loi"])


@unittest.skipIf(np is None, "cần numpy")
class TestSim(unittest.TestCase):
    def test_short_sl_first_and_fees(self):
        # cột: t, o, h, l, c, qv, taker
        a = np.array([[i * H, 100, 101, 99, 100, 1, 0.5] for i in range(10)], dtype=float)
        a[3] = [3 * H, 100, 106, 90, 95, 1, 0.5]              # cùng nến chạm SL và TP -> tính SL
        r = R.sim(a, np.zeros((0, 2)), 2, -1, 105, 2)
        self.assertAlmostEqual(r, (-(105 - 100) - 100 * R.FEE_SLIP) / 5)


if __name__ == "__main__":
    unittest.main()
