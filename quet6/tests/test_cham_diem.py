# -*- coding: utf-8 -*-
"""Test chấm điểm 6 tiêu chí, kế hoạch lệnh, khối lượng và cảnh báo coin tăng nóng."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from quet6 import scoring as sc  # noqa: E402
from quet6.main import load_config  # noqa: E402
from quet6.tests.test_chi_bao import candles, zigzag  # noqa: E402

CFG = load_config()


def oi(vals):
    return [{"sumOpenInterest": str(v)} for v in vals]


def series(n, start, step, wave=3.0, period=12):
    """Xu hướng tuyến tính có sóng để tạo đỉnh/đáy swing."""
    import math
    return [start + step * i + wave * math.sin(2 * math.pi * i / period) for i in range(n)]


def downtrend_data():
    k = {tf: candles(series(200, 300, -1.0), spread=0.5) for tf in ("15m", "1h", "4h", "1d")}
    return k


def tick(price, pct=-5.0, vol=5e7):
    return {"lastPrice": str(price), "priceChangePercent": str(pct), "quoteVolume": str(vol)}


class TestHelpers(unittest.TestCase):
    def test_trend(self):
        self.assertTrue(sc.trend({"gia": 10, "ema50": 9, "ema200": 8}, "LONG"))
        self.assertFalse(sc.trend({"gia": 10, "ema50": 9, "ema200": 11}, "LONG"))
        self.assertTrue(sc.trend({"gia": 7, "ema50": 9, "ema200": 8}, "SHORT"))
        self.assertTrue(sc.trend({"gia": 10, "ema50": 9, "ema200": None}, "LONG"))   # coin mới: chỉ xét EMA50
        self.assertFalse(sc.trend({"gia": 10, "ema50": None, "ema200": None}, "LONG"))

    def test_oi_change(self):
        h = oi([100] * 20 + [100, 104, 106, 108, 110])
        self.assertAlmostEqual(sc.oi_change(h, 4), 10.0)
        self.assertAlmostEqual(sc.oi_change(h, 24), 10.0)
        self.assertIsNone(sc.oi_change([], 4))

    def test_funding_8h(self):
        self.assertAlmostEqual(sc.funding_8h("0.0005", 8), 0.05)
        self.assertAlmostEqual(sc.funding_8h("0.0005", 4), 0.10)      # kỳ 4h: quy về 8h nhân đôi
        self.assertIsNone(sc.funding_8h(None))


class TestPlan(unittest.TestCase):
    def setUp(self):
        # đỉnh swing 1h gần nhất 110 (trên giá 100), đáy 90
        self.c1h = candles(zigzag([100, 110, 90, 100], 1.0), spread=0)

    def test_short_sl_tp_rr_size(self):
        p = sc.plan("SHORT", 100.0, self.c1h, 2.0, [95, 70, 60], [120], CFG)
        # SL gốc = đỉnh 110 + 0.5 × ATR 2 = 111 (rủi ro gốc 11); SL gợi ý rộng 1.5 lần: 100 + 16.5
        self.assertAlmostEqual(p["sl_goc"], 111.0)
        self.assertAlmostEqual(p["sl"], 116.5)
        self.assertAlmostEqual(p["tp1"], 100 - 16.5)            # TP1 = 1R
        self.assertAlmostEqual(p["tp2"], 100 - 33.0)            # TP2 = 2R
        self.assertAlmostEqual(p["rr"], 1.0)
        self.assertAlmostEqual(p["rr2"], 2.0)
        # tiêu chí 6 (đề bài): mức cản kế tiếp cách ≥ 1R gốc là 70 (bỏ 95) -> 30/11
        self.assertTrue(p["tp1_tu_muc"])
        self.assertAlmostEqual(p["muc_tp"], 70)
        self.assertAlmostEqual(p["rr_muc"], 30 / 11)
        # hỗ trợ 95 nằm trước TP1 (83.5) -> cảnh báo cản gần
        self.assertAlmostEqual(p["can_gan"], 95)
        # khối lượng = vốn × %rủi ro / khoảng cách SL = 1000 × 1% / 16.5
        self.assertAlmostEqual(p["kl_coin"], 10 / (16.5 + p["vao"] * 0.0012))
        self.assertAlmostEqual(p["kl_coin"] * (p["sl"] - p["vao"] + p["vao"] * 0.0012), 10.0)   # lỗ ở SL gồm phí = 1% vốn
        self.assertEqual(p["vung_vao"][0], 100.0)
        self.assertGreater(p["vung_vao"][1], 100.0)

    def test_long_plan(self):
        p = sc.plan("LONG", 100.0, self.c1h, 2.0, [80], [130, 140], CFG)
        self.assertAlmostEqual(p["sl_goc"], 89.0)               # đáy 90 − 1
        self.assertAlmostEqual(p["sl"], 100 - 16.5)
        self.assertAlmostEqual(p["tp1"], 116.5)
        self.assertAlmostEqual(p["rr_muc"], 30 / 11)
        self.assertIsNone(p["can_gan"])                         # kháng cự 130 xa hơn TP1
        self.assertLess(p["vung_vao"][0], 100.0)

    def test_no_levels(self):
        p = sc.plan("LONG", 100.0, self.c1h, 2.0, [], [], CFG)
        self.assertFalse(p["tp1_tu_muc"])
        self.assertIsNone(p["rr_muc"])
        self.assertAlmostEqual(p["tp1"], 116.5)
        self.assertAlmostEqual(p["tp2"], 133.0)

    def test_risk_setting(self):
        cfg = copy.deepcopy(CFG)
        cfg["von"].update(von_usdt=5000, rui_ro_moi_lenh_pct=2)
        p = sc.plan("SHORT", 100.0, self.c1h, 2.0, [70], [], cfg)
        self.assertAlmostEqual(p["rui_ro_usdt"], 100.0)
        self.assertAlmostEqual(p["kl_coin"], 100 / (16.5 + p["vao"] * 0.0012))     # khối lượng đã trừ phí khứ hồi

    def test_plan_settings(self):
        cfg = copy.deepcopy(CFG)
        cfg["vao_lenh"].update(sl_nhan_rong=1.0, tp1_r=1.5, tp2_r=3)
        p = sc.plan("SHORT", 100.0, self.c1h, 2.0, [70], [], cfg)
        self.assertAlmostEqual(p["sl"], 111.0)
        self.assertAlmostEqual(p["tp1"], 100 - 16.5)
        self.assertAlmostEqual(p["tp2"], 100 - 33.0)


class TestTicket(unittest.TestCase):
    def row(self, sl_pct=2.0, vol=1e8, side="LONG"):
        pl = {"vao": 100.0, "vung_vao": (99.5, 100.0), "sl": 98.0, "tp1": 102.0, "tp2": 104.0, "rr": 1.0, "rr2": 2.0,
              "rui_ro_pct": sl_pct, "kl_coin": 5.0, "kl_usdt": 500.0, "rui_ro_usdt": 10.0, "can_gan": None}
        return {"a": {"coin": "ABCUSDT", "volume24h": vol}, "huong": side, "diem": 4, "s": {"ke_hoach": pl}}

    def test_leverage_and_margin(self):
        t = sc.ticket(self.row(2.0), CFG)
        # thanh lý phải xa ≥ 2 lần SL 2% -> đòn bẩy ≤ 100/(2×2) = 25 -> giới hạn 20x
        self.assertEqual(t["don_bay"], 20)
        self.assertAlmostEqual(t["ky_quy"], 25.0)
        t = sc.ticket(self.row(6.0), CFG)
        self.assertEqual(t["don_bay"], 8)                       # 100/(2×6) = 8.3
        self.assertTrue(any("Cắt lỗ" in x for x in t["dong"]))
        self.assertTrue(any("dời cắt lỗ về giá vào" in x for x in t["dong"]))


class TestAnalyze(unittest.TestCase):
    def test_downtrend_short_criteria(self):
        k = downtrend_data()
        price = k["1h"][-1]["c"]
        # giá 4h giảm, OI 4h tăng mạnh -> OI xác nhận SHORT; funding +0.06% > 0.05%
        a = sc.analyze("XUSDT", k, oi([100] * 21 + [101, 103, 105, 108]), "0.0006", 8, tick(price), CFG)
        s, l = a["side"]["SHORT"], a["side"]["LONG"]
        self.assertTrue(s["tieu_chi"][1])
        self.assertFalse(l["tieu_chi"][1])
        self.assertTrue(s["tieu_chi"][3])
        self.assertFalse(l["tieu_chi"][3])
        self.assertTrue(s["tieu_chi"][4])
        self.assertFalse(l["tieu_chi"][4])
        self.assertEqual(s["diem"], sum(s["tieu_chi"].values()))
        self.assertLessEqual(s["diem"], 6)
        self.assertEqual(a["xu_huong_4h"], "GIẢM")

    def test_long_oi_and_funding(self):
        k = downtrend_data()
        price = k["1h"][-1]["c"]
        # giá giảm + OI giảm -> LONG đạt tiêu chí OI (theo đúng quy tắc); funding −0.06% < −0.05%
        a = sc.analyze("XUSDT", k, oi([110] * 21 + [108, 106, 103, 100]), "-0.0006", 8, tick(price), CFG)
        self.assertTrue(a["side"]["LONG"]["tieu_chi"][3])
        self.assertFalse(a["side"]["SHORT"]["tieu_chi"][3])
        self.assertTrue(a["side"]["LONG"]["tieu_chi"][4])
        self.assertFalse(a["side"]["SHORT"]["tieu_chi"][4])

    def test_small_oi_move_ignored(self):
        k = downtrend_data()
        a = sc.analyze("XUSDT", k, oi([100] * 24 + [100.2]), "0", 8, tick(k["1h"][-1]["c"]), CFG)
        self.assertFalse(a["side"]["LONG"]["tieu_chi"][3])
        self.assertFalse(a["side"]["SHORT"]["tieu_chi"][3])
        self.assertFalse(a["side"]["LONG"]["tieu_chi"][4])
        self.assertFalse(a["side"]["SHORT"]["tieu_chi"][4])

    def test_rows_filter_and_sort(self):
        def fake(sym, ds, dl, vol=1e8):
            crit_s = {i: i <= ds for i in range(1, 7)}
            crit_l = {i: i <= dl for i in range(1, 7)}
            pl = {"vao": 1.0, "vung_vao": (0.99, 1.0), "sl": 0.98, "tp1": 1.02, "tp2": 1.04, "rr": 1.0, "rr2": 2.0,
                  "rui_ro_pct": 2, "kl_coin": 500, "kl_usdt": 500, "rui_ro_usdt": 10, "tp1_tu_muc": True, "can_gan": None}
            return {"coin": sym, "pct24": 1.0, "volume24h": vol, "funding": 0.01, "oi24": 0, "oi4": 0,
                    "cau_truc_1h": {"pha_xuong": False, "lh": False, "ll": False},
                    "side": {"SHORT": {"diem": ds, "tieu_chi": crit_s, "ke_hoach": pl},
                             "LONG": {"diem": dl, "tieu_chi": crit_l, "ke_hoach": pl}}}
        rs = sc.rows([fake("A", 3, 4), fake("B", 6, 1), fake("C", 5, 0), fake("D", 2, 2)], CFG)
        self.assertEqual([(r["a"]["coin"], r["huong"], r["diem"]) for r in rs],
                         [("B", "SHORT", 6), ("C", "SHORT", 5), ("A", "LONG", 4)])
        self.assertTrue(all(r["trang_thai"] == "CÓ THỂ VÀO" and r["ve"] for r in rs))
        rs = sc.rows([fake("B", 6, 1)], CFG, btc_4h=2.5)
        self.assertTrue(any("BTC" in w for w in rs[0]["canh_bao"]))
        # volume thấp -> BỎ QUA và xếp sau
        rs = sc.rows([fake("LOW", 6, 0, vol=5e5), fake("MID", 5, 0, vol=3e6), fake("OK", 4, 0)], CFG)
        self.assertEqual([(r["a"]["coin"], r["trang_thai"]) for r in rs],
                         [("MID", "CÓ THỂ VÀO"), ("OK", "CÓ THỂ VÀO"), ("LOW", "BỎ QUA")])
        self.assertTrue(any("volume quá thấp" in x for x in rs[2]["bo_qua"]))
        self.assertTrue(any("Volume thấp" in x for x in rs[0]["canh_bao"]))


class TestHotShort(unittest.TestCase):
    def base(self, **kw):
        a = {"coin": "HOTUSDT", "pct24": 45.0, "funding": 0.02, "oi4": -3.0, "oi24": 2.0, "volume24h": 80e6,
             "cau_truc_1h": {"pha_xuong": True, "lh": True, "ll": False}}
        a.update(kw)
        return a

    def test_not_hot(self):
        self.assertIsNone(sc.hot_short(self.base(pct24=12.0), CFG))

    def test_danger_funding(self):
        self.assertEqual(sc.hot_short(self.base(funding=-0.35), CFG)["nhan"], "NGUY HIỂM - KHÔNG SHORT")

    def test_danger_oi_rising(self):
        self.assertEqual(sc.hot_short(self.base(oi24=25.0, oi4=4.0), CFG)["nhan"], "NGUY HIỂM - KHÔNG SHORT")

    def test_watch_no_break(self):
        x = sc.hot_short(self.base(cau_truc_1h={"pha_xuong": False, "lh": False, "ll": False}), CFG)
        self.assertEqual(x["nhan"], "THEO DÕI")

    def test_eligible(self):
        self.assertEqual(sc.hot_short(self.base(), CFG)["nhan"], "CẠN ĐÀ – CHƯA CÓ LỢI THẾ")

    def test_danger_high_funding(self):
        self.assertEqual(sc.hot_short(self.base(funding=0.06), CFG)["nhan"], "NGUY HIỂM - KHÔNG SHORT")

    def test_danger_thin_volume(self):
        self.assertEqual(sc.hot_short(self.base(volume24h=12e6), CFG)["nhan"], "NGUY HIỂM - KHÔNG SHORT")

    def test_broken_but_oi_up(self):
        self.assertEqual(sc.hot_short(self.base(oi4=2.0), CFG)["nhan"], "THEO DÕI")

    def test_btc_warning(self):
        x = sc.hot_short(self.base(), CFG, btc_4h=2.4)
        self.assertTrue(x["canh_bao"])
        self.assertFalse(sc.hot_short(self.base(), CFG, btc_4h=1.0)["canh_bao"])


if __name__ == "__main__":
    unittest.main()
