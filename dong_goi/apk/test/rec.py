import hashlib, json, os, sys, time
sys.path.insert(0, "/home/user/thang")
from binance_client import BinanceFutures
from coin_nong.thi_truong import ThiTruong
from coin_nong import ket_luan as KL
from coin_nong import san_khac as SK
from coin_nong import tong_hop as TH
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

_goc = SK.SanKhac._get
def _get(self, url, post=None):
    k = "SK|" + url + "|" + (json.dumps(post, separators=(",", ":")) if post is not None else "")
    fn = os.path.join(OUT, hashlib.sha1(k.encode()).hexdigest() + ".json")
    try:
        r = _goc(self, url, post)
    except Exception as e:
        json.dump({"__loi__": type(e).__name__}, open(fn, "w"))
        raise
    json.dump(r, open(fn, "w"))
    return r
SK.SanKhac._get = _get

now = int(time.time() * 1000)
tt = ThiTruong(Rec(fallback_url="https://www.binance.com"))
out = tt.update(now)
res = {"now": now, "out": {k: out[k] for k in ("sap_nong", "dang_nong", "da_nong", "giam_sau", "btc24", "so_coin", "tat_ca", "tong_quan", "sap_niem_yet")}}
syms = [r["sym"] for lst in ("dang_nong", "da_nong", "giam_sau", "sap_nong") for r in out[lst][:4]] + ["BTCUSDT", out["tat_ca"][5]["sym"], out["tat_ca"][-1]["sym"]]
ct = {}
for s in syms:
    c = tt.chi_tiet(s)
    c["ket_luan"] = KL.ket_luan(c.get("info"), c.get("luc_mua_ban"), [], c.get("ema20_1h"), c.get("gia"))
    c["quyet_dinh"] = TH.quyet_dinh(c["ket_luan"], (c.get("tong_hop") or {}).get("phieu"))
    ct[s] = c
res["chi_tiet"] = ct
json.dump(res, open(os.path.join(OUT, "_python.json"), "w"), ensure_ascii=False, default=str)
print(now, len(out["tat_ca"]), [len(out[k]) for k in ("sap_nong","dang_nong","da_nong","giam_sau")], syms)
