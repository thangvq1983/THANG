import json, os, io, zipfile, requests, datetime as dt, concurrent.futures as cf, time
ev=json.load(open('/tmp/claude-0/ann/events.json')); s=requests.Session(); os.makedirs('/tmp/claude-0/ann/f',exist_ok=True)
need=set()
for e in ev:
    d=dt.datetime.fromtimestamp(e['t']/1000,dt.timezone.utc)
    for k in (0,1):
        y,m=d.year+(d.month-1+k)//12,(d.month-1+k)%12+1; need.add((e['sym'],f'{y}-{m:02d}'))
def one(x):
    sym,ym=x; p=f'/tmp/claude-0/ann/f/{sym}_{ym}.csv'
    if os.path.exists(p): return
    r=None
    for k in range(4):
        try: r=s.get(f'https://data.binance.vision/data/futures/um/monthly/fundingRate/{sym}/{sym}-fundingRate-{ym}.zip',timeout=60); break
        except Exception: time.sleep(2)
    txt=''
    if r is not None and r.status_code==200:
        z=zipfile.ZipFile(io.BytesIO(r.content)); txt=z.read(z.namelist()[0]).decode()
    elif r is not None and r.status_code==404:   # tháng hiện tại chưa có file tháng -> lấy file ngày
        y,m=map(int,ym.split('-')); rows=[]
        for d in range(1,32):
            try: day=dt.date(y,m,d)
            except ValueError: break
            if day>dt.date.today(): break
            rr=s.get(f'https://data.binance.vision/data/futures/um/daily/fundingRate/{sym}/{sym}-fundingRate-{day}.zip',timeout=60)
            if rr.status_code==200:
                z=zipfile.ZipFile(io.BytesIO(rr.content)); rows+=z.read(z.namelist()[0]).decode().splitlines()[1:]
        txt='h\n'+'\n'.join(rows)
    open(p,'w').write(txt)
with cf.ThreadPoolExecutor(24) as ex: list(ex.map(one,sorted(need)))
print(len(need))
