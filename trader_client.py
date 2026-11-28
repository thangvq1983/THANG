# -*- coding: utf-8 -*-
"""
Client có ký (HMAC-SHA256) cho Binance USDⓈ-M Futures – chỉ dùng cho bot đặt lệnh.

An toàn:
  - CHỈ gọi được các endpoint trong DANH SÁCH TRẮNG bên dưới (đặt/huỷ lệnh futures, vị thế, tài khoản futures).
    Không có và không thể gọi endpoint rút tiền / chuyển tiền (wallet, sapi, transfer...).
  - Khoá API/secret không bao giờ được in ra hay ghi log; thông báo lỗi được làm sạch (bỏ query/chữ ký).
Theo tài liệu Binance (11/2026):
  - Lệnh thường: POST /fapi/v1/order (MARKET/LIMIT).
  - Lệnh điều kiện SL/TP: POST /fapi/v1/algoOrder với algoType=CONDITIONAL (STOP_MARKET, TAKE_PROFIT_MARKET),
    xem/huỷ qua /fapi/v1/openAlgoOrders, /fapi/v1/algoOrder, /fapi/v1/algoOpenOrders.
  - Lỗi -1021: lệch giờ so với máy chủ -> đồng bộ lại giờ (GET /fapi/v1/time) rồi thử lại.
  - HTTP 429/418: chờ theo Retry-After. Giới hạn lệnh: header X-MBX-ORDER-COUNT-10S / -1M.
"""
import hashlib
import hmac
import logging
import random
import threading
import time
from urllib.parse import urlencode

import requests

log = logging.getLogger("scanner")

ALLOWED = {
    ("GET", "/fapi/v1/time"), ("GET", "/fapi/v1/exchangeInfo"), ("GET", "/fapi/v1/premiumIndex"),
    ("GET", "/fapi/v1/klines"), ("GET", "/fapi/v1/ticker/price"), ("GET", "/fapi/v1/depth"),
    ("GET", "/fapi/v3/account"), ("GET", "/fapi/v3/positionRisk"), ("GET", "/fapi/v1/positionSide/dual"),
    ("GET", "/fapi/v1/openOrders"), ("GET", "/fapi/v1/openAlgoOrders"),
    ("GET", "/fapi/v1/order"), ("GET", "/fapi/v1/algoOrder"),
    ("GET", "/fapi/v1/userTrades"), ("GET", "/fapi/v1/income"), ("GET", "/fapi/v1/multiAssetsMargin"),
    ("POST", "/fapi/v1/order"), ("POST", "/fapi/v1/algoOrder"),
    ("POST", "/fapi/v1/leverage"), ("POST", "/fapi/v1/marginType"),
    ("DELETE", "/fapi/v1/order"), ("DELETE", "/fapi/v1/allOpenOrders"),
    ("DELETE", "/fapi/v1/algoOrder"), ("DELETE", "/fapi/v1/algoOpenOrders"),
}


# Ngoại lệ DUY NHẤT ngoài futures: CHỈ ĐỌC quyền của khoá API (để từ chối chạy nếu khoá bật quyền rút tiền).
# Gọi tới api.binance.com. Không có endpoint rút/chuyển tiền nào ở đây.
READ_ONLY_ACCOUNT = {("GET", "/sapi/v1/account/apiRestrictions")}


class ApiError(Exception):
    def __init__(self, status, code, msg, path):
        self.status, self.code, self.msg, self.path = status, code, msg, path
        super().__init__(f"HTTP {status} {path}: [{code}] {msg}")


class NetworkUncertain(Exception):
    """Không biết yêu cầu (đặt lệnh) đã tới sàn hay chưa – phải kiểm tra lại bằng mã lệnh riêng."""


def sign(query, secret):
    return hmac.new(secret.encode(), query.encode(), hashlib.sha256).hexdigest()


class FuturesTrader:
    def __init__(self, base_url, api_key, api_secret, recv_window=5000, timeout=10, max_retries=4,
                 account_base_url="https://api.binance.com"):
        self.base = base_url.rstrip("/")
        self.account_base = account_base_url.rstrip("/")
        self._key = api_key or ""
        self._secret = api_secret or ""
        self.recv_window = int(recv_window)
        self.timeout = timeout
        self.max_retries = max_retries
        self.offset_ms = 0
        self.session = requests.Session()
        self.session.headers["User-Agent"] = "binance-scanner-bot/2.0"
        self.lock = threading.Lock()
        self.pause_until = 0.0
        self.order_count_1m = 0

    def __repr__(self):  # không bao giờ lộ khoá khi in đối tượng
        return f"FuturesTrader(base={self.base!r}, key={'***' if self._key else 'trống'})"

    # ------------------------------------------------------------------ hạ tầng
    def sync_time(self):
        t0 = time.time()
        server = self._raw("GET", "/fapi/v1/time", {}, signed=False)["serverTime"]
        t1 = time.time()
        self.offset_ms = int(server - (t0 + t1) / 2 * 1000)
        if abs(self.offset_ms) > 1000:
            log.warning("Giờ máy tính lệch %d ms so với máy chủ Binance – đã tự bù.", self.offset_ms)
        return self.offset_ms

    def _now_ms(self):
        return int(time.time() * 1000) + self.offset_ms

    def _raw(self, method, path, params, signed):
        base = self.base
        if (method, path) in READ_ONLY_ACCOUNT:
            base = self.account_base
        elif (method, path) not in ALLOWED:
            raise PermissionError(f"Endpoint không được phép: {method} {path}")
        params = {k: v for k, v in (params or {}).items() if v is not None}
        headers = {}
        if signed:
            if not self._key or not self._secret:
                raise PermissionError("Thiếu API key/secret (điền vào file .env)")
            params["recvWindow"] = self.recv_window
            params["timestamp"] = self._now_ms()
            q = urlencode(params)
            q += "&signature=" + sign(q, self._secret)
            headers["X-MBX-APIKEY"] = self._key
        else:
            q = urlencode(params)
        wait = self.pause_until - time.time()
        if wait > 0:
            time.sleep(wait)
        url = f"{base}{path}" + (f"?{q}" if q else "")
        try:
            r = self.session.request(method, url, headers=headers, timeout=self.timeout)
        except requests.RequestException as e:
            raise NetworkUncertain(f"Lỗi mạng khi gọi {method} {path}: {type(e).__name__}") from None
        cnt = r.headers.get("X-MBX-ORDER-COUNT-1M") or r.headers.get("x-mbx-order-count-1m")
        if cnt and cnt.isdigit():
            self.order_count_1m = int(cnt)
        if r.status_code == 200:
            try:
                return r.json()
            except ValueError:
                raise NetworkUncertain(f"Dữ liệu trả về từ {path} bị lỗi") from None
        try:
            body = r.json()
            code, msg = body.get("code"), body.get("msg")
        except ValueError:
            code, msg = None, (r.text or "")[:200]
        if r.status_code in (429, 418):
            try:
                ra = int(r.headers.get("Retry-After", "60"))
            except ValueError:
                ra = 60
            self.pause_until = time.time() + ra
        raise ApiError(r.status_code, code, msg, path)

    def call(self, method, path, params=None, signed=True, idempotent=None):
        """Gọi API có thử lại. Lệnh làm thay đổi trạng thái (POST/DELETE) không tự thử lại khi lỗi mạng."""
        idempotent = (method == "GET") if idempotent is None else idempotent
        last = None
        for attempt in range(1, self.max_retries + 1):
            try:
                return self._raw(method, path, params, signed)
            except ApiError as e:
                last = e
                if e.code == -1021:  # lệch giờ
                    log.warning("Lệch giờ so với máy chủ (-1021), đồng bộ lại rồi thử lại.")
                    self.sync_time()
                    continue
                if e.status in (429, 418):
                    log.warning("Bị giới hạn tần suất (HTTP %s), chờ rồi thử lại.", e.status)
                    continue
                if e.status >= 500 and idempotent:
                    time.sleep(min(30, 2 ** attempt) + random.random())
                    continue
                raise
            except NetworkUncertain as e:
                last = e
                if not idempotent:
                    raise
                time.sleep(min(30, 2 ** attempt) + random.random())
        raise last

    # ------------------------------------------------------------------ dữ liệu
    def exchange_info(self):
        return self.call("GET", "/fapi/v1/exchangeInfo", signed=False)

    def mark_price(self, symbol):
        return float(self.call("GET", "/fapi/v1/premiumIndex", {"symbol": symbol}, signed=False)["markPrice"])

    def klines(self, symbol, interval, limit, start_time=None):
        return self.call("GET", "/fapi/v1/klines", {"symbol": symbol, "interval": interval, "limit": limit,
                                                     "startTime": start_time}, signed=False)

    def depth(self, symbol, limit=50):
        return self.call("GET", "/fapi/v1/depth", {"symbol": symbol, "limit": limit}, signed=False)

    def dual_side(self):
        return bool(self.call("GET", "/fapi/v1/positionSide/dual")["dualSidePosition"])

    def multi_assets(self):
        return bool(self.call("GET", "/fapi/v1/multiAssetsMargin").get("multiAssetsMargin"))

    def api_restrictions(self):
        """Quyền của khoá API (chỉ đọc): enableWithdrawals, enableFutures, ipRestrict..."""
        return self.call("GET", "/sapi/v1/account/apiRestrictions")

    def account(self):
        return self.call("GET", "/fapi/v3/account")

    def positions(self):
        """Vị thế đang mở (positionAmt khác 0)."""
        return [p for p in self.call("GET", "/fapi/v3/positionRisk") if float(p.get("positionAmt", 0)) != 0]

    def open_orders(self, symbol=None):
        return self.call("GET", "/fapi/v1/openOrders", {"symbol": symbol})

    def open_algo_orders(self, symbol=None):
        r = self.call("GET", "/fapi/v1/openAlgoOrders", {"symbol": symbol})
        return r.get("orders", r) if isinstance(r, dict) else r

    def user_trades(self, symbol, start_time=None):
        return self.call("GET", "/fapi/v1/userTrades", {"symbol": symbol, "startTime": start_time, "limit": 1000})

    def income(self, start_time, end_time=None, income_type=None, symbol=None):
        return self.call("GET", "/fapi/v1/income", {"startTime": start_time, "endTime": end_time,
                                                     "incomeType": income_type, "symbol": symbol, "limit": 1000})

    # ------------------------------------------------------------------ cài đặt cặp
    def set_margin_type(self, symbol, margin_type):
        try:
            return self.call("POST", "/fapi/v1/marginType", {"symbol": symbol, "marginType": margin_type},
                             idempotent=True)
        except ApiError as e:
            if e.code == -4046:  # "No need to change margin type."
                return {"msg": "đã đúng kiểu ký quỹ"}
            raise

    def set_leverage(self, symbol, leverage):
        return self.call("POST", "/fapi/v1/leverage", {"symbol": symbol, "leverage": int(leverage)}, idempotent=True)

    # ------------------------------------------------------------------ đặt / huỷ lệnh
    def _query_order(self, symbol, client_id):
        try:
            return self.call("GET", "/fapi/v1/order", {"symbol": symbol, "origClientOrderId": client_id})
        except ApiError as e:
            if e.code == -2013:  # Order does not exist
                return None
            raise

    def _query_algo(self, client_algo_id):
        try:
            return self.call("GET", "/fapi/v1/algoOrder", {"clientAlgoId": client_algo_id})
        except ApiError as e:
            if e.code in (-2013, -2011) or (e.status == 400 and "not exist" in str(e.msg).lower()):
                return None
            raise

    def market_order(self, symbol, side, qty, client_id, reduce_only=False):
        """Lệnh thị trường; an toàn khi mất mạng: kiểm tra lại bằng mã lệnh riêng thay vì đặt trùng."""
        params = {"symbol": symbol, "side": side, "type": "MARKET", "quantity": qty,
                  "newClientOrderId": client_id, "newOrderRespType": "RESULT",
                  "reduceOnly": "true" if reduce_only else None}
        for attempt in range(3):
            try:
                return self.call("POST", "/fapi/v1/order", params, idempotent=False)
            except (NetworkUncertain, ApiError) as e:
                if isinstance(e, ApiError) and e.status < 500:
                    raise
                log.warning("Không chắc lệnh %s đã tới sàn (%s) – kiểm tra lại bằng mã lệnh...", client_id, e)
                time.sleep(1.5 * (attempt + 1))
                found = self._query_order(symbol, client_id)
                if found:
                    return found
        raise NetworkUncertain(f"Không xác định được trạng thái lệnh {client_id}")

    def algo_order(self, symbol, side, order_type, qty, trigger_price, client_algo_id, working_type="MARK_PRICE"):
        """Lệnh điều kiện (SL: STOP_MARKET, TP: TAKE_PROFIT_MARKET), luôn reduce-only."""
        params = {"algoType": "CONDITIONAL", "symbol": symbol, "side": side, "type": order_type,
                  "quantity": qty, "triggerPrice": trigger_price, "reduceOnly": "true",
                  "workingType": working_type, "priceProtect": "true", "clientAlgoId": client_algo_id}
        for attempt in range(3):
            try:
                return self.call("POST", "/fapi/v1/algoOrder", params, idempotent=False)
            except (NetworkUncertain, ApiError) as e:
                if isinstance(e, ApiError) and e.status < 500:
                    raise
                log.warning("Không chắc lệnh điều kiện %s đã tới sàn (%s) – kiểm tra lại...", client_algo_id, e)
                time.sleep(1.5 * (attempt + 1))
                found = self._query_algo(client_algo_id)
                if found:
                    return found
        raise NetworkUncertain(f"Không xác định được trạng thái lệnh điều kiện {client_algo_id}")

    def query_algo(self, client_algo_id):
        return self._query_algo(client_algo_id)

    def cancel_order(self, symbol, client_id):
        """Huỷ một lệnh thường (vd lệnh vào chưa khớp khi không chắc trạng thái)."""
        try:
            return self.call("DELETE", "/fapi/v1/order", {"symbol": symbol, "origClientOrderId": client_id}, idempotent=True)
        except ApiError as e:
            if e.code in (-2011, -2013):  # không còn lệnh để huỷ
                return None
            raise

    def cancel_all(self, symbol):
        """Huỷ mọi lệnh chờ (thường + điều kiện) của một cặp."""
        out = []
        for path in ("/fapi/v1/allOpenOrders", "/fapi/v1/algoOpenOrders"):
            try:
                out.append(self.call("DELETE", path, {"symbol": symbol}, idempotent=True))
            except ApiError as e:
                out.append({"error": str(e)})
        return out

    def cancel_algo(self, algo_id=None, client_algo_id=None):
        return self.call("DELETE", "/fapi/v1/algoOrder", {"algoId": algo_id, "clientAlgoId": client_algo_id},
                         idempotent=True)
