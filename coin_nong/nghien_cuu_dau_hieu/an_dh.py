import pickle, numpy as np, pandas as pd, sys
cols, rows = pickle.load(open("obs2.pkl","rb"))
d = pd.DataFrame(rows, columns=cols)
d["ngay"] = d.t // 86_400_000
CUT = pd.Timestamp("2025-07-01").value // 1_000_000
d["gd"] = np.where(d.t < CUT, "A", "B")
for h in (4, 24, 72):
    d[f"ret{h}"] = d[f"c{h}"]/d.ent - 1
    d[f"ex{h}"] = d[f"ret{h}"] - d.groupby("t")[f"ret{h}"].transform("mean")
# phân vị theo từng thời điểm (so với cả thị trường lúc đó)
for k in ["r4","r24","r7","r30","xe20d","xe50","xe20","rsi","taker24","taker4","vsurge","pos30","pos7","atrp","f"]:
    d["p_"+k] = d.groupby("t")[k].rank(pct=True)
rng = np.random.default_rng(1)
def ci(x, g, B=400):
    s = pd.DataFrame({"x": x, "g": g}).groupby("g").x.agg(["sum","count"])
    S, N = s["sum"].values, s["count"].values; n = len(S)
    if n < 20: return (np.nan, np.nan)
    bs = []
    for _ in range(B):
        j = rng.integers(0, n, n); bs.append(S[j].sum()/N[j].sum())
    return np.percentile(bs, [2.5, 97.5])
def do(ten, m, out):
    r = {"ten": ten}
    for gd in "AB":
        x = d[m & (d.gd == gd)]
        r[gd] = {"n": len(x)}
        for h in (4, 24, 72):
            lo, hi = ci(x[f"ret{h}"].values, x.ngay.values)
            elo, ehi = ci(x[f"ex{h}"].values, x.ngay.values)
            r[gd][h] = dict(up=float((x[f"ret{h}"] > 0).mean()), ret=float(x[f"ret{h}"].mean()), ci=(lo, hi),
                            ex=float(x[f"ex{h}"].mean()), eci=(elo, ehi), exup=float((x[f"ex{h}"] > 0).mean()))
    out.append(r)
out = []
do("Mốc: mọi coin", d.ent > 0, out)
for k, ten in [("r4","tăng 4h"),("r24","tăng 24h"),("r7","tăng 7 ngày"),("r30","tăng 30 ngày"),("xe20d","so EMA 20 ngày"),("xe50","so EMA50 1h"),
               ("rsi","RSI 1h"),("taker24","mua chủ động 24h"),("taker4","mua chủ động 4h"),("vsurge","volume so TB 7 ngày"),("pos30","vị trí biên độ 30 ngày"),
               ("pos7","vị trí biên độ 7 ngày"),("atrp","biến động 1h"),("f","funding")]:
    do(f"{ten}: top 10%", d["p_"+k] >= 0.9, out); do(f"{ten}: đáy 10%", d["p_"+k] <= 0.1, out)
for m, ten in [(d.rsi >= 75, "RSI 1h ≥ 75"), (d.rsi <= 25, "RSI 1h ≤ 25"), (d.pos30 >= 0.98, "sát đỉnh 30 ngày"), (d.pos30 <= 0.02, "sát đáy 30 ngày"),
               (d.r24 >= 0.3, "tăng ≥30%/24h"), (d.r24 <= -0.2, "giảm ≥20%/24h"), (d.f >= 0.0005, "funding ≥ 0,05%"), (d.f <= -0.0005, "funding ≤ −0,05%"),
               ((d.vsurge >= 3) & (d.r4 > 0.03), "volume x3 + tăng 4h > 3%"), ((d.vsurge >= 3) & (d.r4 < -0.03), "volume x3 + giảm 4h > 3%"),
               ((d.xe20d > 0) & (d.xe50 < 0), "trên EMA20 ngày nhưng gãy EMA50 1h"), ((d.xe20d < 0) & (d.xe50 > 0), "dưới EMA20 ngày nhưng vượt EMA50 1h")]:
    do(ten, m, out)
pickle.dump(out, open("kq_dh.pkl", "wb"))
f = lambda v: "   –  " if v is None or v != v else f"{v*100:+.2f}"
for r in out:
    s = f"{r['ten'][:38]:38s}"
    for gd in "AB":
        s += f" | {gd} n={r[gd]['n']:6d}"
        for h in (4, 24, 72):
            q = r[gd][h]; sig = "*" if (q["eci"][0] > 0 or q["eci"][1] < 0) else " "
            s += f" {h}h↑{q['up']*100:3.0f}% ex{f(q['ex'])}{sig}"
    print(s)
