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
    import yaml
    with open(path or os.path.join(HERE, "config.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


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
    def __init__(self, cfg=None, db_path=None, client=None):
        self.cfg = cfg or load_config()
        d = os.path.join(BASE, self.cfg["luu_tru"]["thu_muc"])
        os.makedirs(d, exist_ok=True)
        self.dir = d
        self.store = Store(db_path or os.path.join(BASE, self.cfg["luu_tru"]["db"]))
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
            start = int(s.get("onboardDate") or (time.time() * 1000 - 400 * 24 * H)) // H * H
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
        fr = self.store.kv_get("funding_7d", 4 * 3600)
        if fr is None:
            fr = self._try("fundingRate", lambda: self.cli.get("/fapi/v1/fundingRate", {"symbol": sym, "limit": 42}, weight=0,
                                                               limiter=self.cli.funding_limiter), default=None)
            if fr is not None:
                fr = [_f(x["fundingRate"]) for x in fr]
                self.store.kv_set("funding_7d", fr)
        out["funding_tb_7d"] = sum(fr) / len(fr) if fr else None
        d = self._try("depth", self.cli.depth, sym, 1000)                 # weight 20; vàng rất dày lệnh: 100 mức chỉ phủ ~±0,04%
        if d:
            from collector.metrics import depth_stats
            out["so_lenh"] = depth_stats(d["bids"], d["asks"], (0.1, 0.25))
        return out

    # ---------------------------------------------------------------- vĩ mô (FRED + FOMC)
    def fred(self):
        cached = self.store.kv_get("fred", self.cfg["vi_mo"]["lam_moi_gio"] * 3600)
        if cached:
            return cached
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
            old = self.store.kv_get("fred")                   # lỗi: dùng lại dữ liệu đã lưu (đánh dấu cũ) thay vì bỏ trống
            if old:
                old["_cu"] = True
                return old
            raise
        self.store.kv_set("fred", out)
        return out

    def events(self, now_ms):
        fomc = self.store.kv_get("fomc", 24 * 3600)
        if fomc is None:
            r = self.http.get(self.cfg["vi_mo"]["fomc_url"], timeout=60)
            r.raise_for_status()
            fomc = A.parse_fomc(r.text)
            if not fomc:
                raise RuntimeError("không đọc được lịch FOMC (trang của Fed có thể đã đổi cấu trúc)")
            self.store.kv_set("fomc", fomc)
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
            if i0 is None:
                continue
            d, e, sl, tp = s["huong"], s["vao"], s["sl"], s["tp"]
            done = None
            for i in range(i0, len(c)):
                x = c[i]
                if d > 0:
                    hit = ("CẮT LỖ", sl) if x["l"] <= sl else ("CHỐT LỜI", tp) if x["h"] >= tp else None
                else:
                    hit = ("CẮT LỖ", sl) if x["h"] >= sl else ("CHỐT LỜI", tp) if x["l"] <= tp else None
                if hit is None and A.must_close(x["t"], rules):
                    hit = ("ĐÓNG TRƯỚC CUỐI TUẦN", x["c"])
                if hit is None and i - i0 + 1 >= rules["giu_toi_da_gio"]:
                    hit = ("HẾT 72 GIỜ", x["c"])
                if hit:
                    done = (x["t"] + H, hit[1], hit[0])
                    break
            if done:
                cost = e * 2 * (self.cfg["rui_ro"]["phi_moi_chieu_pct"] + self.cfg["rui_ro"]["truot_gia_pct"]) / 100
                R = (d * (done[1] - e) - cost) / s["rui_ro"]
                self.store.ex("UPDATE tin_hieu SET trang_thai='ĐÃ ĐÓNG', t_dong=?, gia_dong=?, R=?, ly_do_dong=? WHERE id=?",
                              (done[0], done[1], R, done[2], s["id"]))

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
            sig = A.SIG[k](B, i)
            st = {"ten": sc["ten"], "bat": bool(sc.get("bat", True)), "tin_hieu": sig}
            if k == "xu_huong_hoi":
                st["dieu_kien"] = {"xu_huong_d1": d1, "xu_huong_h4": h4, "ema20_1h": B["e1"][i],
                                   "cach_ema20_pct": A.pct(price, B["e1"][i])}
            elif k == "pha_dinh_day_20n":
                st["dieu_kien"] = {"dinh_20n": B["hi20"][jd] if jd >= 0 else None, "day_20n": B["lo20"][jd] if jd >= 0 else None,
                                   "cach_dinh_pct": A.pct(price, B["hi20"][jd]) if jd >= 0 else None,
                                   "cach_day_pct": A.pct(price, B["lo20"][jd]) if jd >= 0 else None}
            else:
                k_day = now // A.D
                rng = B["asia"].get(k_day)
                hr = time.gmtime(now / 1000).tm_hour
                broken = any(A._asia_hit(B, j) for j in range(i + 1) if c[j]["t"] // A.D == k_day)
                st["dieu_kien"] = {"bien_tren": rng[0] if rng else None, "bien_duoi": rng[1] if rng else None,
                                   "xu_huong_h4": h4, "trong_khung_gio": 7 <= hr < 16, "da_pha_hom_nay": broken,
                                   "bien_da_xong": hr >= 7}
            if sig and st["bat"]:
                st["ke_hoach"] = A.plan(sig, price, atr1, sc, cfg["rui_ro"], step=_f(info.get("step")) or 0.001, mmr=(info.get("mmr") or 2.5) / 100)
                if not why_block:
                    ins = self.store.ex("INSERT OR IGNORE INTO tin_hieu(setup, t, huong, vao, sl, tp, rui_ro, ke_hoach, trang_thai) "
                                        "VALUES (?,?,?,?,?,?,?,?, 'MỞ')",
                                        (k, x["t"], sig, c[i]["c"], st["ke_hoach"]["sl"], st["ke_hoach"]["tp"],
                                         sc["sl_atr"] * atr1, json.dumps(st["ke_hoach"])))
                    if ins.rowcount:
                        new_signals.append({"setup": k, "ten": sc["ten"], "huong": sig, "ke_hoach": st["ke_hoach"], "t": x["t"]})
            setups[k] = st
        self.paper_update(c, rules)

        # kết luận
        active = {k: v["tin_hieu"] for k, v in setups.items() if v["bat"] and v["tin_hieu"]}
        dirs = set(active.values())
        if why_now:
            verdict, plan_v = "ĐỨNG NGOÀI", None
            note = "Không mở lệnh mới: " + "; ".join(why_now)
        elif len(dirs) == 1:
            dd = dirs.pop()
            verdict = "LONG" if dd > 0 else "SHORT"
            first = next(k for k in A.SETUPS if k in active)
            plan_v = setups[first]["ke_hoach"]
            note = f"{len(active)} thiết lập kích hoạt ở nến 1h vừa đóng: " + ", ".join(setups[k]["ten"] for k in active)
            if (dd > 0 and d1 < 0) or (dd < 0 and d1 > 0):
                note += " · lưu ý: ngược xu hướng D1"
        elif len(dirs) > 1:
            verdict, plan_v, note = "ĐỨNG NGOÀI", None, "Các thiết lập cho tín hiệu trái chiều"
        else:
            verdict, plan_v = "CHỜ THIẾT LẬP", None
            note = "Chưa có thiết lập nào kích hoạt ở nến 1h vừa đóng – xem các mức kích hoạt bên dưới"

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
        gold_silver = price / ref["XAGUSDT"]["gia"] if ref.get("XAGUSDT", {}).get("gia") else None
        ses = A.session(now)
        cl24 = [y["c"] for y in c[-24 * 30:]]
        out = {
            "time": now, "hop_dong": cfg["hop_dong"], "thong_tin_hop_dong": info, "gia": price, "thi_truong": mk,
            "ket_luan": verdict, "ghi_chu": note, "ke_hoach": plan_v, "chan": why_now, "chan_nen_vua_dong": why_block,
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
            "nhat_ky": self.journal(), "kiem_chung": self.backtest_summary(),
            "trang_thai": {"giay": round(time.time() - t0, 1), "nen_moi": n_new, "so_nen": len(c), "loi": list(self.errors),
                           "nguon": self.cli.base_url},
        }
        tmp = os.path.join(self.dir, "moi_nhat.json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, default=str)
        os.replace(tmp, os.path.join(self.dir, "moi_nhat.json"))
        self.last = out
        log.info("Vàng: %s – %s (%.1fs, %d lỗi)", verdict, note, time.time() - t0, len(self.errors))
        return out

    @staticmethod
    def backtest_summary():
        try:
            with open(os.path.join(HERE, "ket_qua_kiem_chung.json"), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None


def notify_row(sig, port_path="/vang"):
    """Dòng giả lập cho signals.message/notify (dùng chung kênh báo của app)."""
    p = sig["ke_hoach"]
    return {"symbol": "XAUUSDT", "score": 0, "ket_luan": f"VÀNG – {sig['ten']}", "huong": None, "duong_dan": port_path,
            "plan": {"entry_lo": p["vao"], "entry_hi": p["vao"], "entry": p["vao"], "sl": p["sl"], "sl_pct": p["rui_ro_pct_gia"],
                     "tp1": p["tp"], "tp2": p["tp"], "rr1": p["rr"], "rr2": p["rr"]}, "price": p["vao"]}
