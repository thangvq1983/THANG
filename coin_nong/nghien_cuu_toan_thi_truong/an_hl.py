# Chênh lệch funding Binance – Hyperliquid (đổi ra 8h) và đồng thuận funding hai sàn: có báo trước giá 24h?
import glob, os, numpy as np
from an import *
H_ = 3_600_000
hl = {os.path.basename(f)[:-4]: np.load(f) for f in glob.glob("/tmp/claude-0/all/hl/*.npy")}
bnf = {}
for s_ in hl:
    p = f"/tmp/claude-0/all/f/{s_}.npy"
    bnf[s_] = np.load(p) if os.path.exists(p) else np.zeros((0, 2))
T0 = 1772323200000 + 2 * 86400000
bn8 = np.full(len(t), np.nan); hl8 = np.full(len(t), np.nan)
for s_, a in hl.items():
    if len(a) < 100: continue
    b = bnf[s_]
    idx = np.flatnonzero((sym == s_) & (t >= T0))
    for i in idx:
        T = t[i]
        m = (a[:, 0] <= T) & (a[:, 0] > T - 8 * H_)
        if m.sum() >= 6: hl8[i] = a[m, 1].mean() * 8
        mb = b[:, 0] <= T
        if mb.sum() >= 2:
            last = b[mb][-1]; prev = b[mb][-2]
            iv = max(1.0, round((last[0] - prev[0]) / H_))
            bn8[i] = last[1] * 8 / iv
ok = ~np.isnan(bn8) & ~np.isnan(hl8)
print("quan sát có cả hai sàn:", ok.sum(), "coin:", len(set(sym[ok])))
sp = bn8 - hl8
MID = 1786000000000   # ~2026-08-06: chia đôi giai đoạn
KQ2 = []
def bao2(ten, mask, side):
    out = []; rec = {"ten": ten, "huong": "LONG" if side > 0 else "SHORT"}
    for nm, pm in (("nửa đầu", t < MID), ("nửa sau", t >= MID)):
        m = mask & pm & ok
        key = "A" if nm == "nửa đầu" else "B"
        if m.sum() < 20: out.append(f"{nm}: n={m.sum()}"); rec[key] = None; continue
        p = pnl(side)[m]; d = di[m]; ud = np.unique(d); dm = np.array([p[d == u].mean() for u in ud])
        rng = np.random.default_rng(0); bs = [rng.choice(dm, len(dm)).mean() for _ in range(1000)]
        rec[key] = {"n": int(m.sum()), "ngay": int(len(ud)), "tb_lenh": round(float(p.mean()) * 100, 2), "tb_ngay": round(float(dm.mean()) * 100, 2),
                    "ci": [round(float(np.percentile(bs, 2.5)) * 100, 2), round(float(np.percentile(bs, 97.5)) * 100, 2)]}
        out.append(f"{nm}: n={m.sum()} TB/lệnh={p.mean()*100:+.2f}% TB/ngày={dm.mean()*100:+.2f}% CI[{np.percentile(bs,2.5)*100:+.2f},{np.percentile(bs,97.5)*100:+.2f}]")
    KQ2.append(rec); print(f"{ten:<52}", " | ".join(out))
q = np.nanpercentile(sp[ok], [20, 80])
bao2("Mốc: LONG mọi coin có HL", ok, 1); bao2("Mốc: SHORT mọi coin có HL", ok, -1)
bao2("Binance funding cao hơn HL (top 20%) → SHORT", sp >= q[1], -1)
bao2("Binance funding thấp hơn HL (đáy 20%) → LONG", sp <= q[0], 1)
bao2("Cả hai sàn funding ≥ 0,03%/8h → SHORT", (bn8 >= 0.0003) & (hl8 >= 0.0003), -1)
bao2("Cả hai sàn funding ≤ -0,01%/8h → LONG", (bn8 <= -0.0001) & (hl8 <= -0.0001), 1)
bao2("Hai sàn trái dấu funding → SHORT", (np.sign(bn8) != np.sign(hl8)), -1)
import json
json.dump({"n": int(ok.sum()), "so_coin": len(set(sym[ok])), "ket_qua": KQ2}, open("/tmp/claude-0/all/kq_hl.json", "w"), ensure_ascii=False)
