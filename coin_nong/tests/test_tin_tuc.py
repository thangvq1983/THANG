# -*- coding: utf-8 -*-
import unittest

from coin_nong import tin_tuc as TN

M = 60_000
T0 = 1_780_000_000_000


def art(t, title, code="c1"):
    return {"releaseDate": t, "title": title, "code": code}


class FakeAPI:
    def __init__(self, d161, d48, fail=False):
        self.d = {161: d161, 48: d48}
        self.fail = fail

    def __call__(self, url, params):
        if self.fail:
            raise OSError("mất mạng")
        return {"data": {"catalogs": [{"articles": self.d[params["catalogId"]]}]}}


class TestPhanLoai(unittest.TestCase):
    def test_delist_spot(self):
        typ, tk = TN.phan_loai("Binance Will Delist ACX, HFT, VANRY & VIC on 2026-08-15", 161)
        self.assertEqual(typ, "HUY_SPOT")
        self.assertEqual(tk, ["ACX", "HFT", "VANRY", "VIC"])
        self.assertEqual(TN.phan_loai("Binance Will Delist FIO and FUN on 2026-04-22", 161)[1], ["FIO", "FUN"])

    def test_other_titles(self):
        self.assertEqual(TN.phan_loai("Binance Futures Will Delist USDⓈ-Margined XYZUSDT Perpetual Contract", 161),
                         ("HUY_FUTURES", ["XYZUSDT"]))
        self.assertEqual(TN.phan_loai("Notice of Removal of Spot Trading Pairs - 2026-10-10", 161), (None, []))
        self.assertEqual(TN.phan_loai("Binance Will List Foo (FOO) with Seed Tag Applied", 48), ("NIEM_YET_SPOT", ["FOO"]))
        self.assertEqual(TN.phan_loai("Introducing Bar (BAR) on Binance HODLer Airdrops!", 48)[0], "HODLER")
        self.assertEqual(TN.phan_loai("Binance Will Add Baz (BAZ) on Earn, Convert & Margin", 48)[0], "THEM_EARN")

    def test_hop_dong(self):
        perps = {"ACXUSDT", "1000PEPEUSDT"}
        self.assertEqual(TN.hop_dong("ACX", perps), "ACXUSDT")
        self.assertEqual(TN.hop_dong("PEPE", perps), "1000PEPEUSDT")
        self.assertIsNone(TN.hop_dong("ZZZ", perps))


class TestSuKien(unittest.TestCase):
    def setUp(self):
        self.api = FakeAPI([art(T0, "Binance Will Delist ACX, ZZZ & VIC on 2026-08-15", "d1")],
                           [art(T0 - 600 * M, "Binance Will List Foo (FOO)", "l1")])
        self.T = TN.TinTuc(self.api)
        self.perps = {"ACXUSDT", "VICUSDT", "FOOUSDT"}
        self.gia = {"ACXUSDT": 0.1, "VICUSDT": 2.0, "FOOUSDT": 1.0}

    def ev(self, phut):
        self.T.lay(T0 + phut * M)
        return self.T.su_kien(self.perps, self.gia, 1000, 1.0, T0 + phut * M)

    def test_timeline(self):
        e = self.ev(10)
        delist = [x for x in e if x["loai"] == "HUY_SPOT"]
        self.assertEqual([x["sym"] for x in delist], ["ACXUSDT", "VICUSDT"])          # ZZZ không có hợp đồng
        self.assertEqual(delist[0]["trang_thai"], "CHỜ")
        self.assertEqual(delist[0]["vao_tu_ms"], T0 + 30 * M)
        self.assertEqual([x["trang_thai"] for x in self.ev(45) if x["sym"] == "ACXUSDT"], ["CÓ THỂ SHORT"])
        late = [x for x in self.ev(200) if x["sym"] == "ACXUSDT"][0]
        self.assertEqual(late["trang_thai"], "HẾT CỬA SỔ")
        self.assertNotIn("ke_hoach", late)
        good = [x for x in e if x["sym"] == "FOOUSDT"][0]
        self.assertTrue(good["tot"])
        self.assertEqual(good["trang_thai"], "CHỈ ĐỂ BIẾT")
        self.assertNotIn("ke_hoach", good)
        self.assertTrue(good["link"].endswith("/l1"))

    def test_plan(self):
        p = [x for x in self.ev(60) if x["sym"] == "ACXUSDT"][0]["ke_hoach"]
        self.assertAlmostEqual(p["sl"], 0.115)
        self.assertEqual(p["thoat_luc_ms"], T0 + 60 * M + 8 * 3600_000)
        self.assertAlmostEqual(p["gia_tri_lenh"], 5 / 0.153)           # mất đúng 0,5% vốn khi chạm cắt lỗ (gồm phí): mẫu nhỏ
        self.assertLessEqual(p["don_bay_toi_da"], 5)

    def test_expire_and_network_error(self):
        self.ev(10)
        bad = TN.TinTuc(FakeAPI([], [], fail=True))
        self.assertEqual(bad.lay(T0), 0)
        self.assertIn("Không tải được", bad.msg)
        self.T.lay(T0 + 4 * 86400_000)                     # quá 3 ngày: tin cũ bị bỏ
        self.assertEqual(self.T.su_kien(self.perps, self.gia, 1000, 1, T0 + 4 * 86400_000), [])

    def test_kiem_chung_file(self):
        k = TN.load_kiem_chung()
        self.assertEqual(k["quy_tac"]["vao_tu_phut"], 30)
        for p in ("trong_mau", "ngoai_mau", "tat_ca"):
            self.assertIn("ktc90", k["ket_qua"][f"60_{p}"])
        self.assertGreater(k["ket_qua"]["60_ngoai_mau"]["ktc90"][0], 0)


if __name__ == "__main__":
    unittest.main()
