# -*- coding: utf-8 -*-
"""Tải nến 1h + funding (theo tháng) dài hạn cho danh sách coin trong universe.json – dùng cho nghiên cứu chiến lược.
Dùng: python backtest/tai_lich_su_dai.py --thu-muc <cache> --tu 2024-11 --den 2026-10"""
import argparse
import concurrent.futures as cf
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tai_du_lieu import BASE, job, months  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thu-muc", required=True)
    ap.add_argument("--tu", required=True)
    ap.add_argument("--den", required=True)
    a = ap.parse_args()
    syms = json.load(open(os.path.join(a.thu_muc, "universe.json")))
    tasks = []
    for s in syms:
        for mo in months(a.tu, a.den):
            tasks.append((f"{BASE}/monthly/klines/{s}/1h/{s}-1h-{mo}.zip", f"{a.thu_muc}/k/{s}/1h/{mo}.csv"))
            tasks.append((f"{BASE}/monthly/fundingRate/{s}/{s}-fundingRate-{mo}.zip", f"{a.thu_muc}/f/{s}/{mo}.csv"))
    print(len(tasks), "tệp", flush=True)
    stat = {}
    with cf.ThreadPoolExecutor(24) as ex:
        for _, st in ex.map(job, tasks):
            stat[st.split()[0]] = stat.get(st.split()[0], 0) + 1
    print("Xong:", stat, flush=True)


if __name__ == "__main__":
    main()
