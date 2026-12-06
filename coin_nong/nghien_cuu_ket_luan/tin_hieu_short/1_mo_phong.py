import sys, pickle, os, io, zipfile, datetime as dt, numpy as np, requests, concurrent.futures as cf
sys.path.insert(0,'/tmp/claude-0/hot'); os.chdir('/tmp/claude-0/hot')
import research as R
data=R.load(); H=3600_000
X=pickle.load(open('/tmp/claude-0/oi/feat.pkl','rb'))
rows=[]
for f in X:
    if f['sym'] not in data: continue
    a,fr=data[f['sym']]; i=f['i']; n=len(a); end=min(n-1,i+72)
    at=R.atr(a)
    pk,pki=a[i,2],i; j0=None
    for j in range(i+1,end):
        if a[j,2]>pk: pk,pki=a[j,2],j
        elif j>pki and a[j,4]<a[pki,3]: j0=j;break
    if j0 is None: continue
    out=dict(sym=f['sym'],t=f['t'],i=i,j=j0,glob0=f['glob'],fund0=f['funding'],vol0=f['vol24_usdt'])
    out['vol_b']=a[j0-23:j0+1,5].sum()
    out['fund_b']=fr[fr[:,0]<=a[j0,0]+H,1][-1] if len(fr) and (fr[:,0]<=a[j0,0]+H).any() else 0.0
    for d in (0,1,2):
        for tp in (1.5,2.0):
            out[f'r{d}_{tp}']=R.sim(a,fr,j0+1+d,-1,pk+0.5*at[j0],tp)
    out['Tb']=int(a[j0,0]+H)
    rows.append(out)
# glob at break
need=set()
for r in rows:
    d=dt.datetime.fromtimestamp(r['Tb']/1000,dt.timezone.utc).date(); need.add((r['sym'],d))
    d2=dt.datetime.fromtimestamp((r['Tb']-1)/1000,dt.timezone.utc).date(); need.add((r['sym'],d2))
OUT='/tmp/claude-0/oi/met'; s=requests.Session()
def one(x):
    sym,b=x;p=f'{OUT}/{sym}_{b}.csv'
    if os.path.exists(p): return
    txt=''
    for k in range(3):
        try:
            q=s.get(f'https://data.binance.vision/data/futures/um/daily/metrics/{sym}/{sym}-metrics-{b}.zip',timeout=60)
            if q.status_code==200: txt=zipfile.ZipFile(io.BytesIO(q.content)).read(zipfile.ZipFile(io.BytesIO(q.content)).namelist()[0]).decode()
            break
        except Exception: pass
    open(p,'w').write(txt)
with cf.ThreadPoolExecutor(32) as ex: list(ex.map(one,sorted(need)))
def glob_at(sym,T):
    d=dt.datetime.fromtimestamp((T-1)/1000,dt.timezone.utc).date(); best=None
    for dd in (d,d+dt.timedelta(days=1)):
        p=f'{OUT}/{sym}_{dd}.csv'
        if not os.path.exists(p): continue
        for line in open(p).read().splitlines()[1:]:
            q=line.split(',')
            try: ts=int(dt.datetime.strptime(q[0],'%Y-%m-%d %H:%M:%S').replace(tzinfo=dt.timezone.utc).timestamp()*1000)
            except Exception: continue
            if ts<=T and T-ts<=20*60000 and q[6]: best=float(q[6])
    return best
for r in rows: r['glob_b']=glob_at(r['sym'],r['Tb'])
pickle.dump(rows,open('/tmp/claude-0/sig/rows.pkl','wb'))
print(len(rows), sum(r['glob_b'] is not None for r in rows))
