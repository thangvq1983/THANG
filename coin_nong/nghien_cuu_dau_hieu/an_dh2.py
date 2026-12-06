import pickle, numpy as np, pandas as pd
cols, rows = pickle.load(open("obs2.pkl","rb")); d = pd.DataFrame(rows, columns=cols)
d["ngay"] = d.t // 86_400_000; CUT = pd.Timestamp("2025-07-01").value // 1_000_000; d["gd"] = np.where(d.t < CUT, "A", "B")
d["ret4"] = d.c4/d.ent-1; d["ret24"]=d.c24/d.ent-1
for k in ["r24","vsurge","f"]: d["p_"+k] = d.groupby("t")[k].rank(pct=True)
h12 = ((d.t // 3_600_000) % 24 == 12)
d["fpay"] = np.where(h12, d.f.fillna(0), 0.0)   # 1 kỳ funding trong 4h nếu quyết định lúc 12:00 (xấp xỉ)
F4,F24 = pickle.load(open("fund4.pkl","rb")); d["short4"] = -d.ret4 - 0.0012 + F4
rng = np.random.default_rng(2)
def ci(x, g, B=500):
    s = pd.DataFrame({"x": x, "g": g}).groupby("g").x.agg(["sum","count"]); S, N = s["sum"].values, s["count"].values; n=len(S)
    bs=[S[j].sum()/N[j].sum() for j in (rng.integers(0,n,n) for _ in range(B))]; return np.percentile(bs,[2.5,97.5])
s1 = d.p_r24 >= 0.9; s2 = d.p_vsurge >= 0.9; s3 = d.p_f <= 0.1
d["dem"] = s1.astype(int)+s2.astype(int)+s3.astype(int)
for ten, m in [("mốc mọi coin", d.ent>0), ("S1 top tăng 24h", s1), ("S2 volume đột biến", s2), ("S3 funding âm nhất", s3), ("≥1 dấu hiệu", d.dem>=1), ("≥2 dấu hiệu", d.dem>=2), ("cả 3", d.dem==3)]:
    out = f"{ten:22s}"
    for g in "AB":
        x = d[m & (d.gd==g)]; lo,hi = ci(x.short4.values, x.ngay.values); l2,h2 = ci(x.ret4.values, x.ngay.values)
        out += f" | {g} n={len(x):6d} giá 4h sau {x.ret4.mean()*100:+.2f}% [{l2*100:+.2f},{h2*100:+.2f}] P(↓)={(x.ret4<0).mean()*100:.0f}% · short sau phí+funding {x.short4.mean()*100:+.2f}% [{lo*100:+.2f},{hi*100:+.2f}]"
    print(out)
