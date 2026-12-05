# -*- coding: utf-8 -*-
"""
Nghiên cứu COIN TĂNG NÓNG – chạy lại toàn bộ:  python -m coin_nong.nghien_cuu [thư_mục_dữ_liệu]
(tải ~700 MB nến 1h của MỌI cặp USDT Binance Futures, gồm cả cặp đã hủy niêm yết, từ data.binance.vision; ~10–20 phút)

Kết quả ghi vào coin_nong/thong_ke.json – bảng thống kê theo nhóm mà phần mềm dùng để đánh giá coin đang tăng nóng,
và bảng kết quả các chiến lược đã kiểm chứng (walk-forward: trong mẫu 2024-01..2025-06, ngoài mẫu 2025-07 -> nay).
"""
import concurrent.futures as cf
import datetime as dt
import io
import json
import os
import re
import statistics as st
import sys
import time
import zipfile

import numpy as np
import requests

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from coin_nong import nghien_cuu_lib as R  # noqa: E402
from coin_nong import phan_tich as P  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
DV = "https://data.binance.vision/"
sess = requests.Session()


def _get(url, **kw):
    for a in range(6):
        try:
            return sess.get(url, timeout=90, **kw)
        except requests.RequestException:
            time.sleep(3 * (a + 1))
    raise RuntimeError(f"không tải được {url}")


def listing(prefix):
    out, marker = [], ""
    while True:
        r = _get(S3, params={"prefix": prefix, "marker": marker, "delimiter": "/" if prefix.endswith("klines/") else None}).text
        ks = re.findall(r"<Key>([^<]+\.zip)</Key>", r)
        ps = re.findall(r"<Prefix>[^<]*?/([^/<]+)/</Prefix>", r)
        out += ks or ps
        m = re.search(r"<NextMarker>([^<]+)</NextMarker>", r)
        if "<IsTruncated>true" not in r:
            return out
        marker = m.group(1) if m else (ks[-1] if ks else "")


def unzip(url):
    r = _get(url)
    if r.status_code != 200:
        return None
    z = zipfile.ZipFile(io.BytesIO(r.content))
    return z.read(z.namelist()[0]).decode()


def download(root):
    os.makedirs(os.path.join(root, "k"), exist_ok=True)
    os.makedirs(os.path.join(root, "f"), exist_ok=True)
    syms = sorted(x for x in listing("data/futures/um/monthly/klines/") if x.endswith("USDT") and "_" not in x)
    print(len(syms), "cặp USDT (gồm đã hủy niêm yết)")
    first = {}

    def one(sym):
        p = os.path.join(root, "k", f"{sym}.npy")
        keys = listing(f"data/futures/um/monthly/klines/{sym}/1h/")
        months = sorted(re.findall(r"-(\d{4}-\d{2})\.zip$", k)[0] for k in keys if re.search(r"-(\d{4}-\d{2})\.zip$", k))
        if months:
            y, m = map(int, months[0].split("-"))
            first[sym] = int(dt.datetime(y, m, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)
        if os.path.exists(p):
            return
        rows = {}
        for k in keys:
            if not re.search(r"-(202[4-9]-\d\d)\.zip$", k):
                continue
            t = unzip(DV + k)
            for line in (t or "").splitlines():
                q = line.split(",")
                if not q[0][:1].isdigit():
                    continue
                ts = int(q[0])
                ts = ts // 1000 if ts > 1e14 else ts
                rows[ts] = (ts, float(q[1]), float(q[2]), float(q[3]), float(q[4]), float(q[7]), float(q[10]))
        np.save(p, np.array([rows[k] for k in sorted(rows)], dtype=np.float64) if rows else np.zeros((0, 7)))
    with cf.ThreadPoolExecutor(24) as ex:
        list(ex.map(one, syms))
    try:                                       # ngày niêm yết chính xác cho cặp đang giao dịch
        for x in _get("https://www.binance.com/fapi/v1/exchangeInfo").json()["symbols"]:
            if x.get("onboardDate") and x["symbol"] in first:
                first[x["symbol"]] = min(first[x["symbol"]], x["onboardDate"])
    except Exception:
        pass
    return first


def download_funding(root, data, ev):
    need = {}
    for sym, i in ev:
        t = dt.datetime.fromtimestamp(data[sym][0][i, 0] / 1000, dt.timezone.utc)
        for k in (0, 1):
            y, m = t.year + (t.month - 1 + k) // 12, (t.month - 1 + k) % 12 + 1
            need.setdefault(sym, set()).add(f"{y}-{m:02d}")

    def one(sym):
        rows = []
        for ym in sorted(need[sym]):
            t = unzip(f"{DV}data/futures/um/monthly/fundingRate/{sym}/{sym}-fundingRate-{ym}.zip")
            for line in (t or "").splitlines()[1:]:
                q = line.split(",")
                try:
                    rows.append((int(q[0]), float(q[2])))
                except (ValueError, IndexError):
                    pass
        np.save(os.path.join(root, "f", f"{sym}.npy"), np.array(sorted(set(rows)), dtype=np.float64) if rows else np.zeros((0, 2)))
    with cf.ThreadPoolExecutor(24) as ex:
        list(ex.map(one, need))


# ---------------------------------------------------------------- chiến lược (mỗi sự kiện tối đa một lệnh)
def strategies(data, cache, r, tp):
    sym, i = r["sym"], r["i"]
    a, fr = data[sym]
    at, e20 = cache[sym]
    n = len(a)
    end = min(n - 1, i + 72)
    out = {}
    hi24 = a[i - 23:i + 1, 2].max()
    out["Short ngay khi phát hiện"] = R.sim(a, fr, i + 1, -1, max(hi24, a[min(i + 1, n - 1), 1]) + 0.5 * at[i], tp)
    pk, pk_i, res = a[i, 2], i, None
    for j in range(i + 1, end):
        if a[j, 2] > pk:
            pk, pk_i = a[j, 2], j
        elif j > pk_i and a[j, 4] < a[pk_i, 3]:
            res = R.sim(a, fr, j + 1, -1, pk + 0.5 * at[j], tp)
            break
    out["Short khi cạn đà (gãy cấu trúc 1h)"] = res
    pk, res = a[i, 2], None
    for j in range(i + 1, end):
        pk = max(pk, a[j, 2])
        if a[j, 4] < e20[j] and a[j - 1, 4] >= e20[j - 1]:
            res = R.sim(a, fr, j + 1, -1, pk + 0.5 * at[j], tp)
            break
    out["Short khi đóng dưới EMA20 1h"] = res
    res = None
    for j in range(i + 1, end):
        if a[j, 3] <= e20[j] < a[j, 4]:
            res = R.sim(a, fr, j + 1, 1, a[j, 3] - 0.5 * at[j], tp)
            break
    out["Long khi hồi về EMA20 1h"] = res
    j = i + 24
    out["Short trễ 24h nếu đà đã yếu"] = (R.sim(a, fr, j + 1, -1, a[i:j + 1, 2].max() + 2 * at[j], tp, 168)
                                          if j + 1 < n and a[j, 4] < a[i, 4] else None)
    return out


LEVELS = P.LEVELS                      # nhóm/ngưỡng dùng chung với phần phân tích trực tiếp (coin_nong/phan_tich.py)
b_pump, b_fund, b_liq, b_age = P.b_pump, P.b_fund, P.b_liq, P.b_age


def key_of(f, dims):
    b = {"pump": b_pump(f["tang24"]), "fund": b_fund(f["funding"]), "liq": b_liq(f["vol24_usdt"]), "age": b_age(f["tuoi_ngay"])}
    return "|".join(f"{d}={b[d]}" for d in dims)


def cell(rs):
    out = {"n": len(rs)}
    for h in ("r24", "r72", "r168"):
        v = [r[h] for r in rs if r[h] is not None]
        if v:
            out[f"trungvi_{h}"] = st.median(v)
            out[f"giam_{h}"] = sum(x < 0 for x in v) / len(v)
    up = sorted(r["max_tang_72"] for r in rs if r["max_tang_72"] is not None)
    dn = sorted(r["max_giam_72"] for r in rs if r["max_giam_72"] is not None)
    k = max(1, len(up) // 100)
    out["max_tang_72"] = [round(x, 4) for x in up[::k]]
    out["max_giam_72"] = [round(x, 4) for x in dn[::k]]
    s7 = [-r["r168"] - R.FEE_SLIP for r in rs if r["r168"] is not None]
    out["short7d_tb"] = st.mean(s7) if s7 else None
    for part, cond in (("trong_mau", lambda r: r["t"] < R.SPLIT), ("ngoai_mau", lambda r: r["t"] >= R.SPLIT)):
        v = [r["r72"] for r in rs if cond(r) and r["r72"] is not None]
        out[f"{part}_n"] = len(v)
        out[f"{part}_trungvi_r72"] = st.median(v) if v else None
    return out


def main(root):
    first = download(root)
    cwd = os.getcwd()
    data = R.load(root)
    btc = data["BTCUSDT"][0]
    R.btc_c = btc[:, 4]
    btc_idx = {int(t): i for i, t in enumerate(btc[:, 0])}
    ev = R.events(data)
    print(len(ev), "lần tăng nóng")
    download_funding(root, data, ev)
    data = R.load(root)
    os.chdir(cwd)
    rows, cache = [], {}
    for sym, i in ev:
        a, _ = data[sym]
        cache.setdefault(sym, (R.atr(a), R.ema(a[:, 4], 20)))
        f = R.features(data, sym, i, btc_idx)
        if first.get(sym):
            f["tuoi_ngay"] = (a[i, 0] - first[sym]) / R.D
        f.update(R.forward(a, i))
        f.update(sym=sym, i=i, t=int(a[i, 0]))
        rows.append(f)
    strat = {}
    for tp in (1.5, 2.0, 3.0):
        res = [strategies(data, cache, r, tp) for r in rows]
        for name in res[0]:
            for part, cond in (("trong_mau", lambda r: r["t"] < R.SPLIT), ("ngoai_mau", lambda r: r["t"] >= R.SPLIT)):
                s = R.stats([x[name] for r, x in zip(rows, res) if cond(r)])
                strat.setdefault(name, {}).setdefault(f"TP{tp}", {})[part] = {k: float(v) for k, v in s.items()}
    table = {}
    for dims in LEVELS:
        groups = {}
        for r in rows:
            groups.setdefault(key_of(r, dims), []).append(r)
        for k, rs in groups.items():
            if len(rs) >= 40 or not dims:
                table[k] = cell(rs)
    out = {"tao_luc": dt.date.today().isoformat(), "so_su_kien": len(rows), "so_coin": len({r["sym"] for r in rows}),
           "giai_doan": "2024-01 -> nay (trong mẫu đến 2025-06, ngoài mẫu từ 2025-07)",
           "dinh_nghia": "nến 1h đóng có giá tăng ≥30% so với 24h trước; lần đầu trong 72h; coin niêm yết ≥7 ngày; mọi cặp USDT (gồm đã hủy niêm yết)",
           "chi_phi": "phí taker 0,05% + trượt giá 0,1% mỗi chiều; funding thật", "cap": [list(x) for x in LEVELS[:-1]],
           "bang": table, "chien_luoc": strat}
    with open(os.path.join(HERE, "thong_ke.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print("Đã ghi", os.path.join(HERE, "thong_ke.json"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), "ket_qua_coin_nong", "du_lieu"))
