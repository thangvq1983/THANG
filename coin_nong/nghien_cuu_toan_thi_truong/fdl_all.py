# Tải TOÀN BỘ lịch sử funding (data.binance.vision, theo tháng) cho mọi coin có nến 1h trong /tmp/claude-0/hot/k
import concurrent.futures as cf, datetime as dt, io, os, time, zipfile, glob
import numpy as np, requests
K = "/tmp/claude-0/hot/k"
sess = requests.Session()
def months(t0, t1):
    a = dt.datetime.fromtimestamp(t0 / 1000, dt.timezone.utc); b = dt.datetime.fromtimestamp(t1 / 1000, dt.timezone.utc)
    y, m = a.year, a.month
    while (y, m) <= (b.year, b.month):
        yield f"{y}-{m:02d}"; m += 1
        if m > 12: y, m = y + 1, 1
def one(sym):
    out = f"f/{sym}.npy"
    if os.path.exists(out): return sym, -1
    a = np.load(f"{K}/{sym}.npy", mmap_mode="r")
    if len(a) < 24*40:
        np.save(out, np.zeros((0, 2))); return sym, 0
    rows = []
    for ym in months(a[0, 0], a[-1, 0]):
        r = None
        for i in range(4):
            try:
                r = sess.get(f"https://data.binance.vision/data/futures/um/monthly/fundingRate/{sym}/{sym}-fundingRate-{ym}.zip", timeout=60); break
            except Exception:
                time.sleep(2 * (i + 1))
        if r is None or r.status_code != 200: continue
        z = zipfile.ZipFile(io.BytesIO(r.content))
        for line in z.read(z.namelist()[0]).decode().splitlines()[1:]:
            p = line.split(",")
            try: rows.append((int(p[0]), float(p[2])))
            except (ValueError, IndexError): pass
    np.save(out, np.array(sorted(set(rows)), dtype=np.float64) if rows else np.zeros((0, 2)))
    return sym, len(rows)
syms = [os.path.basename(f)[:-4] for f in glob.glob(f"{K}/*.npy")]
with cf.ThreadPoolExecutor(24) as ex:
    for n, (s, c) in enumerate(ex.map(one, syms)):
        if n % 100 == 0: print(n, s, c, flush=True)
print("xong", len(syms))
