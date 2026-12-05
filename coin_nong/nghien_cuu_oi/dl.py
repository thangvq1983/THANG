import pickle, datetime as dt, os, io, zipfile, requests, concurrent.futures as cf, time
R=pickle.load(open('/tmp/claude-0/hot/rows.pkl','rb'))
need=set()
for r in R:
    d=dt.datetime.fromtimestamp(r['t']/1000,dt.timezone.utc).date()
    need.add((r['sym'],d)); need.add((r['sym'],d-dt.timedelta(days=1)))
sess=requests.Session(); OUT='/tmp/claude-0/oi/met'
def one(x):
    sym,b=x; p=f'{OUT}/{sym}_{b}.csv'
    if os.path.exists(p): return
    for k in range(4):
        try:
            r=sess.get(f'https://data.binance.vision/data/futures/um/daily/metrics/{sym}/{sym}-metrics-{b}.zip',timeout=60); break
        except Exception: r=None; time.sleep(2*(k+1))
    txt=''
    if r is not None and r.status_code==200:
        z=zipfile.ZipFile(io.BytesIO(r.content)); txt=z.read(z.namelist()[0]).decode()
    open(p,'w').write(txt)
print(len(need),flush=True)
with cf.ThreadPoolExecutor(40) as ex:
    for k,_ in enumerate(ex.map(one,sorted(need))):
        if k%1000==0: print(k,flush=True)
print('xong')
