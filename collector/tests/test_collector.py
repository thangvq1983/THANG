# -*- coding: utf-8 -*-
"""Test phần tính chỉ số, sổ lệnh, upsert, stale, thanh lý của module thu thập – chỉ dùng dữ liệu mẫu (không gọi mạng)."""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from collector import metrics as M  # noqa: E402
from collector import snapshot as SN  # noqa: E402
from collector.db import DB  # noqa: E402
from collector.fetch import Collector  # noqa: E402
from collector.liq import Buckets, parse  # noqa: E402
from collector.main import load_config  # noqa: E402

H = 3_600_000
D = 24 * H
NOW = 1_800_000_000_000 // H * H + 30 * 60_000          # mốc cố định, giữa một giờ


def candles(iv_ms, n, end, start_price=100.0, step=1.0, qv=1000.0, buy_frac=0.5):
    """n nến liên tiếp, nến cuối chứa thời điểm `end`; giá mở tăng dần `step` mỗi nến."""
    first = end // iv_ms * iv_ms - (n - 1) * iv_ms
    out = []
    for i in range(n):
        o = start_price + i * step
        out.append({"ts": first + i * iv_ms, "close_time": first + (i + 1) * iv_ms - 1, "o": o, "h": o + 2, "l": o - 2,
                    "c": o + step, "v": 10, "qv": qv, "taker_buy_qv": qv * buy_frac, "fetched_at": end})
    return out


class TestPriceChanges(unittest.TestCase):
    def test_changes_from_open_of_candle(self):
        k15 = candles(15 * 60_000, 40, NOW, start_price=100, step=1)
        k1h = candles(H, 200, NOW, start_price=50, step=0.5)
        ch = M.price_changes(200.0, NOW, k15, k1h)
        ref1h = M.price_at(k15, NOW - H)
        self.assertAlmostEqual(ch["1h"], (200 / ref1h - 1) * 100)
        # 40 nến 15m chỉ phủ 10 giờ -> 24h tự dùng nến 1h thay thế
        self.assertAlmostEqual(ch["24h"], (200 / M.price_at(k1h, NOW - 24 * H) - 1) * 100)
        k15_long = candles(15 * 60_000, 120, NOW, start_price=100, step=1)                    # 30 giờ nến 15m
        ch2 = M.price_changes(200.0, NOW, k15_long, k1h)
        self.assertAlmostEqual(ch2["24h"], (200 / M.price_at(k15_long, NOW - 24 * H) - 1) * 100)
        self.assertIsNotNone(ch["7d"])
        self.assertEqual(M.price_changes(200.0, NOW, k15, k1h, pct24_ticker=12.5)["24h"], 12.5)  # ưu tiên ticker

    def test_insufficient_history_is_none(self):
        k15 = candles(15 * 60_000, 3, NOW)
        k1h = candles(H, 10, NOW)
        ch = M.price_changes(100, NOW, k15, k1h)
        self.assertIsNone(ch["24h"])
        self.assertIsNone(ch["7d"])

    def test_price_at_gap_returns_none(self):
        k = candles(H, 5, NOW)
        k = k[:2] + k[3:]                                # thủng một nến
        self.assertIsNone(M.price_at(k, k[1]["close_time"] + 10 * 60_000))
        self.assertEqual(M.price_at(k, k[0]["ts"] + 1), k[0]["o"])

    def test_range_distance(self):
        k1h = candles(H, 200, NOW, start_price=100, step=0)
        k1h[-10]["h"] = 150
        k1h[-20]["l"] = 50
        k1d = candles(D, 40, NOW, start_price=100, step=0)
        r = M.range_distance(120.0, NOW, k1h, k1d)
        self.assertEqual(r["7d"]["dinh"], 150)
        self.assertEqual(r["7d"]["day"], 50)
        self.assertAlmostEqual(r["7d"]["cach_dinh_pct"], (120 / 150 - 1) * 100)
        self.assertAlmostEqual(r["7d"]["cach_day_pct"], (120 / 50 - 1) * 100)
        self.assertIsNotNone(r["30d"])
        self.assertIsNone(M.range_distance(120.0, NOW, k1h, k1d[-10:])["30d"])   # 10 ngày: chưa đủ 30 ngày


class TestOIFundingVolume(unittest.TestCase):
    def test_oi_changes(self):
        oi5 = [{"ts": NOW - 5 * H + i * 300_000, "oi": 1000 + i} for i in range(60)]
        oi1h = [{"ts": NOW - 30 * H + i * H, "oi": 800 + i * 10} for i in range(30)]
        ch = M.oi_changes(1100, NOW, oi5, oi1h)
        ref1 = M.value_at(oi5, NOW - H, "oi", 600_000)
        self.assertAlmostEqual(ch["1h"], (1100 / ref1 - 1) * 100)
        self.assertAlmostEqual(ch["24h"], (1100 / M.value_at(oi1h, NOW - 24 * H, "oi", 2 * H) - 1) * 100)

    def test_oi_missing_window(self):
        self.assertIsNone(M.oi_changes(1100, NOW, [], [])["4h"])

    def test_oi_to_volume(self):
        self.assertAlmostEqual(M.oi_to_volume(100, 50, 10000), 0.5)
        self.assertIsNone(M.oi_to_volume(100, 50, 0))

    def test_funding(self):
        hist = [{"ts": NOW - i * 8 * H, "rate": 0.0001} for i in range(30)][::-1]
        f = M.funding_stats(0.0003, hist, NOW, 8)
        self.assertAlmostEqual(f["tb_7d"], 0.0001)
        self.assertEqual(f["so_ky_7d"], 22)                       # 7 ngày × 3 kỳ + kỳ biên
        self.assertAlmostEqual(f["quy_nam_pct"], 0.0003 * 3 * 365 * 100)
        f4 = M.funding_stats(0.0003, hist, NOW, 4)                # coin kỳ 4h: quy năm gấp đôi, quy về 8h gấp đôi
        self.assertAlmostEqual(f4["quy_nam_pct"], 2 * f["quy_nam_pct"])
        self.assertAlmostEqual(f4["quy_ve_8h"], 0.0006)

    def test_volume_spike(self):
        k1d = candles(D, 9, NOW, qv=1_000_000)
        v = M.volume_spike(3_000_000, k1d, NOW)
        self.assertAlmostEqual(v["he_so"], 3.0)
        self.assertIsNone(M.volume_spike(3_000_000, k1d[-5:], NOW)["he_so"])


class TestFlowDepthLiq(unittest.TestCase):
    def test_cvd(self):
        k = candles(15 * 60_000, 30, NOW, qv=1000, buy_frac=0.7)
        c1 = M.cvd(k, NOW, 1)
        n = len([x for x in k if x["ts"] >= NOW - H])
        self.assertAlmostEqual(c1["usdt"], n * (2 * 700 - 1000))
        self.assertAlmostEqual(c1["pct_volume"], 40.0)
        self.assertIsNone(M.cvd(k[-3:], NOW, 4))

    def test_depth_bands_and_coverage(self):
        bids = [["99.9", "10"], ["99.5", "10"], ["98.5", "10"], ["97.0", "10"]]
        asks = [["100.1", "10"], ["100.5", "10"], ["101.5", "10"], ["103.0", "10"]]
        d = M.depth_stats(bids, asks)
        self.assertAlmostEqual(d["mid"], 100.0)
        self.assertAlmostEqual(d["bid_1"], 999 + 995)            # 99.9 và 99.5 (>= 99)
        self.assertAlmostEqual(d["ask_1"], 1001 + 1005)
        self.assertAlmostEqual(d["bid_2"], 999 + 995 + 985)
        self.assertTrue(d["du_2"])
        thin = M.depth_stats([["99.95", "1"]], [["100.05", "1"]])
        self.assertFalse(thin["du_1"])                           # sổ lệnh chỉ phủ 0.05%: không đủ tính ±1%

    def test_liq_parse_and_buckets(self):
        msg = json.dumps({"stream": "!forceOrder@arr", "data": {"e": "forceOrder", "o": {
            "s": "XUSDT", "S": "SELL", "q": "10", "p": "1.9", "ap": "2.0", "z": "10", "T": NOW, "st": 1}}})
        s, ts, side, usd = parse(msg)
        self.assertEqual((s, side, usd), ("XUSDT", "long", 20.0))
        self.assertIsNone(parse(json.dumps({"o": {"s": "XUSD_PERP", "S": "BUY", "st": 2, "q": "1", "p": "1"}})))
        b = Buckets()
        b.add("XUSDT", NOW, "long", 20)
        b.add("XUSDT", NOW + 1000, "short", 5)
        rows = {(r["interval"], r["ts"]): r for r in b.drain()}
        self.assertEqual(rows[("5m", NOW // 300_000 * 300_000)]["long_usd"], 20)
        self.assertEqual(rows[("1h", NOW // H * H)]["short_n"], 1)
        self.assertEqual(b.drain(), [])

    def test_liq_totals_coverage(self):
        bk = [{"ts": NOW - i * 300_000, "long_usd": 10, "short_usd": 1} for i in range(300)]
        t1 = M.liquidation_totals(bk, NOW, 1, alive_minutes=30)
        self.assertEqual(t1["long_usd"], 10 * 13)
        self.assertEqual(t1["do_phu_pct"], 50.0)

    def test_pump_flag(self):
        cfg = {"tang_24h_pct": 20, "tang_7d_pct": 40, "oi_24h_tang_pct": 10, "funding_toi_thieu": 0.0005}
        self.assertTrue(M.pump_flag(25, 10, 15, 0.001, cfg)["pump"])
        self.assertTrue(M.pump_flag(5, 50, 15, 0.001, cfg)["pump"])
        self.assertFalse(M.pump_flag(25, 10, 5, 0.001, cfg)["pump"])         # OI không tăng đủ
        self.assertFalse(M.pump_flag(25, 10, 15, 0.0001, cfg)["pump"])       # funding chưa cao
        self.assertFalse(M.pump_flag(None, None, None, None, cfg)["pump"])

    def test_stale(self):
        self.assertFalse(M.is_stale(NOW - 9 * 60_000, NOW, 5))
        self.assertTrue(M.is_stale(NOW - 11 * 60_000, NOW, 5))
        self.assertTrue(M.is_stale(None, NOW, 5))


class TestDB(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = DB(os.path.join(self.tmp.name, "t.db"))

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def test_upsert_no_duplicates(self):
        row = {"symbol": "X", "interval": "1h", "ts": 1, "o": 1, "h": 2, "l": 0, "c": 1.5, "v": 1, "qv": 1, "trades": 1,
               "taker_buy_v": 0.5, "taker_buy_qv": 0.5, "close_time": 2, "fetched_at": 10}
        self.db.upsert("klines", [row])
        self.db.upsert("klines", [dict(row, c=1.7, fetched_at=20)])
        r = self.db.q("SELECT * FROM klines")
        self.assertEqual(len(r), 1)
        self.assertEqual((r[0]["c"], r[0]["fetched_at"]), (1.7, 20))

    def test_liq_additive(self):
        r = {"symbol": "X", "interval": "5m", "ts": 0, "long_usd": 5.0, "short_usd": 1.0, "long_n": 1, "short_n": 1, "fetched_at": 1}
        self.db.upsert("liq", [r], add_cols=("long_usd", "short_usd", "long_n", "short_n"))
        self.db.upsert("liq", [r], add_cols=("long_usd", "short_usd", "long_n", "short_n"))
        x = self.db.one("SELECT * FROM liq")
        self.assertEqual((x["long_usd"], x["long_n"]), (10.0, 2))

    def test_snapshot_marks_stale_and_builds(self):
        """Snapshot từ DB mẫu: chỉ số có mặt, dữ liệu chi tiết cũ được đánh dấu stale."""
        cfg = load_config()
        now = NOW
        db = self.db
        db.upsert("symbols", [{"symbol": "X", "base": "X", "status": "TRADING", "contract_type": "PERPETUAL",
                               "tick_size": 0.01, "step_size": 1, "onboard_date": 1, "funding_interval_h": 8, "fetched_at": now}])
        db.upsert("ticker", [{"symbol": "X", "interval": "24h", "ts": now, "last": 120, "open": 100, "high": 125, "low": 99,
                              "pct": 20, "volume": 1, "quote_volume": 5_000_000, "fetched_at": now}])
        db.upsert("premium", [{"symbol": "X", "interval": "now", "ts": now, "mark": 120, "index_price": 119.9,
                               "funding": 0.0006, "next_funding": now + H, "interest": 0.0001, "fetched_at": now}])
        old = now - 3 * 3600_000                       # dữ liệu chi tiết lấy 3 giờ trước > 2 × 15 phút -> stale
        for iv, ms, n in (("15m", 900_000, 400), ("1h", H, 400), ("4h", 4 * H, 200), ("1d", D, 60)):
            db.upsert("klines", [dict(c, symbol="X", interval=iv, v=1, trades=1, taker_buy_v=0.5, fetched_at=old)
                                 for c in candles(ms, n, now, start_price=80, step=0.05)])
        db.upsert("oi", [{"symbol": "X", "interval": "now", "ts": now, "oi": 1150, "fetched_at": now}])
        db.upsert("oi_hist", [{"symbol": "X", "interval": "1h", "ts": now - i * H, "oi": 1000.0, "oi_value": 1, "fetched_at": now}
                              for i in range(30)])
        snap = SN.build(db, cfg, "X", now, ctx={})
        self.assertAlmostEqual(snap["oi"]["thay_doi_pct"]["24h"], 15.0)
        self.assertTrue(snap["stale"]["nen_1h"])
        self.assertFalse(snap["stale"]["ticker"])
        self.assertTrue(any("nen_1h" in w for w in snap["canh_bao"]))
        self.assertEqual(len(snap["nen"]["1h"]["du_lieu"]), cfg["chi_so"]["so_nen_snapshot"])
        self.assertTrue(snap["co_pump"]["oi"] and snap["co_pump"]["funding"])
        self.assertIn("GMT+7", snap["tao_luc_vn"])
        json.dumps(snap)                                # xuất JSON được


class FakeClient:
    """Client giả: kiểm tra một endpoint lỗi không làm dừng cả lượt quét."""
    request_count = 0
    banned_until = 0
    data_limiter = funding_limiter = None

    def exchange_info(self):
        return {"symbols": [{"symbol": "AUSDT", "baseAsset": "A", "status": "TRADING", "contractType": "PERPETUAL",
                             "quoteAsset": "USDT", "onboardDate": 1, "filters": [
                                 {"filterType": "PRICE_FILTER", "tickSize": "0.01"}, {"filterType": "LOT_SIZE", "stepSize": "1"}]}]}

    def funding_info(self):
        return [{"symbol": "AUSDT", "fundingIntervalHours": 4}]

    def ticker_24h(self):
        raise RuntimeError("giả lập lỗi mạng")

    def premium_index_all(self):
        return [{"symbol": "AUSDT", "markPrice": "1.5", "indexPrice": "1.49", "lastFundingRate": "0.0001",
                 "nextFundingTime": 1, "interestRate": "0.0001", "time": 5}]


class TestCollectorResilience(unittest.TestCase):
    def test_one_endpoint_failure_does_not_stop_round(self):
        with tempfile.TemporaryDirectory() as d:
            db = DB(os.path.join(d, "t.db"))
            col = Collector(load_config(), db, client=FakeClient())
            res = col.quick()
            self.assertEqual(len(res["loi"]), 1)
            self.assertIn("ticker/24hr", res["loi"][0])
            self.assertEqual(db.one("SELECT COUNT(*) n FROM premium")["n"], 1)    # premiumIndex vẫn được lưu
            self.assertEqual(db.one("SELECT funding_interval_h h FROM symbols")["h"], 4)
            db.close()


if __name__ == "__main__":
    unittest.main()


class Test418(unittest.TestCase):
    def test_418_stops_all_requests(self):
        """HTTP 418 (IP bị cấm): báo lỗi ngay, mọi lần gọi sau đó KHÔNG gửi request tới hết hạn cấm."""
        from unittest import mock
        from binance_client import BinanceError, BinanceFutures
        cli = BinanceFutures(stop_on_418=True)
        resp = mock.Mock(status_code=418, headers={"Retry-After": "120"}, url="https://fapi.binance.com/x")
        with mock.patch.object(cli.session, "get", return_value=resp) as g, mock.patch("time.sleep") as sl:
            with self.assertRaises(BinanceError):
                cli.get("/fapi/v1/ticker/24hr", weight=40)
            with self.assertRaises(BinanceError):
                cli.get("/fapi/v1/premiumIndex", weight=10)
            self.assertEqual(g.call_count, 1)               # chỉ đúng 1 request, không thử lại
            sl.assert_not_called()                          # không ngủ-rồi-thử-lại
        self.assertGreater(cli.banned_until, 0)


class TestReviewFixesCollector(unittest.TestCase):
    def test_overview_fast_with_history(self):
        import time as _t
        with tempfile.TemporaryDirectory() as d:
            db = DB(os.path.join(d, "t.db"))
            db.upsert("symbols", [{"symbol": f"C{i}USDT", "base": "C", "status": "TRADING", "contract_type": "PERPETUAL",
                                   "tick_size": 0.1, "step_size": 1, "onboard_date": 1, "funding_interval_h": 8, "fetched_at": NOW}
                                  for i in range(300)])
            rows = [{"symbol": f"C{i}USDT", "interval": "24h", "ts": NOW - k * 300_000, "last": 1.0, "open": 1, "high": 1,
                     "low": 1, "pct": 0, "volume": 1, "quote_volume": 1, "fetched_at": NOW} for i in range(300) for k in range(288 * 3)]
            db.upsert("ticker", rows)
            t0 = _t.time()
            o = SN.overview(db, load_config(), NOW)
            self.assertEqual(o["so_coin"], 300)
            self.assertLess(_t.time() - t0, 2.0)                    # trước khi sửa: hàng chục giây với 3 ngày dữ liệu
            db.close()

    def test_liq_flush_failure_keeps_data(self):
        from collector.liq import LiqListener

        class BadDB:
            def upsert(self, *a, **k):
                raise RuntimeError("database is locked")
        L = LiqListener("x", BadDB())
        L.buckets.add("XUSDT", NOW, "long", 50)
        with self.assertRaises(RuntimeError):
            L.flush()
        rows = L.buckets.drain()
        self.assertEqual(sum(r["long_usd"] for r in rows if r["interval"] == "5m"), 50)
