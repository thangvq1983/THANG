import sys, os, numpy as np
exec(open('../nghien_cuu_giam_sau/an5_vao_som.py').read().split("res={}")[0])
def sim2(a,fr,j,e,tp,sl_pct=0.2,max_h=72):
    sl=e*(1-sl_pct); risk=e-sl; end=min(len(a),j+max_h)
    for jj in range(j,end):
        o,h,l,c=a[jj,1:5]; hit=None
        if l<=sl: hit=min(o,sl)
        elif tp and h>=e*(1+tp): hit=e*(1+tp)
        if hit is None and jj==end-1: hit=c
        if hit is not None:
            return (hit-e-e*FEE-R.funding_sum(fr,a[j,0],a[jj,0]+H)*e)/risk
res={}
for sym,(a,fr) in data.items():
    if sym=='BTCUSDT' or len(a)<24*14: continue
    c,t=a[:,4],a[:,0]; last=-10**9
    for i in range(24*7,len(a)-1):
        if t[i]-t[i-24]!=24*H: continue
        if c[i]/c[i-24]-1<=-0.2 and i-last>72:
            last=i; bt=btc24(t[i])
            if bt is not None and bt<-0.03:
                for tp in (None,0.05,0.08,0.10,0.15,0.20):
                    r=sim2(a,fr,i+1,a[i+1,1],tp)
                    if r is not None: res.setdefault(tp,[]).append((t[i],r))
D=86400000
for k,v in res.items():
    o=[]
    for nm,sel in (('trước',[x for x in v if x[0]<SPLIT]),('sau',[x for x in v if x[0]>=SPLIT])):
        y=np.array([x[1] for x in sel]); days={}
        for tt,x in sel: days.setdefault(tt//D,[]).append(x)
        o.append(f"{nm}: thắng {np.mean(y>0)*100:3.0f}% {y.mean():+.3f}R theo ngày {np.mean([np.mean(z) for z in days.values()]):+.3f}R")
    print(f"TP {('giữ 72h (hiện tại)' if k is None else f'+{int(k*100)}%'):20s} "+' | '.join(o))
