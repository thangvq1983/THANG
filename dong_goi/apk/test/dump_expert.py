# -*- coding: utf-8 -*-
"""Tạo dữ liệu so khớp Chuyên gia (Python vang/chuyen_gia.py ↔ Java Expert.java).
Lấy nhiều thời điểm thật trong quá khứ (dữ liệu kiểm chứng đã tải bởi python -m vang.backtest), dựng nến 1h/4h/ngày
đã đóng tại mỗi thời điểm, chạy phân tích Python, ghi đầu vào + kết quả ra JSON. Dùng: python dump_expert.py ra.json [so_ca]"""
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
from vang import analysis as A, backtest as BT, chuyen_gia as CG  # noqa: E402
from vang.engine import asset_config, load_config  # noqa: E402

cfg = load_config()
cache = os.path.join(ROOT, cfg["luu_tru"]["thu_muc"], "du_lieu_kiem_chung")
H = A.H
random.seed(7)
n_cases = int(sys.argv[2]) if len(sys.argv) > 2 else 300
ev = BT.fomc_events()
cases = []
for sym, prefix in (("XAUUSDT", "xau"), ("BTCUSDT", "btcusdt"), ("ETHUSDT", "ethusdt"), ("BNBUSDT", "bnbusdt"), ("SOLUSDT", "solusdt")):
    c = BT.load(cache, prefix)
    ac = asset_config(cfg, sym)
    ends = [i for i in range(24 * 260, len(c) - 1) if (c[i]["t"] + H) % (4 * H) == 0]
    picked = []
    for i in random.sample(ends, min(len(ends), n_cases * 4)):
        k1h = c[i - 99:i + 1]
        h4 = [x for x in A.resample(c[:i + 1], 4) if x["t"] + 4 * H <= c[i]["t"] + H][-300:]
        d1 = [x for x in A.resample(c[:i + 1], 24) if x["t"] + 24 * H <= c[i]["t"] + H][-400:]
        now = c[i]["t"] + H + 60_000
        price = c[i + 1]["o"]
        evs = [e for e in ev if abs(e[0] - now) < 120 * H]
        step = 0.001 if sym != "BNBUSDT" else 0.01
        r = CG.analyze(sym, k1h, h4, d1, price, now, evs, ac["luat"], ac["rui_ro"], step=step, mmr=0.025, name=sym)
        strip = lambda k: [[x["t"], x["o"], x["h"], x["l"], x["c"]] for x in k]  # noqa: E731
        picked.append({"sym": sym, "kind": ac["loai"], "now": now, "price": price, "step": step, "events": evs,
                      "risk": ac["rui_ro"], "k1h": strip(k1h), "k4h": strip(h4), "k1d": strip(d1),
                      "out": {k: r.get(k) for k in ("trang_thai", "huong", "diem", "ke_hoach", "kich_hoat", "lech_atr", "atr_1h", "ema50_h4", "canh_bao")}})
    rare = [x for x in picked if x["out"]["trang_thai"] not in ("ĐỨNG NGOÀI", "CHỜ NHỊP HỒI", "CHỜ KÍCH HOẠT")]
    common = [x for x in picked if x not in rare]
    cases += rare[:n_cases // 10] + common[:max(0, n_cases // 5 - len(rare[:n_cases // 10]))]
with open(sys.argv[1], "w", encoding="utf-8") as f:
    json.dump(cases, f, ensure_ascii=False)
from collections import Counter  # noqa: E402
print(len(cases), "ca", Counter(x["out"]["trang_thai"] for x in cases))
