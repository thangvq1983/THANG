# -*- coding: utf-8 -*-
"""Test bộ phân tích vàng: chỉ báo, 3 thiết lập, luật thời gian, lịch tin, phiếu lệnh, chạy thử trên giấy (dữ liệu mẫu, không gọi mạng)."""
import datetime as dt
import json
import math
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from vang import analysis as A  # noqa: E402
from vang import backtest as BT  # noqa: E402

H = A.H
RULES = {"khong_vao_cuoi_tuan": True, "khong_vao_sau_thu6_gio_utc": 17, "dong_truoc_cuoi_tuan_gio_utc": 20,
         "khong_vao_dau_tuan_gio_utc": 1, "tranh_tin_gio": 3, "giu_toi_da_gio": 72}
RISK = {"von_usdt": 1000, "rui_ro_pct": 1.0, "ky_quy_toi_da_pct_von": 33, "don_bay_toi_da": 20, "ty_le_ky_quy_duy_tri": 0.025,
        "phi_moi_chieu_pct": 0.05, "truot_gia_pct": 0.01}


def utc(s):
    return int(dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def candles(n, start="2026-01-05 00:00", p0=3000.0, step=0.0, wiggle=2.0):
    t0 = utc(start)
    out = []
    for i in range(n):
        o = p0 + i * step
        c = o + step
        out.append({"t": t0 + i * H, "o": o, "h": max(o, c) + wiggle, "l": min(o, c) - wiggle, "c": c, "qv": 1.0})
    return out


class TestIndicators(unittest.TestCase):
    def test_ema_atr_resample(self):
        self.assertEqual(A.ema([1, 1, 1], 5), [1, 1, 1])
        c = candles(48)
        self.assertAlmostEqual(A.atr(c)[-1], 4.0, places=3)                 # h-l = 2×wiggle
        d = A.resample(c, 24)
        self.assertEqual(len(d), 2)
        self.assertEqual(d[0]["h"], max(x["h"] for x in c[:24]))

    def test_closed_index_no_lookahead(self):
        c = candles(30)
        h4 = A.resample(c, 4)
        idx = A.closed_index(c, h4, 4)
        self.assertEqual(idx[0], -1)                                         # nến 1h đầu: chưa có nến H4 nào đóng
        self.assertEqual(idx[3], 0)                                          # nến 1h thứ 4 đóng = nến H4 đầu đóng
        self.assertEqual(idx[4], 0)


class TestSetups(unittest.TestCase):
    def test_donchian_first_cross_only(self):
        c = candles(24 * 25, p0=3000, step=0.0)
        c += [dict(x, t=c[-1]["t"] + (k + 1) * H) for k, x in enumerate(candles(3, p0=3000))]
        for k, x in enumerate(c[-3:]):                                       # 3 nến cuối vượt mạnh lên
            x.update(o=3010 + k * 10, c=3020 + k * 10, h=3021 + k * 10, l=3009 + k * 10)
        B = A.build(c)
        sigs = [A.sig_pha_dinh_day_20n(B, i) for i in range(len(c) - 3, len(c))]
        self.assertEqual(sigs, [1, 0, 0])                                    # chỉ lần vượt đầu tiên

    def test_asia_break_once_per_day_with_trend(self):
        c = candles(24 * 20, start="2026-01-05 00:00", p0=3000, step=0.5)  # xu hướng tăng đều
        B = A.build(c)
        last_day = c[-1]["t"] // A.D
        fired = [i for i in range(len(c)) if c[i]["t"] // A.D == last_day and A.sig_pha_bien_phien_a(B, i)]
        self.assertEqual(len(fired), 1)
        hr = (c[fired[0]]["t"] // H) % 24
        self.assertTrue(7 <= hr < 16)
        self.assertEqual(A.sig_pha_bien_phien_a(B, fired[0]), 1)
        used = set()                                                          # chế độ kiểm chứng: cũng chỉ 1 lần/ngày
        n = sum(1 for i in range(len(c)) if c[i]["t"] // A.D == last_day and A.sig_pha_bien_phien_a(B, i, used))
        self.assertEqual(n, 1)

    def test_trend_pullback_needs_both_trends(self):
        c = candles(24 * 230, p0=2000, step=0.3)                             # tăng dài: D1 và H4 đều tăng
        x = c[-1]
        B = A.build(c)
        e = B["e1"][-1]
        x.update(o=e - 1, l=e - 3, c=e + 4, h=e + 5)                         # chạm EMA20 rồi đóng tăng
        B = A.build(c)
        self.assertEqual(A.trend(B, len(c) - 1), (1, 1))
        self.assertEqual(A.sig_xu_huong_hoi(B, len(c) - 1), 1)


class TestTimeRules(unittest.TestCase):
    def test_blocked_and_close(self):
        self.assertTrue(A.blocked(utc("2026-11-28 10:00"), [], RULES))       # thứ 7
        self.assertTrue(A.blocked(utc("2026-11-27 18:00"), [], RULES))       # thứ 6 sau 17h
        self.assertTrue(A.blocked(utc("2026-11-30 00:30"), [], RULES))       # thứ 2 vừa mở cửa
        self.assertEqual(A.blocked(utc("2026-11-25 14:00"), [], RULES), [])
        ev = [(utc("2026-12-09 19:00"), "FOMC")]
        self.assertTrue(A.blocked(utc("2026-12-09 17:00"), ev, RULES))
        self.assertEqual(A.blocked(utc("2026-12-09 23:00"), ev, RULES), [])
        self.assertTrue(A.must_close(utc("2026-11-27 20:00"), RULES))
        self.assertFalse(A.must_close(utc("2026-11-27 19:00"), RULES))

    def test_us_time_and_fomc_nfp(self):
        self.assertEqual(A.ny_to_utc_ms(dt.date(2026, 12, 9), 14, 0), utc("2026-12-09 19:00"))   # giờ mùa đông
        self.assertEqual(A.ny_to_utc_ms(dt.date(2026, 6, 17), 14, 0), utc("2026-06-17 18:00"))   # giờ mùa hè
        page = """<h4><a>2026 FOMC Meetings</a></h4>
          <div class="fomc-meeting__month"><strong>April/May</strong></div><div class="fomc-meeting__date">30-1</div>
          <div class="fomc-meeting__month"><strong>August</strong></div><div class="fomc-meeting__date">22 (notation vote)</div>
          <div class="fomc-meeting__month"><strong>December</strong></div><div class="fomc-meeting__date">8-9*</div>"""
        ev = A.parse_fomc(page)
        self.assertEqual([e[0] for e in ev], [utc("2026-05-01 18:00"), utc("2026-12-09 19:00")])
        self.assertIn("dự báo", ev[1][1])
        nfp = dict(A.nfp_estimates(utc("2026-12-01 10:00")))
        self.assertIn(utc("2026-12-04 13:30"), nfp)
        m = A.parse_manual_events(["2026-12-10 13:30 CPI Mỹ", "rác"])
        self.assertEqual(m, [(utc("2026-12-10 13:30"), "CPI Mỹ")])

    def test_session(self):
        self.assertEqual(A.session(utc("2026-11-25 14:00"))[0], "my")
        self.assertEqual(A.session(utc("2026-11-25 09:00"))[0], "au")
        self.assertEqual(A.session(utc("2026-11-28 09:00"))[0], "cuoi_tuan")
        self.assertEqual(A.next_weekend_close(utc("2026-11-25 14:00"), RULES), utc("2026-11-27 20:00"))


class TestPlan(unittest.TestCase):
    def test_sizing(self):
        p = A.plan(1, 3600.0, 17.0, {"sl_atr": 3.0, "rr": 2.0}, RISK)
        self.assertAlmostEqual(p["sl"], 3600 - 51)
        self.assertAlmostEqual(p["tp"], 3600 + 102)
        self.assertLessEqual(p["rui_ro_usdt"], 10.0001)                     # đúng 1% vốn (đã tính phí)
        self.assertGreater(p["rui_ro_usdt"], 9.5)
        self.assertAlmostEqual(p["kl_xau"] * 1000 % 1, 0, places=6)         # bước khối lượng 0.001
        self.assertLessEqual(p["ky_quy_usdt"], 330 + 1e-6)
        self.assertTrue(p["thanh_ly_an_toan"])
        s = A.plan(-1, 3600.0, 17.0, {"sl_atr": 3.0, "rr": 1.5}, RISK)
        self.assertGreater(s["sl"], 3600)
        self.assertLess(s["tp"], 3600)
        self.assertIsNone(A.plan(0, 3600, 17, {"sl_atr": 3, "rr": 2}, RISK))


class TestMacro(unittest.TestCase):
    def test_regime_corr(self):
        days = [f"2026-0{1 + i // 28}-{1 + i % 28:02d}" for i in range(80)]
        gold = [(d, 3000 * math.exp(0.01 * math.sin(i))) for i, d in enumerate(days)]
        ry = [(d, 2.0 - 0.5 * math.sin(i)) for i, d in enumerate(days)]       # lãi suất thực ngược pha
        usd = [(d, 100 + math.cos(i * 1.7)) for i, d in enumerate(days)]
        r = A.macro_regime(gold, ry, usd)
        self.assertLess(r["corr_lai_suat_thuc"], -0.9)
        self.assertEqual(r["so_phien"], 60)


class TestBacktestAndPaper(unittest.TestCase):
    def test_backtest_weekend_close_and_costs(self):
        c = candles(24 * 40, start="2026-01-05 00:00", p0=3000, step=0.5)
        tr = BT.run(c, "pha_bien_phien_a", 3.0, 2.0, RULES, [])
        self.assertTrue(tr)
        for x in tr:
            w = dt.datetime.fromtimestamp(x["t"] / 1000, dt.timezone.utc)
            self.assertLess(w.weekday(), 5)                                  # không vào cuối tuần
        self.assertTrue(all(math.isfinite(x["R"]) for x in tr))

    def test_paper_update(self):
        from vang.engine import Engine, Store

        class Fake:
            data_limiter = funding_limiter = None
            base_url = "fake"
        with tempfile.TemporaryDirectory() as d:
            cfg = {"luu_tru": {"thu_muc": d, "db": os.path.join(d, "v.db")}, "api": {}, "rui_ro": RISK, "luat": RULES}
            e = Engine(cfg, db_path=os.path.join(d, "v.db"), client=Fake())
            c = candles(10, start="2026-11-24 10:00", p0=3000)
            c[3].update(h=3100)                                              # nến thứ 4 chạm chốt lời
            e.store.ex("INSERT INTO tin_hieu(setup,t,huong,vao,sl,tp,rui_ro,ke_hoach,trang_thai) VALUES (?,?,?,?,?,?,?,?,'MỞ')",
                       ("pha_dinh_day_20n", c[0]["t"], 1, 3000, 2950, 3075, 50, json.dumps({})))
            e.paper_update(c, RULES)
            r = e.store.q("SELECT * FROM tin_hieu")[0]
            self.assertEqual(r["trang_thai"], "ĐÃ ĐÓNG")
            self.assertEqual(r["ly_do_dong"], "CHỐT LỜI")
            self.assertAlmostEqual(r["R"], (75 - 3000 * 0.0012) / 50)
            fri = candles(12, start="2026-11-27 12:00", p0=3000)             # thứ 6: tới 20h UTC thì đóng
            e.store.ex("INSERT INTO tin_hieu(setup,t,huong,vao,sl,tp,rui_ro,ke_hoach,trang_thai) VALUES (?,?,?,?,?,?,?,?,'MỞ')",
                       ("pha_bien_phien_a", fri[0]["t"], -1, 3000, 3050, 2900, 50, json.dumps({})))
            e.paper_update(fri, RULES)
            r = e.store.q("SELECT * FROM tin_hieu WHERE setup='pha_bien_phien_a'")[0]
            self.assertEqual(r["ly_do_dong"], "ĐÓNG TRƯỚC CUỐI TUẦN")
            self.assertEqual(r["t_dong"], utc("2026-11-27 20:00"))                 # đóng đúng 20h UTC (nến 19–20h)
            self.assertIsInstance(e.store, Store)
            e.store.conn.close()


if __name__ == "__main__":
    unittest.main()


class TestMultiAsset(unittest.TestCase):
    def test_asset_config_crypto_rules(self):
        from vang.engine import asset_config, db_name, load_config
        cfg = load_config()
        btc = asset_config(cfg, "btcusdt")
        self.assertEqual(btc["loai"], "crypto")
        self.assertIsNone(btc["luat"]["dong_truoc_cuoi_tuan_gio_utc"])
        self.assertEqual(asset_config(cfg, "XAUUSDT")["luat"]["dong_truoc_cuoi_tuan_gio_utc"], 20)
        self.assertEqual(db_name(cfg, "BTCUSDT"), "lich_su_tai_san_BTCUSDT.db")
        self.assertEqual(db_name(cfg, "XAUUSDT"), cfg["luu_tru"]["db"])
        with self.assertRaises(KeyError):
            asset_config(cfg, "DOGEUSDT")
        rules = btc["luat"]
        self.assertEqual(A.blocked(utc("2026-11-28 10:00"), [], rules), [])          # coin: cuối tuần vẫn vào được
        self.assertFalse(A.must_close(utc("2026-11-27 21:00"), rules))
        self.assertIsNone(A.next_weekend_close(utc("2026-11-25 14:00"), rules))
        self.assertTrue(A.blocked(utc("2026-12-09 18:00"), [(utc("2026-12-09 19:00"), "FOMC")], rules))  # vẫn tránh tin

    def test_bias_score_and_signal_hour(self):
        c = candles(24 * 230, p0=2000, step=0.3)
        B = A.build(c)
        i = len(c) - 1
        sc, parts = A.bias_score(B, i)
        self.assertEqual(sc, 5)
        self.assertEqual(parts["xu_huong_d1"], 2)
        hits = [j for j in range(len(c) - 48, len(c)) if A.sig_huong_nghieng(B, j)]
        self.assertEqual(len(hits), 2)                                               # mỗi ngày một lần
        self.assertTrue(all((c[j]["t"] // H) % 24 == 12 for j in hits))


class TestReviewFixes(unittest.TestCase):
    def test_liquidation_exact_and_margin_cap(self):
        p = A.plan(-1, 4000.0, 15.0, {"sl_atr": 3.0, "rr": 1.5}, RISK)
        L, mmr = p["don_bay"], RISK["ty_le_ky_quy_duy_tri"]
        self.assertAlmostEqual(p["gia_thanh_ly_uoc_tinh"], 4000 * (1 + 1 / L) / (1 + mmr))
        q = A.plan(1, 4000.0, 15.0, {"sl_atr": 3.0, "rr": 1.5}, RISK)
        self.assertAlmostEqual(q["gia_thanh_ly_uoc_tinh"], 4000 * (1 - 1 / q["don_bay"]) / (1 - mmr))
        tight = A.plan(1, 4000.0, 0.5, {"sl_atr": 1.0, "rr": 1.5}, RISK)       # SL rất hẹp
        self.assertTrue(tight["giam_khoi_luong"])
        self.assertLessEqual(tight["ky_quy_usdt"], 330 + 1e-6)
        self.assertLess(tight["rui_ro_usdt"], 10)

    def test_events_keep_manual_when_fed_down(self):
        from vang import engine as VE

        class Fake:
            data_limiter = funding_limiter = None
            base_url = "fake"

        class DownHTTP:
            def get(self, *a, **k):
                raise ConnectionError("Fed không truy cập được")
        with tempfile.TemporaryDirectory() as d:
            cfg = {"luu_tru": {"thu_muc": d, "db": "v.db"}, "api": {}, "rui_ro": RISK, "luat": RULES,
                   "vi_mo": {"fomc_url": "x", "tin_them": ["2026-12-10 13:30 CPI Mỹ"], "uoc_tinh_nfp": True}}
            VE._SHARED.update(fomc=(0.0, None), fomc_loi=0.0)
            e = VE.Engine(cfg, db_path=os.path.join(d, "v.db"), client=Fake())
            e.http = DownHTTP()
            ev = e.events(utc("2026-12-01 10:00"))
            self.assertIn((utc("2026-12-10 13:30"), "CPI Mỹ"), ev)
            self.assertTrue(any("NFP" in n for _, n in ev))
            self.assertTrue(any("FOMC" in x for x in e.errors))
            e.store.conn.close()

    def test_session_crypto_friday_night(self):
        self.assertNotEqual(A.session(utc("2026-11-27 22:30"), weekend=False)[0], "cuoi_tuan")
        self.assertEqual(A.session(utc("2026-11-27 22:30"))[0], "cuoi_tuan")         # vàng: đã đóng cửa (22h UTC mùa đông)
        self.assertNotEqual(A.session(utc("2026-11-27 21:30"))[0], "cuoi_tuan")      # vàng: chưa đóng


class TestChuyenGia(unittest.TestCase):
    def _data(self, down=True, bounce_now=True, crossed=False):
        """Ngày: giảm đều 260 ngày; 4h: 120 nến quanh EMA50 với 2 nến cuối điều khiển trạng thái."""
        from vang import chuyen_gia as CG  # noqa: F401
        sgn = -1 if down else 1
        k1d = [{"t": utc("2025-01-01 00:00") + i * 24 * H, "o": 0, "h": 0, "l": 0, "c": 1000 + sgn * i * 2.0} for i in range(260)]
        base = k1d[-1]["c"]
        k4h = [{"t": utc("2026-01-01 00:00") + i * 4 * H, "o": base, "h": base + 5, "l": base - 5, "c": base} for i in range(120)]
        up = -sgn                                   # phía của nhịp hồi (ngược xu hướng)
        if crossed:                                 # nến trước ở phía hồi, nến vừa đóng quay lại phía xu hướng
            k4h[-2]["c"] = base + up * 30
            k4h[-1]["c"] = base - up * 30
        elif bounce_now:
            k4h[-1]["c"] = base + up * 30
        else:
            k4h[-1]["c"] = base - up * 30
            k4h[-2]["c"] = base - up * 30
        k1h = [{"t": utc("2026-01-20 00:00") + i * H, "o": base, "h": base + 4, "l": base - 4, "c": base} for i in range(100)]
        return k1h, k4h, k1d, base

    def test_states_and_plan(self):
        from vang import chuyen_gia as CG
        k1h, k4h, k1d, base = self._data(crossed=True)
        r = CG.analyze("BTCUSDT", k1h, k4h, k1d, base - 30, utc("2026-01-21 10:00"), [], RULES, RISK)
        self.assertEqual(r["huong"], "SHORT")
        self.assertEqual(r["trang_thai"], "CÓ THỂ VÀO")
        p = r["ke_hoach"]
        self.assertGreater(p["sl"], p["vao"])
        self.assertLess(p["tp"], p["vao"])
        self.assertAlmostEqual(p["vao"] - p["tp"], 2 * (p["sl"] - p["vao"]))
        self.assertLessEqual(p["rui_ro_usdt"], 10.0001)
        far = CG.analyze("BTCUSDT", k1h, k4h, k1d, base - 30 - 10 * r["atr_1h"], utc("2026-01-21 10:00"), [], RULES, RISK)
        self.assertEqual(far["trang_thai"], "ĐÃ CHẠY XA")
        k1h, k4h, k1d, base = self._data(bounce_now=True)
        w = CG.analyze("BTCUSDT", k1h, k4h, k1d, base + 30, utc("2026-01-21 10:00"), [], RULES, RISK)
        self.assertEqual(w["trang_thai"], "CHỜ KÍCH HOẠT")
        self.assertIsNotNone(w["kich_hoat"])
        k1h, k4h, k1d, base = self._data(bounce_now=False)
        n = CG.analyze("BTCUSDT", k1h, k4h, k1d, base - 30, utc("2026-01-21 10:00"), [], RULES, RISK)
        self.assertEqual(n["trang_thai"], "CHỜ NHỊP HỒI")
        self.assertIsNone(n["ke_hoach"])
        k1h, k4h, k1d, base = self._data(down=False, crossed=True)
        self.assertEqual(CG.analyze("X", k1h, k4h, k1d, base + 30, utc("2026-01-21 10:00"), [], RULES, RISK)["huong"], "LONG")

    def test_blocked_and_pick(self):
        from vang import chuyen_gia as CG
        k1h, k4h, k1d, base = self._data(crossed=True)
        ev = [(utc("2026-01-21 11:00"), "FOMC – quyết định lãi suất")]
        r = CG.analyze("BTCUSDT", k1h, k4h, k1d, base - 30, utc("2026-01-21 10:00"), ev, RULES, RISK)
        self.assertEqual(r["trang_thai"], "KHÔNG VÀO LÚC NÀY")
        self.assertTrue(any("FOMC trong 72" in x for x in r["canh_bao"]))
        a = {"sym": "A", "trang_thai": "CHỜ KÍCH HOẠT", "do_tin_cay": "THẤP", "ke_hoach": {"rui_ro_pct_gia": 1.0}}
        b = {"sym": "B", "trang_thai": "CHỜ KÍCH HOẠT", "do_tin_cay": "TRUNG BÌNH", "ke_hoach": {"rui_ro_pct_gia": 3.0}}
        c = {"sym": "C", "trang_thai": "CÓ THỂ VÀO", "do_tin_cay": "THẤP", "ke_hoach": {"rui_ro_pct_gia": 2.0}}
        self.assertEqual(CG.pick([a, b]), "B")                    # độ tin cậy kiểm chứng trước, cắt lỗ hẹp sau
        self.assertEqual(CG.pick([a, b, c]), "C")                 # có thể vào ngay luôn được ưu tiên
        self.assertIsNone(CG.pick([{"sym": "D", "trang_thai": "CHỜ NHỊP HỒI", "ke_hoach": None}]))
        self.assertEqual(CG.confidence([["x", {"tb_R": 0.1, "so_lenh": 50}], ["y", {"tb_R": 0.2, "so_lenh": 40}]]), "TRUNG BÌNH")
        self.assertEqual(CG.confidence([["x", {"tb_R": 0.1, "so_lenh": 50}], ["y", {"tb_R": -0.2, "so_lenh": 40}]]), "THẤP")

    def test_backtest_runs(self):
        from vang import chuyen_gia as CG
        c = []
        p = 1000.0
        for i in range(24 * 400):                                   # giảm dài rồi dao động: phải có giao dịch, R hữu hạn
            p *= 0.9995 if (i // 120) % 3 else 1.0012
            c.append({"t": utc("2024-01-01 00:00") + i * H, "o": p, "h": p * 1.003, "l": p * 0.997, "c": p, "qv": 1})
        tr = CG.backtest(c, dict(RULES, dong_truoc_cuoi_tuan_gio_utc=None, khong_vao_cuoi_tuan=False,
                                 khong_vao_sau_thu6_gio_utc=None, khong_vao_dau_tuan_gio_utc=None), [])
        self.assertTrue(tr)
        self.assertTrue(all(math.isfinite(x["R"]) for x in tr))


class TestConfigMerge(unittest.TestCase):
    def test_old_user_config_does_not_break(self):
        """Cập nhật từ bản cũ: vang/config.yaml của người dùng thiếu `tai_san` -> vẫn có đủ 5 tài sản, giữ vốn của người dùng."""
        import shutil
        import yaml
        import cau_hinh_gop
        here = os.path.join(ROOT, "vang")
        with tempfile.TemporaryDirectory() as d:
            shutil.copy(os.path.join(here, "config.yaml"), os.path.join(d, "config_mac_dinh.yaml"))
            old = yaml.safe_load(open(os.path.join(here, "config.yaml"), encoding="utf-8"))
            for k in ("tai_san", "luat_crypto", "phien_ban_cau_hinh"):
                old.pop(k, None)
            old["rui_ro"]["von_usdt"] = 5000
            old["thiet_lap"]["pha_dinh_day_20n"]["bat"] = True           # giá trị cũ đã bị sửa ở bản mới
            yaml.safe_dump(old, open(os.path.join(d, "config.yaml"), "w", encoding="utf-8"), allow_unicode=True)
            cfg, note = cau_hinh_gop.load(d, giu_lai=("rui_ro", "thong_bao", "vi_mo.tin_them", "chu_ky_phut"))
            self.assertIn("BTCUSDT", cfg["tai_san"])
            self.assertEqual(cfg["rui_ro"]["von_usdt"], 5000)
            self.assertFalse(cfg["thiet_lap"]["pha_dinh_day_20n"]["bat"])  # theo mặc định mới (đã kiểm chứng)
            self.assertIsNotNone(note)
            from vang.engine import asset_config
            self.assertEqual(asset_config(cfg, "ETHUSDT")["loai"], "crypto")
            new = dict(old, phien_ban_cau_hinh=2)                          # file đời mới: gộp đầy đủ, người dùng thắng
            yaml.safe_dump(new, open(os.path.join(d, "config.yaml"), "w", encoding="utf-8"), allow_unicode=True)
            cfg2, note2 = cau_hinh_gop.load(d)
            self.assertTrue(cfg2["thiet_lap"]["pha_dinh_day_20n"]["bat"])
            self.assertIn("SOLUSDT", cfg2["tai_san"])
            self.assertIsNone(note2)
