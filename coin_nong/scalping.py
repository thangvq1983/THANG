# -*- coding: utf-8 -*-
"""
Bộ công cụ SCALPING cho người tự giao dịch (mọi coin futures USDT-M, mặc định EVAAUSDT).

KHÔNG phải máy báo tín hiệu: kiểm chứng trên 620.000 nến 1 phút của EVAA (coin_nong/nghien_cuu_scalping)
cho thấy không kiểu scalping kinh điển nào có lãi sau phí ở cả hai giai đoạn. Vì vậy công cụ chỉ đưa ra:
  • số liệu thời gian thực: giá, chênh lệch mua–bán, sổ lệnh, dòng lệnh chủ động, CVD, VWAP, EMA, RSI, ATR, funding;
  • bảng kiểm tra "có nên scalp lúc này không" (phí so với biến động, thanh khoản, giờ funding, coin đang bơm/sập…);
  • bối cảnh ngắn hạn (mô tả, không phải lệnh) và các mức giá quan trọng;
  • dữ liệu cho máy tính lệnh (bước giá, bước khối lượng, giá trị lệnh tối thiểu) – phần tính nằm ở giao diện.

`tinh(raw, cfg)` là hàm thuần (không gọi mạng) – bản Android (Scalping.java) phải cho kết quả giống hệt.
`Scalper` lấy dữ liệu công khai của Binance có bộ đệm để không vượt giới hạn weight.
"""
import threading
import time

PHUT = 60_000
SPREAD_OK = 0.05        # % – chênh lệch mua–bán tối đa
SPREAD_NANG = 0.15      # % – quá mức này: cấm scalp
PHI_X_ATR = 3.0         # biến động 1 phút phải ≥ 3 lần phí khứ hồi
SO_LENH_MIN = 20_000    # USDT mỗi bên trong ±0,5% giá
FUNDING_PHUT = 5        # tránh 5 phút trước giờ funding
VOL_TI_LE = 0.5         # volume 5 phút ≥ 50% trung bình 1 giờ
GIAT_5P = 3.0           # % – giá chạy quá 3% trong 5 phút = giật bất thường
BOM_SAP_7N = 50.0       # % – giá đổi quá 50% trong 7 ngày = đang bơm/sập
TU_DINH = -70.0         # % – đã rơi quá 70% từ đỉnh 30 ngày


def _ema(v, n):
    a = 2 / (n + 1)
    out, e = [], v[0]
    for x in v:
        e = e + a * (x - e)
        out.append(e)
    return out


def _mean(v):
    return sum(v) / len(v) if v else 0.0


def _std(v):
    if not v:
        return 0.0
    m = _mean(v)
    return (sum((x - m) ** 2 for x in v) / len(v)) ** 0.5


def _dau(x):
    return 1 if x > 0 else -1 if x < 0 else 0


def nen(raw):
    """Nến API -> dict (t, o, h, l, c, qv, tb = khối lượng USDT phía MUA chủ động)."""
    return [{"t": int(x[0]), "o": float(x[1]), "h": float(x[2]), "l": float(x[3]), "c": float(x[4]),
             "qv": float(x[7]), "tb": float(x[10])} for x in raw or []]


def _so_lenh(depth, mid):
    bids = [(float(p), float(q)) for p, q in depth.get("bids") or []]
    asks = [(float(p), float(q)) for p, q in depth.get("asks") or []]

    def bac(rows):
        out, cum = [], 0.0
        for p, q in rows[:12]:
            u = p * q
            cum += u
            out.append([p, u, cum])
        return out

    def trong(rows, pct, ben):
        lo, hi = mid * (1 - pct / 100), mid * (1 + pct / 100)
        return sum(p * q for p, q in rows if (lo <= p if ben < 0 else p <= hi))

    m05, b05 = trong(bids, 0.5, -1), trong(asks, 0.5, 1)
    m1, b1 = trong(bids, 1.0, -1), trong(asks, 1.0, 1)
    tuong = []
    for ben, rows in (("mua", bids), ("ban", asks)):
        gan = [(p, p * q) for p, q in rows if abs(p / mid - 1) <= 0.02]
        if len(gan) < 5:
            continue
        us = sorted(u for _, u in gan)
        tv = us[len(us) // 2]
        lon = sorted([g for g in gan if g[1] >= 3 * tv], key=lambda g: -g[1])[:3]
        tuong += [{"ben": ben, "gia": p, "usdt": u, "cach_pct": (p / mid - 1) * 100} for p, u in lon]
    return {"bids": bac(bids), "asks": bac(asks), "sau05": {"mua": m05, "ban": b05}, "sau1": {"mua": m1, "ban": b1},
            "mat_can05": (m05 - b05) / (m05 + b05) if m05 + b05 > 0 else 0.0, "tuong": tuong}


def _dong_lenh(trades):
    """aggTrades: m = True nghĩa là người MUA là bên chờ (maker) → lệnh BÁN chủ động."""
    tr = [(int(x["T"]), float(x["p"]), float(x["q"]), bool(x["m"])) for x in trades or []]
    if not tr:
        return {"so_gd": 0, "mua60": 0.0, "ban60": 0.0, "lenh_lon": [], "gd_moi_phut": 0.0, "phut_bao_phu": 0.0}
    tmax = max(t for t, _, _, _ in tr)
    tmin = min(t for t, _, _, _ in tr)

    def tong(gi, ban):
        return sum(p * q for t, p, q, m in tr if tmax - t <= gi * 1000 and m == ban)
    lon = sorted(tr, key=lambda x: -(x[1] * x[2]))[:8]
    return {"so_gd": len(tr), "mua60": tong(60, False), "ban60": tong(60, True),
            "lenh_lon": [{"t": t, "ben": "ban" if m else "mua", "gia": p, "usdt": p * q} for t, p, q, m in sorted(lon, key=lambda x: -x[0])],
            "gd_moi_phut": len(tr) / max(1.0, (tmax - tmin) / PHUT), "phut_bao_phu": (tmax - tmin) / PHUT}


def tinh(raw, cfg):
    """raw: {sym, now, k1m (nến API 1m, ~240), k1d (nến API 1 ngày, ~31), depth, trades, prem, loc}
    cfg: {phi_taker, phi_maker (%), von, rui_ro_pct}"""
    k = nen(raw.get("k1m"))
    if len(k) < 61:
        return {"sym": raw.get("sym"), "loi": "Chưa đủ dữ liệu nến 1 phút (cần ít nhất 61 nến)."}
    c = [x["c"] for x in k]
    gia = c[-1]
    depth = raw.get("depth") or {}
    bid = float(depth["bids"][0][0]) if depth.get("bids") else gia
    ask = float(depth["asks"][0][0]) if depth.get("asks") else gia
    mid = (bid + ask) / 2
    spread = (ask - bid) / mid * 100 if mid > 0 else 0.0
    sl = _so_lenh(depth, mid) if depth.get("bids") and depth.get("asks") else None

    # ---- biến động
    tr = [k[0]["h"] - k[0]["l"]] + [max(b["h"] - b["l"], abs(b["h"] - a["c"]), abs(b["l"] - a["c"])) for a, b in zip(k, k[1:])]
    atr1 = _ema(tr, 27)[-1] / gia * 100
    n5 = len(k) // 5
    k5 = [k[len(k) - 5 * (n5 - i):len(k) - 5 * (n5 - i - 1)] for i in range(n5)]
    k5 = [{"h": max(x["h"] for x in g), "l": min(x["l"] for x in g), "c": g[-1]["c"]} for g in k5]
    tr5 = [k5[0]["h"] - k5[0]["l"]] + [max(b["h"] - b["l"], abs(b["h"] - a["c"]), abs(b["l"] - a["c"])) for a, b in zip(k5, k5[1:])]
    atr5 = _ema(tr5, 27)[-1] / gia * 100
    bd15 = (max(x["h"] for x in k[-15:]) - min(x["l"] for x in k[-15:])) / gia * 100
    doi5 = (gia / c[-6] - 1) * 100

    # ---- chỉ báo
    e9, e21 = _ema(c, 9), _ema(c, 21)
    tp = [(x["h"] + x["l"] + x["c"]) / 3 for x in k]
    vwap_s, sd_s = [], []
    for i in range(len(k)):
        a = max(0, i - 59)
        v = sum(x["qv"] for x in k[a:i + 1])
        vwap_s.append(sum(tp[j] * k[j]["qv"] for j in range(a, i + 1)) / v if v > 0 else c[i])
        sd_s.append(_std(c[a:i + 1]))
    vwap, sd = vwap_s[-1], sd_s[-1]
    d = [0.0] + [b - a for a, b in zip(c, c[1:])]
    ru, rd = _ema([max(x, 0.0) for x in d], 13)[-1], _ema([max(-x, 0.0) for x in d], 13)[-1]
    rsi = 100.0 if rd <= 0 else 100 - 100 / (1 + ru / rd)
    vol5 = sum(x["qv"] for x in k[-5:])
    tb5 = sum(x["qv"] for x in k[-60:]) / 12
    delta = [2 * x["tb"] - x["qv"] for x in k]
    cvd, s = [], 0.0
    for x, dl in zip(k[-60:], delta[-60:]):
        s += dl
        cvd.append([x["t"], s])

    # ---- phí
    ft, fm = float(cfg.get("phi_taker", 0.05)), float(cfg.get("phi_maker", 0.02))
    phi_t = 2 * ft + spread
    phi_l = fm + ft + spread / 2

    # ---- funding
    prem = raw.get("prem") or {}
    nft = int(prem.get("nextFundingTime") or 0)
    now = int(raw.get("now") or k[-1]["t"])
    phut_fund = (nft - now) / PHUT if nft else None

    # ---- lịch sử ngày
    kd = nen(raw.get("k1d"))
    ls = None
    if len(kd) >= 2:
        dinh, day = max(x["h"] for x in kd), min(x["l"] for x in kd)
        c7 = kd[-8]["c"] if len(kd) >= 8 else kd[0]["o"]
        ls = {"so_ngay": len(kd), "dinh": dinh, "day": day, "tu_dinh_pct": (gia / dinh - 1) * 100,
              "doi7_pct": (gia / c7 - 1) * 100, "kl_hom_qua": kd[-2]["qv"],
              "bien_do_ngay_tb": _mean([(x["h"] - x["l"]) / x["o"] * 100 for x in kd[-8:-1]]) if len(kd) >= 3 else None}

    # ---- bảng kiểm tra
    kt = []

    def them(ten, ok, ct, nang=False):
        kt.append({"ten": ten, "ok": bool(ok), "chi_tiet": ct, "nang": bool(nang and not ok)})
    them("Chênh lệch giá mua–bán nhỏ", spread <= SPREAD_OK,
         f"spread {spread:.3f}% (cần ≤ {SPREAD_OK}%)", spread > SPREAD_NANG)
    them("Biến động đủ lớn so với phí", atr1 >= PHI_X_ATR * phi_t,
         f"biến động 1 phút {atr1:.3f}% · phí khứ hồi lệnh thị trường {phi_t:.3f}% → phí ăn {phi_t / atr1 * 100 if atr1 > 0 else 999:.0f}% "
         f"biến động (cần ≤ {100 / PHI_X_ATR:.0f}%)", atr1 < 1.5 * phi_t)
    if sl:
        mn = min(sl["sau05"]["mua"], sl["sau05"]["ban"])
        them("Sổ lệnh đủ dày", mn >= SO_LENH_MIN, f"trong ±0,5% giá: mua {sl['sau05']['mua']:,.0f} · bán {sl['sau05']['ban']:,.0f} USDT "
             f"(cần mỗi bên ≥ {SO_LENH_MIN:,} USDT)", mn < SO_LENH_MIN / 4)
    else:
        them("Sổ lệnh đủ dày", False, "Không lấy được sổ lệnh", True)
    if phut_fund is not None:
        them("Không sát giờ funding", phut_fund > FUNDING_PHUT, f"còn {phut_fund:.0f} phút tới funding "
             f"({float(prem.get('lastFundingRate') or 0) * 100:+.4f}%) – giá hay giật quanh giờ này")
    them("Volume 5 phút không cạn", vol5 >= VOL_TI_LE * tb5, f"5 phút qua {vol5:,.0f} USDT = {vol5 / tb5 * 100 if tb5 > 0 else 0:.0f}% "
         f"mức trung bình 1 giờ (cần ≥ {VOL_TI_LE * 100:.0f}%)")
    them("Không có cú giật bất thường", abs(doi5) <= GIAT_5P, f"5 phút qua giá đổi {doi5:+.2f}% (ngưỡng ±{GIAT_5P}%)")
    if ls:
        ok = abs(ls["doi7_pct"]) < BOM_SAP_7N and ls["tu_dinh_pct"] > TU_DINH
        them("Coin không trong đợt bơm/sập", ok, f"7 ngày: {ls['doi7_pct']:+.0f}% · cách đỉnh {ls['so_ngay']} ngày: {ls['tu_dinh_pct']:+.0f}% "
             "– giai đoạn này hay có giật giá, thanh lý dây chuyền, sổ lệnh mỏng đột ngột", True)
    hong = [x for x in kt if not x["ok"]]
    if any(x["nang"] for x in kt) or len(hong) >= 2:
        muc, nhan = "khong", "KHÔNG NÊN SCALP LÚC NÀY"
    elif hong:
        muc, nhan = "can_than", "CẨN THẬN – có 1 điều kiện chưa đạt"
    else:
        muc, nhan = "duoc", "ĐỦ ĐIỀU KIỆN ĐỂ SCALP (không phải tín hiệu thắng)"

    # ---- dòng lệnh: 60 giây gần nhất + lệnh lớn từ danh sách giao dịch; 5/15/60 phút từ nến (khối lượng mua chủ động)
    dl = _dong_lenh(raw.get("trades"))
    for n in (5, 15, 60):
        dl[f"mua{n}p"] = sum(x["tb"] for x in k[-n:])
        dl[f"ban{n}p"] = sum(x["qv"] - x["tb"] for x in k[-n:])

    # ---- bối cảnh (mô tả)
    d15 = sum(delta[-15:])
    mc = sl["mat_can05"] if sl else 0.0
    yt = [("EMA9 trên EMA21" if e9[-1] > e21[-1] else "EMA9 dưới EMA21", _dau(e9[-1] - e21[-1])),
          ("giá trên VWAP 1 giờ" if gia > vwap else "giá dưới VWAP 1 giờ", _dau(gia - vwap)),
          ("15 phút qua MUA chủ động nhiều hơn" if d15 > 0 else "15 phút qua BÁN chủ động nhiều hơn", _dau(d15)),
          ("sổ lệnh nghiêng phía mua" if mc > 0.2 else "sổ lệnh nghiêng phía bán" if mc < -0.2 else "sổ lệnh cân bằng",
           1 if mc > 0.2 else -1 if mc < -0.2 else 0)]
    diem = sum(v for _, v in yt)
    z = (gia - vwap) / sd if sd > 0 else 0.0
    bc = {"diem": diem, "yeu_to": [t for t, _ in yt], "z_vwap": z, "rsi": rsi,
          "nghieng": "LONG" if diem >= 3 else "SHORT" if diem <= -3 else "LƯỠNG LỰ",
          "keo_cang": "giá đã xa VWAP hơn 2σ – dễ giật ngược" if abs(z) > 2 else None}

    muc_gia = [{"ten": "VWAP 1h", "gia": vwap}, {"ten": "VWAP +2σ", "gia": vwap + 2 * sd}, {"ten": "VWAP −2σ", "gia": vwap - 2 * sd},
               {"ten": "Đỉnh 60 phút", "gia": max(x["h"] for x in k[-60:])}, {"ten": "Đáy 60 phút", "gia": min(x["l"] for x in k[-60:])}]
    if sl:
        muc_gia += [{"ten": ("Tường mua " if w["ben"] == "mua" else "Tường bán ") + f"{w['usdt'] / 1000:,.0f}k", "gia": w["gia"]} for w in sl["tuong"]]

    return {"sym": raw.get("sym"), "time": now, "gia": gia, "bid": bid, "ask": ask, "mid": mid, "spread_pct": spread,
            "mark": float(prem.get("markPrice") or gia), "so_lenh": sl, "dong_lenh": dl,
            "bien_dong": {"atr1m_pct": atr1, "atr5m_pct": atr5, "bien_do15_pct": bd15, "doi5_pct": doi5},
            "phi": {"taker": ft, "maker": fm, "taker_khu_hoi_pct": phi_t, "limit_khu_hoi_pct": phi_l,
                    "phi_tren_bien_dong_pct": phi_t / atr1 * 100 if atr1 > 0 else None},
            "chi_bao": {"ema9": e9[-1], "ema21": e21[-1], "vwap": vwap, "sd": sd, "rsi7": rsi, "vol5": vol5, "tb5": tb5,
                        "delta15": d15, "delta60": sum(delta[-60:])},
            "funding": {"rate_pct": float(prem.get("lastFundingRate") or 0) * 100, "next_ms": nft, "phut_con": phut_fund},
            "lich_su": ls, "kiem_tra": kt, "muc": muc, "nhan": nhan, "boi_canh": bc, "muc_gia": muc_gia,
            "nen": [[x["t"], x["o"], x["h"], x["l"], x["c"], x["qv"]] for x in k],
            "duong": {"vwap": vwap_s, "ema9": e9, "ema21": e21}, "cvd": cvd,
            "loc": raw.get("loc"), "von": cfg.get("von"), "rui_ro_pct": cfg.get("rui_ro_pct")}


def bo_loc(info):
    """exchangeInfo -> {sym: {tick, step, min_qty, min_notional}} cho hợp đồng vĩnh cửu USDT đang giao dịch."""
    out = {}
    for s in info.get("symbols") or []:
        if s.get("contractType") != "PERPETUAL" or s.get("status") != "TRADING" or s.get("quoteAsset") != "USDT":
            continue
        f = {x.get("filterType"): x for x in s.get("filters") or []}
        out[s["symbol"]] = {"tick": float((f.get("PRICE_FILTER") or {}).get("tickSize") or 0),
                            "step": float((f.get("LOT_SIZE") or {}).get("stepSize") or 0),
                            "min_qty": float((f.get("LOT_SIZE") or {}).get("minQty") or 0),
                            "min_notional": float((f.get("MIN_NOTIONAL") or {}).get("notional") or 5)}
    return out


class Scalper:
    """Lấy dữ liệu công khai cho màn hình Scalping, có bộ đệm theo từng loại để giữ weight thấp
    (trung bình ~200 weight/phút khi mở màn hình, giới hạn Binance là 2400)."""
    HAN = {"depth": 2, "trades": 8, "k1m": 5, "k1d": 600, "prem": 30, "loc": 3600}

    def __init__(self, cli):
        self.cli = cli
        self.lock = threading.Lock()
        self.cache = {}

    def _lay(self, key, fn, han):
        hit = self.cache.get(key)
        if hit and time.time() - hit[0] < han:
            return hit[1]
        try:
            v = fn()
        except Exception:
            if hit:
                return hit[1]
            raise
        self.cache[key] = (time.time(), v)
        return v

    def raw(self, sym):
        with self.lock:
            loc = self._lay("loc", lambda: bo_loc(self.cli.exchange_info()), self.HAN["loc"])
            if sym not in loc:
                raise ValueError(f"{sym} không có hợp đồng vĩnh cửu USDT đang giao dịch trên Binance")
            if len(self.cache) > 60:
                self.cache = {"loc": self.cache["loc"]}
            return {"sym": sym, "now": int(time.time() * 1000), "loc": loc[sym],
                    "k1m": self._lay(("k1m", sym), lambda: self.cli.klines(sym, "1m", limit=240), self.HAN["k1m"]),
                    "k1d": self._lay(("k1d", sym), lambda: self.cli.klines(sym, "1d", limit=31), self.HAN["k1d"]),
                    "depth": self._lay(("depth", sym), lambda: self.cli.depth(sym, 100), self.HAN["depth"]),
                    "trades": self._lay(("trades", sym), lambda: self.cli.agg_trades(sym, 500), self.HAN["trades"]),
                    "prem": self._lay(("prem", sym), lambda: self.cli.premium_index(sym), self.HAN["prem"])}

    def phan_tich(self, sym, cfg):
        return tinh(self.raw(sym), cfg)


def load_kiem_chung():
    import json
    import os
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scalping_kiem_chung.json")
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None
