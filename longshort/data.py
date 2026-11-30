# -*- coding: utf-8 -*-
"""
Tầng dữ liệu (chạy trực tiếp) – chỉ API công khai của Binance, không cần API key.
  Futures (fapi.binance.com, tự chuyển www.binance.com khi bị chặn khu vực):
    exchangeInfo, ticker/24hr, premiumIndex, fundingInfo, fundingRate (30 ngày), klines 15m/1h/4h/1d,
    openInterestHist 1h, globalLongShortAccountRatio, topLongShortPositionRatio, depth (chỉ cho tín hiệu cuối)
  Spot (data-api.binance.vision): klines 1h (có khối lượng mua chủ động -> CVD spot)
Tôn trọng giới hạn tần suất (dùng lại quet6.data.DuLieu: weight, 429/418, Retry-After, 451),
bộ nhớ đệm nến: các lượt sau chỉ tải nến mới rồi ghép vào. Mọi mốc thời gian là UTC (ms).
"""
import time

from quet6.data import BinanceLoi, DuLieu

IV_MS = {"15m": 900_000, "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}


def parse(raw, now_ms):
    """Nến API -> dict; bỏ nến chưa đóng. tbq = khối lượng USDT mua chủ động."""
    out = []
    for k in raw or []:
        if int(k[6]) >= now_ms:
            continue
        out.append({"t": int(k[0]), "o": float(k[1]), "h": float(k[2]), "l": float(k[3]), "c": float(k[4]),
                    "v": float(k[5]), "T": int(k[6]), "qv": float(k[7]), "tbq": float(k[10])})
    return out


def check_gaps(cs, iv):
    """Kiểm tra nến trùng / hụt (tầng dữ liệu: kiểm tra chất lượng). Trả về danh sách mô tả lỗi."""
    errs, ms = [], IV_MS[iv]
    for a, b in zip(cs[:-1], cs[1:]):
        if b["t"] == a["t"]:
            errs.append(f"nến trùng {iv} {a['t']}")
        elif b["t"] - a["t"] != ms:
            errs.append(f"hụt {(b['t'] - a['t']) // ms - 1} nến {iv} sau {a['t']}")
    return errs


class Live:
    def __init__(self, cfg, q6cfg):
        self.cfg = cfg
        self.fut = DuLieu(q6cfg)
        sp = {**q6cfg, "api": {**q6cfg["api"], "base_url": "https://data-api.binance.vision",
                               "du_phong_url": "https://api.binance.com", "bo_nho_dem_giay": {}}}
        self.spot = DuLieu(sp)
        self.kc = {}          # (sym, khung, thị trường) -> nến đã đóng
        self.spot_syms = None

    # ---------------------------------------------------------------- nến có bộ nhớ đệm
    def klines(self, sym, iv, n, spot=False):
        key = (sym, iv, spot)
        now = int(time.time() * 1000)
        old = self.kc.get(key)
        api = self.spot if spot else self.fut
        path = "/api/v3/klines" if spot else "/fapi/v1/klines"
        out = None
        if old:
            last = old[-1]
            new_closed = (now - (last["t"] + IV_MS[iv])) // IV_MS[iv]
            if new_closed <= 0:
                out = old
            elif new_closed + 2 < 99:
                add = parse(api.get(path, {"symbol": sym, "interval": iv, "limit": new_closed + 2}, weight=1), now)
                if add and add[0]["t"] <= last["t"] + IV_MS[iv]:
                    out = old + [c for c in add if c["t"] > last["t"]]
        if out is None:
            lim = n + 1
            w = 1 if lim < 100 else 2 if lim < 500 else 5 if lim <= 1000 else 10
            out = parse(api.get(path, {"symbol": sym, "interval": iv, "limit": lim}, weight=w), now)
        out = out[-n:]
        self.kc[key] = out
        return out

    def spot_symbols(self):
        if self.spot_syms is None:
            try:
                info = self.spot.get("/api/v3/exchangeInfo", {"permissions": "SPOT"}, weight=20)
                self.spot_syms = {s["symbol"] for s in info.get("symbols", []) if s.get("status") == "TRADING"}
            except BinanceLoi:
                self.spot_syms = set()
        return self.spot_syms

    # ---------------------------------------------------------------- danh sách coin
    def universe(self):
        D = self.cfg["du_lieu"]
        info = self.fut.exchange_info()
        now = int(time.time() * 1000)
        meta = {}
        for s in info["symbols"]:
            if s.get("contractType") != "PERPETUAL" or s.get("quoteAsset") != "USDT" or s.get("status") != "TRADING":
                continue
            if s.get("underlyingType", "COIN") != "COIN":
                continue
            meta[s["symbol"]] = s
        tick = {t["symbol"]: t for t in self.fut.ticker_24h() if t["symbol"] in meta}
        ok = []
        for sym, t in tick.items():
            age = (now - int(meta[sym].get("onboardDate") or 0)) / 86_400_000
            if float(t["quoteVolume"]) >= D["khoi_luong_24h_toi_thieu"] and age >= D["niem_yet_toi_thieu_ngay"]:
                ok.append(sym)
        ok.sort(key=lambda s: -float(tick[s]["quoteVolume"]))
        ok = ok[:D["so_coin_toi_da"]]
        for s in D.get("luon_xet") or []:
            if s in tick and s not in ok:
                ok.insert(0, s)
        return ok, tick

    def market(self):
        prem = {p["symbol"]: p for p in self.fut.premium_index()}
        fint = {f["symbol"]: int(f.get("fundingIntervalHours") or 8) for f in self.fut.funding_info()}
        return prem, fint

    # ---------------------------------------------------------------- dữ liệu một coin
    def snapshot(self, sym, tick, prem, fint):
        D = self.cfg["du_lieu"]
        now = int(time.time() * 1000)
        s = {"sym": sym, "now": now}
        for iv, n in D["nen"].items():
            s["k" + iv] = self.klines(sym, iv, n)
        s["s1h"] = self.klines(sym, "1h", D["nen_spot_1h"], spot=True) if sym in self.spot_symbols() else []
        oi = self.fut.get("/futures/data/openInterestHist", {"symbol": sym, "period": "1h", "limit": D["oi_1h_diem"]})
        s["oi"] = sorted((int(x["timestamp"]), float(x["sumOpenInterest"])) for x in oi or [])
        fi = fint.get(sym, 8)
        fr = self.fut.get("/fapi/v1/fundingRate", {"symbol": sym, "limit": D["funding_ky"]})
        s["funding"] = [(int(x["fundingTime"]), float(x["fundingRate"]) * 100 * 8 / fi) for x in fr or []]
        p = prem.get(sym) or {}
        s["funding_now"] = float(p["lastFundingRate"]) * 100 * 8 / fi if p.get("lastFundingRate") not in (None, "") else None
        s["mark"], s["index"] = float(p.get("markPrice") or 0), float(p.get("indexPrice") or 0)
        acc = self.fut.get("/futures/data/globalLongShortAccountRatio", {"symbol": sym, "period": "1h", "limit": 24})
        top = self.fut.get("/futures/data/topLongShortPositionRatio", {"symbol": sym, "period": "1h", "limit": 24})
        s["ls_acc"] = [(int(x["timestamp"]), float(x["longShortRatio"])) for x in acc or []]
        s["ls_top"] = [(int(x["timestamp"]), float(x["longShortRatio"])) for x in top or []]
        t = tick.get(sym) or {}
        s["ticker"] = {"price": float(t.get("lastPrice") or 0), "pct24": float(t.get("priceChangePercent") or 0),
                       "vol24": float(t.get("quoteVolume") or 0)}
        # kiểm tra chất lượng: nến 1h mới nhất phải mới (không trễ), không hụt nến
        lag = (now - s["k1h"][-1]["T"]) / 60_000 if s["k1h"] else 1e9
        errs = []
        if lag > D["tre_toi_da_phut"]:
            errs.append(f"nến 1h mới nhất cũ {lag:.0f} phút")
        for iv in ("1h", "4h"):
            g = check_gaps(s["k" + iv][-100:], iv)
            if g:
                errs.append(g[0])
        s["tre"] = "; ".join(errs) if errs else None
        return s

    def depth(self, sym, limit=100):
        try:
            return self.fut.get("/fapi/v1/depth", {"symbol": sym, "limit": limit}, weight=5)
        except BinanceLoi:
            return None
