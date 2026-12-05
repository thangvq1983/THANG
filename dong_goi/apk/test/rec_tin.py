import json, os, sys, time
sys.path.insert(0, "/home/user/thang")
from coin_nong import tin_tuc as TN
OUT = sys.argv[1]
raw = {}
def g(url, params):
    d = TN.TinTuc._get(url, params)
    raw[str(params["catalogId"])] = d
    return d
T = TN.TinTuc(get_json=g)
now = int(time.time() * 1000)
T.lay(now)
# thêm bài giả để phủ mọi nhánh (hủy spot đang trong cửa sổ, chờ, futures, niêm yết)
fake = [("f1", now - 45 * 60000, "Binance Will Delist ACT, BTW & MOVE on 2026-12-20", 161),
        ("f2", now - 10 * 60000, "Binance Will Delist UAI and GAS on 2026-12-21", 161),
        ("f3", now - 300 * 60000, "Binance Futures Will Delist USDⓈ-Margined OUSDT and CKBUSDT Perpetual Contracts", 161),
        ("f4", now - 3 * 60000, "Binance Will List Pepe (PEPE) and Bonk (BONK) with Seed Tag Applied", 48)]
for c, t, title, muc in fake:
    T.bai[c] = {"t": t, "title": title, "muc": muc, "code": c}
perps = {"ACTUSDT", "BTWUSDT", "MOVEUSDT", "UAIUSDT", "GASUSDT", "OUSDT", "CKBUSDT", "1000PEPEUSDT", "1000BONKUSDT", "BTCUSDT"}
gia = {s: 1.2345 for s in perps}
ev = T.su_kien(perps, gia, 1000, 1, now)
json.dump({"now": now, "raw": raw, "fake": fake, "ev": ev, "tom_tat": T.tom_tat()}, open(f"{OUT}/_tin.json", "w"), ensure_ascii=False)
print(len(ev))
