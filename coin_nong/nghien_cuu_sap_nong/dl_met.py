import numpy as np, json, datetime as dt, random, os, io, zipfile, requests, concurrent.futures as cf, time
R=np.load('/tmp/claude-0/pre/huong_10s.npy'); S=json.load(open('/tmp/claude-0/pre/syms.json'))
random.seed(7)
days={(int(r[-1]),dt.datetime.fromtimestamp(r[0]/1000,dt.timezone.utc).date()) for r in R}
keep=set(random.sample(sorted(days),int(len(days)*0.4)))
json.dump(sorted([[a,str(b)] for a,b in keep]),open('/tmp/claude-0/pre/keep.json','w'))
need=set()
for a,b in keep: need.add((a,b)); need.add((a,b-dt.timedelta(days=1)))
months={(a,f"{b.year}-{b.month:02d}") for a,b in need}
sess=requests.Session(); OUT='/tmp/claude-0/met'
def get(url):
    for k in range(4):
        try: return sess.get(url,timeout=60)
        except Exception: time.sleep(2*(k+1))
def one(x):
    a,b=x; sym=S[a]; p=f'{OUT}/{sym}_{b}.csv'
    if os.path.exists(p): return
    r=get(f'https://data.binance.vision/data/futures/um/daily/metrics/{sym}/{sym}-metrics-{b}.zip')
    txt='' if (r is None or r.status_code!=200) else zipfile.ZipFile(io.BytesIO(r.content)).read(zipfile.ZipFile(io.BytesIO(r.content)).namelist()[0]).decode()
    open(p,'w').write(txt)
def onef(x):
    a,ym=x; sym=S[a]; p=f'{OUT}/F_{sym}_{ym}.csv'
    if os.path.exists(p): return
    r=get(f'https://data.binance.vision/data/futures/um/monthly/fundingRate/{sym}/{sym}-fundingRate-{ym}.zip')
    txt='' if (r is None or r.status_code!=200) else zipfile.ZipFile(io.BytesIO(r.content)).read(zipfile.ZipFile(io.BytesIO(r.content)).namelist()[0]).decode()
    open(p,'w').write(txt)
print(len(need),'file metrics',len(months),'file funding',flush=True)
t=time.time()
with cf.ThreadPoolExecutor(40) as ex:
    for k,_ in enumerate(ex.map(onef,sorted(months))): pass
print('funding xong',time.time()-t,flush=True)
with cf.ThreadPoolExecutor(40) as ex:
    for k,_ in enumerate(ex.map(one,sorted(need))):
        if k%5000==0: print(k,time.time()-t,flush=True)
print('xong',time.time()-t)
