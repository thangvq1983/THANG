import pickle, numpy as np, pandas as pd, itertools
R=pickle.load(open("/tmp/claude-0/bd/ev.pkl","rb"))
cols="sym t d r4 r24 r7 v24 vs4 tk4 atrp btc24 fl ent r4h r24h r72h f4 f24 mx72 mn72 mx24 mn24 hi4 lo4".split()
d=pd.DataFrame([r[:24] for r in R],columns=cols)
CUT=pd.Timestamp("2025-07-01").value//10**6; d["gd"]=np.where(d.t<CUT,"A","B"); d["ngay"]=d.t//86400000
C=0.003
# theo hướng chuyển động (follow): lãi = d*ret - phí - d*funding
for h,f in (("r4h","f4"),("r24h","f24")):
    d["fo_"+h]=d.d*d[h]-C-d.d*d[f]
# mô phỏng lệnh theo hướng: cắt lỗ 2 ATR, chốt 2R, giữ 24h
def sim(r, side, k=2.0, tp=2.0, H=24):
    hi,lo,cc=R[r][24],R[r][25],R[r][26]; e=d.ent.iat[r]; a=d.atrp.iat[r]*e*k
    for j in range(H):
        if side==1:
            if lo[j]<=e-a: return -1-C*e/a
            if hi[j]>=e+tp*a: return tp-C*e/a
        else:
            if hi[j]>=e+a: return -1-C*e/a
            if lo[j]<=e-tp*a: return tp-C*e/a
    return side*(cc[H-1]-e)/a-C*e/a
rng=np.random.default_rng(1)
def ci(x,g):
    s=pd.DataFrame({"x":x,"g":g}).groupby("g").x.agg(["sum","count"]);S,N=s["sum"].values,s["count"].values;n=len(S)
    b=[S[j].sum()/N[j].sum() for j in (rng.integers(0,n,n) for _ in range(500))];return np.percentile(b,[2.5,97.5])
def bao(m,col,ten):
    out=[]
    for g in "AB":
        x=d[m&(d.gd==g)]
        if len(x)<30: out.append(f"{g}: n={len(x)}"); continue
        lo,hi=ci(x[col].values,x.ngay.values)
        out.append(f"{g}: n={len(x):5d} tb={x[col].mean()*100:+.2f}% [{lo*100:+.2f},{hi*100:+.2f}] thắng={np.mean(x[col]>0)*100:.0f}%")
    print(f"{ten:55s} | "+" | ".join(out))
liq=d.v24>=20e6
for dd,nm in ((1,"BẮT ĐẦU TĂNG → LONG theo"),(-1,"BẮT ĐẦU GIẢM → SHORT theo")):
    print("\n====",nm)
    base=(d.d==dd)&liq
    for col in ("fo_r4h","fo_r24h"):
        bao(base,col,f"tất cả ({col})")
        for th in (0.08,0.12,0.20): bao(base&(d.r4.abs()>=th),col,f"  |r4|≥{th:.0%}")
        for v in (3,6): bao(base&(d.vs4>=v),col,f"  vol 4h ≥{v}x")
        bao(base&(d.btc24*dd>0),col,"  BTC cùng hướng")
        bao(base&(d.btc24*dd<0),col,"  BTC ngược hướng")
        bao(base&((d.tk4-0.5)*dd>0.03),col,"  mua/bán chủ động cùng hướng mạnh")
        bao(base&(d.r7*dd>0.1),col,"  đã chạy 7 ngày cùng hướng >10%")
        bao(base&(d.r7*dd<-0.1),col,"  7 ngày ngược hướng (đảo chiều)")
        bao(base&(d.fl*dd<0),col,"  funding ngược đám đông")
pickle.dump(d,open("/tmp/claude-0/bd/d.pkl","wb"))
