# -*- coding: utf-8 -*-
import unittest

from coin_nong import giam_sau as GS
from coin_nong import ket_luan as KL

H = 3_600_000


def nen(gia):
    return [{"t": i * H, "o": p, "h": p * 1.01, "l": p * 0.99, "c": p, "qv": 1e6, "tb": 5e5} for i, p in enumerate(gia)]


class TestGiamSau(unittest.TestCase):
    K = GS.load_kiem_chung()

    def test_phat_hien(self):
        k = nen([100.0] * 200 + [75.0] + [76.0] * 3)              # giảm 25% ở nến 200
        self.assertEqual(GS.su_kien_giam(k), 200)
        self.assertIsNone(GS.su_kien_giam(nen([100.0] * 200 + [85.0] * 4)))      # chỉ −15%
        self.assertIsNone(GS.su_kien_giam(nen([100.0] * 100 + [70.0] + [70.0] * 100)))   # quá 72 giờ
        # lần đầu trong 72h: giảm tiếp ngay sau đó không tạo sự kiện mới
        k = nen([100.0] * 200 + [78.0, 60.0, 50.0])
        self.assertEqual(GS.su_kien_giam(k), 200)

    def test_danh_gia_nhom_va_cua_so(self):
        k = nen([100.0] * 200 + [70.0])
        r = GS.danh_gia(k, 200, {"sym": "XUSDT", "gia": 70.0, "vol24": 5e7}, -0.06, self.K, 1000, 1)
        self.assertEqual(r["nhom_giam"], "thi_truong_sap")
        self.assertTrue(r["trong_cua_so"])
        self.assertAlmostEqual(r["ke_hoach_long"]["sl"], 56.0)
        self.assertAlmostEqual(r["ke_hoach_long"]["tp"], 84.0)              # chốt lời +20% (3.4)
        self.assertEqual(r["ke_hoach_long"]["rui_ro_pct"], 0.5)            # tối đa 0,5% vốn
        self.assertGreater(r["lich_su"]["n"], 60)
        r2 = GS.danh_gia(k + nen([70.0] * 3)[:3], 200, {"sym": "XUSDT", "gia": 70.0, "vol24": 5e7}, -0.06, self.K)
        self.assertFalse(r2["trong_cua_so"])                                 # đã quá 2 giờ
        r3 = GS.danh_gia(k, 200, {"sym": "XUSDT", "gia": 70.0, "vol24": 5e6}, 0.01, self.K)
        self.assertEqual(r3["nhom_giam"], "rieng_coin")
        self.assertFalse(r3["trong_cua_so"])
        self.assertIsNone(r3["ke_hoach_long"])
        self.assertTrue(r3["canh_bao"])

    def test_ket_luan(self):
        k = nen([100.0] * 200 + [70.0])
        r = dict(GS.danh_gia(k, 200, {"sym": "X", "gia": 70.0, "vol24": 5e7, "funding": -0.0002}, -0.06, self.K), danh_sach="giam_sau")
        kl = KL.ket_luan(r)
        self.assertEqual((kl["huong"], kl["muc"]), ("LONG", "long"))
        self.assertTrue(kl["bang"])
        kl = KL.ket_luan(dict(r, trong_cua_so=False))
        self.assertEqual(kl["huong"], "ĐỨNG NGOÀI")
        kl = KL.ket_luan(dict(r, trong_cua_so=False, nhom_giam="rieng_coin"))
        self.assertEqual(kl["muc"], "cam")
        # tin hủy niêm yết thắng: coin giảm vì bị hủy niêm yết thì không long
        kl = KL.ket_luan(r, None, [{"loai": "HUY_SPOT", "trang_thai": "CÓ THỂ SHORT", "t": 1}])
        self.assertEqual(kl["huong"], "SHORT")

    def test_kiem_chung(self):
        c = {x["ten"][:12]: x for x in self.K["chien_luoc"]}
        s = [x for x in self.K["chien_luoc"] if x["huong"] == "SHORT"][0]
        self.assertLess(s["thi_truong_sap_ngoai_mau"]["tb"], 0)
        self.assertTrue(c)


if __name__ == "__main__":
    unittest.main()
