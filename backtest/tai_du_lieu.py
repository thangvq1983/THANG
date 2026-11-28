# -*- coding: utf-8 -*-
"""
Tải dữ liệu LỊCH SỬ công khai của Binance USDⓈ-M Futures từ data.binance.vision để kiểm chứng (backtest):
  nến 15m/1h/4h/1d (tháng), metrics 5 phút (OI, long/short tài khoản & top trader, taker) theo ngày, funding (tháng).
Dùng: python backtest/tai_du_lieu.py --thu-muc <cache> --tu 2026-04 --den 2026-10 [--so-coin 120]
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import io
import json
import os
import sys
import zipfile

import requests

BASE = "https://data.binance.vision/data/futures/um"
STABLE = {"USDC", "FDUSD", "TUSD", "BUSD", "USDP", "DAI", "EUR", "USD1", "USDE", "XUSD", "PAXG", "WBTC", "WBETH", "BFUSD"}
S = requests.Session()


def months(a, b):
    y, m = map(int, a.split("-"))
    y2, m2 = map(int, b.split("-"))
    out = []
    while (y, m) <= (y2, m2):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def get_zip_csv(url):
    r = S.get(url, timeout=60)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    z = zipfile.ZipFile(io.BytesIO(r.content))
    return z.read(z.namelist()[0]).decode()


def universe(n, probe_month):
    """Top n cặp USDT theo khối lượng spot 24h, giữ cặp có dữ liệu futures (thử cả dạng 1000XXX)."""
    t = S.get("https://data-api.binance.vision/api/v3/ticker/24hr", timeout=60).json()
    t = [x for x in t if x["symbol"].endswith("USDT") and x["symbol"][:-4] not in STABLE
         and not any(x["symbol"].endswith(s) for s in ("UPUSDT", "DOWNUSDT"))]
    t.sort(key=lambda x: -float(x["quoteVolume"]))
    picked = []
    for x in t:
        base = x["symbol"][:-4]
        for fut in (base + "USDT", "1000" + base + "USDT", "1000000" + base + "USDT"):
            u = f"{BASE}/monthly/klines/{fut}/1h/{fut}-1h-{probe_month}.zip"
            if S.head(u, timeout=30).status_code == 200:
                picked.append(fut)
                break
        if len(picked) >= n:
            break
    return picked


def job(task):
    url, path = task
    if os.path.exists(path):
        return path, "co_san"
    try:
        txt = get_zip_csv(url)
    except Exception as e:
        return path, f"loi {type(e).__name__}"
    if txt is None:
        return path, "khong_co"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(txt)
    return path, "ok"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thu-muc", required=True)
    ap.add_argument("--tu", required=True, help="tháng đầu cần đánh giá, vd 2026-04")
    ap.add_argument("--den", required=True)
    ap.add_argument("--so-coin", type=int, default=120)
    a = ap.parse_args()
    os.makedirs(a.thu_muc, exist_ok=True)
    upath = os.path.join(a.thu_muc, "universe.json")
    if os.path.exists(upath):
        syms = json.load(open(upath))
    else:
        syms = universe(a.so_coin, a.den)
        json.dump(syms, open(upath, "w"))
    print(f"{len(syms)} coin:", " ".join(syms), flush=True)
    y, m = map(int, a.tu.split("-"))
    warm = dt.date(y, m, 1) - dt.timedelta(days=240)          # 210 nến 1 ngày + dư
    km = months(f"{warm.year}-{warm.month:02d}", a.den)
    tasks = []
    for s in syms:
        for mo in km:
            for iv in ("1d",):
                tasks.append((f"{BASE}/monthly/klines/{s}/{iv}/{s}-{iv}-{mo}.zip", f"{a.thu_muc}/k/{s}/{iv}/{mo}.csv"))
        for mo in months(f"{(dt.date(y, m, 1) - dt.timedelta(days=45)):%Y-%m}", a.den):
            for iv in ("15m", "1h", "4h"):
                tasks.append((f"{BASE}/monthly/klines/{s}/{iv}/{s}-{iv}-{mo}.zip", f"{a.thu_muc}/k/{s}/{iv}/{mo}.csv"))
            tasks.append((f"{BASE}/monthly/fundingRate/{s}/{s}-fundingRate-{mo}.zip", f"{a.thu_muc}/f/{s}/{mo}.csv"))
        d = dt.date(y, m, 1) - dt.timedelta(days=3)
        y2, m2 = map(int, a.den.split("-"))
        end = (dt.date(y2 + (m2 == 12), m2 % 12 + 1, 1) - dt.timedelta(days=1))
        while d <= end:
            tasks.append((f"{BASE}/daily/metrics/{s}/{s}-metrics-{d:%Y-%m-%d}.zip", f"{a.thu_muc}/m/{s}/{d:%Y-%m-%d}.csv"))
            d += dt.timedelta(days=1)
    if os.environ.get("BT_NGUOC"):          # chạy thêm một tiến trình tải theo thứ tự ngược để nhanh hơn
        tasks.reverse()
    print(f"{len(tasks)} tệp cần tải", flush=True)
    stat = {}
    with cf.ThreadPoolExecutor(16) as ex:
        for i, (path, st) in enumerate(ex.map(job, tasks), 1):
            stat[st.split()[0]] = stat.get(st.split()[0], 0) + 1
            if i % 2000 == 0:
                print(i, stat, flush=True)
    print("Xong:", stat, flush=True)


if __name__ == "__main__":
    sys.exit(main())
