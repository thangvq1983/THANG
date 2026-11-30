# -*- coding: utf-8 -*-
"""Test lưu trữ (setups/signals/outcomes), chạy thử trên giấy, tự giám sát, nội dung cảnh báo."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from longshort import calibrate, engine  # noqa: E402
from longshort.store import Store  # noqa: E402

CFG = engine.load_cfg()
H = 3_600_000


def res(sym="ABCUSDT", d=1):
    mods = {m: {"diem": 40 * d, "ly_do": [f"lý do {m}"], "chi_tiet": {}, "du_lieu_du": True}
            for m in ("btc", "wyckoff", "phai_sinh", "order_flow", "coin_nong")}
    plan = {"huong": "LONG" if d > 0 else "SHORT", "vao": 100.0, "stop": 95.0, "muc_tieu": 115.0, "rr": 2.6,
            "kl_coin": 2.0, "kl_usdt": 200.0, "don_bay": 1, "ky_quy": 200.0, "diem_sai": 96.0, "chi_phi_pct": 0.14,
            "vung_vao": (99, 100), "rui_ro_pct": 5, "rui_ro_usdt": 10, "nguon_muc_tieu": "x", "gia_thanh_ly": 0,
            "thanh_ly_an_toan": True, "nong_giam_nua": False}
    return {"sym": sym, "t": 10 * H, "huong": d, "tong": 70.0, "modules": mods, "phan_bien": [], "che_do": "di_ngang",
            "kieu": "Spring", "ke_hoach": plan}


class FakeLive:
    def __init__(self, k15):
        self.kc = {("ABCUSDT", "15m", False): k15}


def k(t, o, h, l, c):
    return {"t": t, "o": o, "h": h, "l": l, "c": c}


class TestStoreAndPaper(unittest.TestCase):
    def setUp(self):
        self.db = os.path.join(tempfile.mkdtemp(), "ls.db")
        self.st = Store(self.db)

    def test_setup_signal_journal(self):
        r = res()
        sid = self.st.add_setup({"sym": "ABCUSDT", "huong": 1, "tong": 70, "diem_module": {}, "che_do": "di_ngang",
                                 "kieu": "Spring", "het_han": 16 * H, "t": 10 * H})
        self.assertEqual(len(self.st.active_setups()), 1)
        sig = self.st.add_signal(sid, r, "B", "A", r["ke_hoach"])
        self.st.set_status(sid, "ĐÃ KÍCH HOẠT")
        self.assertEqual(self.st.active_setups(), [])
        self.assertEqual(len(self.st.open_paper()), 1)
        self.st.journal(sig, True, None, -1.0, "dính stop")
        ctx = self.st.journal_ctx(int(1e13), 1.0)
        self.assertEqual(ctx["dang_mo"], 0)
        self.st.journal(sig, True, None, None, "")
        self.assertEqual(self.st.journal_ctx(int(1e13), 1.0)["dang_mo"], 1)

    def test_paper_target_stop_timeout(self):
        r = res()
        sid = self.st.add_signal(0, r, "B", "B", r["ke_hoach"])
        sig = self.st.open_paper()[0]
        t0 = sig["ts"]
        live = FakeLive([k(t0, 100, 101, 99, 100), k(t0 + 900_000, 100, 116, 99.5, 115)])
        res_, R = engine.paper_check(live, sig, CFG, t0 + H)
        self.assertEqual(res_, "muc_tieu")
        self.assertAlmostEqual(R, 3.0 - 0.14 / 100 * 100 / 5, places=6)
        live = FakeLive([k(t0, 100, 101, 94, 96)])
        self.assertEqual(engine.paper_check(live, sig, CFG, t0 + H)[0], "stop")
        live = FakeLive([k(t0, 100, 101, 99, 100)])
        self.assertIsNone(engine.paper_check(live, sig, CFG, t0 + H))          # còn mở
        flat = [k(t0 + i * 900_000, 100, 101, 99, 100) for i in range(100 * 4)] + [k(t0 + 400 * 900_000, 100, 120, 99, 118)]
        res_, R = engine.paper_check(FakeLive(flat), sig, CFG, t0 + 101 * H)
        self.assertEqual(res_, "het_gio")                                     # chạm mục tiêu sau 100 giờ: không tính
        self.assertLess(abs(R), 0.1)
        self.assertEqual(engine.paper_check(FakeLive([k(t0, 94, 95, 93, 94)]), sig, CFG, t0 + H), ("bo_qua", None))
        self.assertTrue(sid)

    def test_self_monitor(self):
        r = res()
        for i in range(30):
            sid = self.st.add_signal(0, r, "B", "A", r["ke_hoach"])
            self.st.set_paper(sid, "stop", -1.0)
        cal = calibrate.Calib({"nhom": {calibrate.key(1, "A", "di_ngang", "Spring"): {"n": 60, "lo": 0.05}}})
        flagged = engine.self_monitor(self.st, cal)
        self.assertIn(calibrate.key(1, "A", "di_ngang", "Spring"), flagged)
        cal2 = calibrate.Calib({"nhom": {calibrate.key(1, "A", "di_ngang", "Spring"): {"n": 60, "lo": -1.5}}})
        self.assertEqual(engine.self_monitor(self.st, cal2), {})


class TestCalibAndMessage(unittest.TestCase):
    def test_build_summary(self):
        rows = [{"loai": "tin_hieu", "huong": 1, "hang": "A", "che_do": "di_ngang", "kieu": "Spring", "R": x, "t": i, "tong": 70}
                for i, x in enumerate([1.0, -1.0, 2.0, -1.0])]
        t = calibrate.build(rows)
        g = calibrate.Calib(t).lookup(1, "A", "di_ngang", "Spring")
        self.assertEqual(g["n"], 4)
        self.assertAlmostEqual(g["thang"], 50.0)
        self.assertAlmostEqual(g["R_tb"], 0.25)
        self.assertLess(g["lo"], g["R_tb"])

    def test_message(self):
        lines = engine.message({"res": engine.compact({**res(), "gia": 100, "ket_luan": "LONG", "phu_quyet": [], "nong": False,
                                                       "che_do_ct": {}, "da_khung": {}, "dong_thuan": True,
                                                       "bon_cung_dau": True, "dung_che_do": True, "trong_so": {},
                                                       "ticker": {}}),
                                "hang": "B", "thong_ke": None})
        txt = "\n".join(lines)
        for must in ("LONG ABCUSDT", "Stop", "Mục tiêu", "R:R sau phí", "đòn bẩy", "Lý do", "Mất hiệu lực", "không phải khuyến nghị"):
            self.assertIn(must, txt)
        self.assertIn("chưa đủ dữ liệu", txt)


if __name__ == "__main__":
    unittest.main()
