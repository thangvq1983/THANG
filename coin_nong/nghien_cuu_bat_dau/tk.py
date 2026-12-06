import pickle, numpy as np, pandas as pd, json
d=pickle.load(open("/tmp/claude-0/bd/d.pkl","rb"))
so_ngay=(d.t.max()-d.t.min())/86400000
for th in (0.08,0.10,0.12):
  for dd in (1,-1):
    out={}
    for g in "AB":
        x=d[(d.v24>=20e6)&(d.d==dd)&(d.r4.abs()>=th)&(d.gd==g)]
        r=dd*x.r24h
        out[g]=dict(n=len(x), tiep10=round(float((dd*np.where(dd==1,x.mx24,x.mn24)>=0.10).mean()),3),
           quay10=round(float((dd*np.where(dd==1,x.mn24,x.mx24)<=-0.10).mean()),3),
           cung_huong24=round(float((r>0).mean()),3), tv24=round(float(np.median(x.r24h))*100,2))
    n=sum(o["n"] for o in out.values())
    print(th, dd, f"{n/so_ngay:.1f}/ngày", out)
