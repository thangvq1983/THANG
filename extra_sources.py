# -*- coding: utf-8 -*-
"""
Nguồn dữ liệu bổ sung ngoài các chỉ số futures của Binance. Mọi nguồn đều là API công khai,
không cần key. Nguồn nào lỗi / bị chặn thì bỏ qua (ghi cảnh báo), không làm hỏng lượt quét.

  - Bối cảnh thị trường: xu hướng BTC (Binance), BTC dominance (CoinGecko), Fear & Greed (alternative.me)
  - Funding + OI ở sàn khác: OKX, Bybit
  - Spot Binance (data-api.binance.vision): khối lượng spot, lực mua chủ động trên spot
  - Thông báo Binance (niêm yết / hủy niêm yết / nhãn Monitoring) – API web không chính thức
  - Upbit: coin mới niêm yết sàn KRW, cờ cảnh báo/lưu ý của Upbit
  - Lịch mở khóa token: file CSV do bạn tự điền (lich_mo_khoa.csv)
  - Thanh lý theo thời gian thực: websocket Binance !forceOrder@arr
"""
import collections
import csv
import json
import logging
import os
import re
import threading
import time
from datetime import datetime, timedelta

import requests

log = logging.getLogger("scanner")
H = 3600 * 1000


class SourceError(Exception):
    pass


_session = requests.Session()
_session.headers["User-Agent"] = "binance-short-scanner/1.0"


def http_get(url, params=None, timeout=15, retries=3):
    last = None
    for a in range(retries):
        try:
            r = _session.get(url, params=params, timeout=timeout)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 418):
                try:
                    wait = int(r.headers.get("Retry-After", "30"))
                except ValueError:
                    wait = 30
                time.sleep(min(wait, 120))
                last = SourceError(f"HTTP {r.status_code}")
                continue
            if r.status_code >= 500:
                time.sleep(2 ** a)
                last = SourceError(f"HTTP {r.status_code}")
                continue
            raise SourceError(f"HTTP {r.status_code}")
        except (requests.ConnectionError, requests.Timeout, ValueError) as e:
            last = e
            time.sleep(2 ** a)
    raise SourceError(str(last))


def norm_base(base):
    """1000PEPE -> PEPE, 1MBABYDOGE -> BABYDOGE (để khớp tên coin giữa các sàn)."""
    return re.sub(r"^(1000000|100000|10000|1000|1M)(?=[A-Z])", "", base.upper())


def _ema(vals, n):
    k = 2 / (n + 1)
    e = vals[0]
    for v in vals[1:]:
        e = v * k + e * (1 - k)
    return e


# ------------------------------------------------------------------ bối cảnh thị trường
def market_context(client, tickers, cfg):
    S = cfg["extras"]
    ctx = {"btc_regime": "unknown", "btc_text": "Không rõ"}
    try:
        t = next((x for x in tickers if x["symbol"] == "BTCUSDT"), None)
        if t is None:
            raise ValueError("không có BTCUSDT trong danh sách ticker")
        k4 = client.klines("BTCUSDT", "4h", 60)
        closes = [float(k[4]) for k in k4]
        price = float(t["lastPrice"])
        chg24 = float(t["priceChangePercent"])
        chg4 = (price / float(k4[-2][4]) - 1) * 100 if len(k4) >= 2 else 0.0
        e20, e50 = _ema(closes, 20), _ema(closes, 50)
        strong = S["params"]["btc_strong_pct"]
        if chg24 >= strong or (price > e20 > e50 and chg24 > 0):
            regime = "up"
        elif chg24 <= -strong or (price < e20 < e50 and chg24 < 0):
            regime = "down"
        else:
            regime = "flat"
        ctx.update(btc_price=price, btc_chg24=chg24, btc_chg4=chg4, btc_ema20_4h=e20, btc_ema50_4h=e50,
                   btc_regime=regime, btc_strong=abs(chg24) >= strong)
        word = {"up": "TĂNG", "down": "GIẢM", "flat": "ĐI NGANG"}[regime]
        ctx["btc_text"] = (f"BTC {word}{' MẠNH' if ctx['btc_strong'] and regime != 'flat' else ''}: "
                           f"{price:,.0f} USDT, 24h {chg24:+.1f}%, 4h {chg4:+.1f}%, "
                           f"{'trên' if price > e20 else 'dưới'} EMA20 khung 4h")
    except Exception as e:
        log.warning("Không xác định được xu hướng BTC: %s", e)
    try:
        d = http_get(S["coingecko_global_url"])["data"]
        ctx["btc_dominance"] = d["market_cap_percentage"]["btc"]
        ctx["total_mcap_chg24"] = d.get("market_cap_change_percentage_24h_usd")
    except Exception as e:
        log.warning("Không lấy được BTC dominance (CoinGecko): %s", e)
    try:
        d = http_get(S["fear_greed_url"], {"limit": 1})["data"][0]
        ctx["fear_greed"] = int(d["value"])
        vi = {"Extreme Fear": "Cực kỳ sợ hãi", "Fear": "Sợ hãi", "Neutral": "Trung lập", "Greed": "Tham lam",
              "Extreme Greed": "Cực kỳ tham lam"}
        ctx["fear_greed_text"] = vi.get(d["value_classification"], d["value_classification"])
    except Exception as e:
        log.warning("Không lấy được chỉ số Fear & Greed: %s", e)
    return ctx


# ------------------------------------------------------------------ sàn khác
def other_exchanges(cfg):
    """Trả về {base: {okx_f8, okx_oi_usd, bybit_f8, bybit_oi_usd}} (funding quy đổi %/8h)."""
    S = cfg["extras"]
    out = collections.defaultdict(dict)
    if S.get("okx", True):
        try:
            for r in http_get("https://www.okx.com/api/v5/public/funding-rate", {"instId": "ANY"})["data"]:
                parts = r["instId"].split("-")
                if len(parts) != 3 or parts[1] != "USDT" or parts[2] != "SWAP":
                    continue
                rate = float(r["fundingRate"])
                try:
                    interval = (int(r["fundingTime"]) - int(r["prevFundingTime"])) / H
                except (KeyError, TypeError, ValueError):
                    interval = 8
                interval = interval if 0 < interval <= 24 else 8
                out[norm_base(parts[0])]["okx_f8"] = rate * 100 * 8 / interval
            for r in http_get("https://www.okx.com/api/v5/public/open-interest", {"instType": "SWAP"})["data"]:
                parts = r["instId"].split("-")
                if len(parts) == 3 and parts[1] == "USDT":
                    out[norm_base(parts[0])]["okx_oi_usd"] = float(r.get("oiUsd") or 0)
        except Exception as e:
            log.warning("Không lấy được dữ liệu OKX: %s", e)
    if S.get("bybit", True):
        try:
            for r in http_get("https://api.bybit.com/v5/market/tickers", {"category": "linear"})["result"]["list"]:
                sym = r["symbol"]
                if not sym.endswith("USDT") or not r.get("fundingRate"):
                    continue
                interval = float(r.get("fundingIntervalHour") or 8) or 8
                b = norm_base(sym[:-4])
                out[b]["bybit_f8"] = float(r["fundingRate"]) * 100 * 8 / interval
                out[b]["bybit_oi_usd"] = float(r.get("openInterestValue") or 0)
        except Exception as e:
            log.warning("Không lấy được dữ liệu Bybit: %s", e)
    return dict(out)


# ------------------------------------------------------------------ thông báo Binance
_ann_cache = {"ts": 0, "data": None}
BULL_RE = re.compile(r"\bWill List\b|HODLer Airdrops|Launchpool|Megadrop|Will Be Available on Binance Spot", re.I)
BEAR_RE = re.compile(r"\bWill Delist\b|\bDelisting of\b|Monitoring Tag", re.I)
QUOTES = {"USDT", "USDC", "FDUSD", "TRY", "EUR", "BRL", "USD", "BUSD", "TUSD", "JPY", "ARS", "MXN", "PLN", "UAH"}


def binance_announcements(cfg, bases):
    """{base: [ {kind: bull|bear, title, ts} ]} từ các bài thông báo trong N ngày gần nhất."""
    S = cfg["extras"]
    if not S.get("binance_announcements", True):
        return {}
    if _ann_cache["data"] is not None and time.time() - _ann_cache["ts"] < 1800:
        articles = _ann_cache["data"]
    else:
        articles = []
        for cat in (48, 161, 49):  # 48 niêm yết mới, 161 hủy niêm yết, 49 tin Binance (nhãn Monitoring)
            try:
                d = http_get("https://www.binance.com/bapi/composite/v1/public/cms/article/list/query",
                             {"type": 1, "pageNo": 1, "pageSize": 20, "catalogId": cat}, retries=1)
                articles += d["data"]["catalogs"][0]["articles"]
            except Exception as e:
                log.warning("Không đọc được thông báo Binance (mục %s): %s", cat, e)
            time.sleep(1.5)
        if articles:  # chỉ nhớ đệm khi lấy được dữ liệu
            _ann_cache.update(ts=time.time(), data=articles)
    since = (time.time() - S["announce_days"] * 86400) * 1000
    out = collections.defaultdict(list)
    for a in articles:
        title, ts = a.get("title", ""), int(a.get("releaseDate") or 0)
        if ts < since:
            continue
        kind = "bear" if BEAR_RE.search(title) else ("bull" if BULL_RE.search(title) else None)
        if not kind:
            continue
        text = title
        if kind == "bear":  # "...Monitoring Tag to Include A, B, Remove the Seed Tag for C" -> chỉ A, B là tin xấu
            text = re.split(r"\bRemove(?:s|d)? the\b.*?\bTags?\b", title, flags=re.I)[0]
        for tok in set(re.findall(r"\b(?=[A-Z0-9]*[A-Z])[A-Z0-9]{2,15}\b", text)):  # phải có chữ cái (bỏ ngày tháng)
            tok = tok[:-4] if tok.endswith("USDT") and len(tok) > 5 else tok
            if tok in QUOTES or tok not in bases:
                continue
            out[tok].append({"kind": kind, "title": title, "ts": ts})
    return dict(out)


# ------------------------------------------------------------------ Upbit
CAUTION_VI = {"PRICE_FLUCTUATIONS": "giá biến động mạnh", "TRADING_VOLUME_SOARING": "khối lượng tăng đột biến",
              "DEPOSIT_AMOUNT_SOARING": "lượng nạp lên sàn tăng đột biến",
              "GLOBAL_PRICE_DIFFERENCES": "chênh giá lớn với sàn quốc tế",
              "CONCENTRATION_OF_SMALL_ACCOUNTS": "giao dịch tập trung ở ít tài khoản"}


def upbit_info(cfg, store):
    """{base: {warning, cautions[], new_krw_ms}} cho các coin có trên sàn KRW của Upbit."""
    if not cfg["extras"].get("upbit", True):
        return {}
    try:
        data = http_get("https://api.upbit.com/v1/market/all", {"isDetails": "true"})
    except Exception as e:
        log.warning("Không lấy được dữ liệu Upbit: %s", e)
        return {}
    now = int(time.time() * 1000)
    krw = {}
    for r in data:
        q, _, b = r["market"].partition("-")
        if q != "KRW":
            continue
        ev = r.get("market_event") or {}
        cautions = [CAUTION_VI.get(k, k) for k, v in (ev.get("caution") or {}).items() if v]
        krw[b.upper()] = {"warning": bool(ev.get("warning")), "cautions": cautions}
    first_seen = store.upbit_first_seen(list(krw), now)
    for b, info in krw.items():
        fs = first_seen.get(b)
        info["new_krw_ms"] = fs if fs and now - fs <= cfg["extras"]["upbit_new_days"] * 86400 * 1000 else None
    return krw


# ------------------------------------------------------------------ lịch mở khóa (CSV tự điền)
def read_text_any(path):
    """Đọc file văn bản: thử UTF-8 trước, rồi bảng mã Windows (Excel/Notepad cũ hay lưu kiểu ANSI)."""
    with open(path, "rb") as f:
        raw = f.read()
    for enc in ("utf-8-sig", "cp1258", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def load_unlocks(path, days_ahead):
    """Đọc lich_mo_khoa.csv: coin,ngay,phan_tram_luu_hanh,ghi_chu. Dòng bắt đầu bằng # bị bỏ qua.
    Chấp nhận dấu phân cách , hoặc ; (Excel tiếng Việt), ngày YYYY-MM-DD hoặc DD/MM/YYYY, số thập phân 1.5 hoặc 1,5."""
    out = collections.defaultdict(list)
    if not os.path.exists(path):
        return {}
    try:
        lines = [ln for ln in read_text_any(path).splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    except OSError as e:
        log.warning("Không đọc được %s: %s", os.path.basename(path), e)
        return {}
    if not lines:
        return {}
    delim = ";" if lines[0].count(";") > lines[0].count(",") else ","
    today = datetime.now().date()
    for r in csv.DictReader(lines, delimiter=delim):
        try:
            r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
            coin = norm_base(r["coin"].upper().replace("USDT", ""))
            ds = r["ngay"]
            d = datetime.strptime(ds, "%Y-%m-%d" if "-" in ds else "%d/%m/%Y").date()
            pct = float((r.get("phan_tram_luu_hanh") or "0").replace("%", "").replace(",", ".") or 0)
            if not coin:
                raise ValueError("thiếu tên coin")
        except (KeyError, ValueError, AttributeError, TypeError) as e:
            log.warning("Bỏ qua dòng lỗi trong %s: %s (%s)", os.path.basename(path), dict(r), e)
            continue
        if today - timedelta(days=1) <= d <= today + timedelta(days=days_ahead):
            out[coin].append({"date": d, "days": (d - today).days, "pct": pct, "note": r.get("ghi_chu", "")})
    return dict(out)


# ------------------------------------------------------------------ thanh lý (websocket)
class LiquidationListener(threading.Thread):
    """Nghe luồng thanh lý toàn thị trường. S=SELL: lệnh LONG bị thanh lý; S=BUY: lệnh SHORT bị thanh lý.
    Lưu ý: Binance chỉ đẩy lệnh thanh lý lớn nhất mỗi giây cho mỗi coin, nên số liệu là ước lượng thấp."""

    def __init__(self, url, keep_hours=6):
        super().__init__(daemon=True)
        self.url = url
        self.keep_ms = keep_hours * H
        self.data = collections.defaultdict(collections.deque)
        self.lock = threading.Lock()
        self.started_ms = int(time.time() * 1000)
        self.connected = False
        self.count = 0

    def run(self):
        try:
            import websocket  # thư viện websocket-client
        except ImportError:
            log.warning("Chưa cài thư viện websocket-client nên không theo dõi được thanh lý.")
            return
        import urllib.parse
        proxy = urllib.parse.urlparse(os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or "")
        kw = {}
        if proxy.hostname:
            kw.update(http_proxy_host=proxy.hostname, http_proxy_port=proxy.port, proxy_type="http")
        ca = os.environ.get("REQUESTS_CA_BUNDLE") or os.environ.get("SSL_CERT_FILE")
        if ca:
            kw["sslopt"] = {"ca_certs": ca}
        backoff = 5
        while True:
            try:
                ws = websocket.create_connection(self.url, timeout=30, **kw)
                ws.settimeout(300)  # thị trường yên có thể vài phút không có lệnh thanh lý nào
                self.connected = True
                backoff = 5
                while True:
                    try:
                        msg = ws.recv()
                    except websocket.WebSocketTimeoutException:
                        ws.ping()  # giữ kết nối, nếu đã chết thì ping sẽ lỗi và kết nối lại
                        continue
                    self._on_message(msg)
            except Exception as e:
                self.connected = False
                log.warning("Mất kết nối luồng thanh lý (%s), kết nối lại sau %ds", type(e).__name__, backoff)
                time.sleep(backoff)
                backoff = min(backoff * 2, 120)

    def _on_message(self, msg):
        try:
            d = json.loads(msg)
            o = (d.get("data") or d).get("o") or {}
            if o.get("st", 1) != 1 or not o.get("s"):
                return
            usd = float(o.get("ap") or o.get("p") or 0) * float(o.get("z") or o.get("q") or 0)
            ts = int(o.get("T") or time.time() * 1000)
        except (ValueError, TypeError, AttributeError):
            return
        with self.lock:
            dq = self.data[o["s"]]
            dq.append((ts, o.get("S"), usd))
            while dq and ts - dq[0][0] > self.keep_ms:
                dq.popleft()
            self.count += 1

    def snapshot(self, symbol, hours=1):
        now = int(time.time() * 1000)
        window_ms = min(hours * H, now - self.started_ms)
        long_usd = short_usd = 0.0
        with self.lock:
            for ts, side, usd in self.data.get(symbol, ()):
                if now - ts <= window_ms:
                    if side == "SELL":
                        long_usd += usd
                    else:
                        short_usd += usd
        return {"long_usd": long_usd, "short_usd": short_usd, "window_min": window_ms / 60000}
