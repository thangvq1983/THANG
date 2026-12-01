# -*- coding: utf-8 -*-
"""
Bộ phân tích VÀNG chạy trực tiếp (XAUUSDT – Binance USDⓈ-M TradFi perpetual). Chỉ dữ liệu công khai, KHÔNG đặt lệnh.

Mỗi lượt (mặc định 5 phút):
  - nến 1h XAUUSDT (lưu SQLite, chỉ tải phần mới; lần đầu tải từ ngày niêm yết)
  - giá / mark / index / funding / OI / tỷ lệ long-short / taker / sổ lệnh của XAUUSDT; giá PAXG, XAUT, XAG
  - FRED (lãi suất thực 10 năm, lợi suất 10 năm, USD rộng, lạm phát kỳ vọng) mỗi 6 giờ; lịch FOMC mỗi ngày
  - 3 thiết lập (vang/analysis.py – cùng mã với kiểm chứng), luật thời gian, phiếu lệnh, kết luận
  - tín hiệu mới -> lưu + chạy thử trên giấy theo đúng luật (SL / TP / đóng trước cuối tuần / tối đa 72 giờ)
Kết quả: dict trả về + file ket_qua_vang/moi_nhat.json.
"""
import csv
import io
import json
import logging
import math
import os
import sqlite3
import threading
import time

import requests

from binance_client import BinanceFutures

from . import analysis as A

log = logging.getLogger("vang")
H = A.H
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)


def load_config(path=None):
    """Cấu hình đã gộp: mặc định mới + config.yaml của người dùng (file cũ thiếu mục mới không còn gây lỗi)."""
    import cau_hinh_gop
    cfg, note = cau_hinh_gop.load(HERE, giu_lai=("rui_ro", "thong_bao", "vi_mo.tin_them", "chu_ky_phut"), user_path=path)
    if note:
        log.warning("vang: %s", note)
    return cfg


def asset_config(cfg, sym):
    """Cấu hình đã gộp cho một tài sản: luật (vàng / crypto), tham chiếu, ghi đè thiet_lap / rui_ro / luat."""
    import copy
    sym = sym.upper()
    ts = (cfg.get("tai_san") or {}).get(sym)
    if ts is None:
        raise KeyError(f"{sym} không có trong mục tai_san của vang/config.yaml")
    c = copy.deepcopy(cfg)
    c["hop_dong"] = sym
    c["ten"] = ts.get("ten", sym)
    c["loai"] = ts.get("loai", "crypto")
    c["tham_chieu"] = ts.get("tham_chieu") or []
    if c["loai"] != "vang":
        c["luat"] = dict(cfg.get("luat_crypto") or {})
    for k in ("luat", "rui_ro"):
        c[k].update(ts.get(k) or {})
    for k, v in (ts.get("thiet_lap") or {}).items():
        c["thiet_lap"].setdefault(k, {}).update(v)
    return c


def db_name(cfg, sym):
    return cfg["luu_tru"]["db"] if sym == "XAUUSDT" else f"lich_su_tai_san_{sym}.db"


_SHARED = {"fred": (0.0, None), "fomc": (0.0, None), "fred_loi": 0.0, "fomc_loi": 0.0}   # dùng chung giữa các tài sản
_RETRY_AFTER_FAIL = 30 * 60                                # nguồn lỗi: 30 phút sau mới thử lại (dùng dữ liệu đã lưu)


def _f(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


class Store:
    def __init__(self, path):
        self.lock = threading.RLock()
        self.conn = sqlite3.connect(path, check_same_thread=False, timeout=30)
        self.conn.row_factory = sqlite3.Row
        c = self.conn
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("CREATE TABLE IF NOT EXISTS nen (t INTEGER PRIMARY KEY, o REAL, h REAL, l REAL, c REAL, qv REAL, tb REAL)")
        c.execute("CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT, t INTEGER)")
        c.execute("""CREATE TABLE IF NOT EXISTS tin_hieu (id INTEGER PRIMARY KEY AUTOINCREMENT, setup TEXT, t INTEGER, huong INTEGER,
                     vao REAL, sl REAL, tp REAL, rui_ro REAL, ke_hoach TEXT, trang_thai TEXT, t_dong INTEGER, gia_dong REAL,
                     R REAL, ly_do_dong TEXT, UNIQUE(setup, t))""")
        c.commit()

    def q(self, sql, a=()):
        with self.lock:
            return [dict(r) for r in self.conn.execute(sql, a).fetchall()]

    def ex(self, sql, a=()):
        with self.lock:
            cur = self.conn.execute(sql, a)
            self.conn.commit()
            return cur

    def many(self, sql, rows):
        with self.lock:
            self.conn.executemany(sql, rows)
            self.conn.commit()

    def kv_get(self, k, max_age_s=None):
        r = self.q("SELECT v, t FROM kv WHERE k=?", (k,))
        if not r or (max_age_s and time.time() - r[0]["t"] > max_age_s):
            return None
        return json.loads(r[0]["v"])

    def kv_set(self, k, v):
        self.ex("INSERT INTO kv(k, v, t) VALUES (?,?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v, t=excluded.t",
                (k, json.dumps(v), int(time.time())))

    def candles(self):
        return self.q("SELECT * FROM nen ORDER BY t")


class Engine:
    def __init__(self, cfg=None, db_path=None, client=None, symbol=None):
        cfg = cfg or load_config()
        if symbol or cfg.get("tai_san"):
            cfg = asset_config(cfg, symbol or cfg.get("hop_dong", "XAUUSDT"))
        self.cfg = cfg
        self.sym = cfg.get("hop_dong", "XAUUSDT")
        d = os.path.join(BASE, self.cfg["luu_tru"]["thu_muc"])
        os.makedirs(d, exist_ok=True)
        self.dir = d
        self.store = Store(db_path or os.path.join(BASE, db_name(self.cfg, self.sym)))
        a = self.cfg["api"]
        self.cli = client or BinanceFutures(base_url=a["base_url"], fallback_url=a.get("du_phong_url"),
                                            timeout=a["timeout_giay"], weight_safety=0.7, stop_on_418=True)
        self.http = requests.Session()     # FRED treo kết nối với User-Agent tùy chỉnh / giả trình duyệt: giữ UA mặc định của requests
        self.errors = []
        self.last = None

    # ---------------------------------------------------------------- tiện ích
    def _try(self, what, fn, *a, default=None):
        try:
            return fn(*a)
        except Exception as e:
            self.errors.append(f"{what}: {type(e).__name__}: {str(e)[:150]}")
            log.warning("Vàng – lỗi %s: %s", what, e)
            return default

    # ---------------------------------------------------------------- dữ liệu Binance
    def sync_candles(self):
        sym = self.cfg["hop_dong"]
        last = self.store.q("SELECT MAX(t) m FROM nen")[0]["m"]
        if last is None:
            info = self.cli.exchange_info()
            s = next((x for x in info["symbols"] if x["symbol"] == sym), None)
            if not s:
                raise RuntimeError(f"Không thấy {sym} trên Binance Futures")
            self.store.kv_set("hop_dong", {"tick": next((f["tickSize"] for f in s["filters"] if f["filterType"] == "PRICE_FILTER"), None),
                                           "step": next((f["stepSize"] for f in s["filters"] if f["filterType"] == "LOT_SIZE"), None),
                                           "mmr": _f(s.get("maintMarginPercent")), "niem_yet": s.get("onboardDate"),
                                           "loai": s.get("contractType"), "trang_thai": s.get("status")})
            start = max(int(s.get("onboardDate") or 0), int(time.time() * 1000) - 500 * 24 * H) // H * H
        else:
            start = last                                   # tải lại nến cuối (có thể khi đó chưa đóng)
        n = 0
        while True:
            raw = self.cli.klines(sym, "1h", limit=1500, start_time=start)
            now = time.time() * 1000
            rows = [(int(k[0]), float(k[1]), float(k[2]), float(k[3]), float(k[4]), float(k[7]), float(k[10]))
                    for k in raw if int(k[6]) < now]        # chỉ nến ĐÃ ĐÓNG
            if rows:
                self.store.many("INSERT OR REPLACE INTO nen VALUES (?,?,?,?,?,?,?)", rows)
                n += len(rows)
            if len(raw) < 1500:
                break
            start = int(raw[-1][0]) + H
        return n

    def funding_hours(self):
        """Kỳ funding (giờ) của hợp đồng – làm mới mỗi ngày; lỗi thì dùng lần lấy được gần nhất (không lưu giá trị đoán)."""
        h = self.store.kv_get("ky_funding_gio", 24 * 3600)
        if h:
            return h
        try:
            rows = self.cli.get("/fapi/v1/fundingInfo", weight=0, limiter=self.cli.funding_limiter) or []
            h = next((_f(x.get("fundingIntervalHours")) for x in rows if x.get("symbol") == self.sym), None) or 8.0
            self.store.kv_set("ky_funding_gio", h)                  # fundingInfo chỉ liệt kê cặp có kỳ khác 8 giờ
            return h
        except Exception as e:
            self.errors.append(f"fundingInfo: {e}")
            return self.store.kv_get("ky_funding_gio")             # lần lấy được gần nhất (có thể None)

    def market(self):
        sym = self.cfg["hop_dong"]
        out = {}
        tk = self.cli.get("/fapi/v1/ticker/24hr", {"symbol": sym}, weight=1)
        pr = self.cli.get("/fapi/v1/premiumIndex", {"symbol": sym}, weight=1)
        out["gia"] = _f(tk["lastPrice"])
        out["pct24"] = _f(tk["priceChangePercent"])
        out["cao24"], out["thap24"] = _f(tk["highPrice"]), _f(tk["lowPrice"])
        out["vol24"] = _f(tk["quoteVolume"])
        out["mark"], out["index"] = _f(pr["markPrice"]), _f(pr["indexPrice"])
        out["funding"] = _f(pr["lastFundingRate"])
        out["funding_tiep"] = pr.get("nextFundingTime")
        out["basis_pct"] = A.pct(out["mark"], out["index"])
        refs = {}
        for s in self.cfg.get("tham_chieu") or []:
            t = self._try(f"ticker {s}", self.cli.get, "/fapi/v1/ticker/24hr", {"symbol": s}, 1)
            if t:
                refs[s] = {"gia": _f(t["lastPrice"]), "pct24": _f(t["priceChangePercent"]), "vol24": _f(t["quoteVolume"])}
        out["tham_chieu"] = refs
        return out

    def positioning(self):
        sym = self.cfg["hop_dong"]
        dl = self.cli.data_limiter
        g = lambda path, **p: self.cli.get(path, dict(symbol=sym, **p), weight=0, limiter=dl) or []  # noqa: E731
        out = {}
        oi = self._try("openInterest", self.cli.open_interest, sym)
        out["oi"] = _f(oi["openInterest"]) if oi else None
        hist = self._try("openInterestHist", lambda: g("/futures/data/openInterestHist", period="1h", limit=30), default=[])
        if hist:
            v = [_f(x["sumOpenInterest"]) for x in hist]
            out["oi_usdt"] = _f(hist[-1]["sumOpenInterestValue"])
            out["oi_24h_pct"] = A.pct(out["oi"] or v[-1], v[-25]) if len(v) >= 25 else None
            out["oi_4h_pct"] = A.pct(out["oi"] or v[-1], v[-5]) if len(v) >= 5 else None
        for k, path in (("ls_toan_thi_truong", "/futures/data/globalLongShortAccountRatio"),
                        ("ls_top_vi_the", "/futures/data/topLongShortPositionRatio")):
            r = self._try(k, lambda p=path: g(p, period="1h", limit=1), default=[])
            out[k] = {"ty_le": _f(r[-1]["longShortRatio"]), "long_pct": _f(r[-1]["longAccount"])} if r else None
        tk = self._try("takerlongshortRatio", lambda: g("/futures/data/takerlongshortRatio", period="1h", limit=4), default=[])
        if tk:
            b, s = sum(_f(x["buyVol"]) for x in tk), sum(_f(x["sellVol"]) for x in tk)
            out["taker_4h_mua_pct"] = b / (b + s) * 100 if b + s else None
        fr = self.store.kv_get("funding_7d_v2", 3600)
        if fr is None:
            since = int(time.time() * 1000) - 7 * 24 * H
            fr = self._try("fundingRate", lambda: self.cli.get("/fapi/v1/fundingRate", {"symbol": sym, "startTime": since, "limit": 200},
                                                               weight=0, limiter=self.cli.funding_limiter), default=None)
            if fr is not None:
                fr = [_f(x["fundingRate"]) for x in fr if int(x["fundingTime"]) >= since]   # đúng 7 ngày (kỳ 4h hay 8h đều đúng)
                self.store.kv_set("funding_7d_v2", fr)
        out["funding_tb_7d"] = sum(fr) / len(fr) if fr else None
        d = self._try("depth", self.cli.depth, sym, 1000)                 # weight 20; vàng rất dày lệnh: 100 mức chỉ phủ ~±0,04%
        if d:
            from collector.metrics import depth_stats
            out["so_lenh"] = depth_stats(d["bids"], d["asks"], (0.1, 0.25))
        return out

    # ---------------------------------------------------------------- vĩ mô (FRED + FOMC)
    def fred(self):
        t, v = _SHARED["fred"]
        if v and time.time() - t < self.cfg["vi_mo"]["lam_moi_gio"] * 3600:
            return v
        cached = self.store.kv_get("fred", self.cfg["vi_mo"]["lam_moi_gio"] * 3600)
        if cached:
            _SHARED["fred"] = (time.time(), cached)
            return cached
        if time.time() - _SHARED["fred_loi"] < _RETRY_AFTER_FAIL:      # vừa lỗi: không thử lại ngay
            old = self.store.kv_get("fred") or _SHARED["fred"][1]
            if old:
                return dict(old, _cu=True)
            raise RuntimeError("FRED lỗi gần đây – sẽ thử lại sau 30 phút")
        out = {}
        start = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 400 * 86400))
        try:
            for name, sid in self.cfg["vi_mo"]["chuoi"].items():
                for attempt in range(3):                       # FRED đôi khi từ chối kết nối thoáng qua: thử lại có giãn cách
                    try:
                        r = self.http.get(self.cfg["vi_mo"]["fred_url"], params={"id": sid, "cosd": start}, timeout=60)
                        r.raise_for_status()
                        break
                    except requests.RequestException:
                        if attempt == 2:
                            raise
                        time.sleep(3 * (attempt + 1))
                out[name] = [(d, float(v)) for d, v in list(csv.reader(io.StringIO(r.text)))[1:] if v not in ("", ".")]
        except Exception:
            _SHARED["fred_loi"] = time.time()
            old = self.store.kv_get("fred")                   # lỗi: dùng lại dữ liệu đã lưu (đánh dấu cũ) thay vì bỏ trống
            if old:
                old["_cu"] = True
                return old
            raise
        self.store.kv_set("fred", out)
        _SHARED["fred"] = (time.time(), out)
        return out

    def events(self, now_ms):
        """Lịch tin: FOMC (Fed, làm mới mỗi ngày) + tin nhập tay + NFP ước tính. Lỗi tải trang Fed KHÔNG làm mất
        tin nhập tay / NFP: dùng lịch FOMC đã lưu lần trước (hoặc bỏ FOMC kèm cảnh báo)."""
        t, fomc = _SHARED["fomc"]
        if fomc is None or time.time() - t > 24 * 3600:
            fomc = self.store.kv_get("fomc", 24 * 3600)
            if fomc is not None:
                _SHARED["fomc"] = (time.time(), fomc)
        if fomc is None:
            if time.time() - _SHARED["fomc_loi"] < _RETRY_AFTER_FAIL:
                fomc = self.store.kv_get("fomc") or []
            else:
                try:
                    r = self.http.get(self.cfg["vi_mo"]["fomc_url"], timeout=60)
                    r.raise_for_status()
                    fomc = A.parse_fomc(r.text)
                    if not fomc:
                        raise RuntimeError("không đọc được lịch FOMC (trang của Fed có thể đã đổi cấu trúc)")
                    self.store.kv_set("fomc", fomc)
                    _SHARED["fomc"] = (time.time(), fomc)
                except Exception as e:
                    _SHARED["fomc_loi"] = time.time()
                    self.errors.append(f"lịch FOMC: {type(e).__name__}: {str(e)[:120]} – dùng lịch đã lưu")
                    fomc = self.store.kv_get("fomc") or []
        ev = [tuple(x) for x in fomc]
        ev += A.parse_manual_events(self.cfg["vi_mo"].get("tin_them"))
        if self.cfg["vi_mo"].get("uoc_tinh_nfp", True):
            ev += A.nfp_estimates(now_ms)
        return sorted(ev)

    # ---------------------------------------------------------------- chạy thử trên giấy
    def paper_update(self, c, rules):
        idx = {x["t"]: i for i, x in enumerate(c)}
        for s in self.store.q("SELECT * FROM tin_hieu WHERE trang_thai='MỞ'"):
            i0 = idx.get(s["t"] + H)                       # vào ở giá mở nến kế tiếp
            if i0 is None:                                 # sàn thiếu nến: dùng nến đầu tiên sau tín hiệu (nếu đã có)
                i0 = next((j for j, x in enumerate(c) if x["t"] > s["t"]), None)
                if i0 is None:
                    continue
            d, sl, tp = s["huong"], s["sl"], s["tp"]
            e = c[i0]["o"]                                  # khớp thật ở giá mở nến kế tiếp (như kiểm chứng)
            risk = abs(e - sl)
            done = None
            for i in range(i0, len(c)):
                x = c[i]
                if d > 0:
                    hit = ("CẮT LỖ", min(x["o"], sl)) if x["l"] <= sl else ("CHỐT LỜI", tp) if x["h"] >= tp else None
                else:
                    hit = ("CẮT LỖ", max(x["o"], sl)) if x["h"] >= sl else ("CHỐT LỜI", tp) if x["l"] <= tp else None
                if hit is None and A.must_close(x["t"] + H, rules):
                    hit = ("ĐÓNG TRƯỚC CUỐI TUẦN", x["c"])
                if hit is None and i - i0 + 1 >= rules["giu_toi_da_gio"]:
                    hit = ("HẾT 72 GIỜ", x["c"])
                if hit:
                    done = (x["t"] + H, hit[1], hit[0])
                    break
            if done:
                cost = e * 2 * (self.cfg["rui_ro"]["phi_moi_chieu_pct"] + self.cfg["rui_ro"]["truot_gia_pct"]) / 100
                R = (d * (done[1] - e) - cost) / risk if risk > 0 else 0.0
                self.store.ex("UPDATE tin_hieu SET trang_thai='ĐÃ ĐÓNG', vao=?, rui_ro=?, t_dong=?, gia_dong=?, R=?, ly_do_dong=? "
                              "WHERE id=?", (e, risk, done[0], done[1], R, done[2], s["id"]))

    def journal(self):
        rows = self.store.q("SELECT * FROM tin_hieu ORDER BY t DESC LIMIT 100")
        closed = [r["R"] for r in rows if r["R"] is not None]
        for r in rows:
            r["ke_hoach"] = json.loads(r["ke_hoach"] or "null")
        return {"danh_sach": rows, "so_da_dong": len(closed), "tong_R": sum(closed) if closed else 0.0,
                "tb_R": sum(closed) / len(closed) if closed else None,
                "thang_pct": sum(1 for x in closed if x > 0) / len(closed) * 100 if closed else None}

    # ---------------------------------------------------------------- một lượt phân tích
    def run(self):
        t0 = time.time()
        self.errors = []
        cfg, rules = self.cfg, self.cfg["luat"]
        now = int(time.time() * 1000)
        n_new = self._try("nến 1h", self.sync_candles, default=0)
        c = self.store.candles()
        if len(c) < 300:
            raise RuntimeError(f"Chưa đủ nến 1h ({len(c)}) để phân tích")
        mk = self._try("giá", self.market, default={}) or {}
        pos = self._try("vị thế", self.positioning, default={}) or {}
        fred = self._try("FRED", self.fred, default=None)
        ev = self._try("lịch tin", self.events, now, default=[]) or []
        info = self.store.kv_get("hop_dong") or {}

        B = A.build(c)
        i = len(c) - 1
        x = c[i]
        price = mk.get("gia") or x["c"]
        atr1 = B["atr"][i]
        d1, h4 = A.trend(B, i)
        jd = B["id"][i]
        d_bars = B["d1"]
        atr_d = A.atr(d_bars, 14)[jd] if jd >= 14 else None

        # thiết lập trên nến 1h vừa đóng
        close_t = x["t"] + H
        why_block = A.blocked(close_t, ev, rules)
        why_now = A.blocked(now, ev, rules)
        setups = {}
        new_signals = []
        for k in A.SETUPS:
            sc = cfg["thiet_lap"][k]
            sig = A.SIG[k](B, i, sc.get("diem_toi_thieu", 2)) if k == "huong_nghieng" else A.SIG[k](B, i)
            st = {"ten": sc["ten"], "bat": bool(sc.get("bat", True)), "tin_hieu": sig}
            if k == "xu_huong_hoi":
                st["dieu_kien"] = {"xu_huong_d1": d1, "xu_huong_h4": h4, "ema20_1h": B["e1"][i],
                                   "cach_ema20_pct": A.pct(price, B["e1"][i])}
            elif k == "pha_dinh_day_20n":
                st["dieu_kien"] = {"dinh_20n": B["hi20"][jd] if jd >= 0 else None, "day_20n": B["lo20"][jd] if jd >= 0 else None,
                                   "cach_dinh_pct": A.pct(price, B["hi20"][jd]) if jd >= 0 else None,
                                   "cach_day_pct": A.pct(price, B["lo20"][jd]) if jd >= 0 else None}
            elif k == "huong_nghieng":
                score, parts = A.bias_score(B, i)
                st["dieu_kien"] = {"diem": score, "thanh_phan": parts, "diem_toi_thieu": sc.get("diem_toi_thieu", 2)}
            else:
                k_day = now // A.D
                rng = B["asia"].get(k_day)
                hr = time.gmtime(now / 1000).tm_hour
                broken = any(A._asia_hit(B, j) for j in range(i + 1) if c[j]["t"] // A.D == k_day)
                st["dieu_kien"] = {"bien_tren": rng[0] if rng else None, "bien_duoi": rng[1] if rng else None,
                                   "xu_huong_h4": h4, "trong_khung_gio": 7 <= hr < 16, "da_pha_hom_nay": broken,
                                   "bien_da_xong": hr >= 7}
            if sig and st["bat"]:
                old = self.store.q("SELECT ke_hoach FROM tin_hieu WHERE setup=? AND t=?", (k, x["t"]))
                st["ke_hoach"] = (json.loads(old[0]["ke_hoach"]) if old and old[0]["ke_hoach"] not in (None, "{}") else
                                  A.plan(sig, c[i]["c"], atr1, sc, cfg["rui_ro"], step=_f(info.get("step")) or 0.001,
                                         mmr=(info.get("mmr") or 2.5) / 100))
                if st["ke_hoach"] is None:                 # khối lượng < bước tối thiểu (vốn nhỏ / SL quá rộng)
                    st["bi_chan"] = ["khối lượng tính ra nhỏ hơn bước tối thiểu của sàn với vốn và % rủi ro hiện tại"]
                elif why_block:
                    st["bi_chan"] = why_block
                else:
                    ins = self.store.ex("INSERT OR IGNORE INTO tin_hieu(setup, t, huong, vao, sl, tp, rui_ro, ke_hoach, trang_thai) "
                                        "VALUES (?,?,?,?,?,?,?,?, 'MỞ')",
                                        (k, x["t"], sig, c[i]["c"], st["ke_hoach"]["sl"], st["ke_hoach"]["tp"],
                                         abs(c[i]["c"] - st["ke_hoach"]["sl"]), json.dumps(st["ke_hoach"])))
                    if ins.rowcount and k != "huong_nghieng":     # hướng nghiêng: chỉ ghi nhật ký, không báo (tín hiệu yếu, mỗi ngày)
                        new_signals.append({"setup": k, "ten": sc["ten"], "huong": sig, "ke_hoach": st["ke_hoach"], "t": x["t"]})
            setups[k] = st
        self.paper_update(c, rules)

        # kết luận: LUÔN đưa ra LONG hoặc SHORT + SL/TP.
        #   1) có thiết lập (đã kiểm chứng) kích hoạt ở nến 1h vừa đóng -> theo thiết lập (độ tin cậy: TRUNG BÌNH)
        #   2) không -> theo hướng nghiêng (điểm xu hướng D1/H4 + động lực 20/60 ngày) (độ tin cậy: THẤP)
        risk_cfg, step, mmr = cfg["rui_ro"], _f(info.get("step")) or 0.001, (info.get("mmr") or 2.5) / 100
        score, parts = A.bias_score(B, i)
        bias = 1 if score > 0 else -1 if score < 0 else (h4 or d1 or (1 if price >= B["e1"][i] else -1))
        # thiết lập chỉ được dùng khi KHÔNG bị chặn lúc nến đóng (giống kiểm chứng + nhật ký)
        active = {k: v["tin_hieu"] for k, v in setups.items()
                  if v["bat"] and v["tin_hieu"] and k != "huong_nghieng" and not v.get("bi_chan")}
        dirs = set(active.values())
        bt = (self.backtest_summary(self.sym) or {}).get("thiet_lap") or {}

        def proven(k):          # lãi cả trong mẫu lẫn ngoài mẫu (theo walk-forward) -> độ tin cậy TRUNG BÌNH; còn lại THẤP
            b = bt.get(k) or {}
            rows = b.get("bang") or []
            return len(rows) >= 2 and all((r[1].get("tb_R") or 0) > 0 for r in rows[:2])
        if len(dirs) == 1:
            dd = dirs.pop()
            first = next(k for k in A.SETUPS if k in active)
            plan_v, nguon = setups[first]["ke_hoach"], "THIẾT LẬP"
            tin_cay = "TRUNG BÌNH" if proven(first) else "THẤP"
            note = "Thiết lập kích hoạt ở nến 1h vừa đóng: " + ", ".join(setups[k]["ten"] for k in active)
            if not proven(first):
                note += " · thiết lập này CHƯA lãi ổn định trong kiểm chứng (xem bảng bên dưới)"
            if dd != bias:
                note += " · lưu ý: ngược hướng nghiêng chung"
        else:
            dd = bias
            hc = cfg["thiet_lap"]["huong_nghieng"]
            plan_v = A.plan(dd, price, atr1, hc, risk_cfg, step=step, mmr=mmr)
            nguon, tin_cay = "HƯỚNG NGHIÊNG", "THẤP" if abs(score) >= 2 else "RẤT THẤP"
            note = (f"Chưa có thiết lập nào kích hoạt – kết luận theo hướng nghiêng {score:+d}/5 "
                    f"(D1 {parts['xu_huong_d1']:+d}, H4 {parts['xu_huong_h4']:+d}, động lực 20 ngày {parts['dong_luc_20n']:+d}, 60 ngày {parts['dong_luc_60n']:+d})")
            if len(dirs) > 1:
                note = "Các thiết lập trái chiều nhau – " + note
        verdict = "LONG" if dd > 0 else "SHORT"
        # lệnh chờ giá tốt hơn: hồi về EMA20 (1h) nếu giá đang ở phía thuận lợi và cách đủ xa (> 0,3 ATR)
        e20 = B["e1"][i]
        plan_wait = None
        if (price - e20) * dd > 0.3 * atr1:
            plan_wait = A.plan(dd, e20, atr1, cfg["thiet_lap"]["huong_nghieng"] if nguon == "HƯỚNG NGHIÊNG"
                               else cfg["thiet_lap"][first], risk_cfg, step=step, mmr=mmr)
        ema50_h4 = B["e4s"][B["i4"][i]]
        h4_close = B["h4"][B["i4"][i]]["c"]
        violated = (h4_close - ema50_h4) * dd < 0                      # nến H4 gần nhất đã đóng sai phía
        diem_sai = {"gia": ema50_h4, "da_vi_pham": violated,
                    "mo_ta": f"Hướng {verdict} sai nếu nến 4 giờ đóng {'dưới' if dd > 0 else 'trên'} EMA50 (H4) ≈ {ema50_h4:,.2f}"
                             + (" – nến H4 gần nhất ĐÃ đóng sai phía: hướng này đang yếu" if violated else "")}
        if violated and nguon == "HƯỚNG NGHIÊNG":
            tin_cay = "RẤT THẤP"
        # giá đã đi bao xa so với giá vào của phiếu (tính bằng ATR 1h) – quá 0,5 ATR theo hướng lệnh: không đuổi
        lech = (price - plan_v["vao"]) * dd / atr1 if plan_v and atr1 else 0.0
        if plan_v:
            plan_v = dict(plan_v, lech_atr=round(lech, 2), gia_hien_tai=price)
        stale_candle = now - (x["t"] + H) > 70 * 60_000
        if stale_candle:
            why_now = ["dữ liệu nến 1h bị cũ (lần cập nhật nến cuối quá 70 phút) – không ra quyết định trên dữ liệu cũ"] + list(why_now)
        if why_now:
            vao = "KHÔNG VÀO LÚC NÀY"
            note = "Không mở lệnh mới: " + "; ".join(why_now) + " · " + note
        elif plan_v and ((dd > 0 and price <= plan_v["sl"]) or (dd < 0 and price >= plan_v["sl"])):
            vao = "ĐÃ CHẠM CẮT LỖ – BỎ"
        elif lech > 0.5:
            vao = "ĐÃ CHẠY XA – KHÔNG ĐUỔI LỆNH"
            note += f" · giá đã đi {lech:.1f} ATR theo hướng lệnh kể từ tín hiệu: chờ hồi (phương án 2) hoặc bỏ qua"
        elif nguon == "THIẾT LẬP":
            vao = "CÓ THỂ VÀO"
        elif abs(score) < 2:
            vao = "KHÔNG NÊN VÀO – XU HƯỚNG KHÔNG RÕ"
        else:
            vao = "CHỈ THAM KHẢO"

        # vĩ mô
        macro = None
        if fred:
            gd = {}
            for y in c:
                gd[time.strftime("%Y-%m-%d", time.gmtime(y["t"] / 1000))] = y["c"]
            ry, usd = fred.get("lai_suat_thuc_10y") or [], fred.get("usd_rong") or []
            reg = A.macro_regime(sorted(gd.items()), ry, usd)
            stale = bool(fred.pop("_cu", False))
            macro = {k: {"gia_tri": v[-1][1] if v else None, "ngay": v[-1][0] if v else None,
                         "doi_5p": A.series_change(v, 5), "doi_20p": A.series_change(v, 20)} for k, v in fred.items()}
            if usd:
                macro["usd_rong"]["doi_5p_pct"] = A.pct(usd[-1][1], usd[-6][1]) if len(usd) > 5 else None
                macro["usd_rong"]["doi_20p_pct"] = A.pct(usd[-1][1], usd[-21][1]) if len(usd) > 20 else None
            macro["tuong_quan_60p"] = reg
            macro["du_lieu_cu"] = stale
        upcoming = [{"t": t, "ten": n} for t, n in ev if t >= now - 3 * H][:8]
        ref = mk.get("tham_chieu") or {}
        gold_silver = price / ref["XAGUSDT"]["gia"] if self.sym == "XAUUSDT" and ref.get("XAGUSDT", {}).get("gia") else None
        ses = A.session(now, weekend=self.cfg.get("loai", "vang") == "vang")
        cl24 = [y["c"] for y in c[-24 * 30:]]
        out = {
            "time": now, "hop_dong": cfg["hop_dong"], "ten": cfg.get("ten", "Vàng"), "loai": cfg.get("loai", "vang"),
            "ky_funding_gio": self.funding_hours(), "thong_tin_hop_dong": info, "gia": price, "thi_truong": mk,
            "ket_luan": verdict, "ghi_chu": note, "ke_hoach": plan_v, "ke_hoach_cho": plan_wait, "nguon_ket_luan": nguon,
            "do_tin_cay": tin_cay, "trang_thai_vao": vao, "diem_sai": diem_sai, "diem_huong": score, "thanh_phan_huong": parts, "chan": why_now, "chan_nen_vua_dong": why_block,
            "xu_huong": {"d1": d1, "h4": h4, "ema50_d1": B["edf"][jd] if jd >= 0 else None, "ema200_d1": B["eds"][jd] if jd >= 0 else None,
                         "ema20_h4": B["e4f"][B["i4"][i]], "ema50_h4": B["e4s"][B["i4"][i]], "ema20_1h": B["e1"][i],
                         "dong_luc_20n_pct": A.pct(price, d_bars[jd - 20]["c"]) if jd >= 20 else None,
                         "dong_luc_60n_pct": A.pct(price, d_bars[jd - 60]["c"]) if jd >= 60 else None},
            "bien_dong": {"atr_1h": atr1, "atr_1h_pct": atr1 / price * 100, "atr_d1": atr_d,
                          "atr_d1_pct": atr_d / price * 100 if atr_d else None,
                          "cao_30n": max(cl24) if cl24 else None, "thap_30n": min(cl24) if cl24 else None},
            "thiet_lap": setups, "tin_hieu_moi": new_signals, "phien": {"ma": ses[0], "ten": ses[1]},
            "dong_cuoi_tuan_luc": A.next_weekend_close(now, rules), "su_kien": upcoming, "vi_mo": macro, "vi_the": pos,
            "ty_le_vang_bac": gold_silver,
            "nen": [[y["t"], y["o"], y["h"], y["l"], y["c"]] for y in c[-24 * 20:]],
            "ema_1h": [round(v, 3) for v in B["e1"][-24 * 20:]],
            "nhat_ky": self.journal(), "kiem_chung": self.backtest_summary(self.sym),
            "trang_thai": {"giay": round(time.time() - t0, 1), "nen_moi": n_new, "so_nen": len(c), "loi": list(self.errors),
                           "nguon": self.cli.base_url},
        }
        tmp = os.path.join(self.dir, f"moi_nhat_{self.sym}.json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, default=str)
        os.replace(tmp, os.path.join(self.dir, f"moi_nhat_{self.sym}.json"))
        self.last = out
        log.info("%s: %s – %s (%.1fs, %d lỗi)", self.sym, verdict, note, time.time() - t0, len(self.errors))
        return out

    @staticmethod
    def backtest_summary(sym="XAUUSDT"):
        try:
            with open(os.path.join(HERE, "ket_qua_kiem_chung.json"), encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            return None
        if "tai_san" in d:
            return d["tai_san"].get(sym)
        return d if sym == "XAUUSDT" else None


def load_expert_stats():
    try:
        with open(os.path.join(HERE, "ket_qua_chuyen_gia.json"), encoding="utf-8") as f:
            return json.load(f).get("tai_san") or {}
    except (OSError, ValueError):
        return {}


def _closed(raw, now_ms):
    return [{"t": int(k[0]), "o": float(k[1]), "h": float(k[2]), "l": float(k[3]), "c": float(k[4])}
            for k in raw or [] if int(k[6]) < now_ms]


def expert_for(eng, out):
    """Nhận định chuyên gia cho tài sản của engine (nến 1h / 4h / ngày lấy trực tiếp từ Binance – giống bản điện thoại)."""
    from . import chuyen_gia as CG
    now = int(time.time() * 1000)
    k1h = _closed(eng.cli.klines(eng.sym, "1h", limit=500), now)
    k4h = _closed(eng.cli.klines(eng.sym, "4h", limit=500), now)
    k1d = _closed(eng.cli.klines(eng.sym, "1d", limit=1000), now)
    info = eng.store.kv_get("hop_dong") or {}
    ev = [tuple(x) for x in eng.events(now)]
    r = CG.analyze(eng.sym, k1h, k4h, k1d, out.get("gia") or k1h[-1]["c"], now, ev, eng.cfg["luat"], eng.cfg["rui_ro"],
                   step=_f(info.get("step")) or 0.001, mmr=(info.get("mmr") or 2.5) / 100, name=eng.cfg.get("ten"))
    rows = load_expert_stats().get(eng.sym) or []
    r["kiem_chung"] = rows
    r["do_tin_cay"] = CG.confidence(rows)
    r["boi_canh"] = {"ls_long_pct": ((out.get("vi_the") or {}).get("ls_toan_thi_truong") or {}).get("long_pct"),
                     "funding": (out.get("thi_truong") or {}).get("funding"), "pct24": (out.get("thi_truong") or {}).get("pct24")}
    return r


def notify_row(sig, symbol="XAUUSDT", name="Vàng"):
    """Dòng giả lập cho signals.message/notify (dùng chung kênh báo của app)."""
    p = sig["ke_hoach"]
    return {"symbol": symbol, "score": 0, "ket_luan": f"{name.upper()} – {sig['ten']}", "huong": None,
            "duong_dan": f"/vang?s={symbol}",
            "plan": {"entry_lo": p["vao"], "entry_hi": p["vao"], "entry": p["vao"], "sl": p["sl"], "sl_pct": p["rui_ro_pct_gia"],
                     "tp1": p["tp"], "tp2": p["tp"], "rr1": p["rr"], "rr2": p["rr"]}, "price": p["vao"]}
