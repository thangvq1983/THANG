# -*- coding: utf-8 -*-
"""
NGHIÊN CỨU CHIẾN LƯỢC (danh mục nhiều coin, cân bằng hằng ngày) trên dữ liệu futures thật – có chi phí thật và kiểm tra ngoài mẫu.

Quy ước (không nhìn trước tương lai):
  - Mỗi ngày lúc 00:00 UTC tính tín hiệu từ dữ liệu ĐẾN 00:00, vào lệnh ở giá 00:00, giữ tới 00:00 hôm sau.
  - Lãi lỗ mỗi coin = trọng số × (lợi nhuận giá − funding phải trả trong ngày). Long trả funding dương, short nhận.
  - Chi phí = |thay đổi trọng số| × CHI_PHI (phí taker 0.05% + trượt giá) mỗi lần cân bằng.
  - Chỉ xét coin đủ thanh khoản: khối lượng trung bình 30 ngày ≥ 20 triệu USDT, có đủ dữ liệu.
Chọn tham số trên NĂM ĐẦU (11/2024–10/2025), kiểm tra trên NĂM SAU (11/2025–10/2026).
Dùng: python backtest/nghien_cuu.py --thu-muc <cache>
"""
import argparse
import glob
import itertools
import json
import os

import numpy as np
import pandas as pd

CHI_PHI = 0.0007          # mỗi đơn vị vòng quay (0.05% phí taker + ~0.02% trượt giá)
TACH = pd.Timestamp("2025-11-01", tz="UTC")
BAT_DAU = pd.Timestamp("2024-11-01", tz="UTC")


def load(cache):
    syms = json.load(open(os.path.join(cache, "universe.json")))
    close, qv, fund = {}, {}, {}
    for s in syms:
        fs = sorted(glob.glob(os.path.join(cache, "k", s, "1h", "*.csv")))
        if not fs:
            continue
        parts = []
        for f in fs:
            d = pd.read_csv(f, header=None, usecols=[0, 4, 7], names=["t", "c", "qv"], dtype=str)
            d = d[d["t"].str.isdigit()]
            parts.append(d)
        d = pd.concat(parts).astype({"t": "int64", "c": float, "qv": float}).drop_duplicates("t")
        idx = pd.to_datetime(d["t"], unit="ms", utc=True) + pd.Timedelta(hours=1)   # thời điểm ĐÓNG nến
        close[s] = pd.Series(d["c"].values, index=idx).sort_index()
        qv[s] = pd.Series(d["qv"].values, index=idx).sort_index()
        ff = sorted(glob.glob(os.path.join(cache, "f", s, "*.csv")))
        if ff:
            fr = pd.concat([pd.read_csv(f) for f in ff])
            fr = fr.dropna(subset=["calc_time"]).drop_duplicates("calc_time")
            fund[s] = pd.Series(fr["last_funding_rate"].astype(float).values,
                                index=pd.to_datetime(fr["calc_time"].astype("int64"), unit="ms", utc=True).dt.round("h"))
            fund[s] = fund[s].groupby(level=0).first().sort_index()   # cùng một lần thanh toán ghi lệch vài ms
    C = pd.DataFrame(close).sort_index()
    Q = pd.DataFrame(qv).reindex(C.index)
    F = pd.DataFrame(fund).reindex(C.index).fillna(0.0) if fund else pd.DataFrame(0.0, index=C.index, columns=C.columns)
    F = F.reindex(columns=C.columns, fill_value=0.0)
    return C, Q, F


def daily(C, Q, F):
    days = pd.date_range(max(C.index.min().ceil("D"), BAT_DAU), C.index.max().floor("D"), freq="D", tz="UTC")
    px = C.reindex(days)                                       # giá đóng lúc 00:00
    ret = px.shift(-1) / px - 1                                # lợi nhuận ngày tới (từ 00:00 hôm nay tới 00:00 mai)
    vol_d = Q.resample("D", label="right", closed="right").sum(min_count=20).reindex(days)
    fund_d = F.resample("D", label="left", closed="right").sum().reindex(days).fillna(0.0)   # funding trong ngày tới
    liq = vol_d.rolling(30, min_periods=20).mean() >= 20e6
    hist = px.notna().rolling(35, min_periods=35).sum() >= 35
    ok = liq & hist & ret.notna()
    hpx = C                                                     # cho tín hiệu cần giá giờ
    return days, px, ret, fund_d, ok, hpx


# ---------------------------------------------------------------- các chiến lược (trả về trọng số mỗi ngày)
def xs_weights(score, ok, n_side, gross=1.0):
    """Long n_side coin điểm cao nhất, short n_side điểm thấp nhất (cân bằng, tổng |w| = gross)."""
    W = pd.DataFrame(0.0, index=score.index, columns=score.columns)
    for d in score.index:
        s = score.loc[d][ok.loc[d]].dropna()
        if len(s) < 2 * n_side + 2:
            continue
        top, bot = s.nlargest(n_side).index, s.nsmallest(n_side).index
        W.loc[d, top] = gross / 2 / n_side
        W.loc[d, bot] = -gross / 2 / n_side
    return W


def strat_xs_mom(px, ok, fund, look, skip, n_side):
    score = px.shift(skip) / px.shift(skip + look) - 1
    return xs_weights(score, ok, n_side)


def strat_xs_rev(px, ok, fund, look, n_side):
    return xs_weights(-(px / px.shift(look) - 1), ok, n_side)


def strat_carry(px, ok, fund, look, n_side):
    past = fund.shift(1).rolling(look).mean()                  # funding đã trả trong `look` ngày trước (đã biết)
    return xs_weights(-past, ok, n_side)


def strat_ts_mom(px, ok, fund, look, long_only, btc_filter):
    sig = np.sign(px / px.shift(look) - 1)
    if long_only:
        sig = sig.clip(lower=0)
    if btc_filter and "BTCUSDT" in px:
        b = px["BTCUSDT"]
        up = (b > b.rolling(50).mean())
        sig = sig.mul(up.astype(float), axis=0) if long_only else sig
    sig = sig.where(ok, 0.0).fillna(0.0)
    n = sig.abs().sum(axis=1).replace(0, np.nan)
    return sig.div(n, axis=0).fillna(0.0)


def run(W, ret, fund):
    W = W.fillna(0.0)
    pnl = (W * (ret.fillna(0.0) - fund.reindex_like(W).fillna(0.0))).sum(axis=1)
    turn = W.diff().abs().sum(axis=1).fillna(W.abs().sum(axis=1))
    net = pnl - turn * CHI_PHI
    return net, turn


def metrics(r):
    r = r.dropna()
    if len(r) < 30 or r.std() == 0:
        return None
    eq = (1 + r).cumprod()
    dd = (eq / eq.cummax() - 1).min()
    m = r.resample("ME").apply(lambda x: (1 + x).prod() - 1)
    return {"nam": r.mean() * 365 * 100, "sharpe": r.mean() / r.std() * np.sqrt(365), "dd": dd * 100,
            "thang_duong": (m > 0).mean() * 100, "ngay": len(r)}


def fm(x):
    if not x:
        return "–"
    return f"lãi/năm {x['nam']:+6.1f}%  Sharpe {x['sharpe']:+5.2f}  sụt giảm max {x['dd']:6.1f}%  tháng dương {x['thang_duong']:3.0f}%"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thu-muc", required=True)
    a = ap.parse_args()
    C, Q, F = load(a.thu_muc)
    days, px, ret, fund, ok, _ = daily(C, Q, F)
    print(f"{C.shape[1]} coin, {len(days)} ngày ({days[0].date()} → {days[-1].date()}); coin đủ điều kiện TB/ngày: "
          f"{ok.sum(axis=1).mean():.0f}")
    tr, te = days < TACH, days >= TACH
    bench = ret["BTCUSDT"] if "BTCUSDT" in ret else None
    if bench is not None:
        print(f"\nMốc so sánh – giữ BTC:   năm đầu: {fm(metrics(bench[tr]))}\n                         năm sau: {fm(metrics(bench[te]))}")
    fams = {
        "Động lượng chéo": (strat_xs_mom, dict(look=[7, 14, 30], skip=[0, 1], n_side=[3, 5, 10])),
        "Đảo chiều ngắn hạn": (strat_xs_rev, dict(look=[1, 3], n_side=[3, 5, 10])),
        "Funding carry": (strat_carry, dict(look=[1, 3, 7], n_side=[3, 5, 10])),
        "Theo xu hướng từng coin": (strat_ts_mom, dict(look=[7, 14, 30], long_only=[False], btc_filter=[False])),
        "Xu hướng, chỉ long, lọc BTC": (strat_ts_mom, dict(look=[7, 14, 30], long_only=[True], btc_filter=[True])),
    }
    summary = []
    for name, (fn, grid) in fams.items():
        print("\n" + "=" * 100 + f"\n{name}")
        rows = []
        for vals in itertools.product(*grid.values()):
            p = dict(zip(grid.keys(), vals))
            W = fn(px, ok, fund, **p)
            net, turn = run(W, ret, fund)
            mtr, mte = metrics(net[tr]), metrics(net[te])
            rows.append((p, mtr, mte, turn[te].mean()))
            print(f"  {p}\n     năm đầu: {fm(mtr)}\n     năm sau: {fm(mte)}   vòng quay TB/ngày {turn[te].mean():.2f}")
        best = max((r for r in rows if r[1]), key=lambda r: r[1]["sharpe"])
        te_sh = [r[2]["sharpe"] for r in rows if r[2]]
        summary.append((name, best, float(np.median(te_sh)) if te_sh else None, sum(1 for x in te_sh if x > 0), len(te_sh)))
    print("\n" + "=" * 100 + "\nTÓM TẮT: tham số tốt nhất chọn trên NĂM ĐẦU → kết quả NĂM SAU (ngoài mẫu)")
    for name, (p, mtr, mte, turn), med, npos, n in summary:
        print(f"\n{name}: {p}\n   năm đầu: {fm(mtr)}\n   năm sau: {fm(mte)}\n   mọi tham số, năm sau: Sharpe trung vị "
              f"{med:+.2f}, {npos}/{n} bộ tham số có lãi")


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------- kiểm tra sâu chiến lược funding carry
def hold_every(W, k):
    """Chỉ cân bằng mỗi k ngày (giữ nguyên trọng số ở giữa) – ít thao tác hơn khi làm tay."""
    if k <= 1:
        return W
    keep = W.iloc[::k]
    return keep.reindex(W.index).ffill()


def kiem_tra_carry(cache):
    global CHI_PHI
    C, Q, F = load(cache)
    days, px, ret, fund, ok, _ = daily(C, Q, F)
    tr, te = days < TACH, days >= TACH
    print("\n" + "=" * 100 + "\nKIỂM TRA SÂU: FUNDING CARRY")
    for look, n in ((7, 10), (7, 5), (3, 10)):
        W = strat_carry(px, ok, fund, look=look, n_side=n)
        net, turn = run(W, ret, fund)
        price_pnl = (W * ret.fillna(0)).sum(axis=1)
        fund_pnl = -(W * fund).sum(axis=1)
        cost = turn * CHI_PHI
        print(f"\nlook={look}, n_side={n}")
        for nm, msk in (("năm đầu", tr), ("năm sau", te)):
            print(f"  {nm}: tổng {net[msk].sum() * 100:+6.1f}% = giá {price_pnl[msk].sum() * 100:+6.1f}% + funding "
                  f"{fund_pnl[msk].sum() * 100:+6.1f}% − phí {cost[msk].sum() * 100:5.1f}%")
        longp = (W.clip(lower=0) * (ret.fillna(0) - fund)).sum(axis=1)
        shortp = (W.clip(upper=0) * (ret.fillna(0) - fund)).sum(axis=1)
        print(f"  năm sau theo chân: chân LONG {longp[te].sum() * 100:+.1f}%, chân SHORT {shortp[te].sum() * 100:+.1f}%")
        for a, b in (("2024-11-01", "2025-05-01"), ("2025-05-01", "2025-11-01"), ("2025-11-01", "2026-05-01"), ("2026-05-01", "2026-11-02")):
            msk = (days >= pd.Timestamp(a, tz="UTC")) & (days < pd.Timestamp(b, tz="UTC"))
            print(f"  {a} → {b}: {fm(metrics(net[msk]))}")
        contrib = (W * (ret.fillna(0) - fund))[te].sum().sort_values()
        top = contrib.nlargest(5)
        print("  5 coin đóng góp nhiều nhất năm sau: " + ", ".join(f"{k} {v * 100:+.1f}%" for k, v in top.items()))
        ok2 = ok.copy()
        ok2[top.index] = False
        W2 = strat_carry(px, ok2, fund, look=look, n_side=n)
        print(f"  bỏ 5 coin đó, năm sau: {fm(metrics(run(W2, ret, fund)[0][te]))}")
        for k in (3, 7):
            print(f"  cân bằng mỗi {k} ngày, năm sau: {fm(metrics(run(hold_every(W, k), ret, fund)[0][te]))}")
        old = CHI_PHI
        CHI_PHI = old * 2
        print(f"  chi phí gấp đôi, năm sau: {fm(metrics(run(W, ret, fund)[0][te]))}")
        CHI_PHI = old
        worst = net[te].nsmallest(3)
        print("  3 ngày tệ nhất năm sau: " + ", ".join(f"{d.date()} {v * 100:+.1f}%" for d, v in worst.items()))


# ---------------------------------------------------------------- CASH-AND-CARRY: mua spot + short futures cùng lượng, nhận funding
CP_CARRY = 0.0019     # mỗi đơn vị vòng quay của CẢ 2 chân: spot 0.1% + futures 0.05% + trượt giá ~0.02% x 2


def load_spot(cache, cols):
    out = {}
    for s in cols:
        fs = sorted(glob.glob(os.path.join(cache, "spot", s, "*.csv")))
        if not fs:
            continue
        d = pd.concat(pd.read_csv(f, header=None, usecols=[0, 4], names=["t", "c"], dtype=str) for f in fs)
        d = d[d["t"].str.isdigit()].astype({"t": "int64", "c": float})
        d.loc[d["t"] > 10**14, "t"] //= 1000          # từ 2025 dữ liệu spot ghi thời gian theo micro giây
        d = d.drop_duplicates("t")
        out[s] = pd.Series(d["c"].values, index=pd.to_datetime(d["t"], unit="ms", utc=True) + pd.Timedelta(hours=1)).sort_index()
    return pd.DataFrame(out)


def cash_carry(cache):
    C, Q, F = load(cache)
    days, px, ret, fund, ok, _ = daily(C, Q, F)
    S = load_spot(cache, C.columns).reindex(days)
    sret = S.shift(-1) / S - 1
    okc = ok & S.notna() & sret.notna()
    tr, te = days < TACH, days >= TACH
    past = lambda k: fund.shift(1).rolling(k).sum()   # noqa: E731  funding đã biết của k ngày trước
    print("\n" + "=" * 100 + "\nCASH-AND-CARRY (mua spot + short futures cùng lượng). Lãi tính trên giá trị 1 chân;"
          "\nvốn thực cần ≈ 1.33 lần (spot + ký quỹ futures 3x).")
    print(f"Coin có cả spot lẫn futures đủ thanh khoản TB/ngày: {okc.sum(axis=1).mean():.0f}")
    rows = []
    for look, n, k, thr in itertools.product((3, 7), (3, 5, 10), (1, 3, 7), (0.0, 0.0003)):
        score = past(look) / look                          # funding trung bình mỗi ngày
        W = pd.DataFrame(0.0, index=days, columns=C.columns)
        for i, d in enumerate(days):
            if i % k:
                continue
            s = score.loc[d][okc.loc[d]].dropna()
            s = s[s > thr * 3]                               # thr: mỗi kỳ 8h -> x3 mỗi ngày
            if len(s):
                pick = s.nlargest(n).index
                W.loc[d, pick] = 1.0 / n
        W.loc[~W.index.isin(days[::k])] = np.nan            # giữ nguyên vị thế giữa các lần cân bằng
        W = W.ffill().fillna(0.0)
        W = W.where(okc | (W == 0), 0.0)                    # coin mất dữ liệu: đóng
        fpnl = (W * fund).sum(axis=1)                        # short futures nhận funding dương
        bpnl = (W * (sret.fillna(0) - ret.fillna(0))).sum(axis=1)   # spot lên – futures lên (chênh lệch)
        turn = W.diff().abs().sum(axis=1).fillna(W.abs().sum(axis=1))
        net = fpnl + bpnl - turn * CP_CARRY
        rows.append(((look, n, k, thr), net, fpnl, bpnl, turn))
    best = max(rows, key=lambda r: (metrics(r[1][tr]) or {"sharpe": -9})["sharpe"])
    for (look, n, k, thr), net, fpnl, bpnl, turn in rows:
        a, b = metrics(net[tr]), metrics(net[te])
        star = " ← tốt nhất năm đầu" if (look, n, k, thr) == best[0] else ""
        print(f"  look={look} n={n:2d} cân bằng {k} ngày ngưỡng {thr * 100:.2f}%/8h{star}\n     năm đầu: {fm(a)}\n     năm sau: {fm(b)}"
              f"   | năm sau: funding {fpnl[te].sum() * 100:+.1f}%, chênh lệch {bpnl[te].sum() * 100:+.1f}%, phí "
              f"{(turn[te] * CP_CARRY).sum() * 100:.1f}%")
    te_sh = [metrics(r[1][te])["sharpe"] for r in rows if metrics(r[1][te])]
    print(f"\n  Mọi tham số, năm sau: Sharpe trung vị {np.median(te_sh):+.2f}; {sum(x > 0 for x in te_sh)}/{len(te_sh)} bộ có lãi")
    (look, n, k, thr), net, fpnl, bpnl, turn = best
    for a_, b_ in (("2024-11-01", "2025-05-01"), ("2025-05-01", "2025-11-01"), ("2025-11-01", "2026-05-01"), ("2026-05-01", "2026-11-02")):
        msk = (days >= pd.Timestamp(a_, tz="UTC")) & (days < pd.Timestamp(b_, tz="UTC"))
        print(f"  {a_} → {b_}: {fm(metrics(net[msk]))}")
    return rows
