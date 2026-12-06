import pickle, numpy as np, pandas as pd
R=pickle.load(open("/tmp/claude-0/bd/ev.pkl","rb")); d=pickle.load(open("/tmp/claude-0/bd/d.pkl","rb"))
C=0.003; rng=np.random.default_rng(2)
def sim(r, side, k=2.0, tp=2.0, H=24):
    hi,lo,cc=R[r][24],R[r][25],R[r][26]; e=d.ent.iat[r]; a=max(d.atrp.iat[r],0.002)*e*k; c=C*e/a
    for j in range(H):
        if side==1:
            if lo[j]<=e-a: return -1-c
            if hi[j]>=e+tp*a: return tp-c
        else:
            if hi[j]>=e+a: return -1-c
            if lo[j]<=e-tp*a: return tp-c
    return side*(cc[H-1]-e)/a-c
def ci(x,g):
    s=pd.DataFrame({"x":x,"g":g}).groupby("g").x.agg(["sum","count"]);S,N=s["sum"].values,s["count"].values;n=len(S)
    b=[S[j].sum()/N[j].sum() for j in (rng.integers(0,n,n) for _ in range(500))];return np.percentile(b,[2.5,97.5])
liq=(d.v24>=20e6).values
def chay(mask, side_of, ten, **kw):
    idx=np.flatnonzero(mask)
    if len(idx)>6000: idx=np.sort(rng.choice(idx,6000,replace=False))
    x=np.array([sim(i, side_of(i), **kw) for i in idx]); g=d.gd.values[idx]; ng=d.ngay.values[idx]
    o=[]
    for G in "AB":
        m=g==G
        if m.sum()<30: o.append(f"{G}: n={m.sum()}"); continue
        lo,hi=ci(x[m],ng[m]); o.append(f"{G}: n={m.sum():5d} {x[m].mean():+.3f}R [{lo:+.2f},{hi:+.2f}] thắng={np.mean(x[m]>0)*100:.0f}%")
    print(f"{ten:52s} | "+" | ".join(o))
D=d.d.values
for nm,f in (("THEO hướng",lambda i:D[i]),("NGƯỢC hướng",lambda i:-D[i])):
  for dd,t in ((1,"bắt đầu tăng"),(-1,"bắt đầu giảm")):
    print(f"\n== {nm} – {t} (cắt lỗ 2 ATR, chốt 2R, giữ 24h)")
    b=liq&(D==dd)
    chay(b,f,"tất cả")
    for th in (0.08,0.12): chay(b&(np.abs(d.r4.values)>=th),f,f"|4h|≥{th:.0%}")
    chay(b&(d.vs4.values>=3),f,"vol 4h ≥3x")
    chay(b&(d.btc24.values*dd<0),f,"BTC ngược hướng")
    chay(b&(d.r7.values*dd<-0.1),f,"7 ngày ngược hướng")
