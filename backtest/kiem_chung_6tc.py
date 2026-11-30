# -*- coding: utf-8 -*-
"""
KIỂM CHỨNG LỊCH SỬ bộ quét 6 tiêu chí (quet6) – chạy lại ĐÚNG code quet6/scoring.py trên dữ liệu futures thật.

Ở mỗi giờ t: dựng lại dữ liệu công cụ sẽ thấy lúc đó (chỉ dữ liệu đã có trước t):
  200 nến ĐÃ ĐÓNG mỗi khung 15m/1h/4h/1d, OI 1h (25 điểm), funding gần nhất + chu kỳ, ticker 24h (từ nến 1h).
Chấm điểm LONG và SHORT, lưu mọi tín hiệu từ 2 điểm, rồi mô phỏng kế hoạch lệnh trên nến 15m trong 48h:
  - "tp1": vào ngay ở giá lúc quét, thoát toàn bộ ở TP1 hoặc SL (hết 48h: tính theo giá cuối);
  - "ql":  chốt 50% ở TP1 rồi dời SL về hòa vốn, phần còn lại ở TP2 (cách quản lý lệnh phổ biến).
Thận trọng: cùng một nến 15m chạm cả SL và TP thì tính SL. Có trừ phí + trượt giá (mặc định 0.07%/chiều).
Dùng: python backtest/kiem_chung_6tc.py --thu-muc <cache> --tu 2026-05-01 --den 2026-10-30 --ra 6tc.jsonl
"""
import argparse
import bisect
import json
import multiprocessing as mp
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "backtest"))

import chay  # noqa: E402  (bộ nạp dữ liệu lịch sử dùng chung)
from quet6 import scoring as q6  # noqa: E402
from quet6.main import load_config  # noqa: E402

H = 3600_000
CFG = load_config()
COST = 0.07  # % mỗi chiều (phí taker 0.05% + trượt giá 0.02%)


def kl(s, iv, t, n=200):
    out = []
    for k in chay.closed(s, iv, t, n):
        out.append({"t": k[0], "o": k[1], "h": k[2], "l": k[3], "c": k[4], "v": k[5], "T": k[6], "qv": k[7]})
    return out


def oi_rows(s, t):
    i = bisect.bisect_right(chay.D[s]["mt"], t)
    return [{"sumOpenInterest": x[1]} for x in chay.D[s]["m"][max(0, i - 25):i] if x[1]]


def funding(s, t):
    fi = bisect.bisect_right(chay.D[s]["ft"], t)
    if not fi:
        return None, 8
    x = chay.D[s]["f"][fi - 1]
    return x[2], x[1]


def simulate(s, t, side, pl):
    fut15 = chay.D[s]["k"]["15m"]
    i = bisect.bisect_left(chay.D[s]["kt"]["15m"], t)
    fut = [k for k in fut15[i:i + 48 * 4] if k[0] < t + 48 * H]
    if len(fut) < 48 * 4 * 0.9:
        return None
    sg = 1 if side == "LONG" else -1
    e, sl, tp1, tp2 = pl["vao"], pl["sl"], pl["tp1"], pl["tp2"]
    risk = abs(e - sl)
    r1, r2 = abs(tp1 - e) / risk, abs(tp2 - e) / risk
    cost_r = 2 * COST / 100 * e / risk

    def hit(k, lvl, above):
        return k[2] >= lvl if above else k[3] <= lvl
    # thoát toàn bộ ở TP1
    a = None
    for k in fut:
        if hit(k, sl, sg < 0):
            a = -1.0
            break
        if hit(k, tp1, sg > 0):
            a = r1
            break
    if a is None:
        a = sg * (fut[-1][4] - e) / risk
    # 50% TP1 + hòa vốn + TP2
    b, half = None, False
    for k in fut:
        stop = e if half else sl
        if hit(k, stop, sg < 0):
            b = 0.5 * r1 if half else -1.0
            break
        if hit(k, tp2, sg > 0):
            b = 0.5 * r1 + 0.5 * r2
            break
        if not half and hit(k, tp1, sg > 0):
            half = True
    if b is None:
        last = sg * (fut[-1][4] - e) / risk
        b = 0.5 * r1 + 0.5 * last if half else last
    ret = {}
    for h in (4, 24):
        w = [k for k in fut if k[6] < t + h * H]
        ret[h] = sg * (w[-1][4] / e - 1) * 100 if w else None
    mae = min(sg * ((k[3] if sg > 0 else k[2]) / e - 1) * 100 for k in fut[:16])   # bất lợi nhất trong 4h đầu
    return {"r_tp1": a - cost_r, "r_ql": b - cost_r, "ret4": ret[4], "ret24": ret[24], "mae4": mae, "cost_r": cost_r}


def evaluate(t):
    out = []
    btc = None
    k = {}
    analyses = {}
    for s in chay.D:
        if len(chay.D[s]["kt"]["15m"]) == 0 or chay.D[s]["kt"]["15m"][0] > t - 51 * H:
            continue
        k = {tf: kl(s, tf, t) for tf in ("15m", "1h", "4h", "1d")}
        if len(k["1h"]) < 60 or len(k["4h"]) < 30:
            continue
        tk = chay.ticker(s, t)
        if not tk:
            continue
        rate, fih = funding(s, t)
        oi = oi_rows(s, t)
        if len(oi) < 5:
            continue
        a = q6.analyze(s, k, oi, rate, fih, tk, CFG)
        if a:
            analyses[s] = (a, k)
    if "BTCUSDT" in analyses:
        btc = analyses["BTCUSDT"][0]
    btc4 = btc["pct4h"] if btc else None
    for s, (a, k) in analyses.items():
        hot = q6.hot_short(a, CFG, btc4)
        for side, sd in a["side"].items():
            if sd["diem"] < 2 or not sd["ke_hoach"]:
                continue
            pl = sd["ke_hoach"]
            o = simulate(s, t, side, pl)
            if not o:
                continue
            st1, st4 = a["cau_truc_1h"], a["cau_truc_4h"]
            out.append({
                "t": t, "s": s, "side": side, "diem": sd["diem"], "tc": [int(sd["tieu_chi"][i]) for i in range(1, 7)],
                "rr": pl["rr"], "rr2": pl["rr2"], "sl_pct": pl["rui_ro_pct"], "tp_muc": pl["tp1_tu_muc"],
                "vol": a["volume24h"], "p24": a["pct24"], "p4": a["pct4h"], "fund": a["funding"], "oi4": a["oi4"],
                "oi24": a["oi24"], "rsi1h": a["rsi1h"], "rsi4h": a["rsi4h"], "rsi15m": a["rsi15m"], "rsi1d": a["rsi1d"],
                "xh1d": a["xu_huong_1d"], "xh4h": a["xu_huong_4h"], "ct1h": st1["xu_huong"], "ct4h": st4["xu_huong"],
                "bos4_up": st4["pha_len"], "bos4_dn": st4["pha_xuong"], "pk4_up": a["phan_ky_4h"]["tang"],
                "pk4_dn": a["phan_ky_4h"]["giam"], "pk1_up": a["phan_ky_1h"]["tang"], "pk1_dn": a["phan_ky_1h"]["giam"],
                "bos1_up": st1["pha_len"], "bos1_dn": st1["pha_xuong"], "volx1h": a["vol_x_1h"], "volx4h": a["vol_x_4h"],
                "macd1h": a["macd_hist_1h"], "macd4h": a["macd_hist_4h"], "atr1h_pct": a["atr1h"] / a["gia"] * 100,
                "btc4": btc4, "btc24": btc["pct24"] if btc else None, "btc_xh4h": btc["xu_huong_4h"] if btc else None,
                "btc_xh1d": btc["xu_huong_1d"] if btc else None, "hot": hot["nhan"] if hot else None, **o})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thu-muc", required=True)
    ap.add_argument("--tu", required=True)
    ap.add_argument("--den", required=True)
    ap.add_argument("--buoc-gio", type=int, default=1)
    ap.add_argument("--ra", required=True)
    ap.add_argument("--so-tien-trinh", type=int, default=os.cpu_count())
    a = ap.parse_args()
    t0 = time.time()
    syms = chay.load_all(a.thu_muc)
    print(f"Nạp {len(syms)} coin trong {time.time() - t0:.0f} giây", flush=True)
    ts = list(range(chay.ms(a.tu), chay.ms(a.den), a.buoc_gio * H))
    n = 0
    with open(a.ra, "w") as f, mp.Pool(a.so_tien_trinh) as pool:
        for i, rows in enumerate(pool.imap(evaluate, ts, chunksize=4)):
            for r in rows:
                f.write(json.dumps(r) + "\n")
            n += len(rows)
            if i % 100 == 0:
                print(f"{i}/{len(ts)} giờ · {n} tín hiệu · {time.time() - t0:.0f} giây", flush=True)
    print(f"Xong: {n} tín hiệu, {time.time() - t0:.0f} giây")


if __name__ == "__main__":
    main()
