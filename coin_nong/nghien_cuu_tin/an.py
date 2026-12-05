import json, numpy as np, datetime as dt, statistics as st, os
ev=json.load(open('/tmp/claude-0/ann/events.json')); SPLIT=1751328000000; COST=0.003
LEN={'NIEM_YET_SPOT':1,'THEM_EARN':1,'HODLER':1,'LAUNCHPOOL':1,'HUY_SPOT':-1,'HUY_FUTURES':-1}
def series(sym,t):
    rows=[]
    d=dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).date()
    for k in (-1,0,1,2):
        p=f'/tmp/claude-0/ann/m1/{sym}_{d+dt.timedelta(days=k)}.csv'
        for line in open(p).read().splitlines():
            q=line.split(',')
            if q[0][:1].isdigit(): rows.append((int(q[0]),float(q[1]),float(q[2]),float(q[3]),float(q[4])))
    return np.array(sorted(rows))
# loại trùng: cùng coin, cùng chiều, trong 48h -> giữ sự kiện đầu
ev.sort(key=lambda e:e['t']); seen={}; E=[]
for e in ev:
    k=(e['sym'],LEN[e['typ']])
    if k in seen and e['t']-seen[k]<48*3600_000: continue
    seen[k]=e['t']; E.append(e)
res=[]
for e in E:
    a=series(e['sym'],e['t'])
    if len(a)<1000: continue
    T=e['t']//60000*60000; ts=a[:,0]
    def idx(x): 
        i=np.searchsorted(ts,x); return i if i<len(a) and ts[i]==x else None
    i0=idx(T-60000)
    if i0 is None: continue
    p0=a[i0,4]; r={'typ':e['typ'],'sym':e['sym'],'t':e['t'],'dir':LEN[e['typ']]}
    r['truoc_60m']=p0/a[idx(T-3600000),4]-1 if idx(T-3600000) is not None else None
    for d in (1,2,5,15,60):
        ie=idx(T+d*60000)
        if ie is None: continue
        pe=a[ie,1]; r[f'nhay_{d}m']=pe/p0-1
        for h in (60,240,1440,2880):
            ix=idx(T+d*60000+h*60000)
            if ix is not None: r[f'r_{d}_{h}']=a[ix,4]/pe-1
    res.append(r)
json.dump(res,open('/tmp/claude-0/ann/res.json','w'))
def show(group,label):
    print(f'\n=== {label}: {len(group)} sự kiện (trong mẫu {sum(r["t"]<SPLIT for r in group)}, ngoài mẫu {sum(r["t"]>=SPLIT for r in group)})')
    for k in ('truoc_60m','nhay_1m','nhay_5m','nhay_15m','nhay_60m'):
        v=[r[k] for r in group if r.get(k) is not None]; print(f'  {k:10s} trung vị {st.median(v)*100:+6.2f}%  TB {st.mean(v)*100:+6.2f}%')
    for d in (1,5,15,60):
        for h in (60,240,1440,2880):
            out=[]
            for part in (lambda r:r['t']<SPLIT, lambda r:r['t']>=SPLIT):
                v=[r['dir']*r[f'r_{d}_{h}']-COST for r in group if part(r) and r.get(f'r_{d}_{h}') is not None]
                out.append(f'{st.mean(v)*100:+6.2f}% (TV {st.median(v)*100:+5.2f}%, thắng {sum(x>0 for x in v)/len(v)*100:3.0f}%, n={len(v)})' if v else '–')
            print(f'  vào sau {d:2d}p giữ {h/60:4.0f}h: trong mẫu {out[0]} | ngoài mẫu {out[1]}')
show([r for r in res if r['dir']>0],'TIN TỐT (niêm yết spot / Earn / HODLer / Launchpool) – LONG')
show([r for r in res if r['typ']=='NIEM_YET_SPOT'],'riêng NIÊM YẾT SPOT – LONG')
show([r for r in res if r['typ']=='THEM_EARN'],'riêng THÊM VÀO EARN – LONG')
show([r for r in res if r['dir']<0],'TIN XẤU (hủy niêm yết spot / futures) – SHORT')
show([r for r in res if r['typ']=='HUY_SPOT'],'riêng HỦY NIÊM YẾT SPOT – SHORT')
