# Thêm đặc trưng phái sinh (OI, long/short, taker, funding) cho các thời điểm "sắp biến động" và kiểm tra hướng
import numpy as np, json, datetime as dt, os, bisect
R=np.load('/tmp/claude-0/pre/huong_10s.npy'); S=json.load(open('/tmp/claude-0/pre/syms.json'))
keep={(a,b) for a,b in json.load(open('/tmp/claude-0/pre/keep.json'))}
MET='/tmp/claude-0/met'; cache={}; fcache={}
def met(sym,day):
    k=(sym,day)
    if k not in cache:
        rows=[]
        p=f'{MET}/{sym}_{day}.csv'
        if os.path.exists(p):
            for line in open(p).read().splitlines()[1:]:
                q=line.split(',')
                try:
                    ts=int(dt.datetime.strptime(q[0],'%Y-%m-%d %H:%M:%S').replace(tzinfo=dt.timezone.utc).timestamp()*1000)
                    rows.append((ts,)+tuple(float(x) if x else np.nan for x in q[2:8]))
                except Exception: pass
        cache[k]=rows
    return cache[k]
def fund(sym,ym):
    k=(sym,ym)
    if k not in fcache:
        out=[]; p=f'{MET}/F_{sym}_{ym}.csv'
        if os.path.exists(p):
            for line in open(p).read().splitlines()[1:]:
                q=line.split(',')
                try: out.append((int(q[0]),float(q[2])))
                except Exception: pass
        fcache[k]=sorted(out)
    return fcache[k]
out=[]
for r in R:
    a=int(r[-1]); t=int(r[0]); d=dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).date()
    if (a,str(d)) not in keep: continue
    sym=S[a]; T=t+3_600_000
    ser=sorted(met(sym,str(d-dt.timedelta(days=1)))+met(sym,str(d)))
    ser=[x for x in ser if x[0]<=T]
    if len(ser)<60: continue
    ts=[x[0] for x in ser]
    def at(h):
        j=bisect.bisect_right(ts,T-h*3_600_000)-1
        return ser[j] if j>=0 else None
    now=ser[-1]
    if T-now[0]>30*60_000: continue
    p4,p24=at(4),at(24)
    tk=[x[6] for x in ser[-12:]]; tk4=[x[6] for x in ser[-48:]]
    fl=fund(sym,f'{d.year}-{d.month:02d}'); fj=[x for x in fl if x[0]<=T]
    f=[np.log(now[1]/p4[1]) if p4 and p4[1] else np.nan, np.log(now[1]/p24[1]) if p24 and p24[1] else np.nan,
       now[4], now[3], now[5],                                   # top position, top account, global account
       now[4]-p24[4] if p24 else np.nan, now[5]-p24[5] if p24 else np.nan,
       np.nanmean(tk), np.nanmean(tk4), fj[-1][1] if fj else np.nan, now[4]/now[5] if now[5] else np.nan]
    out.append(list(r[:-1])+f)
O=np.array(out,dtype=float); np.save('/tmp/claude-0/pre/huong_ps.npy',O); print(O.shape, np.isnan(O[:,-11:]).mean(0).round(3))
