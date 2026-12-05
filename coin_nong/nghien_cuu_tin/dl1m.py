import json, os, io, zipfile, requests, datetime as dt, concurrent.futures as cf, time
ev=json.load(open('/tmp/claude-0/ann/events.json')); s=requests.Session()
need=set()
for e in ev:
    d=dt.datetime.fromtimestamp(e['t']/1000,dt.timezone.utc).date()
    for k in (-1,0,1,2): need.add((e['sym'],str(d+dt.timedelta(days=k))))
def one(x):
    sym,day=x; p=f'/tmp/claude-0/ann/m1/{sym}_{day}.csv'
    if os.path.exists(p): return
    for k in range(4):
        try:
            r=s.get(f'https://data.binance.vision/data/futures/um/daily/klines/{sym}/1m/{sym}-1m-{day}.zip',timeout=60); break
        except Exception: time.sleep(2)
    txt=''
    if r.status_code==200:
        z=zipfile.ZipFile(io.BytesIO(r.content)); txt=z.read(z.namelist()[0]).decode()
    open(p,'w').write(txt)
with cf.ThreadPoolExecutor(32) as ex: list(ex.map(one,sorted(need)))
print(len(need),'file')
