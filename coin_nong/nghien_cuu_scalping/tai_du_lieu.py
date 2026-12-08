# -*- coding: utf-8 -*-
"""Tải nến 1 phút futures của một coin thành .npy cho kiem_chung.py.
Chạy:  python tai_du_lieu.py <SYM> <thư mục zip> <ra.npy>
Tải các file tháng/ngày từ data.binance.vision (công khai), phần còn thiếu đến hiện tại lấy qua API nến công khai."""
import datetime as dt, glob, os, sys, time, zipfile
import numpy as np, requests

SYM, DIR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(DIR, exist_ok=True)
s = requests.Session()
d = dt.date(2019, 9, 1); hom_nay = dt.date.today()
while d < hom_nay.replace(day=1):                       # file tháng
    p = f"{DIR}/m_{d:%Y-%m}.zip"
    if not os.path.exists(p):
        r = s.get(f"https://data.binance.vision/data/futures/um/monthly/klines/{SYM}/1m/{SYM}-1m-{d:%Y-%m}.zip", timeout=60)
        if r.status_code == 200: open(p, "wb").write(r.content)
    d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
d = hom_nay.replace(day=1)
while d < hom_nay:                                        # file ngày của tháng này
    p = f"{DIR}/d_{d}.zip"
    if not os.path.exists(p):
        r = s.get(f"https://data.binance.vision/data/futures/um/daily/klines/{SYM}/1m/{SYM}-1m-{d}.zip", timeout=60)
        if r.status_code == 200: open(p, "wb").write(r.content)
    d += dt.timedelta(days=1)


def dong(q):
    return [float(q[0]), float(q[1]), float(q[2]), float(q[3]), float(q[4]), float(q[7]), float(q[8]), float(q[10])]


rows = {}
for f in sorted(glob.glob(f"{DIR}/*.zip")):
    z = zipfile.ZipFile(f)
    for line in z.read(z.namelist()[0]).decode().splitlines():
        q = line.split(",")
        if q[0].isdigit(): rows[int(q[0])] = dong(q)
t = max(rows) + 60000 if rows else int(time.time() * 1000) - 30 * 86400000
while True:
    r = s.get("https://www.binance.com/fapi/v1/klines", params=dict(symbol=SYM, interval="1m", startTime=t, limit=1500), timeout=30).json()
    r = [k for k in r if k[6] < time.time() * 1000]
    if not r: break
    for k in r: rows[int(k[0])] = dong(k)
    t = int(r[-1][0]) + 60000
a = np.array([rows[k] for k in sorted(rows)])
np.save(OUT, a)
print(a.shape)
