import pickle, datetime as dt, numpy as np, os
R=pickle.load(open('/tmp/claude-0/hot/rows.pkl','rb')); SPLIT=1751328000000; H=3600_000
def load(sym,t):
    rows=[]
    d=dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).date()
    for k in (1,0):
        p=f'/tmp/claude-0/oi/met/{sym}_{d-dt.timedelta(days=k)}.csv'
        for line in open(p).read().splitlines()[1:]:
            q=line.split(',')
            try:
                ts=int(dt.datetime.strptime(q[0],'%Y-%m-%d %H:%M:%S').replace(tzinfo=dt.timezone.utc).timestamp()*1000)
                rows.append([ts]+[float(x) if x else np.nan for x in q[2:8]])
            except Exception: pass
    return np.array(sorted(rows)) if rows else np.zeros((0,7))
def at(a,ts):
    i=np.searchsorted(a[:,0],ts,side='right')-1
    return a[i] if i>=0 and ts-a[i,0]<=20*60000 else None
out=[]
for r in R:
    a=load(r['sym'],r['t'])
    if len(a)<50: continue
    T=r['t']+H                      # lúc nến 1h đóng
    now=at(a,T); h4=at(a,T-4*H); h24=at(a,T-24*H)
    if now is None or h4 is None or h24 is None: continue
    w1=a[(a[:,0]>T-H)&(a[:,0]<=T)]; w4=a[(a[:,0]>T-4*H)&(a[:,0]<=T)]
    f=dict(r)
    f['oi24']=now[1]/h24[1]-1 if h24[1]>0 else np.nan
    f['oi4']=now[1]/h4[1]-1 if h4[1]>0 else np.nan
    f['oiv_vol']=now[2]/r['vol24_usdt'] if r['vol24_usdt']>0 else np.nan
    f['taker1']=np.nanmean(w1[:,6]); f['taker4']=np.nanmean(w4[:,6])
    f['top']=now[4]; f['top_d24']=now[4]-h24[4]
    f['glob']=now[5]; f['glob_d24']=now[5]-h24[5]; f['topacc']=now[3]
    out.append(f)
pickle.dump(out,open('/tmp/claude-0/oi/feat.pkl','wb'))
print(len(out),'sự kiện có OI')
F=['oi24','oi4','oiv_vol','taker1','taker4','top','top_d24','glob','glob_d24','topacc','funding']
def tbl(rows,feat):
    v=np.array([x[feat] for x in rows]); ok=~np.isnan(v); rows=[x for x,o in zip(rows,ok) if o]; v=v[ok]
    qs=np.quantile(v,[0.2,0.4,0.6,0.8]); res=[]
    for b in range(5):
        lo=-np.inf if b==0 else qs[b-1]; hi=np.inf if b==4 else qs[b]
        g=[x for x,y in zip(rows,v) if lo<=y<hi] if b<4 else [x for x,y in zip(rows,v) if y>=lo]
        r72=np.array([x['r72'] for x in g if x['r72'] is not None and not np.isnan(x['r72'])])
        mt=np.array([x['max_tang_72'] for x in g]); s1=np.array([x['S1_short_ngay@2.0'] for x in g if x['S1_short_ngay@2.0'] is not None])
        res.append((np.median(v[(v>=lo)&(v<hi)]) if b<4 else np.median(v[v>=lo]), len(g),np.mean(r72<0),np.median(r72),np.mean(mt>=0.2),np.mean(s1)))
    return res
for feat in F:
    print(f'\n== {feat}')
    for lab,c in (('TRONG',lambda x:x['t']<SPLIT),('NGOÀI',lambda x:x['t']>=SPLIT)):
        rr=tbl([x for x in out if c(x)],feat)
        print(f' {lab}: '+' | '.join(f'q{i+1}[{m:.3g}] n{n} giảm72 {g*100:.0f}% tv72 {t*100:+.0f}% squeeze20 {s*100:.0f}% shortR {sr:+.2f}' for i,(m,n,g,t,s,sr) in enumerate(rr)))
