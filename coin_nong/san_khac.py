# -*- coding: utf-8 -*-
"""
Dữ liệu các sàn khác + toàn thị trường (chỉ API công khai, không cần khóa):
  OKX, Bybit, Bitget, Gate, Hyperliquid – giá, funding, OI (USD), volume 24h của TOÀN BỘ hợp đồng USDT vĩnh cửu
  (mỗi sàn 1–3 lần gọi); chỉ số Sợ hãi & Tham lam (alternative.me); vốn hóa toàn thị trường (CoinGecko).

Mỗi nguồn lỗi riêng thì bỏ qua nguồn đó – không làm hỏng cả lượt. Lưu ảnh chụp OI tổng theo thời gian để
tính OI thay đổi 4h / 24h trên các sàn khác (chỉ có khi phần mềm đã chạy đủ lâu).
"""
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests

SAN = ("OKX", "Bybit", "Bitget", "Gate", "Hyperliquid")
TIEN_TO = re.compile(r"^(1000000|100000|10000|1000|1M)(?=[A-Z0-9]{2,})")


def chuan_hoa(base):
    """BTC / 1000PEPE / kPEPE / 1MBABYDOGE → khóa chung (PEPE, BABYDOGE…)."""
    b = (base or "").upper()
    if b.startswith("K") and base[:1] == "k":
        b = b[1:]
    return TIEN_TO.sub("", b)


def khoa_binance(sym):
    return chuan_hoa(sym[:-4] if sym.endswith("USDT") else sym)


def _f(x):
    try:
        v = float(x)
        return v if v == v else None
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ bộ đọc từng sàn → {khóa: {gia, pct24, vol24, funding, oi}}
def doc_okx(tick, fund, oi):
    out = {}
    for t in (tick or {}).get("data") or []:
        i = t.get("instId", "")
        if not i.endswith("-USDT-SWAP"):
            continue
        g, o = _f(t.get("last")), _f(t.get("open24h"))
        vc = _f(t.get("volCcy24h"))
        out[chuan_hoa(i[:-10])] = {"gia": g, "pct24": (g / o - 1) * 100 if g and o else None,
                                   "vol24": vc * g if vc is not None and g else None, "funding": None, "oi": None}
    for r in (fund or {}).get("data") or []:
        i = r.get("instId", "")
        k = chuan_hoa(i[:-10]) if i.endswith("-USDT-SWAP") else None
        if k in out:
            out[k]["funding"] = _f(r.get("fundingRate"))
    for r in (oi or {}).get("data") or []:
        i = r.get("instId", "")
        k = chuan_hoa(i[:-10]) if i.endswith("-USDT-SWAP") else None
        if k in out:
            out[k]["oi"] = _f(r.get("oiUsd"))
    return out


def doc_bybit(j):
    out = {}
    for t in ((j or {}).get("result") or {}).get("list") or []:
        s = t.get("symbol", "")
        if not s.endswith("USDT"):
            continue
        p = _f(t.get("price24hPcnt"))
        out[chuan_hoa(s[:-4])] = {"gia": _f(t.get("lastPrice")), "pct24": p * 100 if p is not None else None,
                                  "vol24": _f(t.get("turnover24h")), "funding": _f(t.get("fundingRate")),
                                  "oi": _f(t.get("openInterestValue"))}
    return out


def doc_bitget(j):
    out = {}
    for t in (j or {}).get("data") or []:
        s = t.get("symbol", "")
        if not s.endswith("USDT"):
            continue
        p, h, m = _f(t.get("change24h")), _f(t.get("holdingAmount")), _f(t.get("markPrice"))
        out[chuan_hoa(s[:-4])] = {"gia": _f(t.get("lastPr")), "pct24": p * 100 if p is not None else None,
                                  "vol24": _f(t.get("usdtVolume")), "funding": _f(t.get("fundingRate")),
                                  "oi": h * m if h is not None and m else None}
    return out


def doc_gate(j):
    out = {}
    for t in j or []:
        s = t.get("contract", "")
        if not s.endswith("_USDT"):
            continue
        n, q, m = _f(t.get("total_size")), _f(t.get("quanto_multiplier")), _f(t.get("mark_price"))
        out[chuan_hoa(s[:-5])] = {"gia": _f(t.get("last")), "pct24": _f(t.get("change_percentage")),
                                  "vol24": _f(t.get("volume_24h_quote")), "funding": _f(t.get("funding_rate")),
                                  "oi": n * q * m if None not in (n, q, m) else None}
    return out


def doc_hyperliquid(j):
    """Funding Hyperliquid tính theo GIỜ – đổi ra kỳ 8 giờ để so được với sàn khác."""
    out = {}
    if not isinstance(j, list) or len(j) < 2:
        return out
    for u, c in zip(j[0].get("universe") or [], j[1] or []):
        if u.get("isDelisted"):
            continue
        g, o, fr, oi = _f(c.get("markPx")), _f(c.get("prevDayPx")), _f(c.get("funding")), _f(c.get("openInterest"))
        out[chuan_hoa(u.get("name"))] = {"gia": g, "pct24": (g / o - 1) * 100 if g and o else None,
                                         "vol24": _f(c.get("dayNtlVlm")), "funding": fr * 8 if fr is not None else None,
                                         "oi": oi * g if oi is not None and g else None}
    return out


# ------------------------------------------------------------------ tổng hợp
def tong_hop_coin(khoa, san, binance=None):
    """Gộp số liệu một coin trên mọi sàn. binance: {gia, pct24, vol24, funding, oi} (có thể thiếu oi)."""
    rows = {}
    if binance:
        rows["Binance"] = binance
    for ten in SAN:
        r = (san.get(ten) or {}).get(khoa)
        if r:
            rows[ten] = r
    fs = [(r["funding"], r.get("oi") or 0) for r in rows.values() if r.get("funding") is not None]
    ois = [r["oi"] for r in rows.values() if r.get("oi")]
    vols = [r["vol24"] for r in rows.values() if r.get("vol24")]
    w = sum(o for _, o in fs)
    return {"san": rows, "so_san": len(rows),
            "funding_tb": (sum(f * o for f, o in fs) / w if w > 0 else (sum(f for f, _ in fs) / len(fs) if fs else None)),
            "funding_duong": sum(1 for f, _ in fs if f > 0), "funding_am": sum(1 for f, _ in fs if f < 0),
            "oi_tong": sum(ois) if ois else None, "vol_tong": sum(vols) if vols else None}


def thi_truong_chung(rows_binance, san, k_by_sym=None, fng=None, cg=None):
    """
    Tổng quan toàn thị trường. rows_binance: danh sách dòng 'Tất cả' (sym, pct24, vol24, funding, xe20…).
    """
    n = len(rows_binance)
    tang = sum(1 for r in rows_binance if (r.get("pct24") or 0) > 0)
    tren = [r for r in rows_binance if r.get("xe20") is not None]
    tren_ema = sum(1 for r in tren if r["xe20"] > 0)
    fs = sorted(r["funding"] for r in rows_binance if r.get("funding") is not None)
    oi_san = {}
    for ten in SAN:
        d = san.get(ten) or {}
        if d:
            oi_san[ten] = sum(r["oi"] for r in d.values() if r.get("oi"))
    btc = next((r for r in rows_binance if r["sym"] == "BTCUSDT"), None)
    return {"so_coin": n, "ty_le_tang24": tang / n if n else None,
            "ty_le_tren_ema20d": tren_ema / len(tren) if tren else None,
            "funding_trung_vi": fs[len(fs) // 2] if fs else None,
            "btc": {k: btc.get(k) for k in ("gia", "pct24", "r7", "xe20", "funding")} if btc else None,
            "oi_san": oi_san, "fng": fng, "cg": cg}


class SanKhac:
    """Bộ đệm dữ liệu các sàn khác (làm mới tối đa mỗi `ttl` giây) + lịch sử OI tổng để tính thay đổi 4h/24h."""

    def __init__(self, ttl=600, timeout=20):
        self.ttl, self.timeout = ttl, timeout
        self.s = requests.Session()
        self.s.headers["User-Agent"] = "CoinNong/2"
        self.data, self.trang_thai, self.t = {}, {}, 0
        self.fng, self.cg = None, None
        self.lich_su = []                  # [(t, {khóa: oi tổng các sàn khác})]
        self.lock = threading.Lock()

    def _get(self, url, post=None):
        r = self.s.post(url, json=post, timeout=self.timeout) if post is not None else self.s.get(url, timeout=self.timeout)
        r.raise_for_status()
        return r.json()

    def _nguon(self):
        g = self._get
        return {
            "OKX": lambda: doc_okx(g("https://www.okx.com/api/v5/market/tickers?instType=SWAP"),
                                   g("https://www.okx.com/api/v5/public/funding-rate?instId=ANY"),
                                   g("https://www.okx.com/api/v5/public/open-interest?instType=SWAP")),
            "Bybit": lambda: doc_bybit(g("https://api.bybit.com/v5/market/tickers?category=linear")),
            "Bitget": lambda: doc_bitget(g("https://api.bitget.com/api/v2/mix/market/tickers?productType=USDT-FUTURES")),
            "Gate": lambda: doc_gate(g("https://api.gateio.ws/api/v4/futures/usdt/tickers")),
            "Hyperliquid": lambda: doc_hyperliquid(g("https://api.hyperliquid.xyz/info", {"type": "metaAndAssetCtxs"})),
            "_fng": lambda: g("https://api.alternative.me/fng/?limit=2"),
            "_cg": lambda: g("https://api.coingecko.com/api/v3/global"),
        }

    def lay(self, bat=None, now=None):
        """Làm mới nếu đã quá ttl. bat: tập tên sàn được bật (None = tất cả)."""
        now = now or time.time()
        if now - self.t < self.ttl and self.data:
            return self.data
        nguon = {k: f for k, f in self._nguon().items() if k.startswith("_") or bat is None or k in bat}
        kq = {}
        with ThreadPoolExecutor(max_workers=len(nguon)) as ex:
            fut = {k: ex.submit(f) for k, f in nguon.items()}
            for k, f in fut.items():
                try:
                    kq[k] = f.result()
                except Exception as e:
                    kq[k] = e
        data, tt = {}, {}
        for ten in SAN:
            if ten not in nguon:
                tt[ten] = "tắt"
                continue
            v = kq.get(ten)
            if isinstance(v, Exception) or not v:
                tt[ten] = f"lỗi: {type(v).__name__}" if isinstance(v, Exception) else "không có dữ liệu"
                if ten in self.data:                       # giữ số cũ của sàn lỗi
                    data[ten] = self.data[ten]
            else:
                data[ten] = v
                tt[ten] = f"{len(v)} coin"
        fng = kq.get("_fng")
        if not isinstance(fng, Exception) and fng:
            try:
                d = fng["data"]
                self.fng = {"gia_tri": int(d[0]["value"]), "nhan": d[0]["value_classification"],
                            "hom_qua": int(d[1]["value"]) if len(d) > 1 else None}
            except (KeyError, IndexError, TypeError, ValueError):
                pass
        cg = kq.get("_cg")
        if not isinstance(cg, Exception) and cg:
            try:
                d = cg["data"]
                self.cg = {"von_hoa_usd": d["total_market_cap"]["usd"], "von_hoa_pct24": d["market_cap_change_percentage_24h_usd"],
                           "btc_ty_trong": d["market_cap_percentage"]["btc"], "eth_ty_trong": d["market_cap_percentage"].get("eth")}
            except (KeyError, TypeError):
                pass
        with self.lock:
            self.data, self.trang_thai, self.t = data, tt, now
            self._ghi_lich_su(now)
        return data

    def _ghi_lich_su(self, now):
        snap = {ten: {k: r["oi"] for k, r in d.items() if r.get("oi")} for ten, d in self.data.items()
                if not str(self.trang_thai.get(ten, "")).startswith("lỗi")}
        self.lich_su.append((now, snap))
        self.lich_su = [x for x in self.lich_su if now - x[0] <= 26 * 3600]

    def oi_doi(self, khoa, gio, now=None):
        """OI (cộng các sàn khác có số ở cả hai thời điểm) thay đổi so với ~`gio` giờ trước; None nếu chưa đủ lịch sử."""
        now = now or time.time()
        cu = [x for x in self.lich_su if now - x[0] >= gio * 3600 - 900]
        if not self.lich_su or not cu:
            return None
        a, b = cu[-1][1], self.lich_su[-1][1]
        old = new = 0.0
        for ten in set(a) & set(b):
            if khoa in a[ten] and khoa in b[ten]:
                old += a[ten][khoa]
                new += b[ten][khoa]
        return new / old - 1 if old > 0 else None
