import json, numpy as np, datetime as dt, os, random, statistics as st
exec(open('/tmp/claude-0/ann/an.py').read().split('res=[]')[0])     # series(), E, LEN
SPLIT=1751328000000; COST=0.003
def funding(sym,t0,t1):
    tot=0.0; miss=True
    for ym in {dt.datetime.fromtimestamp(x/1000,dt.timezone.utc).strftime('%Y-%m') for x in (t0,t1)}:
        p=f'/tmp/claude-0/ann/f/{sym}_{ym}.csv'
        if not os.path.exists(p): continue
        for line in open(p).read().splitlines()[1:]:
            q=line.split(',')
            try:
                ft=int(q[0]); r=float(q[2]); miss=False
                if t0<ft<=t1: tot+=r
            except Exception: pass
    return tot, miss
def trade(e,a,side,d,h,sl):
    T=e['t']//60000*60000; ts=a[:,0]; i=np.searchsorted(ts,T+d*60000)
    if i>=len(a) or ts[i]!=T+d*60000: return None
    ent=a[i,1]; end=T+(d+h)*60000; stop=ent*(1-side*sl) if sl else None; ex=None; tx=end
    j=i
    while j<len(a) and ts[j]<end:
        o,hh,ll,c=a[j,1:5]
        if stop is not None and ((side<0 and hh>=stop) or (side>0 and ll<=stop)):
            ex=(max(o,stop) if side<0 else min(o,stop)); tx=ts[j]+60000; break
        j+=1
    if ex is None:
        if j==0 or ts[j-1]<end-120000: return None
        ex=a[j-1,4]
    f,miss=funding(e['sym'],T+d*60000,tx)
    return side*(ex/ent-1)-COST-side*f, miss, f
def run(name,evs,side,d,h,sl):
    rs=[]
    for e in evs:
        a=series(e['sym'],e['t'])
        if len(a)<1000: continue
        r=trade(e,a,side,d,h,sl)
        if r: rs.append((e['t'],r[0],r[1],r[2]))
    out=[]
    for lab,cond in (('trong',lambda t:t<SPLIT),('ngoài',lambda t:t>=SPLIT),('tất cả',lambda t:True)):
        v=[x for x in rs if cond(x[0])]
        if not v: continue
        R=[x[1] for x in v]
        cl={}
        for x in v: cl.setdefault(x[0]//60000,[]).append(x[1])
        cm=[np.mean(c) for c in cl.values()]; random.seed(1)
        bs=sorted(np.mean(random.choices(cm,k=len(cm))) for _ in range(2000))
        out.append(f'{lab}: TB {np.mean(R)*100:+5.1f}% TV {np.median(R)*100:+5.1f}% thắng {np.mean(np.array(R)>0)*100:3.0f}% n={len(R)}/{len(cl)} tb | KTC90 [{bs[100]*100:+.1f}, {bs[1900]*100:+.1f}]')
    fu=[x[3] for x in rs]; miss=sum(x[2] for x in rs)
    print(f'{name} vào+{d}p giữ {h//60}h SL {sl*100 if sl else 0:.0f}% | funding TB {np.mean(fu)*100:+.2f}% (thiếu {miss}) || '+' || '.join(out))
bad=[e for e in E if e['typ']=='HUY_SPOT']; badall=[e for e in E if LEN[e['typ']]<0]; good=[e for e in E if LEN[e['typ']]>0]
for evs,nm in ((bad,'SHORT hủy spot'),(badall,'SHORT hủy spot+futures'),(good,'SHORT sau tin tốt')):
    for d in (15,60):
        for h in (240,1440):
            for sl in (0.10,0.20,None):
                run(nm,evs,-1,d,h,sl)
