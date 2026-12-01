# -*- coding: utf-8 -*-
"""
Kiểm chứng 3 thiết lập vàng trên dữ liệu quá khứ (dùng ĐÚNG các hàm của vang/analysis.py như khi chạy trực tiếp).

  python -m vang.backtest            tải dữ liệu (data.binance.vision) rồi chạy, ghi vang/ket_qua_kiem_chung.json

Dữ liệu:
  - PAXGUSDT spot nến 1h (08/2020 → nay): vàng token hóa, bám giá vàng – lịch sử dài để chọn tham số.
  - XAUUSDT futures nến 1h (12/2025 → nay): đúng hợp đồng giao dịch.
Cách làm (walk-forward): chọn tham số (SL theo ATR, R:R) trên PAXG 09/2020–12/2023 (TRONG MẪU),
rồi kiểm tra NGOÀI MẪU trên PAXG 2024 → nay và XAUUSDT. Phí taker 0,05%/chiều + trượt giá 0,01%/chiều.
Luật như khi chạy thật: không vào cuối tuần / chiều tối thứ 6 / đầu tuần / ±3 giờ quanh FOMC; đóng lệnh thứ 6 20h UTC; giữ tối đa 72 giờ.
Vào lệnh ở giá mở của nến 1h kế tiếp; trong cùng một nến chạm cả SL và TP thì tính là chạm SL (thận trọng).
"""
import csv
import datetime as dt
import glob
import io
import itertools
import json
import math
import os
import statistics as st
import sys
import zipfile

import requests

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from vang import analysis as A  # noqa: E402

H = A.H
HERE = os.path.dirname(os.path.abspath(__file__))
COST = 2 * (0.05 + 0.01) / 100
# Ngày công bố quyết định FOMC 2020–2026 (federalreserve.gov) – dùng cho luật "tránh tin" trong kiểm chứng
FOMC = ["2020-09-16", "2020-11-05", "2020-12-16",
        "2021-01-27", "2021-03-17", "2021-04-28", "2021-06-16", "2021-07-28", "2021-09-22", "2021-11-03", "2021-12-15",
        "2022-01-26", "2022-03-16", "2022-05-04", "2022-06-15", "2022-07-27", "2022-09-21", "2022-11-02", "2022-12-14",
        "2023-02-01", "2023-03-22", "2023-05-03", "2023-06-14", "2023-07-26", "2023-09-20", "2023-11-01", "2023-12-13",
        "2024-01-31", "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18", "2024-11-07", "2024-12-18",
        "2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30", "2025-09-17", "2025-10-29", "2025-12-10",
        "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17", "2026-07-29", "2026-09-16", "2026-10-28", "2026-12-09"]


def fomc_events():
    """FOMC + NFP ước tính (thứ 6 đầu tháng 8:30 New York) – giống luật tránh tin khi chạy trực tiếp."""
    ev = [(A.ny_to_utc_ms(dt.date.fromisoformat(d), 14, 0), "FOMC") for d in FOMC]
    for y in range(2020, dt.date.today().year + 1):
        for m in range(1, 13):
            first = dt.date(y, m, 1)
            ev.append((A.ny_to_utc_ms(first + dt.timedelta(days=(4 - first.weekday()) % 7), 8, 30), "NFP"))
    return sorted(ev)


def avg_funding_per_hour(sym):
    """Funding trung bình mỗi giờ (phần thập phân) từ 1000 kỳ gần nhất – ước tính chi phí giữ lệnh. Lỗi -> 0."""
    try:
        s = requests.Session()
        for base in ("https://fapi.binance.com", "https://www.binance.com"):
            r = s.get(base + "/fapi/v1/fundingRate", params={"symbol": sym, "limit": 1000}, timeout=30)
            if r.status_code == 200:
                rows = r.json()
                break
        else:
            return 0.0
        ts = [x["fundingTime"] for x in rows]
        hours = max(1.0, (ts[-1] - ts[0]) / 3_600_000 / max(1, len(ts) - 1))
        return sum(float(x["fundingRate"]) for x in rows) / len(rows) / hours
    except Exception:
        return 0.0


# ---------------------------------------------------------------- dữ liệu
def _months(a, b):
    y, m = a
    while (y, m) <= b:
        yield f"{y}-{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def download(cache, crypto=()):
    os.makedirs(cache, exist_ok=True)
    s = requests.Session()
    now = dt.date.today()
    last = (now.year, now.month - 1) if now.month > 1 else (now.year - 1, 12)
    jobs = [(f"spot/monthly/klines/PAXGUSDT/1h/PAXGUSDT-1h-{ym}.zip", f"paxg-{ym}.csv") for ym in _months((2020, 8), last)]
    jobs += [(f"futures/um/monthly/klines/XAUUSDT/1h/XAUUSDT-1h-{ym}.zip", f"xau-{ym}.csv") for ym in _months((2025, 12), last)]
    for sym in crypto:
        jobs += [(f"futures/um/monthly/klines/{sym}/1h/{sym}-1h-{ym}.zip", f"{sym.lower()}-{ym}.csv")
                 for ym in _months((2020, 1), last)]
    for url, name in jobs:
        p = os.path.join(cache, name)
        if os.path.exists(p):
            continue
        r = s.get("https://data.binance.vision/data/" + url, timeout=60)
        if r.status_code == 200:
            z = zipfile.ZipFile(io.BytesIO(r.content))
            with open(p, "wb") as f:
                f.write(z.read(z.namelist()[0]))


def load(cache, prefix):
    rows = {}
    for f in sorted(glob.glob(os.path.join(cache, prefix + "-*.csv"))):
        for r in csv.reader(open(f)):
            if not r or not r[0][:1].isdigit():
                continue
            t = int(r[0])
            t = t // 1000 if t > 1e14 else t                        # dữ liệu spot từ 2025 tính bằng micro giây
            rows[t] = {"t": t, "o": float(r[1]), "h": float(r[2]), "l": float(r[3]), "c": float(r[4]), "qv": float(r[7])}
    return [rows[k] for k in sorted(rows)]


# ---------------------------------------------------------------- mô phỏng
_FH = {"v": 0.0}          # funding trung bình mỗi giờ của tài sản đang kiểm chứng


def run(c, setup, sl_atr, rr, rules, events, start=None, end=None, B=None, funding_h=None):
    """Mô phỏng một thiết lập – CÙNG luật với chạy trực tiếp (vang/engine.py paper_update):
    vào ở giá mở nến kế tiếp; SL/TP cố định; cùng nến chạm cả hai = chạm SL; giá mở nhảy qua SL -> khớp ở giá mở (trượt);
    đóng ở giá đóng nến khi tới giờ đóng cuối tuần hoặc đủ `giu_toi_da_gio` nến; phí + trượt giá; funding ước tính
    (funding_h = funding trung bình mỗi giờ, phần thập phân: LONG trả khi dương, SHORT nhận)."""
    B = B or A.build(c)
    a = B["atr"]
    funding_h = _FH["v"] if funding_h is None else funding_h
    used = set()
    trades, pos = [], None
    for i in range(250, len(c) - 1):
        t = c[i]["t"]
        sig = A.SIG[setup](B, i, used) if setup == "pha_bien_phien_a" else A.SIG[setup](B, i)   # luôn xét (để "lần đầu trong ngày" khớp chạy trực tiếp)
        if pos:
            d, e, sl, tp, ti, risk = pos
            x = c[i]
            hit = None
            if d > 0:
                if x["l"] <= sl:
                    hit = min(x["o"], sl)
                elif x["h"] >= tp:
                    hit = tp
            else:
                if x["h"] >= sl:
                    hit = max(x["o"], sl)
                elif x["l"] <= tp:
                    hit = tp
            if hit is None and (A.must_close(t + H, rules) or i - ti + 1 >= rules["giu_toi_da_gio"]):
                hit = x["c"]
            if hit is None:
                continue
            hours = i - ti + 1
            pnl = d * (hit - e) - e * COST - d * funding_h * hours * e
            trades.append({"t": c[ti]["t"], "huong": d, "R": pnl / risk})
            pos = None
            continue
        if start and t < start or end and t >= end:
            continue
        if not sig or A.blocked(c[i]["t"] + H, events, rules):          # quyết định lúc nến đóng
            continue
        e = c[i + 1]["o"]
        risk = sl_atr * a[i]
        pos = (sig, e, e - sig * risk, e + sig * rr * risk, i + 1, risk)
    return trades


def stats(trades):
    if not trades:
        return {"so_lenh": 0}
    R = [x["R"] for x in trades]
    m, s = st.mean(R), st.pstdev(R) or 1
    eq = peak = dd = 0.0
    for r in R:
        eq += r
        peak = max(peak, eq)
        dd = min(dd, eq - peak)
    return {"so_lenh": len(R), "thang_pct": round(sum(r > 0 for r in R) / len(R) * 100, 1), "tb_R": round(m, 3),
            "t_stat": round(m / (s / math.sqrt(len(R))), 2), "tong_R": round(sum(R), 1), "sut_toi_da_R": round(dd, 1)}


def ms(y, m=1):
    return int(dt.datetime(y, m, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)


def grid_pick(c, setup, rules, ev, end, B):
    grid = []
    for sl, rr in itertools.product((1.0, 1.5, 2.0, 3.0), (1.5, 2.0, 3.0)):
        s_in = stats(run(c, setup, sl, rr, rules, ev, end=end, B=B))
        grid.append((s_in.get("tong_R", -1e9), sl, rr, s_in))
    grid.sort(key=lambda g: g[0], reverse=True)
    return grid[0][1:]


def crypto_asset(cfg, sym, cache, ev):
    from vang.engine import asset_config
    ac = asset_config(cfg, sym)
    rules = ac["luat"]
    c = load(cache, sym.lower())
    if len(c) < 5000:
        print(f"{sym}: thiếu dữ liệu ({len(c)} nến)")
        return None
    B = A.build(c)
    _FH["v"] = avg_funding_per_hour(sym)
    print(f"\n===== {sym}: {len(c)} nến 1h, funding TB {_FH['v'] * 100:.5f}%/giờ =====")
    res = {"du_lieu": [c[0]["t"], c[-1]["t"]], "funding_tb_gio": _FH["v"], "thiet_lap": {}}
    for setup in A.SETUPS:
        sl, rr, s_in = grid_pick(c, setup, rules, ev, ms(2024), B)
        s_oos = stats(run(c, setup, sl, rr, rules, ev, start=ms(2024), B=B))
        cur = ac["thiet_lap"][setup]
        s_cur = stats(run(c, setup, cur["sl_atr"], cur["rr"], rules, ev, start=ms(2024), B=B))
        res["thiet_lap"][setup] = {"ten": cur["ten"], "sl_atr_chon": sl, "rr_chon": rr, "loi_trong_mau": (s_in.get("tb_R") or 0) > 0,
                                   "bang": [[f"{sym} 2020–23 (trong mẫu)", s_in], [f"{sym} 2024→ (ngoài mẫu)", s_oos],
                                            [f"{sym} 2024→ với cấu hình đang dùng", s_cur]]}
        print(f"  {cur['ten']}: SL {sl}×ATR R:R {rr} | trong mẫu {s_in} | NGOÀI MẪU {s_oos}")
    return res


def main():
    import yaml
    cfg = yaml.safe_load(open(os.path.join(HERE, "config.yaml"), encoding="utf-8"))
    rules = cfg["luat"]
    only = [a.upper() for a in sys.argv[1:]]
    crypto = [s for s, v in (cfg.get("tai_san") or {}).items() if v.get("loai") == "crypto" and (not only or s in only)]
    cache = os.path.join(os.path.dirname(HERE), cfg["luu_tru"]["thu_muc"], "du_lieu_kiem_chung")
    print("Tải dữ liệu (chỉ tải phần chưa có)…")
    download(cache, crypto)
    ev = fomc_events()
    old = {}
    try:
        old = json.load(open(os.path.join(HERE, "ket_qua_kiem_chung.json"), encoding="utf-8")).get("tai_san") or {}
    except (OSError, ValueError):
        pass
    out = {"tao_luc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "tai_san": dict(old)}
    for sym in crypto:
        r = crypto_asset(cfg, sym, cache, ev)
        if r:
            out["tai_san"][sym] = r
    if only and "XAUUSDT" not in only:
        _save(out)
        return
    px, xau = load(cache, "paxg"), load(cache, "xau")
    print(f"PAXG {len(px)} nến 1h, XAUUSDT {len(xau)} nến 1h")
    Bp, Bx = A.build(px), A.build(xau)
    _FH["v"] = avg_funding_per_hour("XAUUSDT")          # PAXG spot không có funding; dùng funding của XAUUSDT làm ước tính
    gold = {"du_lieu": {"paxg": [px[0]["t"], px[-1]["t"]], "xau": [xau[0]["t"], xau[-1]["t"]]}, "thiet_lap": {}}
    for setup in A.SETUPS:
        sl, rr, s_in = grid_pick(px, setup, rules, ev, ms(2024), Bp)
        s_oos = stats(run(px, setup, sl, rr, rules, ev, start=ms(2024), B=Bp))
        s_xau = stats(run(xau, setup, sl, rr, rules, ev, B=Bx))
        cur = cfg["thiet_lap"][setup]
        s_cur = stats(run(xau, setup, cur["sl_atr"], cur["rr"], rules, ev, B=Bx))
        gold["thiet_lap"][setup] = {"ten": cur["ten"], "sl_atr_chon": sl, "rr_chon": rr, "loi_trong_mau": (s_in.get("tb_R") or 0) > 0, "trong_mau_paxg_2020_2023": s_in,
                                    "ngoai_mau_paxg_2024_nay": s_oos, "ngoai_mau_xau": s_xau, "xau_theo_cau_hinh": s_cur,
                                    "bang": [["PAXG 2020–23 (trong mẫu)", s_in], ["PAXG 2024→ (ngoài mẫu)", s_oos],
                                             ["XAUUSDT (ngoài mẫu)", s_xau]]}
        print(f"\n{cur['ten']}: chọn SL {sl}×ATR, R:R {rr}")
        for k, v in (("trong mẫu PAXG 2020–2023", s_in), ("NGOÀI MẪU PAXG 2024→", s_oos), ("NGOÀI MẪU XAUUSDT", s_xau)):
            print(f"   {k:26s} {v}")
    out["tai_san"]["XAUUSDT"] = gold
    _save(out)


def _save(out):
    p = os.path.join(HERE, "ket_qua_kiem_chung.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("\nĐã ghi", p)


if __name__ == "__main__":
    main()
