# -*- coding: utf-8 -*-
"""Test bộ quyết định Long/Short: luật nhận diện của từng module, bộ quyết định, rủi ro, không nhìn trước tương lai."""
import copy
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from longshort import decision as Dz  # noqa: E402
from longshort import features as F  # noqa: E402
from longshort import risk  # noqa: E402
from longshort.engine import load_cfg  # noqa: E402
from longshort.modules import derivatives, pump_short, wyckoff  # noqa: E402

CFG = load_cfg()
H4 = 4 * 3_600_000


def bar(i, o, h, l, c, v=100.0, step=H4, buy=0.5):
    qv = v * c
    return {"t": i * step, "o": o, "h": h, "l": l, "c": c, "v": v, "T": (i + 1) * step - 1, "qv": qv, "tbq": qv * buy}


def accumulation(with_sos=True):
    """Chuỗi H4 mẫu: giảm dài -> SC -> AR -> ST -> đi ngang 35 nến -> Spring -> (SOS)."""
    cs, i, p = [], 0, 200.0
    for _ in range(100):                       # nhịp giảm dài
        cs.append(bar(i, p, p + 0.6, p - 1.6, p - 1.0))
        p -= 1.0
        i += 1
    cs.append(bar(i, 101, 101, 90, 97, v=400))  # SC: rộng, khối lượng lớn, đóng nửa trên
    i += 1
    for q in (99, 101, 103, 105, 103):          # AR
        cs.append(bar(i, q - 1, q, q - 1.5, q - 0.5, v=120))
        i += 1
    cs.append(bar(i, 95, 96, 91, 93, v=150))     # ST: gần đáy SC, khối lượng thấp
    i += 1
    for k in range(35):                          # đi ngang 93–102, khối lượng thấp
        mid = 97.5 + 3 * math.sin(k / 3)
        cs.append(bar(i, mid - 0.3, mid + 0.6, mid - 0.6, mid + 0.3, v=80))
        i += 1
    cs.append(bar(i, 93, 93.5, 88.8, 91, v=90))  # Spring: thủng đáy 90 rồi đóng lại trong biên
    i += 1
    for q in (92, 93.5, 94.5):
        cs.append(bar(i, q - 0.5, q + 0.5, q - 0.8, q, v=80))
        i += 1
    if with_sos:
        cs.append(bar(i, 95.5, 101, 95.3, 100.8, v=300))   # SOS
        i += 1
    return cs


def d1_series(n=40, rng=5.0):
    return [bar(i, 100, 100 + rng / 2, 100 - rng / 2, 100, step=86_400_000) for i in range(n)]


def flip(cs, axis=300.0):
    """Đảo chiều giá (tích lũy -> phân phối) mà vẫn là giá dương."""
    return [dict(c, o=axis - c["o"], h=axis - c["l"], l=axis - c["h"], c=axis - c["c"]) for c in cs]


class TestFeatures(unittest.TestCase):
    def test_adx_trend_vs_range(self):
        up = [bar(i, 100 + i, 101 + i, 99.5 + i, 100.8 + i) for i in range(80)]
        flat = [bar(i, 100, 101 if i % 2 else 100.5, 99 if i % 2 else 99.5, 100.2 if i % 2 else 99.8) for i in range(80)]
        self.assertGreater(F.adx(up, 14), 40)
        self.assertLess(F.adx(flat, 14), 25)

    def test_percentile(self):
        self.assertAlmostEqual(F.percentile_rank(list(range(1, 101)), 95), 94.5)
        self.assertAlmostEqual(F.percentile_rank([0.01] * 90, 0.01), 50.0)       # funding đứng yên: phân vị 50
        self.assertIsNone(F.percentile_rank([], 1))

    def test_delta_and_cvd(self):
        cs = [bar(i, 1, 1, 1, 1, v=10, buy=0.7) for i in range(5)]
        self.assertAlmostEqual(F.delta(cs[0]), 2 * 7 - 10)
        self.assertAlmostEqual(F.cvd_change(cs, 5), 5 * 4)

    def test_liquidation_map(self):
        k = [bar(i, 100, 101, 99, 100, v=10, step=3_600_000, buy=0.6) for i in range(5)]
        oi = [(0, 1000.0), (3_600_000, 1100.0)]          # OI tăng 100 trong giờ đầu
        lv = F.liquidation_map(k, oi, {10: 1.0}, mmr=0.005)
        longs = [x for x in lv if x[2] == "long"]
        shorts = [x for x in lv if x[2] == "short"]
        self.assertAlmostEqual(longs[0][0], 100 * (1 - 0.1 + 0.005))
        self.assertAlmostEqual(shorts[0][0], 100 * (1 + 0.1 - 0.005))
        self.assertAlmostEqual(longs[0][1] / longs[0][0], 60.0)          # 60% mua chủ động -> phe long
        # giá quét qua mức thanh lý long -> bị xoá
        k[1] = bar(1, 100, 101, 80, 90, v=10, step=3_600_000)
        lv = F.liquidation_map(k, [(0, 1000.0), (3_600_000, 1100.0)], {10: 1.0})
        self.assertFalse([x for x in lv if x[2] == "long"])


class TestWyckoff(unittest.TestCase):
    def test_accumulation_spring_then_sos(self):
        cs = accumulation(with_sos=False)
        st = wyckoff.detect(cs, 5.0, CFG["wyckoff"])
        names = [e[0] for e in st["events"]]
        self.assertEqual(names[:3], ["sc", "ar", "st"])
        self.assertIn("spring", names)
        self.assertEqual(st["pha"], "C")
        r = wyckoff.score({"k4h": cs, "k1d": d1_series()}, CFG)
        self.assertEqual(r["diem"], CFG["wyckoff"]["diem"]["spring"])
        self.assertEqual(r["chi_tiet"]["loai"], "tích lũy")
        self.assertAlmostEqual(r["chi_tiet"]["bien_duoi"], 90)
        r = wyckoff.score({"k4h": accumulation(True), "k1d": d1_series()}, CFG)
        self.assertEqual(r["diem"], CFG["wyckoff"]["diem"]["sos"])
        self.assertEqual(r["chi_tiet"]["pha"], "D")

    def test_distribution_mirror(self):
        r = wyckoff.score({"k4h": flip(accumulation(True)), "k1d": d1_series()}, CFG)
        self.assertEqual(r["diem"], CFG["wyckoff"]["diem"]["sow"])
        self.assertEqual(r["chi_tiet"]["loai"], "phân phối")
        self.assertAlmostEqual(r["chi_tiet"]["bien_tren"], 210)       # 300 - 90

    def test_failure_below_spring(self):
        cs = accumulation(False)
        cs.append(bar(len(cs), 91, 91.5, 86, 87, v=200))              # đóng dưới đáy spring
        st = wyckoff.detect(cs, 5.0, CFG["wyckoff"])
        self.assertEqual(st["pha"], "Thất bại")
        self.assertEqual(wyckoff.score({"k4h": cs, "k1d": d1_series()}, CFG)["diem"], 0)   # thất bại: không cho điểm Long

    def test_no_run_no_structure(self):
        flat = [bar(i, 100, 101, 99, 100) for i in range(200)]
        self.assertEqual(wyckoff.score({"k4h": flat, "k1d": d1_series()}, CFG)["diem"], 0)


def snap_base(n=220, p=100.0):
    k1h = [bar(i, p, p + 0.5, p - 0.5, p, step=3_600_000) for i in range(n)]
    return {"sym": "XUSDT", "k1h": k1h, "oi": [(i * 3_600_000, 1000.0) for i in range(30)],
            "funding": [(i, 0.01) for i in range(90)], "funding_now": 0.01, "ls_acc": [], "ls_top": []}


class TestDerivatives(unittest.TestCase):
    def test_price_oi_table(self):
        for dp, doi, exp in ((2, 5, 30), (-2, 5, -30), (2, -5, -10), (-2, -5, 10)):
            s = snap_base()
            s["k1h"][-1] = dict(s["k1h"][-1], c=100 * (1 + dp / 100))
            s["oi"][-1] = (s["oi"][-1][0], 1000 * (1 + doi / 100))
            self.assertEqual(derivatives.score(s, CFG)["diem"], exp, (dp, doi))

    def test_funding_percentile_and_retail(self):
        s = snap_base()
        s["funding"] = [(i, 0.001 * i) for i in range(90)]
        s["funding_now"] = 0.2
        self.assertEqual(derivatives.score(s, CFG)["diem"], -25)
        s["funding_now"] = -0.1
        self.assertEqual(derivatives.score(s, CFG)["diem"], 25)
        s = snap_base()
        s["ls_acc"], s["ls_top"] = [(0, 2.0)], [(0, 0.9)]
        self.assertEqual(derivatives.score(s, CFG)["diem"], -20)


class TestPumpShort(unittest.TestCase):
    def hot(self):
        s = snap_base(220)
        s["k1d"] = [bar(i, 1, 1, 1, 1, v=1e6, step=86_400_000) for i in range(25)]
        s["ticker"] = {"pct24": 45.0, "vol24": 25e6}
        return s

    def test_not_in_list(self):
        s = self.hot()
        s["ticker"]["pct24"] = 10
        r = pump_short.score(s, CFG)
        self.assertEqual(r["diem"], 0)
        self.assertFalse(r["chi_tiet"]["trong_danh_sach"])

    def test_signs_and_activation_needs_break(self):
        s = self.hot()
        s["funding"] = [(i, 0.0001 * i) for i in range(90)]
        s["funding_now"] = 0.04                                   # cực đoan với chính coin nhưng < 0,05%
        k = s["k1h"]
        k[-3] = bar(len(k) - 3, 100, 130, 99.5, 100.5, v=10_000, step=3_600_000)   # nến cao trào
        r = pump_short.score(s, CFG)
        self.assertEqual(r["diem"], -50)
        self.assertFalse(r["chi_tiet"]["kich_hoat"])               # chưa gãy cấu trúc
        for x in pump_short.score(s, CFG)["chi_tiet"]["dau_hieu"]:
            self.assertIn(x, ("cao_trao", "funding"))

    def test_block_high_funding_or_thin_volume(self):
        s = self.hot()
        s["funding_now"] = 0.06
        r = pump_short.score(s, CFG)
        self.assertEqual(r["diem"], 0)
        self.assertTrue(r["chi_tiet"].get("chan"))
        s = self.hot()
        s["ticker"]["vol24"] = 12e6
        s["k1d"] = [bar(i, 1, 1, 1, 1, v=1e5, step=86_400_000) for i in range(25)]
        r = pump_short.score(s, CFG)
        self.assertTrue(r["chi_tiet"]["trong_danh_sach"])
        self.assertTrue(r["chi_tiet"].get("chan"))

    def test_block_when_oi_and_price_rise(self):
        s = self.hot()
        s["k1h"][-1] = dict(s["k1h"][-1], c=110)
        s["oi"][-1] = (s["oi"][-1][0], 1100.0)
        r = pump_short.score(s, CFG)
        self.assertEqual(r["diem"], 0)
        self.assertTrue(r["chi_tiet"].get("chan"))


class TestRisk(unittest.TestCase):
    def test_plan_size_leverage(self):
        s = snap_base()
        s["k4h"] = [bar(i, 100, 101, 99, 100) for i in range(60)]
        s["k4h"][30] = bar(30, 100, 120, 99, 100)                  # đỉnh swing H4 = mục tiêu
        s["k1d"] = d1_series()
        s["k1h"][-10] = bar(len(s["k1h"]) - 10, 100, 100.5, 95, 100, step=3_600_000)   # đáy swing H1 = điểm sai
        s["ticker"] = {"vol24": 1e9}
        p = risk.plan(1, s, {"chi_tiet": {}}, [], CFG)
        atr = F.last(F.atr(s["k1h"], 14))
        self.assertAlmostEqual(p["diem_sai"], 95)
        self.assertAlmostEqual(p["stop"], 95 - 0.5 * atr)
        self.assertAlmostEqual(p["muc_tieu"], 120)
        risk_usdt = CFG["rui_ro"]["von_usdt"] * CFG["rui_ro"]["rui_ro_pct"] / 100
        # lỗ thật ở stop (gồm phí + trượt giá + funding) = rủi ro đã đặt
        self.assertAlmostEqual(p["kl_coin"] * (p["vao"] - p["stop"] + p["vao"] * p["chi_phi_pct"] / 100), risk_usdt)
        self.assertLessEqual(p["ky_quy"], CFG["rui_ro"]["von_usdt"] * CFG["rui_ro"]["ky_quy_toi_da_pct_von"] / 100 + 1e-9)
        self.assertGreater(p["rr"], 0)
        self.assertLess(p["rr"], p["rr_tho"])                      # chi phí làm giảm R:R
        hot = risk.plan(1, s, {"chi_tiet": {}}, [], CFG, hot=True)
        self.assertAlmostEqual(hot["kl_coin"], p["kl_coin"] / 2)   # coin nóng: nửa khối lượng

    def test_limits(self):
        self.assertIsNotNone(risk.limits_veto({"dang_mo": 3}, CFG))
        self.assertIsNotNone(risk.limits_veto({"dang_mo": 0, "lo_hom_nay_pct": 3.5}, CFG))
        self.assertIsNone(risk.limits_veto({"dang_mo": 1, "lo_hom_nay_pct": 1}, CFG))


class TestDecision(unittest.TestCase):
    def full_snap(self):
        s = snap_base(420)
        s["k15m"] = [bar(i, 100, 100.2, 99.8, 100, step=900_000) for i in range(700)]
        s["k4h"] = accumulation(True)
        s["k1d"] = d1_series(60)
        s["s1h"] = []
        s["ticker"] = {"price": 100, "pct24": 1, "vol24": 1e9}
        return s

    def test_deterministic(self):
        s = self.full_snap()
        a = Dz.analyze(copy.deepcopy(s), copy.deepcopy(s), CFG, 10 ** 12)
        b = Dz.analyze(copy.deepcopy(s), copy.deepcopy(s), CFG, 10 ** 12)
        self.assertEqual(a["tong"], b["tong"])
        self.assertEqual(a["ket_luan"], b["ket_luan"])
        self.assertEqual({m: v["diem"] for m, v in a["modules"].items()}, {m: v["diem"] for m, v in b["modules"].items()})

    def test_btc_blocks_long(self):
        s = self.full_snap()
        btc_mod = {"diem": -80, "ly_do": [], "chi_tiet": {}, "du_lieu_du": True}
        r = Dz.analyze(s, s, CFG, 10 ** 12, btc_mod=btc_mod, force_dir=1)
        self.assertTrue(any("chặn Long" in v for v in r["phu_quyet"]))
        self.assertEqual(r["ket_luan"], "ĐỨNG NGOÀI")

    def test_missing_data_veto(self):
        s = self.full_snap()
        s["k15m"] = []
        r = Dz.analyze(s, s, CFG, 10 ** 12, force_dir=1)
        self.assertTrue(any("thiếu dữ liệu" in v for v in r["phu_quyet"]))

    def test_grade_requires_history_for_A(self):
        res = {"dong_thuan": True, "ket_luan": "LONG", "bon_cung_dau": True, "dung_che_do": True,
               "da_khung": {"ok": True, "H1": 1}, "huong": 1, "phan_bien": [], "che_do": "di_ngang", "kieu": "Spring"}
        g, miss, _, raw = Dz.grade(res, True, None, CFG)
        self.assertEqual(raw, "A")
        self.assertEqual(g, "B")                                   # chưa có kho tín hiệu quá khứ -> tối đa B

        class Cal:
            def lookup(self, *a):
                return {"n": 80, "lo": 0.1}
        self.assertEqual(Dz.grade(res, True, Cal(), CFG)[0], "A")
        res2 = dict(res, phan_bien=["a", "b"])
        self.assertEqual(Dz.grade(res2, True, Cal(), CFG)[3], "B")  # đủ điều kiện nhưng 2 phản biện: hạ đúng MỘT hạng

    def test_trigger_long(self):
        s = snap_base(30)
        setup = {"bien": 99.0, "nen_quet": None, "t": 0}
        s["k1h"][-3] = bar(27, 99.5, 99.6, 98.0, 98.5, step=3_600_000)      # quét xuống dưới biên 99
        s["k1h"][-1] = bar(29, 99.0, 100.2, 98.9, 100.0, step=3_600_000, buy=0.7)   # đóng lại trên biên, mua chủ động
        self.assertTrue(Dz.trigger(1, s, setup))
        s["k1h"][-1] = bar(29, 99.0, 100.2, 98.9, 100.0, step=3_600_000, buy=0.3)   # bán chủ động -> không kích hoạt
        self.assertFalse(Dz.trigger(1, s, setup))
        s["k1h"][-1] = bar(29, 99.0, 100.2, 98.9, 100.0, step=3_600_000, buy=0.7)
        self.assertFalse(Dz.trigger(1, s, dict(setup, t=30 * 3_600_000)))   # nến đóng TRƯỚC khi tạo thiết lập: không tính
        self.assertFalse(Dz.trigger(1, s, dict(setup, nen_da_xet=29 * 3_600_000)))   # nến đã xét rồi: không xét lại


class TestNoLookahead(unittest.TestCase):
    def test_backtest_snapshot_only_closed(self):
        try:
            sys.path.insert(0, os.path.join(ROOT, "backtest"))
            from longshort import backtest as B
            import chay
        except ImportError:
            self.skipTest("bộ backtest chỉ có trong mã nguồn (không có trong bản cài)")
        H = 3_600_000
        k = [[i * H, 1, 1, 1, 1, 1, (i + 1) * H - 1, 1, 1, 1, 0.5, 0] for i in range(10)]
        chay.D["ZZZ"] = {"k": {"1h": k}, "kt": {"1h": [x[0] for x in k]}}
        try:
            out = B.closed("ZZZ", "1h", 5 * H, 100)
            self.assertEqual(len(out), 5)
            self.assertTrue(all(c["T"] < 5 * H for c in out))      # nến đang chạy lúc t không được dùng
            out = B.closed("ZZZ", "1h", 5 * H + 1, 100)
            self.assertTrue(all(c["T"] < 5 * H + 1 for c in out))
        finally:
            chay.D.pop("ZZZ", None)


if __name__ == "__main__":
    unittest.main()
