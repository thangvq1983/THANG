# Hướng biến động: với coin "sắp biến động mạnh", giá chạm +X% trước hay -X% trước (24h)?
import numpy as np, sys, os, json, pickle
sys.path.insert(0,'/home/user/thang')
src=open('/tmp/claude-0/pre/sim.py').read().split("# điểm mọi coin")[0]
exec(src)                                 # data, feats(), roll_* , btc
M=json.load(open('/home/user/thang/coin_nong/mo_hinh_sap_nong.json'))
thr=[b['tu'] for b in M['bins'] if abs(b['phan_vi'][0]-0.9)<1e-9][0]     # top 10% điểm
X_PCT=float(sys.argv[1]) if len(sys.argv)>1 else 0.10
rows=[]
SYMS=sorted(data)
for sym,(a,fr) in data.items():
    if len(a)<24*40: continue
    s,at,r24=feats(a); t,o,h,l,c,qv,tb=[a[:,k] for k in range(7)]; n=len(a)
    v=qv; e20=R.ema(c,20); e50=R.ema(c,50); e200=R.ema(c,200)
    hi24=roll_max(h,24); lo24=roll_min(l,24); v1=v; tb1=tb
    cand=np.flatnonzero((s>=thr)&(r24>=-0.10)&(r24<0.30))
    cand=cand[(cand%2==0)&(cand<n-25)&(cand>=720)]
    for i in cand:
        up=c[i]*(1+X_PCT); dn=c[i]*(1-X_PCT); lab=None; hit=None
        for j in range(i+1,i+25):
            u=h[j]>=up; d=l[j]<=dn
            if u and d: lab=-1;break
            if u: lab=1;hit=j;break
            if d: lab=0;hit=j;break
        if lab is None or lab==-1: lab=-1 if lab==-1 else -2       # -1 mơ hồ, -2 không chạm
        rng=hi24[i]-lo24[i]
        f=[c[i]/c[i-1]-1, c[i]/c[i-4]-1, c[i]/c[i-24]-1, c[i]/c[i-168]-1,
           (c[i]-lo24[i])/rng if rng>0 else 0.5, c[i]/e20[i]-1, e20[i]/e50[i]-1, c[i]/e200[i]-1,
           tb[i]/(v[i]+1e-9), tb[i-3:i+1].sum()/(v[i-3:i+1].sum()+1e-9), tb[i-23:i+1].sum()/(v[i-23:i+1].sum()+1e-9),
           v[i]/(v[i-24:i].mean()+1e-9), (h[i]-max(o[i],c[i]))/(h[i]-l[i]+1e-12), (min(o[i],c[i])-l[i])/(h[i]-l[i]+1e-12),
           (h[i-3:i+1].max()-c[i])/c[i], (c[i]-l[i-3:i+1].min())/c[i], s[i]]
        rows.append([t[i],lab]+f+[c[i+24]/c[i]-1, SYMS.index(sym)])
RR=np.array(rows); np.save(f"/tmp/claude-0/pre/huong_{int(X_PCT*100)}s.npy",RR); json.dump(SYMS,open("/tmp/claude-0/pre/syms.json","w")); print(RR.shape,{k:int((RR[:,1]==k).sum()) for k in (1,0,-1,-2)})
