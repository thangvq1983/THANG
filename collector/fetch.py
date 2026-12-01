# -*- coding: utf-8 -*-
"""
Lấy dữ liệu công khai Binance USDⓈ-M Futures và ghi vào SQLite.

Chế độ:
  quick()        mỗi 5 phút: exchangeInfo (làm mới mỗi giờ) + ticker/24hr + premiumIndex cho TẤT CẢ cặp USDT perpetual TRADING
  detail(syms)   klines 15m/1h/4h/1d, OI, OI hist, tỷ lệ long/short, taker, funding history, depth – cho nhóm được chọn
  context()      Fear & Greed + BTC dominance / tổng vốn hóa (CoinGecko)
Mỗi endpoint chạy trong try riêng: một endpoint lỗi chỉ ghi log + đếm lỗi, không dừng cả lượt.
Giới hạn tần suất do binance_client.BinanceFutures lo: đọc header X-MBX-USED-WEIGHT-1m, tự chờ khi quá 70%,
429 -> chờ Retry-After rồi thử lại; 418 -> dừng hẳn mọi request tới khi hết hạn cấm.
"""
import logging
import math
import time

import requests

from binance_client import BinanceFutures, kline_weight
from . import metrics as M
from .db import now_ms

log = logging.getLogger("collector")
IV_MS = {"5m": 300_000, "15m": 900_000, "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}
RATIO = {"top_tai_khoan": "/futures/data/topLongShortAccountRatio",
         "top_vi_the": "/futures/data/topLongShortPositionRatio",
         "toan_thi_truong": "/futures/data/globalLongShortAccountRatio"}


def _f(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


class Collector:
    def __init__(self, cfg, db, client=None):
        self.cfg = cfg
        self.db = db
        a = cfg["api"]
        self.cli = client or BinanceFutures(
            base_url=a["base_url"], fallback_url=a.get("du_phong_url"), timeout=a["timeout_giay"],
            max_retries=a["thu_lai_toi_da"], weight_safety=a["weight_toi_da_phan_tram"] / 100,
            data_limit_per_5m=a["futures_data_moi_5_phut"], funding_limit_per_5m=a["funding_moi_5_phut"],
            stop_on_418=True)
        self.http = requests.Session()
        self.http.headers["User-Agent"] = "thu-thap-du-lieu-tham-khao/1.0"
        self.errors = []

    # ---------------------------------------------------------------- tiện ích
    def _try(self, what, fn, *a, **kw):
        t0 = time.time()
        try:
            r = fn(*a, **kw)
            log.debug("%s: xong %.2fs", what, time.time() - t0)
            return r
        except Exception as e:
            self.errors.append(f"{what}: {type(e).__name__}: {e}")
            log.warning("LỖI %s – %s: %s (bỏ qua, chạy tiếp)", what, type(e).__name__, str(e)[:200])
            return None

    def _req_count(self):
        return self.cli.request_count

    # ---------------------------------------------------------------- A. danh sách coin
    def refresh_symbols(self, force=False):
        last = self.db.one("SELECT MAX(fetched_at) t FROM symbols")
        if not force and last and last["t"] and now_ms() - last["t"] < self.cfg["chu_ky"]["exchange_info_phut"] * 60_000:
            return None
        info = self.cli.exchange_info()
        fint = self._try("fundingInfo", self.cli.funding_info) or []
        hours = {x["symbol"]: _f(x.get("fundingIntervalHours")) for x in fint}
        t = now_ms()
        rows = []
        for s in info.get("symbols", []):
            tradfi = self.cfg["chon_coin"].get("them_tradfi") or []
            ok_type = s.get("contractType") == "PERPETUAL" or (
                s.get("contractType") == "TRADIFI_PERPETUAL" and s.get("underlyingType") in tradfi)   # vd XAUUSDT (vàng)
            if not ok_type or s.get("quoteAsset") != "USDT":
                continue
            flt = {f["filterType"]: f for f in s.get("filters", [])}
            rows.append({"symbol": s["symbol"], "base": s.get("baseAsset"), "status": s.get("status"),
                         "contract_type": s.get("contractType"), "tick_size": _f(flt.get("PRICE_FILTER", {}).get("tickSize")),
                         "step_size": _f(flt.get("LOT_SIZE", {}).get("stepSize")), "onboard_date": s.get("onboardDate"),
                         "funding_interval_h": hours.get(s["symbol"]) or 8.0, "fetched_at": t})
        self.db.upsert("symbols", rows)
        # cặp đã biến mất khỏi exchangeInfo: đánh dấu không còn giao dịch
        names = {r["symbol"] for r in rows}
        for r in self.db.q("SELECT symbol FROM symbols WHERE status='TRADING'"):
            if r["symbol"] not in names:
                self.db.execute("UPDATE symbols SET status='REMOVED', fetched_at=? WHERE symbol=?", (t, r["symbol"]))
        log.info("Danh sách coin: %d cặp USDT perpetual (%d TRADING)", len(rows),
                 sum(1 for r in rows if r["status"] == "TRADING"))
        return rows

    def trading(self):
        return {r["symbol"] for r in self.db.q("SELECT symbol FROM symbols WHERE status='TRADING'")}

    # ---------------------------------------------------------------- B/C. ticker + premiumIndex (tất cả)
    def _save_tickers(self, data, syms):
        t = now_ms()
        rows = [{"symbol": x["symbol"], "interval": "24h", "ts": int(x["closeTime"]), "last": _f(x["lastPrice"]),
                 "open": _f(x["openPrice"]), "high": _f(x["highPrice"]), "low": _f(x["lowPrice"]),
                 "pct": _f(x["priceChangePercent"]), "volume": _f(x["volume"]), "quote_volume": _f(x["quoteVolume"]),
                 "fetched_at": t} for x in data if x.get("symbol") in syms]
        return self.db.upsert("ticker", rows)

    def _save_premium(self, data, syms):
        t = now_ms()
        rows = [{"symbol": x["symbol"], "interval": "now", "ts": int(x["time"]) if x.get("time") else t,
                 "mark": _f(x.get("markPrice")), "index_price": _f(x.get("indexPrice")),
                 "funding": _f(x.get("lastFundingRate")), "next_funding": x.get("nextFundingTime"),
                 "interest": _f(x.get("interestRate")), "fetched_at": t} for x in data if x.get("symbol") in syms]
        return self.db.upsert("premium", rows)

    def quick(self):
        t0, r0 = time.time(), self._req_count()
        self.errors = []
        self._try("exchangeInfo", self.refresh_symbols)
        syms = self.trading()
        if not syms:
            raise RuntimeError("Chưa có danh sách coin (exchangeInfo lỗi) – không quét được")
        n_t = self._try("ticker/24hr", lambda: self._save_tickers(self.cli.ticker_24h(), syms)) or 0
        n_p = self._try("premiumIndex", lambda: self._save_premium(self.cli.premium_index_all(), syms)) or 0
        dt = time.time() - t0
        note = f"{len(syms)} coin, ticker {n_t}, premium {n_p}, {self._req_count() - r0} request"
        log.info("QUÉT NHANH xong %.1fs: %s, %d lỗi", dt, note, len(self.errors))
        self.db.log_run("nhanh", dt, int(not self.errors), len(self.errors), note + ("; " + "; ".join(self.errors) if self.errors else ""))
        return {"giay": dt, "coin": len(syms), "loi": list(self.errors)}

    # ---------------------------------------------------------------- chọn coin cho quét chi tiết
    def pick(self):
        c = self.cfg["chon_coin"]
        syms = self.trading()
        rows = self.db.q("""SELECT t.symbol, t.pct, t.quote_volume FROM ticker t
                            JOIN (SELECT symbol, MAX(ts) m FROM ticker GROUP BY symbol) x ON x.symbol=t.symbol AND x.m=t.ts""")
        rows = [r for r in rows if r["symbol"] in syms and (r["quote_volume"] or 0) >= c["volume_24h_toi_thieu_usdt"]
                and r["pct"] is not None]
        by_move = {r["symbol"]: i for i, r in enumerate(sorted(rows, key=lambda r: -abs(r["pct"])))}
        by_vol = {r["symbol"]: i for i, r in enumerate(sorted(rows, key=lambda r: -r["quote_volume"]))}
        ranked = sorted(rows, key=lambda r: (by_move[r["symbol"]] + by_vol[r["symbol"]], by_move[r["symbol"]]))
        out = []
        for s in list(c.get("luon_lay") or []) + list(c.get("theo_doi") or []) + [r["symbol"] for r in ranked[:c["top"]]]:
            s = s.upper()
            if s in syms and s not in out:
                out.append(s)
            elif s not in syms and s not in out:
                log.warning("%s không phải cặp USDT perpetual đang giao dịch – bỏ qua", s)
        return out

    # ---------------------------------------------------------------- chi tiết từng coin
    def _klines(self, sym, iv, n):
        last = self.db.last_ts("klines", sym, iv)
        step = IV_MS[iv]
        if last is None or (now_ms() - last) / step >= n:
            limit = n
            params = {}
        else:
            limit = min(n, int((now_ms() - last) / step) + 2)          # tải lại cả nến cuối (có thể chưa đóng)
            params = {"start_time": last}
        raw = self.cli.klines(sym, iv, limit=limit, **params)
        t = now_ms()
        rows = [{"symbol": sym, "interval": iv, "ts": int(k[0]), "o": float(k[1]), "h": float(k[2]), "l": float(k[3]),
                 "c": float(k[4]), "v": float(k[5]), "qv": float(k[7]), "trades": int(k[8]), "taker_buy_v": float(k[9]),
                 "taker_buy_qv": float(k[10]), "close_time": int(k[6]), "fetched_at": t} for k in raw]
        self.db.upsert("klines", rows)
        return len(rows), kline_weight(limit)

    def _since(self, table, sym, iv, kind=None):
        """Tham số tải phần mới của /futures/data: từ sau điểm cuối đã lưu (Binance chỉ giữ 30 ngày)."""
        last = self.db.last_ts(table, sym, iv, kind)
        n = self.cfg["chi_tiet"]["futures_data_so_diem"]
        if last is None or now_ms() - last > 29 * 86_400_000:
            return {"symbol": sym, "period": iv, "limit": n}
        return {"symbol": sym, "period": iv, "limit": n, "startTime": last + 1}

    def _data(self, path, params):
        return self.cli.get(path, params, weight=0, limiter=self.cli.data_limiter) or []

    def _oi_hist(self, sym, iv):
        raw = self._data("/futures/data/openInterestHist", self._since("oi_hist", sym, iv))
        t = now_ms()
        rows = [{"symbol": sym, "interval": iv, "ts": int(x["timestamp"]), "oi": _f(x["sumOpenInterest"]),
                 "oi_value": _f(x["sumOpenInterestValue"]), "fetched_at": t} for x in raw]
        return self.db.upsert("oi_hist", rows)

    def _ratio(self, sym, kind, iv):
        raw = self._data(RATIO[kind], self._since("ratio", sym, iv, kind))
        t = now_ms()
        rows = [{"symbol": sym, "kind": kind, "interval": iv, "ts": int(x["timestamp"]), "long_pct": _f(x.get("longAccount")),
                 "short_pct": _f(x.get("shortAccount")), "ratio": _f(x.get("longShortRatio")), "fetched_at": t} for x in raw]
        return self.db.upsert("ratio", rows)

    def _taker(self, sym, iv):
        raw = self._data("/futures/data/takerlongshortRatio", self._since("taker", sym, iv))
        t = now_ms()
        rows = [{"symbol": sym, "interval": iv, "ts": int(x["timestamp"]), "buy_vol": _f(x.get("buyVol")),
                 "sell_vol": _f(x.get("sellVol")), "ratio": _f(x.get("buySellRatio")), "fetched_at": t} for x in raw]
        return self.db.upsert("taker", rows)

    def _oi_now(self, sym):
        x = self.cli.open_interest(sym)
        return self.db.upsert("oi", [{"symbol": sym, "interval": "now", "ts": int(x.get("time") or now_ms()),
                                      "oi": _f(x["openInterest"]), "fetched_at": now_ms()}])

    def _funding(self, sym):
        last = self.db.last_ts("funding", sym, "hist")
        ih = (self.db.one("SELECT funding_interval_h h FROM symbols WHERE symbol=?", (sym,)) or {}).get("h") or 8
        if last is not None and now_ms() - last < ih * 3_600_000:
            return 0                                           # chưa tới kỳ funding mới: không gọi (giới hạn 500/5 phút)
        params = {"symbol": sym, "limit": self.cfg["chi_tiet"]["funding_lich_su_so_ky"]}
        if last is not None:
            params["startTime"] = last + 1
        raw = self.cli.get("/fapi/v1/fundingRate", params, weight=0, limiter=self.cli.funding_limiter) or []
        t = now_ms()
        rows = [{"symbol": sym, "interval": "hist", "ts": int(x["fundingTime"]), "rate": _f(x["fundingRate"]),
                 "mark": _f(x.get("markPrice")), "fetched_at": t} for x in raw]
        return self.db.upsert("funding", rows)

    def _depth(self, sym):
        c = self.cfg["chi_tiet"]
        d = self.cli.depth(sym, limit=c["depth_limit"])
        st = M.depth_stats(d.get("bids"), d.get("asks"), c["depth_bien_pct"])
        if not st:
            raise ValueError("sổ lệnh rỗng")
        row = {"symbol": sym, "interval": f"L{c['depth_limit']}", "ts": int(d.get("T") or d.get("E") or now_ms()),
               "mid": st["mid"], "spread_pct": st["spread_pct"], "bid_1": st.get("bid_1"), "ask_1": st.get("ask_1"),
               "bid_2": st.get("bid_2"), "ask_2": st.get("ask_2"), "phu_bid_pct": st["phu_bid_pct"],
               "phu_ask_pct": st["phu_ask_pct"], "fetched_at": now_ms()}
        return self.db.upsert("depth", [row])

    def detail_one(self, sym):
        """Lấy đầy đủ dữ liệu chi tiết cho một coin. Trả số lỗi của coin đó."""
        c = self.cfg["chi_tiet"]
        e0 = len(self.errors)
        for iv in c["klines_khung"]:
            self._try(f"{sym} klines {iv}", self._klines, sym, iv, c["klines_so_nen"])
        self._try(f"{sym} openInterest", self._oi_now, sym)
        for iv in c["oi_hist_khung"]:
            self._try(f"{sym} openInterestHist {iv}", self._oi_hist, sym, iv)
        for iv in c["ty_le_khung"]:
            for kind in RATIO:
                self._try(f"{sym} {kind} {iv}", self._ratio, sym, kind, iv)
        for iv in c["taker_khung"]:
            self._try(f"{sym} takerlongshortRatio {iv}", self._taker, sym, iv)
        self._try(f"{sym} fundingRate", self._funding, sym)
        self._try(f"{sym} depth", self._depth, sym)
        return len(self.errors) - e0

    def detail(self, syms):
        t0, r0 = time.time(), self._req_count()
        self.errors = []
        bad = 0
        for i, s in enumerate(syms, 1):
            t1 = time.time()
            n = self.detail_one(s)
            bad += bool(n)
            log.info("  [%d/%d] %s xong %.1fs%s", i, len(syms), s, time.time() - t1, f" – {n} lỗi" if n else "")
        dt = time.time() - t0
        note = f"{len(syms)} coin, {self._req_count() - r0} request, {bad} coin có lỗi"
        log.info("QUÉT CHI TIẾT xong %.1fs: %s, tổng %d lỗi", dt, note, len(self.errors))
        self.db.log_run("chi_tiet", dt, int(not self.errors), len(self.errors), note + ("; " + "; ".join(self.errors[:30]) if self.errors else ""))
        return {"giay": dt, "coin": len(syms), "loi": list(self.errors)}

    def one_symbol(self, sym):
        """collect --symbol: lấy đầy đủ ngay cho một coin (ticker/premium riêng coin đó – weight 1 mỗi cái)."""
        sym = sym.upper()
        self.errors = []
        self._try("exchangeInfo", self.refresh_symbols)
        if sym not in self.trading():
            raise SystemExit(f"{sym} không phải cặp USDT perpetual đang giao dịch trên Binance Futures")
        t0 = time.time()
        self._try(f"{sym} ticker/24hr", lambda: self._save_tickers([self.cli.get("/fapi/v1/ticker/24hr", {"symbol": sym}, weight=1)], {sym}))
        self._try(f"{sym} premiumIndex", lambda: self._save_premium([self.cli.get("/fapi/v1/premiumIndex", {"symbol": sym}, weight=1)], {sym}))
        self.detail_one(sym)
        log.info("Lấy đầy đủ %s xong %.1fs, %d lỗi", sym, time.time() - t0, len(self.errors))
        return {"giay": time.time() - t0, "loi": list(self.errors)}

    # ---------------------------------------------------------------- H. bối cảnh chung
    def _get_json(self, url):
        for attempt in range(3):
            r = self.http.get(url, timeout=self.cfg["api"]["timeout_giay"])
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 418):
                ra = r.headers.get("Retry-After")
                raise RuntimeError(f"HTTP {r.status_code} (giới hạn tần suất{', chờ ' + ra + 's' if ra else ''}) – bỏ qua lượt này")
            if r.status_code < 500:
                raise RuntimeError(f"HTTP {r.status_code}")
            time.sleep(2 ** attempt)
        raise RuntimeError(f"HTTP {r.status_code} sau 3 lần thử")

    def context(self):
        self.errors = []
        t = now_ms()
        b = self.cfg["boi_canh"]
        rows = []
        fng = self._try("Fear & Greed", self._get_json, b["fear_greed_url"] + "?limit=1")
        if fng and fng.get("data"):
            d = fng["data"][0]
            rows.append({"symbol": "FEAR_GREED", "interval": "1d", "ts": int(d["timestamp"]) * 1000, "value": _f(d["value"]),
                         "fetched_at": t})
        last = self.db.one("SELECT MAX(fetched_at) t FROM market WHERE symbol='BTC_DOMINANCE'")
        if last and last["t"] and t - last["t"] < 120_000:
            g = None                                  # vừa lấy < 2 phút: không gọi lại (CoinGecko công khai giới hạn chặt)
            log.info("CoinGecko: vừa lấy lúc %s – dùng lại", time.strftime("%H:%M:%S", time.localtime(last["t"] / 1000)))
        else:
            g = self._try("CoinGecko global", self._get_json, b["coingecko_global_url"])
        if g and g.get("data"):
            d = g["data"]
            ts = int(d.get("updated_at") or t / 1000) * 1000
            for k, v in (("BTC_DOMINANCE", (d.get("market_cap_percentage") or {}).get("btc")),
                         ("ETH_DOMINANCE", (d.get("market_cap_percentage") or {}).get("eth")),
                         ("TOTAL_MCAP_USD", (d.get("total_market_cap") or {}).get("usd")),
                         ("TOTAL_VOLUME_USD", (d.get("total_volume") or {}).get("usd")),
                         ("MCAP_CHANGE_24H_PCT", d.get("market_cap_change_percentage_24h_usd"))):
                if v is not None:
                    rows.append({"symbol": k, "interval": "now", "ts": ts, "value": _f(v), "fetched_at": t})
        self.db.upsert("market", rows)
        log.info("Bối cảnh: %s", ", ".join(f"{r['symbol']}={r['value']:.4g}" for r in rows) or "không lấy được")
        return {"loi": list(self.errors)}
