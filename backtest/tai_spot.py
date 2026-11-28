# -*- coding: utf-8 -*-
"""Tải nến 1h SPOT (theo tháng) tương ứng các coin futures trong universe.json – để đo chênh lệch spot–futures
khi nghiên cứu cash-and-carry. Hợp đồng 1000XXX/1000000XXX ứng với spot XXX (giá lệch hệ số cố định).
Dùng: python backtest/tai_spot.py --thu-muc <cache> --tu 2024-11 --den 2026-10"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tai_du_lieu import job, months  # noqa: E402

SPOT = "https://data.binance.vision/data/spot/monthly/klines"


def spot_symbol(fut):
    return re.sub(r"^(1000000|1000)", "", fut)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thu-muc", required=True)
    ap.add_argument("--tu", required=True)
    ap.add_argument("--den", required=True)
    a = ap.parse_args()
    syms = json.load(open(os.path.join(a.thu_muc, "universe.json")))
    tasks = []
    for s in syms:
        sp = spot_symbol(s)
        for mo in months(a.tu, a.den):
            tasks.append((f"{SPOT}/{sp}/1h/{sp}-1h-{mo}.zip", f"{a.thu_muc}/spot/{s}/{mo}.csv"))
    print(len(tasks), "tệp", flush=True)
    stat = {}
    with cf.ThreadPoolExecutor(24) as ex:
        for _, st in ex.map(job, tasks):
            stat[st.split()[0]] = stat.get(st.split()[0], 0) + 1
    print("Xong:", stat, flush=True)


if __name__ == "__main__":
    main()
