# -*- coding: utf-8 -*-
"""
Luồng nền nghe WebSocket thanh lý toàn thị trường (!forceOrder@arr) và cộng dồn theo coin, theo ô 5 phút và 1 giờ.

- Địa chỉ: wss://fstream.binance.com/market/stream?streams=!forceOrder@arr (địa chỉ /ws cũ không còn đẩy dữ liệu).
- Binance chỉ đẩy lệnh thanh lý LỚN NHẤT mỗi coin trong mỗi 1 giây -> tổng là ước tính THẤP hơn thực tế.
- S=SELL: lệnh bán cưỡng bức = vị thế LONG bị thanh lý; S=BUY: SHORT bị thanh lý. Giá trị = ap × z (giá khớp TB × khối lượng đã khớp).
- Ghi phần cộng thêm xuống DB mỗi phút (upsert cộng dồn) + một "nhịp tim" mỗi phút (market: symbol=_LIQ_ALIVE)
  để biết luồng đã chạy bao nhiêu phút trong cửa sổ -> độ phủ của số liệu thanh lý.
- Binance ngắt mọi kết nối sau 24 giờ: tự kết nối lại (chủ động sau 23 giờ), giãn cách khi lỗi.
"""
import collections
import json
import logging
import os
import threading
import time
import urllib.parse

from .db import now_ms

log = logging.getLogger("collector")
ALIVE = "_LIQ_ALIVE"
FIVE_MIN = 300_000
HOUR = 3_600_000


def parse(msg):
    """Tin nhắn -> (symbol, ts, side 'long'/'short', usd) hoặc None. Bỏ hợp đồng COIN-M (st=2)."""
    try:
        d = json.loads(msg)
        o = (d.get("data") or d).get("o") or {}
        if not o.get("s") or int(o.get("st", 1)) != 1:
            return None
        usd = float(o.get("ap") or o.get("p") or 0) * float(o.get("z") or o.get("q") or 0)
        side = "long" if o.get("S") == "SELL" else "short"
        return o["s"], int(o.get("T") or now_ms()), side, usd
    except (ValueError, TypeError, AttributeError):
        return None


class Buckets:
    """Bộ cộng dồn trong bộ nhớ (phần chưa ghi DB)."""

    def __init__(self):
        self.lock = threading.Lock()
        self.data = collections.defaultdict(lambda: [0.0, 0.0, 0, 0])

    def add(self, sym, ts, side, usd):
        with self.lock:
            for iv, size in (("5m", FIVE_MIN), ("1h", HOUR)):
                b = self.data[(sym, iv, ts // size * size)]
                if side == "long":
                    b[0] += usd
                    b[2] += 1
                else:
                    b[1] += usd
                    b[3] += 1

    def restore(self, rows):
        with self.lock:
            for r in rows:
                b = self.data[(r["symbol"], r["interval"], r["ts"])]
                b[0] += r["long_usd"]
                b[1] += r["short_usd"]
                b[2] += r["long_n"]
                b[3] += r["short_n"]

    def drain(self):
        with self.lock:
            out, self.data = self.data, collections.defaultdict(lambda: [0.0, 0.0, 0, 0])
        t = now_ms()
        return [{"symbol": s, "interval": iv, "ts": ts, "long_usd": v[0], "short_usd": v[1], "long_n": v[2],
                 "short_n": v[3], "fetched_at": t} for (s, iv, ts), v in out.items()]


class LiqListener(threading.Thread):
    def __init__(self, url, db, flush_s=60):
        super().__init__(daemon=True, name="thanh-ly")
        self.url = url
        self.db = db
        self.flush_s = flush_s
        self.buckets = Buckets()
        self.connected = False
        self.count = 0
        self.stop_flag = threading.Event()

    def flush(self):
        rows = self.buckets.drain()
        if rows:
            try:
                self.db.upsert("liq", rows, add_cols=("long_usd", "short_usd", "long_n", "short_n"))
            except Exception:
                self.buckets.restore(rows)                 # ghi lỗi (vd DB đang bận): giữ lại để lần sau ghi, không mất số liệu
                raise
        if self.connected:
            m = now_ms() // 60_000 * 60_000
            self.db.upsert("market", [{"symbol": ALIVE, "interval": "1m", "ts": m, "value": 1, "fetched_at": now_ms()}])
        return len(rows)

    def _flusher(self):
        while not self.stop_flag.wait(self.flush_s):
            try:
                self.flush()
            except Exception:
                log.exception("Không ghi được dữ liệu thanh lý")

    def run(self):
        threading.Thread(target=self._flusher, daemon=True, name="thanh-ly-ghi").start()
        try:
            import websocket
        except ImportError:
            log.error("Thiếu thư viện websocket-client (pip install websocket-client) – không theo dõi được thanh lý")
            return
        kw = {}
        proxy = urllib.parse.urlparse(os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or "")
        if proxy.hostname:
            kw.update(http_proxy_host=proxy.hostname, http_proxy_port=proxy.port, proxy_type="http")
        ca = os.environ.get("REQUESTS_CA_BUNDLE") or os.environ.get("SSL_CERT_FILE")
        if ca:
            kw["sslopt"] = {"ca_certs": ca}
        backoff = 5
        while not self.stop_flag.is_set():
            ws = None
            try:
                ws = websocket.create_connection(self.url, timeout=30, **kw)
                ws.settimeout(60)
                self.connected = True
                opened = time.time()
                log.info("Đã kết nối luồng thanh lý %s", self.url)
                backoff = 5
                while not self.stop_flag.is_set():
                    if time.time() - opened > 23 * 3600:          # Binance ngắt sau 24h: chủ động kết nối lại
                        log.info("Kết nối luồng thanh lý đủ 23 giờ – kết nối lại")
                        break
                    try:
                        msg = ws.recv()
                    except websocket.WebSocketTimeoutException:
                        ws.ping()
                        continue
                    if not msg:
                        raise ConnectionError("máy chủ đóng kết nối")
                    p = parse(msg)
                    if p:
                        self.buckets.add(*p)
                        self.count += 1
            except Exception as e:
                self.connected = False
                if self.stop_flag.is_set():
                    break
                log.warning("Mất kết nối luồng thanh lý (%s: %s) – thử lại sau %ds", type(e).__name__, str(e)[:80], backoff)
                self.stop_flag.wait(backoff)
                backoff = min(backoff * 2, 300)
            finally:
                self.connected = False
                if ws is not None:
                    try:
                        ws.close()
                    except Exception:
                        pass

    def stop(self):
        self.stop_flag.set()
        try:
            self.flush()
        except Exception:
            pass
