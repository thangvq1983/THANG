# -*- coding: utf-8 -*-
"""
Client đọc dữ liệu công khai của Binance USDⓈ-M Futures (không cần API key, không đặt lệnh).

Endpoint và giới hạn (đối chiếu tài liệu chính thức / binance-connector-python 11/2026):
  GET /fapi/v1/exchangeInfo                weight 1
  GET /fapi/v1/ticker/24hr (không symbol)  weight 40
  GET /fapi/v1/premiumIndex (không symbol) weight 10   -> funding hiện tại (lastFundingRate)
  GET /fapi/v1/fundingInfo                 weight 0, chung hạn mức 500 lần/5 phút với fundingRate
  GET /fapi/v1/fundingRate (limit<=200)    chung hạn mức 500 lần/5 phút/IP
  GET /fapi/v1/openInterest                weight 1
  GET /fapi/v1/klines                      weight 1 (<100 nến), 2 (100-499), 5 (500-1000), 10 (>1000)
  GET /fapi/v1/depth                       weight 2 (<=50), 5 (100), 10 (500), 20 (1000)
  GET /fapi/v1/aggTrades                   weight 20 (tối đa 1000 giao dịch gần nhất)
  GET /futures/data/openInterestHist           \
  GET /futures/data/globalLongShortAccountRatio  |  weight 0, giới hạn 1000 lần/5 phút/IP,
  GET /futures/data/topLongShortPositionRatio    |  chỉ có dữ liệu 30 ngày gần nhất
  GET /futures/data/takerlongshortRatio         /
Giới hạn chung: REQUEST_WEIGHT theo phút (đọc từ exchangeInfo.rateLimits, thường 2400/phút),
header X-MBX-USED-WEIGHT-1m cho biết đã dùng bao nhiêu.
HTTP 429 = vượt giới hạn (phải chờ Retry-After), HTTP 418 = IP bị cấm tạm thời do tiếp tục
gọi sau 429, HTTP 451 = bị chặn theo khu vực địa lý.
"""
import collections
import logging
import random
import threading
import time

import requests

log = logging.getLogger("coin_nong.binance")


class BinanceError(Exception):
    pass


class GeoBlockedError(BinanceError):
    pass


class WindowLimiter:
    """Giới hạn số lần gọi trong một cửa sổ trượt (vd 1000 lần / 300 giây)."""

    def __init__(self, max_calls, window_s):
        self.max_calls = max_calls
        self.window_s = window_s
        self.calls = collections.deque()
        self.lock = threading.Lock()

    def acquire(self):
        while True:
            with self.lock:
                now = time.time()
                while self.calls and now - self.calls[0] >= self.window_s:
                    self.calls.popleft()
                if len(self.calls) < self.max_calls:
                    self.calls.append(now)
                    return
                wait = self.window_s - (now - self.calls[0]) + 0.1
            log.warning("Sắp chạm giới hạn %d lần/%ds, tạm chờ %.0f giây...",
                        self.max_calls, self.window_s, wait)
            time.sleep(wait)


def kline_weight(limit):
    if limit < 100:
        return 1
    if limit < 500:
        return 2
    if limit <= 1000:
        return 5
    return 10


class BinanceFutures:
    def __init__(self, base_url="https://fapi.binance.com", timeout=15, max_retries=5,
                 weight_safety=0.8, data_limit_per_5m=900, funding_limit_per_5m=450, fallback_url=None,
                 stop_on_418=False):
        self.base_url = base_url.rstrip("/")
        # HTTP 451 (chặn theo khu vực): chuyển sang địa chỉ dự phòng phục vụ cùng API công khai (vd www.binance.com)
        self.fallback_url = fallback_url.rstrip("/") if fallback_url else None
        self.timeout = timeout
        self.max_retries = max_retries
        self.weight_safety = weight_safety
        self.session = requests.Session()
        self.session.headers["User-Agent"] = "binance-short-scanner/1.0"
        self.weight_limit = 2400
        self.used_weight = 0
        self.weight_minute = int(time.time() // 60)
        self.pause_until = 0.0
        self.lock = threading.Lock()
        self.data_limiter = WindowLimiter(data_limit_per_5m, 300)
        self.funding_limiter = WindowLimiter(funding_limit_per_5m, 300)
        self.request_count = 0
        # stop_on_418: bị cấm IP (HTTP 418) thì KHÔNG gửi thêm request nào tới khi hết hạn cấm (báo lỗi ngay, không thử lại)
        self.stop_on_418 = stop_on_418
        self.banned_until = 0.0

    # ---------------- hạ tầng gọi API ----------------
    def _reserve_weight(self, weight):
        while True:
            with self.lock:
                now = time.time()
                if now < self.pause_until:
                    wait = self.pause_until - now
                else:
                    minute = int(now // 60)
                    if minute != self.weight_minute:
                        self.weight_minute = minute
                        self.used_weight = 0
                    if self.used_weight + weight <= self.weight_limit * self.weight_safety:
                        self.used_weight += weight
                        return
                    wait = 60 - (now % 60) + 0.5
                    log.warning("Đã dùng %d/%d weight trong phút này, chờ %.0f giây...",
                                self.used_weight, self.weight_limit, wait)
            time.sleep(wait)

    def _update_weight(self, resp):
        val = resp.headers.get("X-MBX-USED-WEIGHT-1m") or resp.headers.get("x-mbx-used-weight-1m")
        if val and str(val).isdigit():
            with self.lock:
                if int(time.time() // 60) == self.weight_minute:
                    self.used_weight = max(self.used_weight, int(val))

    @staticmethod
    def _retry_after(resp, default):
        try:
            return max(1, int(float(resp.headers.get("Retry-After"))))
        except (TypeError, ValueError):
            return default

    def get(self, path, params=None, weight=1, limiter=None):
        last_err = None
        for attempt in range(1, self.max_retries + 1):
            if self.stop_on_418 and time.time() < self.banned_until:
                raise BinanceError(f"IP đang bị Binance cấm tạm thời (HTTP 418) thêm "
                                   f"{self.banned_until - time.time():.0f} giây – bỏ qua, không gửi request")
            if limiter is not None:
                limiter.acquire()
            self._reserve_weight(weight)
            try:
                resp = self.session.get(self.base_url + path, params=params, timeout=self.timeout)
            except requests.RequestException as e:  # mất kết nối, đứt giữa chừng, timeout...
                last_err = e
                wait = min(60, 2 ** attempt) + random.random()
                log.warning("Lỗi mạng khi gọi %s (%s). Thử lại sau %.0f giây (%d/%d)",
                            path, type(e).__name__, wait, attempt, self.max_retries)
                time.sleep(wait)
                continue
            self.request_count += 1
            self._update_weight(resp)
            status = resp.status_code
            if status == 200:
                try:
                    return resp.json()
                except ValueError as e:  # nội dung bị cụt / không phải JSON
                    last_err = e
                    wait = min(60, 2 ** attempt) + random.random()
                    log.warning("Dữ liệu trả về từ %s bị lỗi, thử lại sau %.0f giây (%d/%d)",
                                path, wait, attempt, self.max_retries)
                    time.sleep(wait)
                    continue
            if status == 451:
                with self.lock:
                    if self.fallback_url and self.base_url != self.fallback_url:
                        log.warning("Địa chỉ %s bị chặn theo khu vực (HTTP 451) – chuyển sang %s",
                                    self.base_url, self.fallback_url)
                        self.base_url = self.fallback_url
                        switched = True
                    else:
                        switched = self.base_url == self.fallback_url and not resp.url.startswith(self.base_url)
                if switched:
                    continue
                raise GeoBlockedError(
                    "Binance chặn truy cập từ khu vực của địa chỉ IP này (HTTP 451). "
                    "Hãy chạy từ mạng/khu vực mà Binance cho phép.")
            if status in (429, 418):
                wait = self._retry_after(resp, 60 if status == 429 else 120)
                with self.lock:
                    self.pause_until = max(self.pause_until, time.time() + wait)
                if status == 418:
                    log.error("IP bị Binance cấm tạm thời (HTTP 418) trong %d giây.", wait)
                    if self.stop_on_418:
                        with self.lock:
                            self.banned_until = max(self.banned_until, time.time() + wait)
                        raise BinanceError(f"IP bị cấm {wait} giây (HTTP 418) – dừng gửi request tới khi hết hạn cấm")
                    if wait > 900:
                        raise BinanceError(f"IP bị cấm {wait} giây (HTTP 418). Hãy chạy lại sau.")
                else:
                    log.warning("Bị giới hạn tần suất (HTTP 429). Tạm dừng %d giây rồi thử lại.", wait)
                time.sleep(wait)
                continue
            if status >= 500:
                wait = min(60, 2 ** attempt) + random.random()
                log.warning("Binance lỗi máy chủ HTTP %d tại %s, thử lại sau %.0f giây", status, path, wait)
                time.sleep(wait)
                last_err = BinanceError(f"HTTP {status}")
                continue
            try:
                body = resp.json()
                msg = f"{body.get('code')}: {body.get('msg')}"
            except ValueError:
                msg = resp.text[:200]
            raise BinanceError(f"HTTP {status} tại {path} {params or ''} -> {msg}")
        raise BinanceError(f"Gọi {path} thất bại sau {self.max_retries} lần thử: {last_err}")

    # ---------------- các endpoint ----------------
    def exchange_info(self):
        data = self.get("/fapi/v1/exchangeInfo", weight=1)
        for rl in data.get("rateLimits", []):
            if rl.get("rateLimitType") == "REQUEST_WEIGHT" and rl.get("interval") == "MINUTE" \
                    and int(rl.get("intervalNum", 1)) == 1:
                self.weight_limit = int(rl["limit"])
        return data

    def ticker_24h(self):
        return self.get("/fapi/v1/ticker/24hr", weight=40)

    def premium_index_all(self):
        return self.get("/fapi/v1/premiumIndex", weight=10)

    def funding_info(self):
        return self.get("/fapi/v1/fundingInfo", weight=0, limiter=self.funding_limiter)

    def funding_rate(self, symbol, limit=3):
        return self.get("/fapi/v1/fundingRate", {"symbol": symbol, "limit": limit},
                        weight=0, limiter=self.funding_limiter)

    def funding_rate_all(self, start_ms, end_ms):
        """Các kỳ funding ĐÃ CHỐT của mọi coin trong [start_ms, end_ms] (tối đa 1000 bản ghi)."""
        return self.get("/fapi/v1/fundingRate", {"startTime": int(start_ms), "endTime": int(end_ms), "limit": 1000},
                        weight=0, limiter=self.funding_limiter)

    def global_long_short_luc(self, symbol, ts_ms):
        """Tỷ lệ tài khoản long/short (khung 5 phút) quanh thời điểm ts_ms – giống dữ liệu đã kiểm chứng."""
        return self.get("/futures/data/globalLongShortAccountRatio",
                        {"symbol": symbol, "period": "5m", "startTime": int(ts_ms) - 30 * 60_000, "endTime": int(ts_ms), "limit": 10},
                        weight=0, limiter=self.data_limiter)

    def open_interest(self, symbol):
        return self.get("/fapi/v1/openInterest", {"symbol": symbol}, weight=1)

    def _data(self, path, symbol, period, limit):
        return self.get(path, {"symbol": symbol, "period": period, "limit": limit},
                        weight=0, limiter=self.data_limiter)

    def oi_hist(self, symbol, period="1h", limit=30):
        return self._data("/futures/data/openInterestHist", symbol, period, limit)

    def global_long_short(self, symbol, period="1h", limit=30):
        return self._data("/futures/data/globalLongShortAccountRatio", symbol, period, limit)

    def top_long_short_position(self, symbol, period="1h", limit=30):
        return self._data("/futures/data/topLongShortPositionRatio", symbol, period, limit)

    def taker_ratio(self, symbol, period="1h", limit=30):
        return self._data("/futures/data/takerlongshortRatio", symbol, period, limit)

    def klines(self, symbol, interval, limit=100, start_time=None, end_time=None):
        params = {"symbol": symbol, "interval": interval, "limit": limit}
        if start_time is not None:
            params["startTime"] = int(start_time)
        if end_time is not None:
            params["endTime"] = int(end_time)
        return self.get("/fapi/v1/klines", params, weight=kline_weight(limit))

    def premium_index(self, symbol):
        return self.get("/fapi/v1/premiumIndex", {"symbol": symbol}, weight=1)

    # ---- sổ lệnh futures: weight 2 (limit 5-50), 5 (100), 10 (500), 20 (1000)
    def depth(self, symbol, limit=100):
        w = {5: 2, 10: 2, 20: 2, 50: 2, 100: 5, 500: 10, 1000: 20}.get(limit, 20)
        return self.get("/fapi/v1/depth", {"symbol": symbol, "limit": limit}, weight=w)

    # ---- giao dịch khớp gần nhất (gộp theo 100ms, cùng giá, cùng phía chủ động): weight 20, tối đa 1000
    def agg_trades(self, symbol, limit=1000):
        return self.get("/fapi/v1/aggTrades", {"symbol": symbol, "limit": min(int(limit), 1000)}, weight=20)

    # ---- spot (dùng với base_url spot, vd https://data-api.binance.vision)
    def spot_ticker_24h(self):
        return self.get("/api/v3/ticker/24hr", weight=80)

    def spot_klines(self, symbol, interval="1h", limit=30):
        return self.get("/api/v3/klines", {"symbol": symbol, "interval": interval, "limit": limit}, weight=2)
