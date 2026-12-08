# Tạo ca cho ScalpingTest.java (dữ liệu thật của nhiều coin + ca biên) và kết quả Python: python3 rec_scalping.py <thư mục>
# So sánh: java ... ScalpingTest <thư mục>/cases.json <thư mục>/java.json ; python3 so_sanh_tin_hieu.py <thư mục>
import copy, json, os, random, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, ROOT)
from binance_client import BinanceFutures
from coin_nong import scalping as SC
from coin_nong.tests import test_scalping as TS
D = sys.argv[1]
os.makedirs(D, exist_ok=True)
rnd = random.Random(11)
cases = []
x = SC.Scalper(BinanceFutures(fallback_url="https://www.binance.com"))
for sym in ["EVAAUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "DOGEUSDT", "XRPUSDT", "PEPEUSDT", "1000BONKUSDT", "SUIUSDT", "WIFUSDT"]:
    try:
        r = x.raw(sym)
    except Exception as e:
        print("bỏ", sym, e); continue
    for j in range(4):
        c = copy.deepcopy(r)
        if j == 1: c["depth"] = {"bids": [], "asks": []}
        if j == 2: c["prem"] = {}; c["k1d"] = c["k1d"][-5:]; c["trades"] = []
        if j == 3: c["k1m"] = c["k1m"][-rnd.randint(61, 120):]; c["k1d"] = c["k1d"][-2:]
        cases.append({"raw": c, "cfg": {"phi_taker": rnd.choice([0.05, 0.04, 0.0]), "phi_maker": rnd.choice([0.02, 0.0, -0.005]), "von": 1000, "rui_ro_pct": 0.5}})
for kw in ({}, {"k1d": TS.k1d(10.0, 0.3)}, {"depth": TS.depth(buoc=0.001)}, {"k1m": TS.k1m(bien=0.0002)}, {"k1m": TS.k1m(30)},
           {"depth": TS.depth(tuong=20), "prem": {"markPrice": "1", "lastFundingRate": "0", "nextFundingTime": 240 * 60000 + 120000}},
           {"k1m": TS.k1m(buoc=0.001, mua=0.7)}, {"k1m": TS.k1m(buoc=-0.002, mua=0.2)}):
    cases.append({"raw": TS.raw(**kw), "cfg": TS.CFG})
json.dump(cases, open(os.path.join(D, "cases.json"), "w"))
json.dump([SC.tinh(c["raw"], c["cfg"]) for c in cases], open(os.path.join(D, "py.json"), "w"), ensure_ascii=False)
print(len(cases), "ca")
