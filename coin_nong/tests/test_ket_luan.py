# -*- coding: utf-8 -*-
import unittest

from coin_nong import ket_luan as KL


def nong(**kw):
    r = {"danh_sach": "dang_nong", "funding": 0.0001, "vol24": 80e6, "dac_trung": {"tang24": 0.42, "tuoi_ngay": 400, "cach_dinh24": -0.02},
         "lich_su": {"giam_72h": 0.68, "trungvi_72h": -0.09, "tang_them_20": 0.41}}
    r.update(kw)
    return r


class TestKetLuan(unittest.TestCase):
    def test_khong_bao_gio_long_coin_nong(self):
        for info in (nong(), nong(funding=-0.001), nong(danh_sach="da_nong")):
            k = KL.ket_luan(info, None, None, ema20=1.0, gia=1.2)
            self.assertNotEqual(k["huong"], "LONG")
            self.assertEqual(k["huong"], "ĐỨNG NGOÀI")

    def test_luat_cam_short(self):
        for info in (nong(funding=0.0006), nong(vol24=5e6)):
            k = KL.ket_luan(info)
            self.assertEqual(k["muc"], "cam")
            self.assertIn("KHÔNG VÀO LỆNH", k["nhan"])
            self.assertGreaterEqual(k["diem"]["CAM"], 1)

    def test_tin_huy_niem_yet(self):
        e = {"loai": "HUY_SPOT", "trang_thai": "CÓ THỂ SHORT", "t": 1, "huong_dan": "x"}
        k = KL.ket_luan(nong(funding=0.0009), None, [e])
        self.assertEqual(k["huong"], "SHORT")                  # tin thắng cả luật né (kịch bản riêng đã kiểm chứng)
        k = KL.ket_luan(None, None, [dict(e, trang_thai="CHỜ")])
        self.assertEqual((k["huong"], k["muc"]), ("ĐỨNG NGOÀI", "cho"))
        k = KL.ket_luan(None, None, [dict(e, trang_thai="HẾT CỬA SỔ")])
        self.assertNotEqual(k["huong"], "SHORT")
        k = KL.ket_luan(None, None, [{"loai": "HUY_FUTURES", "trang_thai": "CHỈ ĐỂ BIẾT", "t": 1, "phut": 30}])
        self.assertEqual(k["muc"], "cam")

    def test_khong_tin_hieu_thi_chua_co_diem_vao(self):
        for gia in (1.2, 0.9):                      # trên hay dưới EMA20 đều chưa vào khi chưa có tín hiệu short
            k = KL.ket_luan(nong(), None, None, ema20=1.0, gia=gia)
            self.assertEqual(k["muc"], "dung")
            self.assertIn("Chỉ short khi phần mềm báo tín hiệu SHORT", k["neu_bat_buoc"])

    def test_diem_vao_ro_rang(self):
        info = nong(tin_hieu_short={"trang_thai": "VAO", "sl": 1.1, "ly_do": []})
        k = KL.ket_luan(info, None, None, gia=1.0)
        self.assertIn("Điểm vào: SHORT ngay ở giá hiện tại (~1)", k["neu_bat_buoc"])
        self.assertIn("Cắt lỗ: 1.1", k["neu_bat_buoc"])
        self.assertIn("Chốt lời: 0.9 (hoặc 0.85)", k["neu_bat_buoc"])
        k = KL.ket_luan(nong(tin_hieu_short={"trang_thai": "CHO", "muc_gay": 1.38, "ly_do": []}))
        self.assertIn("LỆNH CHỜ BÁN (Sell Stop) tại 1.38", k["neu_bat_buoc"])

    def test_bang_oi(self):
        lmb = {"chi_so": {"oi24": 0.8, "glob": 2.5, "taker1": 1.3, "oi4": None},
               "nhom": {"oi24": {"nhom": 5, "tat_ca": {"giam72": 0.71, "squeeze20": 0.4}},
                        "glob": {"nhom": 1, "tat_ca": {"giam72": 0.60, "squeeze20": 0.45}}}}
        k = KL.ket_luan(nong(), lmb, None)
        m = {r["chi_so"]: r["nghieng"] for r in k["bang"]}
        self.assertEqual(m["OI thay đổi 24h"], "SHORT")
        self.assertEqual(m["Tài khoản long/short"], "LONG")
        self.assertEqual(m["Mua/bán chủ động 1h"], "")
        self.assertNotIn("OI thay đổi 4h", m)

    def test_thieu_du_lieu_khong_loi(self):
        for info in (None, {}, {"danh_sach": "dang_nong"}, {"danh_sach": "da_nong", "lich_su": {"giam_72h": None}},
                     {"danh_sach": "sap_nong"}):
            k = KL.ket_luan(info, {"loi": "x"}, [])
            self.assertIn(k["huong"], ("SHORT", "ĐỨNG NGOÀI"))
            KL.nhan_ngan(info)

    def test_kiem_chung(self):
        K = KL.load_kiem_chung()
        self.assertEqual(K["so_su_kien"], 4321)
        self.assertTrue(all(c["ngoai_mau"]["tbR"] < 0.05 for c in K["chien_luoc"]))


if __name__ == "__main__":
    unittest.main()
