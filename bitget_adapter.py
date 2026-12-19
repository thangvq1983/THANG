# -*- coding: utf-8 -*-
"""
Nguồn dữ liệu thay thế khi Binance Futures chặn khu vực (HTTP 451), vd khi chạy trên máy chủ đám mây.

Trả về dữ liệu ĐÚNG ĐỊNH DẠNG của binance_client.BinanceFutures để scanner/scoring chạy nguyên vẹn:
  - Danh sách coin: các hợp đồng USDT perpetual của Binance Futures (lấy từ kho data.binance.vision)
    giao với các hợp đồng đang giao dịch trên Bitget.
  - Giá, ticker 24h, nến, funding, sổ lệnh: Bitget USDT-M Futures.
  - Lịch sử OI, taker buy/sell, tỷ lệ L/S tài khoản toàn sàn, L/S vị thế top trader, ngày niêm yết: OKX (coin nào OKX
    không có thì L/S lấy từ Bitget, OI chỉ có giá trị hiện tại).
Vì là dữ liệu sàn khác nên số liệu lệch nhẹ so với Binance; giá thường lệch < 0,1%.
"""
import logging
import re
import threading
import time

import requests

from binance_client import BinanceError, WindowLimiter

log = logging.getLogger("scanner")

BG = "https://api.bitget.com/api/v2/mix/market"
OKX = "https://www.okx.com/api/v5"
PT = {"productType": "USDT-FUTURES"}
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
GRAN = {"5m": "5m", "15m": "15m", "1h": "1H", "4h": "4H", "1d": "1D"}
MS = {"5m": 300_000, "15m": 900_000, "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}


def binance_um_symbols(session, timeout=20):
    """Mọi symbol USDT từng có trên Binance USDⓈ-M Futures (gồm cả đã hủy niêm yết)."""
    out, marker = set(), ""
    for _ in range(20):
        r = session.get(S3, params={"delimiter": "/", "prefix": "data/futures/um/daily/klines/", "marker": marker},
                        timeout=timeout)
        r.raise_for_status()
        syms = re.findall(r"<Prefix>data/futures/um/daily/klines/([A-Z0-9]+)/</Prefix>", r.text)
        out.update(s for s in syms if s.endswith("USDT"))
        nxt = re.search(r"<NextMarker>([^<]+)</NextMarker>", r.text)
        if "<IsTruncated>true" not in r.text or not nxt:
            break
        marker = nxt.group(1)
    return out


def _int(v):
    try:
        return int(v) if v else None
    except (TypeError, ValueError):
        return None


class BitgetAsBinance:
    def __init__(self, timeout=15, max_retries=4, **_):
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()
        self.request_count = 0
        self.weight_limit = 2400
        self.bg_lim = WindowLimiter(15, 1)    # Bitget: 20 lần/giây/IP
        self.okx_lim = WindowLimiter(4, 2)    # OKX rubik: 5 lần/2 giây
        self.lock = threading.Lock()
        self._contracts = None
        self._tickers = None
        self._okx = None          # {SYMBOL: instId}
        self._okx_list = {}       # {SYMBOL: listTime}
        self._oi = {}

    # ------------------------------------------------------------ HTTP
    def _get(self, url, params=None, lim=None, okx=False):
        last = None
        for a in range(self.max_retries):
            (lim or self.bg_lim).acquire()
            try:
                r = self.session.get(url, params=params, timeout=self.timeout)
                with self.lock:
                    self.request_count += 1
                if r.status_code == 429:
                    time.sleep(2 + 2 * a)
                    continue
                j = r.json()
                code = j.get("code")
                if okx and code == "0" or not okx and code == "00000":
                    return j["data"]
                if code in ("40054",) or (okx and code in ("51001", "50030")):  # không có dữ liệu cho coin này
                    return None
                if code in ("429", "50011", "40010"):
                    time.sleep(2 + 2 * a)
                    continue
                raise BinanceError(f"{url} -> {code} {j.get('msg')}")
            except (requests.RequestException, ValueError) as e:
                last = e
                time.sleep(1 + a)
        raise BinanceError(f"{url} lỗi sau {self.max_retries} lần thử: {last}")

    def _bg(self, path, **params):
        return self._get(f"{BG}/{path}", params)

    def _ok(self, path, **params):
        return self._get(f"{OKX}/{path}", params, lim=self.okx_lim, okx=True)

    def _load_okx(self):
        if self._okx is None:
            self._okx = {}
            try:
                for i in self._get(f"{OKX}/public/instruments", {"instType": "SWAP"}, okx=True) or []:
                    if i.get("settleCcy") == "USDT" and i.get("state") == "live":
                        sym = i["instId"].replace("-USDT-SWAP", "") + "USDT"
                        self._okx[sym] = i["instId"]
                        if i.get("listTime"):
                            self._okx_list[sym] = int(i["listTime"])
            except Exception as e:
                log.warning("Không lấy được danh sách hợp đồng OKX: %s", e)
        return self._okx

    # ------------------------------------------------------------ danh sách & ticker
    def exchange_info(self):
        try:
            bn = binance_um_symbols(self.session, self.timeout)
        except Exception as e:
            log.warning("Không lấy được danh sách Binance Futures (%s), dùng toàn bộ coin Bitget.", e)
            bn = None
        self._contracts = {c["symbol"]: c for c in self._bg("contracts", **PT)
                           if c.get("symbolStatus") == "normal" and c.get("quoteCoin") == "USDT"}
        okx = self._load_okx()
        syms = []
        for s, c in self._contracts.items():
            if bn is not None and s not in bn:
                continue
            # bn=None: chỉ giữ coin cũng có trên OKX để loại hợp đồng cổ phiếu/vàng/dầu của Bitget
            crypto = c.get("isRwa") != "YES" and (bn is not None or s in okx)
            syms.append({"symbol": s, "contractType": "PERPETUAL", "quoteAsset": "USDT", "status": "TRADING",
                         "baseAsset": c["baseCoin"], "underlyingType": "COIN" if crypto else "OTHER",
                         "onboardDate": self._okx_list.get(s) or _int(c.get("openTime"))})
        log.info("Bitget: %d hợp đồng khớp danh sách Binance Futures.", len(syms))
        return {"symbols": syms, "rateLimits": []}

    def _ticker_rows(self):
        if self._tickers is None:
            self._tickers = {t["symbol"]: t for t in self._bg("tickers", **PT)}
        return self._tickers

    def ticker_24h(self):
        out = []
        for s, t in self._ticker_rows().items():
            try:
                last, op = float(t["lastPr"]), float(t.get("open24h") or 0)
                out.append({"symbol": s, "lastPrice": t["lastPr"],
                            "priceChangePercent": str((last / op - 1) * 100 if op else float(t["change24h"]) * 100),
                            "quoteVolume": t["usdtVolume"], "volume": t["baseVolume"],
                            "highPrice": t["high24h"], "lowPrice": t["low24h"], "openPrice": t.get("open24h")})
            except (TypeError, ValueError, KeyError):
                continue
        return out

    def premium_index_all(self):
        return [{"symbol": s, "lastFundingRate": t.get("fundingRate"), "markPrice": t.get("markPrice"),
                 "indexPrice": t.get("indexPrice")} for s, t in self._ticker_rows().items()]

    def funding_info(self):
        return [{"symbol": s, "fundingIntervalHours": int(c.get("fundInterval") or 8)}
                for s, c in (self._contracts or {}).items()]

    def funding_rate(self, symbol, limit=3):
        d = self._bg("history-fund-rate", symbol=symbol, pageSize=limit, **PT) or []
        return [{"symbol": symbol, "fundingTime": int(r["fundingTime"]), "fundingRate": r["fundingRate"]} for r in d]

    # ------------------------------------------------------------ OI & long/short
    def _okx_oi(self, symbol):
        if symbol not in self._oi:
            inst = self._load_okx().get(symbol)
            rows = None
            if inst:
                d = self._ok("rubik/stat/contracts/open-interest-history", instId=inst, period="1H", limit=30)
                # [ts, oi (hợp đồng), oiCcy (coin), oiUsd]
                rows = [{"symbol": symbol, "timestamp": int(r[0]), "sumOpenInterest": r[2],
                         "sumOpenInterestValue": r[3]} for r in (d or [])]
            self._oi[symbol] = rows
        return self._oi[symbol]

    def open_interest(self, symbol):
        if self._okx_oi(symbol):
            return {}  # dùng điểm OI mới nhất của OKX để cùng đơn vị với lịch sử
        d = self._bg("open-interest", symbol=symbol, **PT)
        try:
            return {"symbol": symbol, "openInterest": d["openInterestList"][0]["size"]}
        except (TypeError, KeyError, IndexError):
            return {}

    def oi_hist(self, symbol, period="1h", limit=30):
        return self._okx_oi(symbol) or []

    def _okx_ratio(self, path, symbol, limit):
        inst = self._load_okx().get(symbol)
        if not inst:
            return None
        d = self._ok(path, instId=inst, period="1H", limit=limit)
        if not d:
            return None
        out = []
        for ts, r in d:
            r = float(r)
            out.append({"symbol": symbol, "timestamp": int(ts), "longShortRatio": str(r),
                        "longAccount": str(r / (1 + r)), "shortAccount": str(1 / (1 + r))})
        return out

    def global_long_short(self, symbol, period="1h", limit=30):
        rows = self._okx_ratio("rubik/stat/contracts/long-short-account-ratio-contract", symbol, limit)
        if rows:
            return rows
        d = self._bg("long-short", symbol=symbol, period="1h") or []
        return [{"symbol": symbol, "timestamp": int(r["ts"]), "longShortRatio": r["longShortRatio"],
                 "longAccount": r["longRatio"], "shortAccount": r["shortRatio"]} for r in d][-limit:]

    def top_long_short_position(self, symbol, period="1h", limit=30):
        rows = self._okx_ratio("rubik/stat/contracts/long-short-position-ratio-contract-top-trader", symbol, limit)
        if rows:
            return rows
        d = self._bg("position-long-short", symbol=symbol, period="1h") or []
        return [{"symbol": symbol, "timestamp": int(r["ts"]), "longShortRatio": r["longShortPositionRatio"],
                 "longAccount": r["longPositionRatio"], "shortAccount": r["shortPositionRatio"]} for r in d][-limit:]

    def taker_ratio(self, symbol, period="1h", limit=30):
        inst = self._load_okx().get(symbol)
        if inst:
            d = self._ok("rubik/stat/taker-volume-contract", instId=inst, period="1H", limit=limit) or []
            rows = [{"ts": r[0], "sellVolume": r[1], "buyVolume": r[2]} for r in d]  # OKX: [ts, bán, mua]
        else:
            rows = []
        if not rows:
            rows = self._bg("taker-buy-sell", symbol=symbol, period="1h") or []
        out = []
        for r in sorted(rows, key=lambda r: int(r["ts"])):
            b, s = float(r["buyVolume"]), float(r["sellVolume"])
            if s > 0:
                out.append({"timestamp": int(r["ts"]), "buySellRatio": str(b / s), "buyVol": r["buyVolume"],
                            "sellVol": r["sellVolume"]})
        return out[-limit:]

    # ------------------------------------------------------------ nến & sổ lệnh
    def klines(self, symbol, interval, limit=100, start_time=None, end_time=None):
        g, step = GRAN[interval], MS[interval]
        p = dict(symbol=symbol, granularity=g, limit=min(int(limit), 1000), **PT)
        if start_time:
            p["startTime"] = int(start_time)
            p["endTime"] = int(end_time or min(start_time + step * int(limit), time.time() * 1000))
        elif end_time:
            p["endTime"] = int(end_time)
        path = "candles"
        if start_time and start_time < time.time() * 1000 - 30 * 86_400_000:
            path = "history-candles"
            p["limit"] = min(p["limit"], 200)
        d = self._bg(path, **p) or []
        # định dạng Binance: [openTime, o, h, l, c, vol, closeTime, quoteVol] (không có taker buy)
        return [[int(k[0]), k[1], k[2], k[3], k[4], k[5], int(k[0]) + step - 1, k[6]] for k in d]

    def depth(self, symbol, limit=100):
        d = self._bg("merge-depth", symbol=symbol, limit="max", **PT) or {}
        return {"bids": d.get("bids", []), "asks": d.get("asks", [])}
