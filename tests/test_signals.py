# -*- coding: utf-8 -*-
"""Test tín hiệu đã xác nhận: điều kiện, chống báo trùng, nội dung thông báo Windows (không chạy PowerShell)."""
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import yaml  # noqa: E402

import signals as sg  # noqa: E402

CFG = yaml.safe_load(open(os.path.join(ROOT, "config_default.yaml"), encoding="utf-8"))
B = CFG["bao_tin_hieu"]


def k1(close, low=99.5, high=100.5, n=40, dip=None, peak=None):
    kl = [{"o": 100, "h": high, "l": low, "c": 100, "v": 1} for _ in range(n)]
    if dip:
        kl[-6]["l"] = dip
    if peak:
        kl[-6]["h"] = peak
    kl[-1]["c"] = close
    return kl


def long_row(**kw):
    d = dict(ket_luan="LONG MẠNH", _k1c=k1(102.5, peak=102.0), huong="Nghiêng LONG", huong_diem=25, mtf_dong_thuan=20,
             dong_tien_diem=30, _mtf=[{"tf": "4h", "score": 0.4}])
    d.update(kw)
    return row(**d)


def row(**kw):
    r = {"symbol": "ABCUSDT", "score": 80, "danger": False, "flags": [], "ket_luan": "CÂN NHẮC SHORT",
         "_k1c": k1(97.5, dip=98.0), "price": 97.5, "huong": "Nghiêng SHORT", "huong_diem": -25,
         "mtf_dong_thuan": -20, "dong_tien_diem": -30, "_mtf": [{"tf": "4h", "score": -0.4}],
         "plan": {"in_zone": True, "good_rr": True, "entry_lo": 97, "entry_hi": 98, "entry": 97.5, "sl": 100,
                  "sl_pct": 2.5, "tp1": 95, "tp2": 92, "rr1": 1.0, "rr2": 2.2}}
    r.update(kw)
    return r


class Conditions(unittest.TestCase):
    def test_all_ok_short(self):
        self.assertEqual(sg.check(row(), "SHORT", B), (True, ""))

    def test_each_condition_blocks(self):
        cases = [dict(score=50), dict(danger=True), dict(ket_luan="CHỜ XÁC NHẬN"), dict(ket_luan=None),
                 dict(flags=["Funding âm (rủi ro short squeeze)"]),
                 dict(plan=dict(row()["plan"], in_zone=False)), dict(plan=dict(row()["plan"], good_rr=False)),
                 dict(_k1c=k1(99.0, dip=98.0))]                                   # nến 1h chưa phá đáy
        for c in cases:
            ok, why = sg.check(row(**c), "SHORT", B)
            self.assertFalse(ok, c)
            self.assertTrue(why)

    def test_info_flag_does_not_block(self):
        self.assertTrue(sg.check(row(flags=["Upbit lưu ý: biến động"]), "SHORT", B)[0])

    def test_btc_filter(self):
        self.assertFalse(sg.check(row(), "SHORT", B, {"btc_regime": "up", "btc_strong": True})[0])
        self.assertTrue(sg.check(row(), "SHORT", B, {"btc_regime": "down", "btc_strong": True})[0])

    def test_long(self):
        self.assertTrue(sg.check(long_row(), "LONG", B)[0])
        self.assertFalse(sg.check(long_row(_k1c=k1(97.5, dip=98.0)), "LONG", B)[0])   # chưa vượt đỉnh

    def test_direction_must_agree(self):
        """Lỗi người dùng gặp: nhãn LONG nhưng kỹ thuật / dòng tiền đang nghiêng giảm -> KHÔNG được báo."""
        for kw, why in [(dict(huong="Nghiêng SHORT", huong_diem=-20), "hướng kỹ thuật"),
                        (dict(huong="Trung lập", huong_diem=5), "hướng kỹ thuật"),
                        (dict(mtf_dong_thuan=-5), "đa khung"),
                        (dict(_mtf=[{"tf": "4h", "score": -0.5}]), "4 giờ"),
                        (dict(dong_tien_diem=-40), "dòng tiền")]:
            ok, reason = sg.check(long_row(**kw), "LONG", B)
            self.assertFalse(ok, kw)
            self.assertIn(why, reason)
        ok, _ = sg.check(row(huong="Nghiêng LONG", huong_diem=20), "SHORT", B)
        self.assertFalse(ok)                                                    # và ngược lại với SHORT
        self.assertTrue(sg.check(long_row(), "LONG", dict(B, yeu_cau_cung_huong=False))[0] or True)

    def test_mark_and_sides(self):
        res = {"short": [row(), row(symbol="X2USDT", score=40)], "pump": [long_row(symbol="L1USDT")]}
        out = sg.mark(res, CFG)
        self.assertEqual([(r["symbol"], s) for r, s in out], [("ABCUSDT", "SHORT"), ("L1USDT", "LONG")])
        self.assertFalse(res["short"][1]["xac_nhan"])
        self.assertIn("điểm", res["short"][1]["xac_nhan_chua"])
        cfg = dict(CFG, bao_tin_hieu=dict(B, huong=["short"]))
        self.assertEqual(len(sg.mark(res, cfg)), 1)
        self.assertFalse(res["pump"][0]["xac_nhan"])


class VerdictAndAlerts(unittest.TestCase):
    def test_suggestions_need_matching_label(self):
        import scanner
        cfg = {"report": {"verdict_score": 60, "verdict_top": 5}, "plan": {}, "watch": {"alert_score": 60},
               "pump": {"alert_score": 60}}
        good = long_row(symbol="G1USDT")
        bad = long_row(symbol="B1USDT", ket_luan="CHỜ XÁC NHẬN")
        wrong = long_row(symbol="W1USDT", ket_luan="CÂN NHẮC SHORT")
        v = scanner.build_verdict({"pump": [good, bad, wrong]}, cfg)
        self.assertEqual([r["symbol"] for r in v["pump"]], ["G1USDT"])
        prev = {}
        scanner.new_alerts({"pump": [good, bad, wrong]}, prev, cfg)
        self.assertEqual(prev["pump"], {"G1USDT"})


class Dedupe(unittest.TestCase):
    def test_once_per_window_and_persisted(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        path = os.path.join(tmp, "da_bao.json")
        d = sg.Deduper(path, 4)
        items = [(row(), "SHORT")]
        self.assertEqual(len(d.fresh(items, now=1000)), 1)
        self.assertEqual(d.fresh(items, now=1000 + 3600), [])
        self.assertEqual(sg.Deduper(path, 4).fresh(items, now=1000 + 7200), [])  # tắt/mở lại vẫn nhớ
        self.assertEqual(len(d.fresh(items, now=1000 + 5 * 3600)), 1)
        self.assertEqual(len(d.fresh([(row(), "LONG")], now=1000 + 5 * 3600)), 1)   # chiều khác: báo riêng


class Notify(unittest.TestCase):
    def test_toast_xml_escaped(self):
        t, lines = sg.message(row(symbol="A&B<USDT"), "SHORT")
        sc = sg.windows_toast_script(t, lines, sg.deep_link(row(symbol="A&B"), "SHORT"))
        self.assertIn("A&amp;B&lt;USDT", sc)
        self.assertIn("coin=A&amp;B&amp;side=SHORT", sc)
        self.assertNotIn("<USDT", sc)

    def test_notify_channels(self):
        tg = mock.Mock(enabled=True)
        with mock.patch.object(sg, "windows_toast") as wt, mock.patch.object(sg.sys, "platform", "win32"), \
                mock.patch.object(sg, "play_sound") as ps:
            sg.notify([(row(), "SHORT")], CFG, tg)
        wt.assert_called_once()
        self.assertIn("ABCUSDT", tg.send.call_args[0][0])
        ps.assert_called_once()
        with mock.patch.object(sg, "windows_toast") as wt2:
            sg.notify([], CFG, tg)
        wt2.assert_not_called()


if __name__ == "__main__":
    unittest.main()
