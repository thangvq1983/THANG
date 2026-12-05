# -*- coding: utf-8 -*-
import json
import os
import unittest

from coin_nong import du_bao as DB
from coin_nong import thi_truong as TT

H = 3_600_000
M = DB.load_model()


class TestDuBao(unittest.TestCase):
    def test_score_matches_numpy_research(self):
        d = json.load(open(os.path.join(os.path.dirname(__file__), "mau_du_bao.json")))
        k = [{"o": a, "h": b, "l": c, "c": e, "qv": f, "tb": g} for a, b, c, e, f, g in d["k"]]
        self.assertAlmostEqual(DB.score(DB.features(k, d["btc24"]), M), d["score"], places=8)
        self.assertIsNone(DB.features(k[:700]))

    def test_calib_monotone_and_range(self):
        lo, hi = DB.calib(-50, M), DB.calib(50, M)
        self.assertLess(lo["tang30"], hi["tang30"])
        self.assertGreater(hi["giam20"], hi["goc_giam20"])          # điểm cao = biến động cả hai chiều
        self.assertTrue(DB.trong_pham_vi(0.0, M) and not DB.trong_pham_vi(-0.2, M) and not DB.trong_pham_vi(0.3, M))


def candles(n, start, path):
    """path(i) -> giá đóng; nến 1h liên tục kết thúc trước start."""
    out = []
    for i in range(n):
        c = path(i)
        out.append({"t": start - (n - i) * H, "o": c, "h": c * 1.01, "l": c * 0.99, "c": c, "qv": 3e6, "tb": 1.5e6})
    return out


class TestQuyTac(unittest.TestCase):
    def test_su_kien_va_gay_cau_truc(self):
        k = candles(100, 1000 * H, lambda i: 1.0 if i < 60 else 1.5 if i < 70 else 1.2)
        i0 = TT.su_kien_gan(k)
        self.assertEqual(i0, 60)
        broke, pk = TT.gay_cau_truc(k, i0)
        self.assertTrue(broke)
        self.assertIsNone(TT.su_kien_gan(candles(100, 1000 * H, lambda i: 1.0)))


class FakeCli:
    def __init__(self, now):
        self.now = now
        self.paths = {"BTCUSDT": lambda i: 50000.0, "HOTUSDT": lambda i: 1.0 if i < 745 else 1.6,
                      "OLDUSDT": lambda i: 1.0 if i < 700 else 1.4 if i < 705 else 1.05, "CALMUSDT": lambda i: 2.0 + 0.001 * (i % 5)}

    def exchange_info(self):
        return {"symbols": [{"symbol": s, "contractType": "PERPETUAL", "quoteAsset": "USDT", "status": "TRADING", "onboardDate": 0}
                            for s in self.paths]}

    def klines(self, s, iv, limit=100):
        k = candles(760, (self.now // H) * H, self.paths[s])[-limit:]
        return [[x["t"], x["o"], x["h"], x["l"], x["c"], 0, x["t"] + H - 1, x["qv"], 0, 0, x["tb"]] for x in k]

    def ticker_24h(self):
        return [{"symbol": s, "lastPrice": str(p(759)), "priceChangePercent": "1", "quoteVolume": "9e7"} for s, p in self.paths.items()]

    def premium_index_all(self):
        return [{"symbol": "HOTUSDT", "lastFundingRate": "0.0001"}]


class TestThiTruong(unittest.TestCase):
    def test_lists_and_plans(self):
        now = 2_000_000 * H + 60_000
        tt = TT.ThiTruong(FakeCli(now))
        o = tt.update(now)
        self.assertEqual([r["sym"] for r in o["dang_nong"]], ["HOTUSDT"])
        self.assertEqual([r["sym"] for r in o["da_nong"]], ["OLDUSDT"])   # tăng nóng 59 giờ trước, đã rời đỉnh
        x = o["da_nong"][0]
        self.assertEqual(x["gio_tu_su_kien"], 59)
        self.assertTrue(x["gay_cau_truc"])
        self.assertAlmostEqual(x["cach_dinh"], 1.05 / (1.4 * 1.01) - 1)
        self.assertIn("CALMUSDT", [r["sym"] for r in o["sap_nong"]])
        self.assertEqual(len(o["tat_ca"]), 4)
        d = tt.chi_tiet("HOTUSDT")
        self.assertEqual(d["info"]["danh_sach"], "dang_nong")
        L, S = d["ke_hoach"]["LONG"], d["ke_hoach"]["SHORT"]
        self.assertLess(L["sl"], L["vao"])
        self.assertGreater(S["sl"], d["dinh24"])
        for p in (L, S):
            for t in ("tp1", "tp2", "tp3"):
                self.assertTrue(p[t] is None or p[t] > 0)
        # lượt sau trong cùng giờ: không tải lại nến
        calls = []
        tt.cli.klines = lambda *a, **k: calls.append(a) or []
        tt.update(now + 30_000)
        self.assertFalse(calls)


if __name__ == "__main__":
    unittest.main()
