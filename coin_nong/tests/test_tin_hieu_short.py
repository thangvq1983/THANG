# -*- coding: utf-8 -*-
import unittest

from coin_nong import ket_luan as KL
from coin_nong import tin_hieu_short as T

H = 3_600_000


def nen(gia):
    """Chuỗi nến 1h từ danh sách (o,h,l,c), volume 2 triệu USDT/nến."""
    return [{"t": i * H, "o": o, "h": h, "l": l, "c": c, "qv": 2e6} for i, (o, h, l, c) in enumerate(gia)]


def mau(them):
    k = [(1, 1.01, 0.99, 1)] * 30 + [(1, 1.45, 1, 1.4)]          # nến 30: tăng 40% → lúc nóng
    return nen(k + them), 30


class TestTinHieuShort(unittest.TestCase):
    def test_cho_roi_vao_roi_qua(self):
        k, i0 = mau([(1.4, 1.6, 1.38, 1.55), (1.55, 1.58, 1.5, 1.52)])   # đỉnh ở nến 31 (đáy 1.38), chưa gãy
        r = T.danh_gia(k, i0, 0.0001, 2.5)
        self.assertEqual(r["trang_thai"], "CHO")
        self.assertAlmostEqual(r["muc_gay"], 1.38)
        k, _ = mau([(1.4, 1.6, 1.38, 1.55), (1.55, 1.58, 1.3, 1.35)])    # đóng 1.35 < 1.38 → gãy
        r = T.danh_gia(k, i0, 0.0001, 2.5)
        self.assertEqual((r["trang_thai"], r["tre_gio"]), ("VAO", 0))
        self.assertEqual(r["t_gay"], 33 * H)                                     # nến gãy (32) đóng lúc 33h
        self.assertEqual((r["vao_truoc_ms"], r["dong_truoc_ms"]), (35 * H, 105 * H))
        self.assertGreater(r["sl"], 1.6)
        kh = T.ke_hoach(r, 1.35, 1000, 0.5)
        self.assertAlmostEqual(kh["tp1"], 1.35 - 1.0 * (r["sl"] - 1.35))
        self.assertEqual(kh["rui_ro_usdt"], 5)
        k2, _ = mau([(1.4, 1.6, 1.38, 1.55), (1.55, 1.58, 1.3, 1.35), (1.35, 1.36, 1.3, 1.32)])
        self.assertEqual(T.danh_gia(k2, i0, 0.0001, 2.5)["trang_thai"], "VAO")     # trễ 1 giờ: vẫn được vào (kiểm chứng)
        k3, _ = mau([(1.4, 1.6, 1.38, 1.55), (1.55, 1.58, 1.3, 1.35), (1.35, 1.36, 1.3, 1.32), (1.32, 1.33, 1.3, 1.31)])
        self.assertEqual(T.danh_gia(k3, i0, 0.0001, 2.5)["trang_thai"], "QUA")     # quá 2 giờ sau khi gãy: không vào
        self.assertIsNone(T.ke_hoach(r, 1.7, 1000, 0.5))                        # giá đã vượt cắt lỗ

    def test_vao_som_lenh_cho(self):
        k, i0 = mau([(1.4, 1.6, 1.38, 1.55), (1.55, 1.58, 1.5, 1.52)])   # CHỜ, mức gãy 1.38
        r = T.danh_gia(k, i0, 0.0001, 2.5, gia=1.45)
        self.assertEqual(r["trang_thai"], "CHO")
        self.assertGreater(r["sl_cho"], 1.6)
        kh = T.ke_hoach(r, 1.45, 1000, 0.5)                                    # lệnh chờ bán tại mức gãy
        self.assertTrue(kh["cho_kich_hoat"])
        self.assertAlmostEqual(kh["vao"], 1.38)
        self.assertAlmostEqual(kh["tp1"], 1.38 - (r["sl_cho"] - 1.38))
        v = T.danh_gia(k, i0, 0.0001, 2.5, gia=1.37)                          # giá thủng mức gãy, nến chưa đóng
        self.assertEqual((v["trang_thai"], v["vao_som"]), ("VAO", True))
        self.assertAlmostEqual(v["sl"], r["sl_cho"])
        self.assertEqual((v["t_gay"], v["vao_truoc_ms"], v["dong_truoc_ms"]), (34 * H, 34 * H, 105 * H))
        self.assertFalse(T.ke_hoach(v, 1.37, 1000, 0.5)["cho_kich_hoat"])
        k2, _ = mau([(1.4, 1.6, 1.38, 1.55), (1.55, 1.58, 1.5, 1.52), (1.52, 1.55, 1.3, 1.33)])
        self.assertEqual(T.danh_gia(k2, i0, 0.0001, 2.5, gia=1.33)["t_gay"], 34 * H)   # nến đóng gãy: cùng mốc, không báo trùng
        self.assertEqual(T.danh_gia(k, i0, 0.0006, 2.5, gia=1.37)["trang_thai"], "NE")  # thiếu điều kiện: không vào sớm

    def test_tin_hieu_manh(self):
        k, i0 = mau([(1.4, 1.6, 1.38, 1.55), (1.55, 1.58, 1.3, 1.35)])
        self.assertFalse(T.danh_gia(k, i0, 0.0001, 2.9)["manh"])
        r = T.danh_gia(k, i0, 0.0001, 3.0)
        self.assertTrue(r["manh"])
        info = {"danh_sach": "da_nong", "funding": 0.0001, "vol24": 8e7, "tin_hieu_short": r}
        kl = KL.ket_luan(info, None, None, None, 1.35)
        self.assertTrue(kl["nhan"].startswith("⭐ SHORT NGAY"))
        self.assertIn("68%", kl["do_tin_cay"])

    def test_dieu_kien_luc_nong(self):
        k, i0 = mau([(1.4, 1.6, 1.38, 1.55), (1.55, 1.58, 1.3, 1.35)])
        for f, g in ((0.0006, 2.5), (0.0001, 1.9), (None, 2.5), (0.0001, None)):
            self.assertEqual(T.danh_gia(k, i0, f, g)["trang_thai"], "NE")
        k = [dict(x, qv=1e5) for x in k]                                          # volume lúc nóng < 20 triệu
        self.assertEqual(T.danh_gia(k, i0, 0.0001, 2.5)["trang_thai"], "NE")

    def test_het_cua_so(self):
        k, i0 = mau([(1.4, 1.5 + j * 0.01, 1.45 + j * 0.01, 1.5 + j * 0.01) for j in range(75)])
        self.assertEqual(T.danh_gia(k, i0, 0.0001, 2.5)["trang_thai"], "HET")

    def test_gia_tri_luc(self):
        rows = [{"timestamp": 10 * H, "longShortRatio": "2.1"}, {"timestamp": 11 * H, "longShortRatio": "2.4"}]
        self.assertEqual(T.gia_tri_luc(rows, 11 * H, "longShortRatio"), 2.4)
        self.assertIsNone(T.gia_tri_luc(rows, 13 * H, "longShortRatio"))         # lệch quá 20 phút
        fr = [{"fundingTime": 8 * H + 3, "fundingRate": "0.0001"}]
        self.assertEqual(T.gia_tri_luc(fr, 11 * H, "fundingRate", lech=None), 0.0001)

    def test_ket_luan(self):
        info = {"danh_sach": "da_nong", "funding": 0.0001, "vol24": 80e6, "lich_su": {"giam_72h": 0.7}, "gia": 1.8,
                "tin_hieu_short": {"trang_thai": "VAO", "sl": 2.0, "ly_do": ["x"]}}
        k = KL.ket_luan(info)
        self.assertEqual((k["huong"], k["muc"]), ("SHORT", "short"))
        k = KL.ket_luan(dict(info, gia=2.1))                                     # giá đã vượt cắt lỗ → bỏ
        self.assertEqual((k["huong"], k["muc"]), ("ĐỨNG NGOÀI", "dung"))
        k = KL.ket_luan(dict(info, funding=0.0007))                              # luật né hiện tại vẫn thắng
        self.assertEqual(k["muc"], "cam")
        k = KL.ket_luan(dict(info, tin_hieu_short={"trang_thai": "CHO", "nhan": "CHỜ SHORT", "ly_do": []}))
        self.assertEqual(k["muc"], "cho")
        k = KL.ket_luan(dict(info, tin_hieu_short={"trang_thai": "NE", "nhan": "Không", "ly_do": ["a"]}))
        self.assertEqual(k["muc"], "dung")


if __name__ == "__main__":
    unittest.main()


class TestSuKienGan(unittest.TestCase):
    def test_khong_truot(self):
        from coin_nong.thi_truong import su_kien_gan
        g = [1.0] * 30 + [1.4] * 80                      # nóng ở nến 30, giá đi ngang sau đó
        k = [{"t": i * H, "o": c, "h": c, "l": c, "c": c, "qv": 1} for i, c in enumerate(g)]
        self.assertEqual(su_kien_gan(k[:60]), 30)
        self.assertIsNone(su_kien_gan(k))                # lần nóng đã quá 72 giờ – không được trượt sang nến khác
        g2 = g[:105] + [1.4 * 1.35] * 5                  # nóng lại sau > 72 giờ → lần nóng mới
        k2 = [{"t": i * H, "o": c, "h": c, "l": c, "c": c, "qv": 1} for i, c in enumerate(g2)]
        self.assertEqual(su_kien_gan(k2), 105)
        self.assertIsNone(su_kien_gan(k[:60], onboard=25 * H))   # niêm yết chưa đủ 7 ngày


class TestChiaRuiRo(unittest.TestCase):
    def test_tong_toi_da_1pct(self):
        from coin_nong import giam_sau as GS
        kh = lambda: {"rui_ro_pct": 0.5, "rui_ro_usdt": 5.0, "gia_tri_lenh": 24.0}
        sap = lambda tcs, gio: {"nhom_giam": "thi_truong_sap", "trong_cua_so": tcs, "gio_tu_su_kien": gio,
                                "ke_hoach_long": kh() if tcs else None}
        rows = [sap(True, 0) for _ in range(4)]
        GS.chia_rui_ro(rows)
        self.assertAlmostEqual(sum(r["ke_hoach_long"]["rui_ro_pct"] for r in rows), 1.0)
        self.assertAlmostEqual(rows[0]["ke_hoach_long"]["gia_tri_lenh"], 12.0)
        # cùng đợt: 4 coin đã hết giờ vào (sập 3 giờ trước) vẫn tính vào đợt → coin mới chỉ được 1%/8
        rows = [sap(False, 3) for _ in range(4)] + [sap(True, 0) for _ in range(4)]
        GS.chia_rui_ro(rows)
        self.assertAlmostEqual(rows[4]["ke_hoach_long"]["rui_ro_pct"], 0.125)
        self.assertEqual(rows[4]["ke_hoach_long"]["so_coin_cung_dot"], 8)
        # coin sập riêng lẻ hoặc đã quá 24 giờ không tính vào đợt
        rows = [sap(False, 30), {"nhom_giam": "rieng_coin", "gio_tu_su_kien": 0}, sap(True, 0)]
        GS.chia_rui_ro(rows)
        self.assertEqual(rows[2]["ke_hoach_long"]["rui_ro_pct"], 0.5)
