# -*- coding: utf-8 -*-
import json
import os
import sys
import tempfile
import threading
import time
import unittest
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import cau_hinh as CH  # noqa: E402
import thong_bao as TB  # noqa: E402


class TestCauHinh(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def test_default_and_save(self):
        c = CH.CauHinh(self.d)
        self.assertEqual(c.c["von_usdt"], 1000.0)
        c.luu({"von_usdt": 5000, "rui_ro_pct": 99, "thong_bao": {"telegram": False}, "la": 1})
        c2 = CH.CauHinh(self.d)
        self.assertEqual(c2.c["von_usdt"], 5000)
        self.assertEqual(c2.c["rui_ro_pct"], 5)                     # giới hạn tối đa 5%
        self.assertFalse(c2.c["thong_bao"]["telegram"])
        self.assertTrue(c2.c["thong_bao"]["windows"])
        self.assertNotIn("la", c2.c)

    def test_broken_file(self):
        with open(os.path.join(self.d, "cau_hinh.json"), "w") as f:
            f.write("{hỏng")
        self.assertEqual(CH.CauHinh(self.d).c["port"], 8687)

    def test_secrets_never_returned(self):
        c = CH.CauHinh(self.d)
        with open(c.env_path, "w", encoding="utf-8") as f:
            f.write("# ghi chú\nTELEGRAM_BOT_TOKEN=abc\nKHAC=1\n")
        c.luu_bi_mat({"TELEGRAM_CHAT_ID": "42", "BINANCE_API_KEY": "x", "TELEGRAM_BOT_TOKEN": ""})
        e = c.env()
        self.assertEqual(e.get("TELEGRAM_CHAT_ID"), "42")
        self.assertNotIn("BINANCE_API_KEY", e)                       # chỉ nhận các khoá cho phép
        self.assertEqual(e.get("TELEGRAM_BOT_TOKEN"), "abc")         # để trống = giữ nguyên
        self.assertEqual(e.get("KHAC"), "1")
        st = c.trang_thai_bi_mat()
        self.assertEqual(set(st.values()), {True, False})
        self.assertTrue(all(isinstance(v, bool) for v in st.values()))

    def test_utf16_env(self):
        p = os.path.join(self.d, ".env")
        with open(p, "wb") as f:
            f.write("TELEGRAM_CHAT_ID=7\n".encode("utf-16"))
        self.assertEqual(CH.doc_env(p)["TELEGRAM_CHAT_ID"], "7")


class TestThongBao(unittest.TestCase):
    def test_deduper(self):
        p = os.path.join(tempfile.mkdtemp(), "d.json")
        d = TB.Deduper(p, gio=72)
        self.assertTrue(d.moi("a", 1000))
        d.ghi(["a"], 1000)
        self.assertFalse(TB.Deduper(p, gio=72).moi("a", 1000 + 3600))
        self.assertTrue(TB.Deduper(p, gio=72).moi("a", 1000 + 73 * 3600))

    def test_toast_escapes(self):
        s = TB.toast_script('A <b> & "x"', ["dòng 1", "dòng 2", "dòng 3"], "http://127.0.0.1:8687/?s=X&y=1")
        self.assertIn("&lt;b&gt; &amp;", s)
        self.assertIn("s=X&amp;y=1", s)
        self.assertNotIn("dòng 3", s)

    def test_gcal_only_google(self):
        ok, _ = TB.gcal("https://evil.example.com/x", "tok", "t", "d")
        self.assertFalse(ok)

    def test_gui_respects_switches(self):
        kq = TB.gui("t", ["d"], "u", {"windows": False, "telegram": True, "am_thanh": False, "google_calendar": False}, {})
        self.assertEqual(kq, [])                                       # telegram bật nhưng chưa điền -> không gửi


class FakeTT:
    def __init__(self):
        self.out = {"sap_nong": [], "dang_nong": [], "da_nong": [], "tat_ca": [{"sym": "BTCUSDT"}], "btc24": 0.01, "so_coin": 1, "time": 1}
        self.msg = "ok"
        self.onboard = {"BTCUSDT": 1}
        self.tick = {}

    def chi_tiet(self, s):
        return {"sym": s}

    def nen(self, s, tf, lim):
        return [[0, 1, 2, 0.5, 1.5, 10]]


class TestApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import app
        cls.app = app
        cls.tmp = tempfile.mkdtemp()
        app.CFG = CH.CauHinh(cls.tmp)
        app.DATA_DIR = cls.tmp
        app.S["tt"] = FakeTT()
        app.tao_khoa()
        cls.sent = []
        app.TB.gui = lambda *a, **k: cls.sent.append(a) or []
        cls.httpd = app.Server(("127.0.0.1", 0), app.Handler)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def get(self, path):
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with op.open(f"http://127.0.0.1:{self.port}{path}", timeout=5) as r:
            return r.read()

    def post(self, path, body, origin=None, khoa=True):
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        h = {"Content-Type": "application/json", **({"Origin": origin} if origin else {}),
             **({"X-Khoa": self.app.KHOA} if khoa is True else {"X-Khoa": khoa} if khoa else {})}
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=json.dumps(body).encode(), headers=h)
        try:
            with op.open(req, timeout=5) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, None

    def test_pages(self):
        self.assertIn(b"Coin <span>N", self.get("/"))
        d = json.loads(self.get("/api/san"))
        self.assertEqual(d["so_coin"], 1)
        self.assertIn("tin", d)
        self.assertEqual(json.loads(self.get("/api/status"))["app"], "coin_nong")
        self.assertEqual(json.loads(self.get("/api/nen?s=btc'usdt&tf=1h"))[0][4], 1.5)
        k = json.loads(self.get("/api/kiem_chung"))
        self.assertEqual(k["coin_nong"]["so_su_kien"], 4325)
        self.assertIn("ket_qua", k["tin"])

    def test_settings_roundtrip(self):
        st, r = self.post("/api/cai_dat", {"cau_hinh": {"von_usdt": 2500}, "bi_mat": {"TELEGRAM_CHAT_ID": "99"}},
                          origin=f"http://127.0.0.1:{self.port}")
        self.assertEqual(st, 200)
        self.assertEqual(r["cau_hinh"]["von_usdt"], 2500)
        self.assertTrue(r["bi_mat"]["TELEGRAM_CHAT_ID"])
        self.assertNotIn("99", json.dumps(r))                           # không trả giá trị bí mật
        st, _ = self.post("/api/cai_dat", {"cau_hinh": {"von_usdt": 1}}, origin="https://evil.example.com")
        self.assertEqual(st, 403)
        for o in ("null", "http://127.0.0.1:1", f"http://127.0.0.1:{self.port}.evil.com"):
            st, _ = self.post("/api/cai_dat", {"cau_hinh": {"von_usdt": 1}}, origin=o)
            self.assertEqual(st, 403, o)
        for k in (False, "sai", self.app.KHOA[:-1]):                     # thiếu / sai khoá phiên → không đổi được gì
            st, _ = self.post("/api/cai_dat", {"cau_hinh": {"von_usdt": 1}}, khoa=k)
            self.assertEqual(st, 403, k)
        self.assertEqual(self.app.doc_khoa(), self.app.KHOA)
        st, r = self.post("/api/cai_dat", {"bi_mat": {"GCAL_TOKEN": "a\nGCAL_URL=https://x"}}, origin=f"http://127.0.0.1:{self.port}")
        self.assertEqual((st, r["ok"]), (200, False))                  # chặn chèn dòng vào .env
        self.assertEqual(self.app.CFG.c["von_usdt"], 2500)

    def test_host_header(self):
        import http.client
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        c.request("GET", "/api/san", headers={"Host": "evil.example.com"})
        self.assertEqual(c.getresponse().status, 403)                    # chặn DNS rebinding
        c.close()

    def _cho_gui(self, n, han=3.0):
        """Thông báo gửi trên luồng nền – chờ tối đa `han` giây cho đủ `n` thông báo rồi kiểm tra."""
        t = time.time() + han
        while len(self.sent) < n and time.time() < t:
            time.sleep(0.01)
        time.sleep(0.05)
        self.assertEqual(len(self.sent), n)

    def test_port_range(self):
        self.assertEqual(CH.chuan_hoa(dict(CH.copy.deepcopy(CH.MAC_DINH), port=99999))["port"], 8687)

    def test_bao_bat_dau_gop(self):
        app = self.app
        rows = [{"sym": f"B{i}USDT", "bd": {"huong": "tang" if i % 2 else "giam", "r4": (0.1 + i / 100) * (1 if i % 2 else -1),
                                             "gio": 0, "t": 1000 + i}} for i in range(5)] + [{"sym": "OLDUSDT", "bd": {"huong": "tang", "r4": 0.2, "gio": 2, "t": 5}}]
        n0 = len(self.sent)
        moi = app.bao_bat_dau({"tat_ca": rows}, 7000)
        self.assertEqual(len(moi), 5)                                   # coin báo từ 2 giờ trước không báo nữa
        self._cho_gui(n0 + 1)                                           # gộp 1 thông báo
        self.assertIn("2 coin bắt đầu TĂNG", self.sent[-1][0])
        self.assertIn("không phải lệnh", self.sent[-1][1][-1])
        self.assertEqual(app.bao_bat_dau({"tat_ca": rows}, 7100), [])  # không báo lại

    def test_giam_sau_alert_gop(self):
        app = self.app
        kh = {"rui_ro_pct": 1 / 12, "so_coin_cung_dot": 12}
        rows = [{"sym": f"C{i}USDT", "trong_cua_so": True, "giam_luc_phat_hien": -0.2 - i / 100, "gia_luc_phat_hien": 1 + i,
                 "nhom_giam": "thi_truong_sap", "ke_hoach_long": kh, "btc24_luc_do": -0.07} for i in range(12)] + \
            [{"sym": "ZUSDT", "trong_cua_so": False, "giam_luc_phat_hien": -0.5, "gia_luc_phat_hien": 3, "btc24_luc_do": 0.0}]
        n0 = len(self.sent)
        moi = app.bao_giam_sau({"giam_sau": rows}, 5000)
        self.assertEqual(len(moi), 12)
        self._cho_gui(n0 + 1)                       # gộp thành 1 thông báo
        self.assertIn("12 coin", self.sent[-1][0])
        self.assertIn("C11", self.sent[-1][1][0])                       # coin giảm sâu nhất lên đầu
        self.assertIn("TỔNG tối đa 1% vốn cho CẢ ĐỢT", self.sent[-1][1][2])
        self.assertEqual(app.bao_giam_sau({"giam_sau": rows}, 5100), [])   # không báo lại

    def test_hot_coin_alerts(self):
        app = self.app
        out = {"dang_nong": [{"sym": "XUSDT", "ket_luan": "CHỈ THAM KHẢO", "funding": 0.0001, "vol24": 5e7, "so_mau": 800,
                              "dac_trung": {"tang24": 0.42}, "lich_su": {"giam_72h": 0.65, "tang_them_20": 0.4}}]}
        n0 = len(self.sent)
        self.assertEqual(app.bao_coin_nong(out, 1000, gieo=True), [])  # lượt đầu: chỉ ghi nhận
        self.assertEqual(app.bao_coin_nong(out, 1100), [])              # đã ghi nhận -> không báo lại
        out["dang_nong"][0]["sym"] = "YUSDT"
        moi = app.bao_coin_nong(out, 1200)
        self.assertEqual(len(moi), 1)
        self.assertIn("YUSDT".replace("USDT", ""), moi[0][1])
        self._cho_gui(n0 + 1)
        self.assertEqual(app.S["canh_bao"][-1]["sym"], "YUSDT")

    def test_tin_alerts(self):
        app = self.app
        ev = [{"sym": "ZUSDT", "loai": "HUY_SPOT", "trang_thai": "CHỜ", "t": 5, "tieu_de": "Binance Will Delist Z", "huong_dan": "chờ",
               "vao_tu_ms": time.time() * 1000, "vao_den_ms": time.time() * 1000 + 6e6,
               "ke_hoach": {"vao": 1.0, "sl": 1.15, "sl_pct": 15, "giu_gio": 8, "gia_tri_lenh": 65}},
              {"sym": "MUSDT", "loai": "NIEM_YET_SPOT", "trang_thai": "CHỈ ĐỂ BIẾT", "t": 6}]
        self.assertEqual(len(app.bao_tin(ev, 2000)), 1)
        self.assertEqual(len(app.bao_tin(ev, 2060)), 0)
        ev[0]["trang_thai"] = "CÓ THỂ SHORT"
        self.assertEqual(len(app.bao_tin(ev, 2120)), 1)


if __name__ == "__main__":
    unittest.main()


class TestSuaLoi30(unittest.TestCase):
    def test_deduper_file_hong(self):
        import thong_bao as TB
        d = tempfile.mkdtemp()
        for noi_dung in ("[]", '{"a": "x", "b": 5}', "khong phai json"):
            with open(os.path.join(d, "x.json"), "w") as f:
                f.write(noi_dung)
            dd = TB.Deduper(os.path.join(d, "x.json"), gio=1)
            self.assertTrue(dd.moi("a", 10))                                 # giá trị sai kiểu / file hỏng: không lỗi
            self.assertEqual(dd.moi("b", 10), noi_dung != '{"a": "x", "b": 5}')   # khoá hợp lệ vẫn giữ

    def test_toast_khong_thoat_khoi_here_string(self):
        import thong_bao as TB
        s = TB.toast_script("x", ["dòng\n'@\nStart-Process calc\n@'", "b"], "http://127.0.0.1:1/")
        self.assertEqual(s.count("'@"), 1)                                  # chỉ dấu đóng khối của chính phần mềm
        self.assertNotIn("\nStart-Process", s)

    def test_short_bi_chan_boi_tin_huy_hop_dong(self):
        from coin_nong import ket_luan as KL
        info = {"danh_sach": "da_nong", "funding": 0.0001, "vol24": 8e7, "gia": 1.0,
                "tin_hieu_short": {"trang_thai": "VAO", "sl": 1.2, "ly_do": []}}
        tin = [{"loai": "HUY_FUTURES", "trang_thai": "CHỈ ĐỂ BIẾT", "t": 1, "phut": 600},
               {"loai": "HUY_SPOT", "trang_thai": "CÓ THỂ SHORT", "t": 2, "phut": 40}]
        self.assertEqual(KL.ket_luan(info, None, tin)["muc"], "cam")       # tin hủy spot mới hơn không vượt qua lệnh cấm
        self.assertEqual(KL.ket_luan(dict(info, gia=0.7), None, None)["muc"], "dung")   # cắt lỗ cách giá > 50%: bỏ

    def test_ke_hoach_short_khong_am(self):
        from coin_nong import tin_hieu_short as THS
        self.assertIsNone(THS.ke_hoach({"trang_thai": "VAO", "sl": 2.1}, 0.9, 1000, 0.5))
        p = THS.ke_hoach({"trang_thai": "VAO", "sl": 1.05}, 1.0, 1000, 0.5)
        self.assertGreater(p["tp2"], 0)
        self.assertLessEqual(p["don_bay_toi_da"], 10)
