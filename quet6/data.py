# -*- coding: utf-8 -*-
"""
Lấy dữ liệu công khai Binance USDⓈ-M Futures (KHÔNG cần API key, KHÔNG đặt lệnh).

Endpoint dùng (weight theo tài liệu Binance):
  GET /fapi/v1/exchangeInfo                       1
  GET /fapi/v1/ticker/24hr (mọi cặp)              40
  GET /fapi/v1/premiumIndex (mọi cặp)             10
  GET /fapi/v1/fundingInfo                        0   (chu kỳ funding riêng của từng cặp để quy về 8h)
  GET /fapi/v1/klines (limit 200)                 2
  GET /futures/data/openInterestHist              0   (giới hạn riêng ~1000 request / 5 phút / IP)
  GET /futures/data/globalLongShortAccountRatio   0
  GET /futures/data/takerlongshortRatio           0
Tôn trọng giới hạn tần suất:
  - theo dõi header X-MBX-USED-WEIGHT-1M, tự chờ khi dùng quá `weight_toi_da_phan_tram`;
  - nghỉ ngắn giữa các request;
  - HTTP 429 / 418: chờ đúng Retry-After rồi thử lại; 5xx / lỗi mạng: thử lại có giãn cách.
  - HTTP 451 (bị chặn theo khu vực): tự chuyển sang địa chỉ dự phòng (www.binance.com phục vụ cùng API công khai).
Có bộ nhớ đệm (cache) theo thời gian sống cho từng loại dữ liệu.
"""
import logging
import random
import threading
import time

import requests

log = logging.getLogger("quet6")


class BinanceLoi(Exception):
    pass


class DuLieu:
    def __init__(self, cfg):
        a = cfg["api"]
        self.urls = [a["base_url"].rstrip("/")] + ([a["du_phong_url"].rstrip("/")] if a.get("du_phong_url") else [])
        self.url_idx = 0
        self.timeout = a["timeout_giay"]
        self.retries = int(a["thu_lai_toi_da"])
        self.pause = float(a["nghi_giua_request_giay"])
        self.wmax = 2400 * float(a["weight_toi_da_phan_tram"]) / 100
        self.ttl = a.get("bo_nho_dem_giay") or {}
        self.s = requests.Session()
        self.s.headers["User-Agent"] = "quet6-tham-khao/1.0"
        self.lock = threading.Lock()
        self.used = 0
        self.used_at = 0.0
        self.pause_until = 0.0
        self.cache = {}
        self.so_request = 0

    @property
    def base(self):
        return self.urls[self.url_idx]

    # ---------------------------------------------------------------- hạ tầng
    def _cho_weight(self, w):
        while True:
            with self.lock:
                now = time.time()
                if now - self.used_at > 60:          # cửa sổ 1 phút mới
                    self.used, self.used_at = 0, now
                wait = max(self.pause_until - now, 0)
                if not wait and self.used + w > self.wmax:
                    wait = 60 - (now - self.used_at) + 0.5
                if not wait:
                    self.used += w
                    return
            log.info("Tạm chờ %.0f giây để không vượt giới hạn tần suất của Binance", wait)
            time.sleep(min(wait, 61))

    def get(self, path, params=None, weight=1, ttl_key=None):
        key = (path, tuple(sorted((params or {}).items())))
        ttl = self.ttl.get(ttl_key) if ttl_key else None
        if ttl:
            hit = self.cache.get(key)
            if hit and time.time() - hit[0] < ttl:
                return hit[1]
        last = None
        for attempt in range(1, self.retries + 1):
            self._cho_weight(weight)
            time.sleep(self.pause)
            cur_idx = self.url_idx
            try:
                r = self.s.get(self.urls[cur_idx] + path, params=params, timeout=self.timeout)
                self.so_request += 1
            except requests.RequestException as e:
                last = e
                time.sleep(min(30, 2 ** attempt) + random.random())
                continue
            uw = r.headers.get("X-MBX-USED-WEIGHT-1M") or r.headers.get("x-mbx-used-weight-1m")
            if uw and uw.isdigit():
                with self.lock:
                    self.used = max(self.used, int(uw))
            if r.status_code == 200:
                data = r.json()
                if ttl:
                    self.cache[key] = (time.time(), data)
                return data
            if r.status_code == 451:
                with self.lock:       # nhiều luồng có thể cùng gặp 451: chỉ chuyển một lần
                    if self.url_idx == cur_idx and cur_idx + 1 < len(self.urls):
                        self.url_idx += 1
                        log.warning("Địa chỉ API bị chặn theo khu vực (HTTP 451) – chuyển sang %s", self.base)
                    switched = self.url_idx != cur_idx
                if switched:
                    continue
            if r.status_code in (429, 418):
                try:
                    ra = int(r.headers.get("Retry-After", "60"))
                except ValueError:
                    ra = 60
                if ra > 300:   # bị Binance cấm tạm thời (418) lâu: dừng lượt quét thay vì treo hàng giờ
                    raise BinanceLoi(f"Binance tạm chặn địa chỉ IP này {ra // 60} phút (HTTP {r.status_code}) – "
                                     "hãy giảm tần suất quét rồi thử lại sau")
                with self.lock:
                    self.pause_until = time.time() + ra
                log.warning("Binance báo quá tải (HTTP %s) – chờ %s giây rồi thử lại", r.status_code, ra)
                last = BinanceLoi(f"HTTP {r.status_code}")
                continue
            if r.status_code >= 500:
                last = BinanceLoi(f"HTTP {r.status_code}")
                time.sleep(min(30, 2 ** attempt) + random.random())
                continue
            raise BinanceLoi(f"HTTP {r.status_code} {path}: {r.text[:200]}")
        raise BinanceLoi(f"Không lấy được {path} sau {self.retries} lần thử: {last}")

    # ---------------------------------------------------------------- dữ liệu
    def exchange_info(self):
        return self.get("/fapi/v1/exchangeInfo", weight=1, ttl_key="exchangeInfo")

    def ticker_24h(self):
        return self.get("/fapi/v1/ticker/24hr", weight=40)

    def premium_index(self):
        return self.get("/fapi/v1/premiumIndex", weight=10)

    def funding_info(self):
        try:
            return self.get("/fapi/v1/fundingInfo", weight=1, ttl_key="fundingInfo")
        except BinanceLoi as e:
            log.warning("Không lấy được chu kỳ funding (%s) – coi mọi cặp là 8 giờ", e)
            return []

    def klines(self, symbol, interval, limit=200):
        w = 1 if limit < 100 else 2 if limit < 500 else 5 if limit <= 1000 else 10
        return self.get("/fapi/v1/klines", {"symbol": symbol, "interval": interval, "limit": limit}, weight=w,
                        ttl_key=f"klines_{interval}")

    def oi_hist(self, symbol, limit=25):
        return self.get("/futures/data/openInterestHist", {"symbol": symbol, "period": "1h", "limit": limit}, weight=1)

    def long_short(self, symbol, limit=24):
        return self.get("/futures/data/globalLongShortAccountRatio", {"symbol": symbol, "period": "1h", "limit": limit},
                        weight=1)

    def taker(self, symbol, limit=24):
        return self.get("/futures/data/takerlongshortRatio", {"symbol": symbol, "period": "1h", "limit": limit}, weight=1)


def parse_klines(raw, now_ms=None):
    """Nến API -> list dict; chỉ giữ nến ĐÃ ĐÓNG (close_time < bây giờ)."""
    now_ms = now_ms or int(time.time() * 1000)
    out = []
    for k in raw or []:
        if int(k[6]) >= now_ms:
            continue
        out.append({"t": int(k[0]), "o": float(k[1]), "h": float(k[2]), "l": float(k[3]), "c": float(k[4]),
                    "v": float(k[5]), "T": int(k[6]), "qv": float(k[7])})
    return out
