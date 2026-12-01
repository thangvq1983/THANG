# -*- coding: utf-8 -*-
"""Kiểm tra bộ gộp KẾT LUẬN CUỐI CÙNG (tonghop.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tonghop as T  # noqa: E402


def main_row(sym, label="MẠNH – CÂN NHẮC SHORT", score=70, hd=-20, danger=False, xac_nhan=False):
    return {"symbol": sym, "ket_luan": label, "score": score, "huong_diem": hd, "danger": danger, "xac_nhan": xac_nhan,
            "plan": {"entry_lo": 9.9, "entry_hi": 10.1, "entry": 10, "sl": 10.5, "sl_pct": 5, "tp1": 9.5, "tp2": 9,
                     "rr1": 1, "rr2": 2},
            "explanation": "lý do 1; lý do 2; lý do 3", "price": 10, "change_24h": -3}


def q6_row(sym, side="SHORT", diem=5, other=2, st="CÓ THỂ VÀO"):
    return {"a": {"coin": sym, "side": {side: {"diem": diem}, ("LONG" if side == "SHORT" else "SHORT"): {"diem": other}},
                  "gia": 10, "pct24": -3},
            "huong": side, "diem": diem, "trang_thai": st,
            "s": {"tieu_chi": {i: i <= diem for i in range(1, 7)},
                  "ke_hoach": {"vao": 10, "vung_vao": [10, 10.2], "sl": 10.6, "tp1": 9.4, "tp2": 8.8, "rr2": 2,
                               "kl_coin": 16, "kl_usdt": 160, "rui_ro_usdt": 10, "rui_ro_pct": 6}},
            "ve": {"don_bay": 3, "ky_quy": 53}}


def ls_out(rows, setups=(), signals=(), t=10_000_000):
    return {"time": t, "rows": rows, "setups": list(setups), "signals": list(signals)}


def ls_row(sym, kl="SHORT", tong=-40, phu=(), plan=True):
    return {"sym": sym, "ket_luan": kl, "tong": tong, "phu_quyet": list(phu), "gia": 10, "ticker": {"pct24": -3},
            "modules": {"btc": {"diem": -60, "ly_do": ["BTC yếu"]}, "wyckoff": {"diem": -70, "ly_do": ["UTAD"]},
                        "phai_sinh": {"diem": -30, "ly_do": ["giá giảm OI tăng"]}, "order_flow": {"diem": 0, "ly_do": []},
                        "coin_nong": {"diem": 0, "ly_do": []}},
            "ke_hoach": {"vao": 10, "vung_vao": [10, 10.3], "stop": 10.8, "muc_tieu": 8, "rr": 2.5, "kl_coin": 12,
                         "kl_usdt": 120, "don_bay": 2, "ky_quy": 60, "rui_ro_usdt": 10, "rui_ro_pct": 8,
                         "diem_sai": 10.6} if plan else None}


class TestVotes(unittest.TestCase):
    def test_main_vote(self):
        v = T.vote_main({"short": [main_row("AUSDT"), main_row("BUSDT", label="CHỜ"), main_row("CUSDT", danger=True),
                                   main_row("DUSDT", hd=30)]})
        self.assertEqual(v["AUSDT"]["phieu"], -1)
        self.assertEqual(v["BUSDT"]["phieu"], 0)
        self.assertEqual(v["CUSDT"]["phieu"], 0)          # cờ đỏ
        self.assertEqual(v["DUSDT"]["phieu"], 0)          # hướng kỹ thuật ngược
        self.assertEqual(v["AUSDT"]["ly_do"], ["lý do 1", "lý do 2", "lý do 3"])

    def test_main_both_lists_self_conflict(self):
        v = T.vote_main({"short": [main_row("AUSDT")], "pump": [main_row("AUSDT", label="MẠNH – CÂN NHẮC LONG", hd=20)]})
        self.assertEqual(v["AUSDT"]["phieu"], 0)

    def test_q6_vote(self):
        v = T.vote_q6([q6_row("AUSDT"), q6_row("BUSDT", diem=3, other=1), q6_row("CUSDT", st="CHỜ"),
                       q6_row("DUSDT", diem=4, other=4)])
        self.assertEqual(v["AUSDT"]["phieu"], -1)
        self.assertAlmostEqual(v["AUSDT"]["do_manh"], 5 / 6)
        for s in ("BUSDT", "CUSDT", "DUSDT"):
            self.assertEqual(v[s]["phieu"], 0, s)

    def test_ls_vote_bonus(self):
        o = ls_out([ls_row("AUSDT"), ls_row("BUSDT", kl="ĐỨNG NGOÀI", tong=-10)],
                   signals=[{"symbol": "AUSDT", "ts": 10_000_000 - 3_600_000, "grade": "B"}])
        v = T.vote_ls(o)
        self.assertEqual(v["AUSDT"]["phieu"], -1)
        self.assertEqual(v["AUSDT"]["trang_thai"], "TÍN HIỆU")
        self.assertAlmostEqual(v["AUSDT"]["do_manh"], 1.0)        # 40/50 + 0.25 -> giới hạn 1
        self.assertEqual(v["AUSDT"]["hang"], "B")
        self.assertEqual(v["BUSDT"]["phieu"], 0)
        self.assertEqual(T.vote_ls(None), {})


class TestUnify(unittest.TestCase):
    def test_levels(self):
        out = T.unify({"short": [main_row("AUSDT"), main_row("BUSDT")]},
                      [q6_row("AUSDT"), q6_row("BUSDT"), q6_row("CUSDT")],
                      ls_out([ls_row("AUSDT"), ls_row("DUSDT", kl="LONG", tong=40)]))
        by = {r["sym"]: r for r in out["rows"]}
        self.assertEqual(by["AUSDT"]["muc"], "MẠNH")
        self.assertEqual(by["AUSDT"]["so_phieu"], 3)
        self.assertEqual(by["BUSDT"]["muc"], "KHÁ")
        self.assertEqual(by["CUSDT"]["muc"], "THEO DÕI")
        self.assertEqual(by["DUSDT"]["huong"], 1)
        self.assertEqual(out["rows"][0]["sym"], "AUSDT")           # MẠNH xếp đầu
        self.assertEqual(out["dem"]["MẠNH"], 1)
        self.assertLess(by["AUSDT"]["diem"], 0)
        self.assertTrue(-100 <= by["AUSDT"]["diem"] <= 100)

    def test_conflict_and_none(self):
        out = T.unify({"short": [main_row("AUSDT"), main_row("BUSDT", label="CHỜ")]}, [q6_row("AUSDT", side="LONG")], None)
        by = {r["sym"]: r for r in out["rows"]}
        self.assertEqual(by["AUSDT"]["muc"], "MÂU THUẪN")
        self.assertEqual(by["AUSDT"]["huong"], 0)
        self.assertIsNone(by["AUSDT"]["ke_hoach"])
        self.assertEqual(by["BUSDT"]["muc"], "ĐỨNG NGOÀI")

    def test_common_risk_caps(self):
        out = T.unify({"short": [main_row("AUSDT")]}, [q6_row("AUSDT")],
                      ls_out([ls_row("AUSDT", kl="ĐỨNG NGOÀI", tong=-40, phu=["còn dưới 2 giờ tới tin lớn"])]))
        r = out["rows"][0]
        self.assertEqual(r["muc"], "THEO DÕI")
        self.assertTrue(r["rui_ro"])

    def test_btc_veto_only_same_side(self):
        out = T.unify({"short": [main_row("AUSDT")]}, [q6_row("AUSDT")],
                      ls_out([ls_row("AUSDT", kl="ĐỨNG NGOÀI", tong=-40, phu=["BTC > +50: chặn Short altcoin"]),
                              ls_row("BUSDT", kl="ĐỨNG NGOÀI", tong=-40, phu=["BTC < -50: chặn Long altcoin"])]))
        by = {r["sym"]: r for r in out["rows"]}
        self.assertEqual(by["AUSDT"]["muc"], "THEO DÕI")
        self.assertEqual(T.common_risk("BUSDT", -1, T.vote_ls(ls_out([ls_row("BUSDT", phu=["BTC < -50: chặn Long altcoin"])]))["BUSDT"], None), [])

    def test_opposite_lean_caps_level(self):
        """2 bộ SHORT + bộ thứ 3 không bỏ phiếu nhưng nghiêng LONG -> chỉ THEO DÕI (không được KHÁ)."""
        out = T.unify({"short": [main_row("AUSDT")]}, [q6_row("AUSDT")],
                      ls_out([ls_row("AUSDT", kl="ĐỨNG NGOÀI", tong=20)]))
        r = out["rows"][0]
        self.assertEqual(r["muc"], "THEO DÕI")
        self.assertTrue(any("nghiêng ngược" in x for x in r["rui_ro"]))
        out = T.unify({"short": [main_row("AUSDT")]}, [q6_row("AUSDT")],
                      ls_out([ls_row("AUSDT", kl="ĐỨNG NGOÀI", tong=-5)]))
        self.assertEqual(out["rows"][0]["muc"], "KHÁ")                           # trung tính -> vẫn KHÁ

    def test_plan_priority(self):
        out = T.unify({"short": [main_row("AUSDT")]}, [q6_row("AUSDT")], ls_out([ls_row("AUSDT")]))
        self.assertEqual(out["rows"][0]["ke_hoach"]["nguon"], T.TEN["ls"])
        self.assertEqual(out["rows"][0]["ke_hoach"]["sl"], 10.8)
        out = T.unify({"short": [main_row("AUSDT")]}, [q6_row("AUSDT")], ls_out([ls_row("AUSDT", plan=False)]))
        self.assertEqual(out["rows"][0]["ke_hoach"]["nguon"], T.TEN["q6"])
        out = T.unify({"short": [main_row("AUSDT")]}, None, None)
        self.assertEqual(out["rows"][0]["ke_hoach"]["nguon"], T.TEN["chinh"])

    def test_widget_and_notify(self):
        out = T.unify({"short": [main_row("AUSDT")]}, [q6_row("AUSDT")], ls_out([ls_row("AUSDT")]))
        it = T.widget_items(out, {"AUSDT|SHORT": 123}, {("AUSDT", "SHORT")})
        self.assertEqual(len(it), 1)
        self.assertEqual(it[0]["side"], "SHORT")
        self.assertEqual(it[0]["first_ts"], 123)
        self.assertTrue(it[0]["new"])
        self.assertEqual((it[0]["plan"]["entry_lo"], it[0]["plan"]["entry_hi"]), (10, 10.3))
        n = T.notify_row(out["rows"][0])
        self.assertIn("KẾT LUẬN SHORT MẠNH", n["ket_luan"])
        # THEO DÕI không lên bảng tín hiệu
        out = T.unify({"short": [main_row("AUSDT")]}, None, None)
        self.assertEqual(T.widget_items(out), [])

    def test_signals_message_accepts_row(self):
        import signals
        out = T.unify({"short": [main_row("AUSDT")]}, [q6_row("AUSDT")], ls_out([ls_row("AUSDT")]))
        title, lines = signals.message(T.notify_row(out["rows"][0]), "SHORT")
        self.assertIn("AUSDT", title + " ".join(lines))

    def test_page_renders(self):
        from tonghop_ui import PAGE
        self.assertIn("Kết luận cuối cùng", PAGE)
        self.assertIn("không phải khuyến nghị đầu tư", PAGE)


if __name__ == "__main__":
    unittest.main()
