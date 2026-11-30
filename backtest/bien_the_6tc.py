# -*- coding: utf-8 -*-
"""
So sánh các CÁCH ĐẶT SL / TP cho tín hiệu 6 tiêu chí (dùng lại tín hiệu đã lưu của backtest/kiem_chung_6tc.py).
Giữ nguyên điểm vào (giá lúc quét) và hướng; chỉ thay cách thoát lệnh, mô phỏng trên nến 15m trong 48h, trừ phí.
Biến thể kiểm tra ít và đơn giản (tránh "khớp quá khứ"), so sánh TRONG MẪU / NGOÀI MẪU.
Dùng: python backtest/bien_the_6tc.py --thu-muc <cache> --tin-hieu 6tc.jsonl
"""
import argparse
import bisect
import json
import os
import statistics as st
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backtest"))
import chay  # noqa: E402
from phan_tich_6tc import SPLIT, dedupe  # noqa: E402

H = 3600_000
COST = 0.07


def path(s, t):
    kt = chay.D[s]["kt"]["15m"]
    i = bisect.bisect_left(kt, t)
    return [k for k in chay.D[s]["k"]["15m"][i:i + 48 * 4] if k[0] < t + 48 * H]


def run(fut, sg, e, risk, tp1_r, tp2_r=None, part=1.0, be=False, hours=48):
    """Thoát `part` ở TP1 (tp1_r × R), phần còn lại ở TP2 (hoặc giữ tới hết giờ); be: chạm TP1 thì dời SL về giá vào."""
    sl = e - sg * risk
    tp1 = e + sg * tp1_r * risk
    tp2 = e + sg * tp2_r * risk if tp2_r else None
    half, got = False, 0.0
    last = None
    for k in fut:
        if k[0] >= fut[0][0] + hours * H:
            break
        last = k
        stop = (e if be else sl) if half else sl
        if (sg > 0 and k[3] <= stop) or (sg < 0 and k[2] >= stop):
            return got + (1 - (part if half else 0)) * (sg * (stop - e) / risk)
        if not half and ((sg > 0 and k[2] >= tp1) or (sg < 0 and k[3] <= tp1)):
            half = True
            got = part * tp1_r
            if part >= 1:
                return got
        if half and tp2 and ((sg > 0 and k[2] >= tp2) or (sg < 0 and k[3] <= tp2)):
            return got + (1 - part) * tp2_r
    rest = (1 - part) if half else 1.0
    return got + rest * sg * (last[4] - e) / risk if last else 0.0


VARIANTS = {
    "Hiện tại: SL swing+0.5ATR, TP theo S/R (50% TP1 + hòa vốn + TP2)": None,
    "SL như cũ · TP1 = 1R chốt hết": dict(tp1_r=1.0),
    "SL như cũ · TP1 = 1.5R chốt hết": dict(tp1_r=1.5),
    "SL như cũ · TP1 = 2R chốt hết": dict(tp1_r=2.0),
    "SL như cũ · 50% ở 1R + hòa vốn + 50% ở 2R": dict(tp1_r=1.0, tp2_r=2.0, part=0.5, be=True),
    "SL như cũ · 50% ở 1R + hòa vốn + 50% ở 3R": dict(tp1_r=1.0, tp2_r=3.0, part=0.5, be=True),
    "SL như cũ · giữ 24h (chỉ thoát khi dính SL)": dict(tp1_r=99, hours=24),
    "SL rộng ×1.5 · TP1 = 1R chốt hết": dict(tp1_r=1.0, wide=1.5),
    "SL rộng ×1.5 · 50% ở 1R + hòa vốn + 50% ở 2R": dict(tp1_r=1.0, tp2_r=2.0, part=0.5, be=True, wide=1.5),
}


def stats(xs):
    if not xs:
        return "(không có mẫu)"
    return f"n={len(xs):5d} thắng {sum(1 for x in xs if x > 0) / len(xs) * 100:4.0f}% R TB {st.mean(xs):+.3f} tổng {sum(xs):+7.1f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thu-muc", required=True)
    ap.add_argument("--tin-hieu", required=True)
    ap.add_argument("--diem", type=int, default=4)
    a = ap.parse_args()
    rows = [json.loads(x) for x in open(a.tin_hieu)]
    rows = dedupe(sorted([r for r in rows if r["diem"] >= a.diem], key=lambda r: r["t"]))
    need = {r["s"] for r in rows}
    syms = json.load(open(os.path.join(a.thu_muc, "universe.json")))
    for s in syms:
        if s in need:
            chay.D[s] = {"k": {"15m": chay.load_klines(os.path.join(a.thu_muc, "k", s, "15m"))}}
            chay.D[s]["kt"] = {"15m": [x[0] for x in chay.D[s]["k"]["15m"]]}
    res = {name: {"LONG": [[], []], "SHORT": [[], []]} for name in VARIANTS}
    for r in rows:
        fut = path(r["s"], r["t"])
        if len(fut) < 170:
            continue
        sg = 1 if r["side"] == "LONG" else -1
        e = fut[0][1]
        half = 0 if r["t"] < SPLIT else 1
        for name, v in VARIANTS.items():
            if v is None:
                x = r["r_ql"]
            else:
                v = dict(v)
                wide = v.pop("wide", 1.0)
                risk = e * r["sl_pct"] / 100 * wide
                x = run(fut, sg, e, risk, **v) - 2 * COST / 100 * e / risk
            res[name][r["side"]][half].append(x)
    print(f"Tín hiệu từ {a.diem}/6 điểm (chống trùng 8h). R đã trừ phí + trượt giá 0.07%/chiều.")
    for side in ("LONG", "SHORT"):
        print("\n" + "=" * 110 + f"\n{side}")
        for name in VARIANTS:
            tr, te = res[name][side]
            print(f"  {name}\n     trong mẫu  {stats(tr)}\n     ngoài mẫu  {stats(te)}")


if __name__ == "__main__":
    main()
