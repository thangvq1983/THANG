# -*- coding: utf-8 -*-
"""
Phân tích COIN TĂNG NÓNG đang diễn ra – dựa trên thống kê 4.325 lần tăng nóng thật (coin_nong/thong_ke.json).

Với mỗi coin đang tăng ≥ 30%/24h: tìm nhóm sự kiện quá khứ giống nhất (độ lớn đợt tăng, funding, thanh khoản, tuổi coin;
lùi bậc khi nhóm < 40 mẫu) và cho biết: sau đó bao nhiêu % giảm, trung vị, xác suất còn tăng thêm 20% / 50% trong 72h,
xác suất giá chạm mức cắt lỗ dự kiến của lệnh short. Hai luật "KHÔNG SHORT" đứng vững ở cả hai giai đoạn kiểm chứng:
funding ≥ 0,05%/kỳ và volume 24h < 20 triệu USDT.
Kiểm chứng (coin_nong/nghien_cuu.py): KHÔNG chiến lược short/long coin nóng nào có lợi thế ổn định sau phí.
"""
import bisect
import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
H = 3_600_000
D = 24 * H
NGUONG = 0.30
FUNDING_CAO = 0.0005
THANH_KHOAN_THAP = 20e6


def load_stats():
    with open(os.path.join(HERE, "thong_ke.json"), encoding="utf-8") as f:
        return json.load(f)


def b_pump(x):
    return "30-50" if x < 0.5 else "50-100" if x < 1.0 else "100+"


def b_fund(x):
    return "am" if x < 0 else "0-0.05" if x < FUNDING_CAO else "0.05+"


def b_liq(x):
    return "<20M" if x < THANH_KHOAN_THAP else "20M+"


def b_age(x):
    return "<60" if x < 60 else "60-365" if x < 365 else "365+"


LEVELS = [("pump", "fund", "liq", "age"), ("pump", "fund", "liq"), ("pump", "fund"), ("pump",), ()]


def lookup(stats, f):
    """Nhóm sự kiện quá khứ giống nhất (lùi bậc: bỏ tuổi -> thanh khoản -> funding -> chỉ độ lớn -> tất cả)."""
    b = {"pump": b_pump(f["tang24"]), "fund": b_fund(f["funding"]), "liq": b_liq(f["vol24_usdt"]), "age": b_age(f["tuoi_ngay"])}
    for dims in stats["cap"] + [[]]:
        k = "|".join(f"{d}={b[d]}" for d in dims)
        if k in stats["bang"]:
            return k, stats["bang"][k]
    return "", stats["bang"][""]


def prob_ge(sample, x):
    """Tỷ lệ mẫu (đã sắp xếp tăng) có giá trị >= x."""
    if not sample:
        return None
    return 1 - bisect.bisect_left(sample, x) / len(sample)


def ema(v, n):
    k, out, e = 2 / (n + 1), [], None
    for x in v:
        e = x if e is None else e + k * (x - e)
        out.append(e)
    return out


def atr(k1h, n=14):
    tr = [k1h[0]["h"] - k1h[0]["l"]] + [max(b["h"] - b["l"], abs(b["h"] - a["c"]), abs(b["l"] - a["c"]))
                                         for a, b in zip(k1h, k1h[1:])]
    return ema(tr, 2 * n - 1)


def features(k1h, funding, onboard_ms, now_ms, price=None):
    """Đặc trưng giống hệt lúc nghiên cứu (nến 1h ĐÃ ĐÓNG): tăng 24h, funding, volume 24h, tuổi coin, khoảng cách tới đỉnh."""
    if len(k1h) < 25:
        return None
    c = k1h[-1]["c"]
    hi24 = max(x["h"] for x in k1h[-24:])
    return {"tang24": c / k1h[-25]["c"] - 1, "funding": funding or 0.0, "vol24_usdt": sum(x["qv"] for x in k1h[-24:]),
            "tuoi_ngay": (now_ms - onboard_ms) / D if onboard_ms is not None else 9999, "cach_dinh24": (price or c) / hi24 - 1,
            "dinh24": hi24, "atr1h": atr(k1h)[-1], "gia": price or c}


def analyze(sym, f, stats, von=1000.0, rui_ro_pct=1.0):
    """Đánh giá một coin nóng. Trả dict cho giao diện."""
    key, cell = lookup(stats, f)
    flags, warns = [], []
    if f["funding"] >= FUNDING_CAO:
        flags.append(f"Funding {f['funding'] * 100:.3f}%/kỳ ≥ 0,05%: lịch sử short giữ 7 ngày lỗ trung bình ở cả 2 giai đoạn kiểm chứng (bị ép giá mạnh dù trung vị vẫn giảm)")
    if f["vol24_usdt"] < THANH_KHOAN_THAP:
        flags.append(f"Volume 24h {f['vol24_usdt'] / 1e6:.1f} triệu < 20 triệu USDT: thanh khoản mỏng, lịch sử short lỗ trung bình ở cả 2 giai đoạn; trượt giá lớn")
    if f["tuoi_ngay"] < 60:
        warns.append(f"Coin mới niêm yết {f['tuoi_ngay']:.0f} ngày: biến động cực mạnh, kết quả lịch sử không ổn định")
    if f["tang24"] >= 1.0:
        warns.append("Tăng ≥100%/24h: 38% số lần còn tăng thêm ≥50% trong 72h")
    sl = f["dinh24"] + 2 * f["atr1h"]                       # cắt lỗ short gợi ý: trên đỉnh 24h + 2 ATR(1h)
    sl_pct = sl / f["gia"] - 1
    p_sl = prob_ge(cell.get("max_tang_72") or [], sl_pct)
    qty_usdt = von * rui_ro_pct / 100 / (sl_pct + 0.003) if sl_pct > 0 else None   # khối lượng để mất đúng % rủi ro (gồm phí)
    if flags:
        verdict = "KHÔNG SHORT"
    elif f["tang24"] < NGUONG:
        verdict = "CHƯA ĐỦ NGƯỠNG (tăng < 30% theo nến 1h)"
    else:
        verdict = "CHỈ THAM KHẢO"
    return {"sym": sym, "ket_luan": verdict, "co_cam": flags, "canh_bao": warns, "dac_trung": f, "nhom": key,
            "so_mau": cell["n"],
            "lich_su": {"giam_24h": cell.get("giam_r24"), "giam_72h": cell.get("giam_r72"), "giam_7d": cell.get("giam_r168"),
                        "trungvi_24h": cell.get("trungvi_r24"), "trungvi_72h": cell.get("trungvi_r72"), "trungvi_7d": cell.get("trungvi_r168"),
                        "tang_them_20": prob_ge(cell.get("max_tang_72") or [], 0.20),
                        "tang_them_50": prob_ge(cell.get("max_tang_72") or [], 0.50),
                        "short7d_tb": cell.get("short7d_tb"),
                        "on_dinh": {"trong_mau_n": cell.get("trong_mau_n"), "trong_mau_r72": cell.get("trong_mau_trungvi_r72"),
                                    "ngoai_mau_n": cell.get("ngoai_mau_n"), "ngoai_mau_r72": cell.get("ngoai_mau_trungvi_r72")}},
            "neu_short": {"sl": sl, "sl_pct": sl_pct * 100, "xac_suat_cham_sl_72h": p_sl, "gia_tri_lenh_usdt": qty_usdt,
                          "ghi_chu": "Cắt lỗ trên đỉnh 24h + 2 ATR(1h). Xác suất chạm tính từ các lần tăng nóng tương tự (72h)."}}


def scan(cli, stats, von=1000.0, rui_ro_pct=1.0, now_ms=None):
    """Quét coin đang tăng nóng: ticker 24h toàn thị trường -> các cặp tăng ≥ 25% -> nến 1h -> phân tích."""
    now_ms = now_ms or int(time.time() * 1000)
    info = cli.exchange_info()
    perp = {s["symbol"]: s.get("onboardDate") for s in info["symbols"]
            if s.get("contractType") == "PERPETUAL" and s.get("quoteAsset") == "USDT" and s.get("status") == "TRADING"}
    tick = {t["symbol"]: t for t in cli.ticker_24h() if t["symbol"] in perp}
    prem = {p["symbol"]: p for p in cli.premium_index_all()}
    cands = sorted((s for s, t in tick.items() if float(t["priceChangePercent"]) >= 25), key=lambda s: -float(tick[s]["priceChangePercent"]))
    out, errs = [], []
    for s in cands[:40]:
        try:
            raw = cli.klines(s, "1h", limit=200)
            k = [{"t": int(x[0]), "o": float(x[1]), "h": float(x[2]), "l": float(x[3]), "c": float(x[4]), "qv": float(x[7])}
                 for x in raw if int(x[6]) < now_ms]
            f = features(k, float((prem.get(s) or {}).get("lastFundingRate") or 0), perp.get(s), now_ms,
                         price=float(tick[s]["lastPrice"]))
            if f is None:
                continue
            r = analyze(s, f, stats, von, rui_ro_pct)
            r["pct24_ticker"] = float(tick[s]["priceChangePercent"])
            out.append(r)
        except Exception as e:
            errs.append(f"{s}: {type(e).__name__}: {str(e)[:100]}")
    return {"time": now_ms, "coin": out, "loi": errs, "so_cap": len(tick),
            "tong_ket": {"so_su_kien": stats.get("so_su_kien"), "so_coin": stats.get("so_coin"), "giai_doan": stats.get("giai_doan"),
                         "chien_luoc": stats.get("chien_luoc"), "dinh_nghia": stats.get("dinh_nghia"), "chi_phi": stats.get("chi_phi")}}
