# -*- coding: utf-8 -*-
import unittest

from coin_nong import bat_dau as BD

H = 3_600_000


def nen(gia, qv=2e6):
    return [{"t": i * H, "o": c, "h": c, "l": c, "c": c, "qv": qv} for i, c in enumerate(gia)]


class TestBatDau(unittest.TestCase):
    def test_tang(self):
        k = nen([1.0] * 43 + [1.12])        # +12% trong 4 giờ (lần đầu vượt 5% đã là 12%), nến cuối vừa đóng
        x = BD.su_kien(k, 1.15)
        self.assertEqual((x["huong"], x["gio"]), ("tang", 0))
        self.assertAlmostEqual(x["r4"], 0.12)
        self.assertAlmostEqual(x["so_voi_luc_bao"], 1.15 / 1.12 - 1)
        self.assertEqual(x["t"], 44 * H)

    def test_khong_bao(self):
        self.assertIsNone(BD.su_kien(nen([1.0] * 43 + [1.12], qv=1e5)))  # thanh khoản thấp
        self.assertIsNone(BD.su_kien(nen([1.0] * 43 + [1.12] + [1.12] * 3)))  # quá 3 giờ
        self.assertIsNone(BD.su_kien(nen([1.0] * 20 + [1.0] * 20 + [1.2, 1.3, 1.35, 1.4])))  # đã tăng ≥30%/24h
        # chạy ≥5% trước đó trong 24h → không phải "lần đầu" → không báo
        g = [1.0] * 30 + [1.06] * 10 + [1.09, 1.12, 1.16, 1.2]
        self.assertIsNone(BD.su_kien(nen(g)))

    def test_giam(self):
        x = BD.su_kien(nen([1.0] * 43 + [0.88, 0.88]))
        self.assertEqual((x["huong"], x["gio"]), ("giam", 1))


if __name__ == "__main__":
    unittest.main()
