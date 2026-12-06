# Lịch sử funding Hyperliquid (theo giờ) 2025-06..2026-11 cho các coin có ở cả Binance
import json, time, os, pickle, sys, requests, numpy as np
sys.path.insert(0, "/home/user/thang")
from coin_nong.san_khac import chuan_hoa, khoa_binance
cols, rows = pickle.load(open("/tmp/claude-0/all/obs.pkl", "rb"))
v = {}
for r in rows:
    if r[1] >= 1748736000000: v[r[0]] = v.get(r[0], 0) + r[cols.index("v24")]
bn = {khoa_binance(s): s for s, _ in sorted(v.items(), key=lambda x: -x[1])}
meta = requests.post("https://api.hyperliquid.xyz/info", json={"type": "meta"}, timeout=30).json()
names = [u["name"] for u in meta["universe"]]
pairs = [(n, bn[chuan_hoa(n)]) for n in names if chuan_hoa(n) in bn][:60]
print(len(pairs), flush=True)
S = requests.Session()
for n, s in pairs:
    out = f"/tmp/claude-0/all/hl/{s}.npy"
    if os.path.exists(out): continue
    t0, rs = 1772323200000, []
    while t0 < 1796601600000:
        for a in range(6):
            try:
                r = S.post("https://api.hyperliquid.xyz/info", json={"type": "fundingHistory", "coin": n, "startTime": t0}, timeout=30)
                if r.status_code == 429: time.sleep(10 * (a + 1)); continue
                d = r.json(); break
            except Exception:
                time.sleep(5)
        else:
            d = []
        if not d: break
        rs += [(x["time"], float(x["fundingRate"])) for x in d]
        nt = d[-1]["time"] + 1
        if nt <= t0 or len(d) < 400: break
        t0 = nt
        time.sleep(2.5)
    np.save(out, np.array(sorted(set(rs)), dtype=float) if rs else np.zeros((0, 2)))
    print(s, len(rs), flush=True)
print("xong")
