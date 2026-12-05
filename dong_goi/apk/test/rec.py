import hashlib, json, os, sys, time
sys.path.insert(0, "/home/user/thang")
from binance_client import BinanceFutures
from coin_nong.thi_truong import ThiTruong
from coin_nong import ket_luan as KL
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

def key(path, params):
    q = "&".join(f"{k}={v}" for k, v in (params or {}).items())
    return path + ("?" + q if q else "")

class Rec(BinanceFutures):
    def get(self, path, params=None, weight=1, limiter=None):
        r = super().get(path, params, weight, limiter)
        k = key(path, params)
        with open(os.path.join(OUT, hashlib.sha1(k.encode()).hexdigest() + ".json"), "w") as f:
            json.dump(r, f)
        return r

now = int(time.time() * 1000)
tt = ThiTruong(Rec(fallback_url="https://www.binance.com"))
out = tt.update(now)
res = {"now": now, "out": {k: out[k] for k in ("sap_nong", "dang_nong", "da_nong", "giam_sau", "btc24", "so_coin")}}
syms = [r["sym"] for lst in ("dang_nong", "da_nong", "giam_sau", "sap_nong") for r in out[lst][:4]] + ["BTCUSDT"]
ct = {}
for s in syms:
    c = tt.chi_tiet(s)
    c["ket_luan"] = KL.ket_luan(c.get("info"), c.get("luc_mua_ban"), [], c.get("ema20_1h"), c.get("gia"))
    ct[s] = c
res["chi_tiet"] = ct
json.dump(res, open(os.path.join(OUT, "_python.json"), "w"), ensure_ascii=False, default=str)
print(now, len(out["tat_ca"]), [len(out[k]) for k in ("sap_nong","dang_nong","da_nong","giam_sau")], syms)
