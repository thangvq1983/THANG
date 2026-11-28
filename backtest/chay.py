# -*- coding: utf-8 -*-
"""
CHẠY LẠI LỊCH SỬ (backtest) đúng code của phần mềm trên dữ liệu futures thật của Binance.

Ở mỗi giờ t trong khoảng đánh giá, dựng lại đúng dữ liệu phần mềm sẽ thấy lúc đó (chỉ dữ liệu ĐÃ CÓ trước t):
  ticker 24h, funding, OI, long/short (tài khoản + top trader), taker, nến 15m/1h/4h/1d
rồi chạy: lọc ứng viên (2 danh sách) -> chấm điểm -> phân tích đa khung/Wyckoff/nến/dòng tiền -> kế hoạch -> xác nhận.
Mỗi tín hiệu được mô phỏng 24h sau đó bằng nến 15m (trade_plan.simulate: khớp vùng vào, TP1 50% + hòa vốn, TP2, SL).

Hạn chế (ghi rõ trong báo cáo): không có sổ lệnh / lệnh khớp lịch sử (phần dòng tiền chỉ dùng CVD + top trader),
không có dữ liệu sàn khác, spot, tin tức, thanh lý; giá = giá khớp futures (không phải mark price).
Dùng: python backtest/chay.py --thu-muc <cache> --tu 2026-05-01 --den 2026-11-01 --buoc-gio 1 --ra ket_qua.jsonl
"""
import argparse
import bisect
import csv
import glob
import json
import logging
import multiprocessing as mp
import os
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import scanner as sc  # noqa: E402
import scoring  # noqa: E402
import signals  # noqa: E402
import trade_plan  # noqa: E402

logging.getLogger("scanner").setLevel(logging.CRITICAL)
H = 3600_000
D = {}          # dữ liệu đã nạp (dùng chung cho các tiến trình con nhờ fork)
CFG = None


def ms(s):
    return int(datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000)


def _num(x):
    return float(x)


def load_klines(folder):
    rows = []
    for f in sorted(glob.glob(os.path.join(folder, "*.csv"))):
        with open(f) as fh:
            for r in csv.reader(fh):
                if not r or not r[0].isdigit():
                    continue
                rows.append([int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5]), int(r[6]),
                             float(r[7]), int(float(r[8])), float(r[9]), float(r[10]), 0])
    rows.sort(key=lambda k: k[0])
    out, last = [], None
    for k in rows:   # bỏ trùng
        if k[0] != last:
            out.append(k)
            last = k[0]
    return out


def load_metrics(folder):
    out = []
    for f in sorted(glob.glob(os.path.join(folder, "*.csv"))):
        with open(f) as fh:
            for r in csv.DictReader(fh):
                try:
                    t = int(datetime.strptime(r["create_time"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp() * 1000)
                except (ValueError, KeyError):
                    continue
                if t % H:      # chỉ giữ mốc tròn giờ như dữ liệu "period=1h" của API
                    continue
                g = lambda k: float(r[k]) if r.get(k) not in (None, "") else None  # noqa: E731
                out.append((t, g("sum_open_interest"), g("sum_open_interest_value"), g("count_long_short_ratio"),
                            g("sum_toptrader_long_short_ratio"), g("sum_taker_long_short_vol_ratio")))
    out.sort()
    return out


def load_funding(folder):
    out = []
    for f in sorted(glob.glob(os.path.join(folder, "*.csv"))):
        with open(f) as fh:
            for r in csv.DictReader(fh):
                try:
                    out.append((int(r["calc_time"]), int(float(r.get("funding_interval_hours") or 8)),
                                float(r["last_funding_rate"])))
                except (ValueError, KeyError):
                    continue
    out.sort()
    return out


def load_all(cache):
    syms = json.load(open(os.path.join(cache, "universe.json")))
    for s in syms:
        k = {iv: load_klines(os.path.join(cache, "k", s, iv)) for iv in ("15m", "1h", "4h", "1d")}
        if len(k["1h"]) < 300:
            continue
        D[s] = {"k": k, "kt": {iv: [x[0] for x in v] for iv, v in k.items()},
                "m": load_metrics(os.path.join(cache, "m", s)), "f": load_funding(os.path.join(cache, "f", s))}
        D[s]["mt"] = [x[0] for x in D[s]["m"]]
        D[s]["ft"] = [x[0] for x in D[s]["f"]]
    return list(D)


def closed(s, iv, t, n):
    """n nến ĐÃ ĐÓNG trước thời điểm t (close_time < t)."""
    kt = D[s]["kt"][iv]
    kl = D[s]["k"][iv]
    i = bisect.bisect_left(kt, t)          # nến bắt đầu từ t trở đi chưa có
    out = kl[max(0, i - n - 1):i]
    return [k for k in out if k[6] < t][-n:]


def ticker(s, t):
    k = closed(s, "1h", t, 24)
    if len(k) < 24:
        return None
    price = k[-1][4]
    return {"symbol": s, "lastPrice": price, "priceChangePercent": (price / k[0][1] - 1) * 100,
            "quoteVolume": sum(x[7] for x in k), "highPrice": max(x[2] for x in k)}


def metric_rows(s, t, n=30):
    i = bisect.bisect_right(D[s]["mt"], t)
    return D[s]["m"][max(0, i - n):i]


def raw_for(s, t, tk, n_kl, extra_tfs):
    mr = metric_rows(s, t)
    fi = bisect.bisect_right(D[s]["ft"], t)
    fr = D[s]["f"][max(0, fi - 3):fi]
    raw = {"ticker": tk, "premium": {"markPrice": tk["lastPrice"], "indexPrice": tk["lastPrice"],
                                      "lastFundingRate": fr[-1][2] if fr else None},
           "funding_interval_h": fr[-1][1] if fr else 8,
           "onboard_ms": D[s]["k"]["1d"][0][0] if D[s]["k"]["1d"] else None,
           "funding_hist": [{"fundingTime": x[0], "fundingRate": x[2]} for x in fr],
           "oi_now": {"openInterest": mr[-1][1]} if mr and mr[-1][1] else None,
           "oi_hist": [{"timestamp": x[0], "sumOpenInterest": x[1], "sumOpenInterestValue": x[2]} for x in mr if x[1]],
           "global_ls": [{"timestamp": x[0], "longShortRatio": x[3], "longAccount": x[3] / (1 + x[3])} for x in mr if x[3]],
           "top_ls": [{"timestamp": x[0], "longShortRatio": x[4]} for x in mr if x[4]],
           "taker": [{"timestamp": x[0], "buySellRatio": x[5]} for x in mr if x[5]],
           "k1h": closed(s, "1h", t, n_kl), "k4h": closed(s, "4h", t, n_kl)}
    for tf in extra_tfs:
        raw[f"k{tf}"] = closed(s, tf, t, n_kl)
    raw["depth"] = {"bids": [], "asks": []}   # không có sổ lệnh lịch sử: dòng tiền chỉ dùng CVD + top trader
    return raw


def btc_ctx(t):
    if "BTCUSDT" not in D:
        return {}
    tk = ticker("BTCUSDT", t)
    k4 = closed("BTCUSDT", "4h", t, 60)
    if not tk or len(k4) < 50:
        return {}
    closes = [k[4] for k in k4]
    e20, e50 = sc.xs._ema(closes, 20), sc.xs._ema(closes, 50)
    price, chg24 = tk["lastPrice"], tk["priceChangePercent"]
    strong = CFG["extras"]["params"]["btc_strong_pct"]
    regime = "up" if chg24 >= strong or (price > e20 > e50 and chg24 > 0) else \
        "down" if chg24 <= -strong or (price < e20 < e50 and chg24 < 0) else "flat"
    return {"btc_regime": regime, "btc_strong": abs(chg24) >= strong, "btc_chg24": chg24}


def outcome(s, t, plan, side):
    fut = [k for k in D[s]["k"]["15m"][bisect.bisect_left(D[s]["kt"]["15m"], t):] if k[0] < t + 24 * H]
    if len(fut) < 90:
        return None
    p0 = fut[0][1]
    sg = 1 if side == "LONG" else -1
    o = {}
    for h in (4, 12, 24):
        w = [k for k in fut if k[0] + 15 * 60_000 <= t + h * H]
        o[f"ret_{h}h"] = sg * (w[-1][4] / p0 - 1) * 100 if w else None
    o["mfe"] = max(sg * ((k[2] if sg > 0 else k[3]) / p0 - 1) * 100 for k in fut)
    o["mae"] = min(sg * ((k[3] if sg > 0 else k[2]) / p0 - 1) * 100 for k in fut)
    if plan:
        pl = dict(plan, side="short" if side == "SHORT" else "long")
        filled, res, r = trade_plan.simulate(pl, fut, t)
        o.update(plan_filled=filled, plan_result=res, plan_r=r)
    return o


def conditions(m, side, B, ctx):
    """Từng điều kiện xác nhận, xét RIÊNG (để thử các bộ quy tắc khác nhau khi phân tích)."""
    sg = 1 if side == "LONG" else -1
    need = B.get("yeu_cau_ket_luan") if side == "SHORT" else B.get("yeu_cau_ket_luan_long")
    pl = m.get("plan") or {}
    if side == "SHORT":
        c1h, _ = signals.closed_below_recent_low(m.get("_k1c") or [])
    else:
        c1h, _ = signals.closed_above_recent_high(m.get("_k1c") or [])
    btc_bad = bool(ctx.get("btc_strong")) and ctx.get("btc_regime") == ("up" if side == "SHORT" else "down")
    tf4 = next((r["score"] for r in m.get("_mtf") or [] if r["tf"] == "4h"), None)
    return {"label": m.get("ket_luan") in (need or []), "noflag": not signals.blocking_flags(m) and not m.get("danger"),
            "rr": bool(pl.get("good_rr")), "zone": bool(pl.get("in_zone")), "c1h": bool(c1h), "btc": not btc_bad,
            "huong": (m.get("huong_diem") or 0) * sg, "mtf": (m.get("mtf_dong_thuan") or 0) * sg,
            "tf4": (tf4 or 0) * sg, "flow": None if m.get("dong_tien_diem") is None else m["dong_tien_diem"] * sg}


def evaluate_hour(t):
    """Toàn bộ quy trình của phần mềm tại thời điểm t. Trả về danh sách bản ghi."""
    cfg = CFG
    P = sc.analysis_cfg(cfg)
    n_kl = int(P["so_nen"])
    extra = tuple(tf for tf in (set(P["khung"]) | set(P["wyckoff_khung"])) if tf not in ("1h", "4h"))
    tks = {s: ticker(s, t) for s in D}
    tks = {s: x for s, x in tks.items() if x}
    ctx = btc_ctx(t)
    out = []
    # danh sách SUY YẾU
    c = cfg["candidates"]
    short = sorted([x for x in tks.values() if x["priceChangePercent"] >= c["min_change_pct"]
                    and x["quoteVolume"] >= c["min_quote_volume_usdt"]], key=lambda x: -x["priceChangePercent"])[:c["top_n"]]
    # danh sách SẮP TĂNG: 2 tầng như phần mềm
    pc = cfg["pump"]["candidates"]
    pool = sorted([x for x in tks.values() if pc["min_change_pct"] <= x["priceChangePercent"] < pc["max_change_pct"]
                   and x["quoteVolume"] >= pc["min_quote_volume_usdt"]], key=lambda x: -x["quoteVolume"])[:pc["stage1_max"]]
    pre = []
    for x in pool:
        m = scoring.compute_metrics(x["symbol"], {"ticker": x, "k1h": closed(x["symbol"], "1h", t, 99)}, now_ms=t)
        ps = scoring.score_pump(m, cfg)[0]
        if ps >= pc["min_prescore"]:
            pre.append((ps, x))
    pump = [x for _, x in sorted(pre, key=lambda y: -y[0])[:pc["stage2_n"]]]
    for mode, lst in (("short", short), ("pump", pump)):
        side = signals.SIDE_OF[mode]
        for x in lst:
            s = x["symbol"]
            try:
                raw = raw_for(s, t, x, n_kl, extra)
                m = scoring.compute_metrics(s, raw, now_ms=t)
                score, plus, minus, flags, danger = scoring.SCORERS[mode](m, cfg)
                m.update(score=score, flags=flags, danger=danger, mode=mode)
                sc.apply_analysis(m, raw, mode, P)
                m["plan"] = trade_plan.make_plan(m, cfg, "short" if mode == "short" else "long")
                ok, why = signals.check(m, side, cfg["bao_tin_hieu"], ctx)
            except Exception as e:
                out.append({"t": t, "s": s, "mode": mode, "error": f"{type(e).__name__}: {e}"})
                continue
            tf4 = next((r["score"] for r in m.get("_mtf") or [] if r["tf"] == "4h"), None)
            pl = m.get("plan")
            rec = {"t": t, "s": s, "mode": mode, "side": side, "score_goc": m.get("score_goc"), "score": m["score"],
                   "danger": danger, "flags": flags, "ket_luan": m.get("ket_luan"), "huong": m.get("huong_diem"),
                   "mtf": m.get("mtf_dong_thuan"), "nen": m.get("nen_diem"), "dong_tien": m.get("dong_tien_diem"),
                   "tf4": tf4, "wy": (m.get("_wyckoff") or {}).get("kind"), "ok": ok, "why": why,
                   "chg24": x["priceChangePercent"], "btc": ctx.get("btc_regime"),
                   "plan": {k: pl.get(k) for k in ("entry_lo", "entry_hi", "entry", "sl", "tp1", "tp2", "rr1", "rr2",
                                                    "in_zone", "good_rr", "sl_pct")} if pl else None}
            rec["c"] = conditions(m, side, cfg["bao_tin_hieu"], ctx)
            rec["o"] = outcome(s, t, rec["plan"], side)
            out.append(rec)
    return out


def worker(ts):
    res = []
    for t in ts:
        res.extend(evaluate_hour(t))
    return res


def main():
    global CFG
    ap = argparse.ArgumentParser()
    ap.add_argument("--thu-muc", required=True)
    ap.add_argument("--tu", required=True)
    ap.add_argument("--den", required=True)
    ap.add_argument("--buoc-gio", type=int, default=1)
    ap.add_argument("--ra", required=True)
    ap.add_argument("--tien-trinh", type=int, default=4)
    ap.add_argument("--config", default=os.path.join(ROOT, "config_default.yaml"))
    a = ap.parse_args()
    CFG = sc.load_config(a.config)
    t0 = time.time()
    syms = load_all(a.thu_muc)
    print(f"Đã nạp {len(syms)} coin trong {time.time() - t0:.0f}s", flush=True)
    hours = list(range(ms(a.tu), ms(a.den) - 24 * H, a.buoc_gio * H))
    chunks = [hours[i::a.tien_trinh * 8] for i in range(a.tien_trinh * 8)]
    n = 0
    with mp.get_context("fork").Pool(a.tien_trinh) as pool, open(a.ra, "w") as f:
        for i, res in enumerate(pool.imap_unordered(worker, chunks), 1):
            for r in res:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            n += len(res)
            print(f"{i}/{len(chunks)} phần, {n} bản ghi, {time.time() - t0:.0f}s", flush=True)
    print("Xong", flush=True)


if __name__ == "__main__":
    main()
