# Kiểm chứng các quy tắc LONG/SHORT cho MỌI coin (quyết định lúc 00:00 UTC, giữ 24h). Đánh giá theo NGÀY (gộp lệnh cùng ngày) để khoảng tin cậy không bị thổi phồng.
import pickle, numpy as np, sys
cols, rows = pickle.load(open("/tmp/claude-0/all/obs.pkl", "rb"))
C = {c: i for i, c in enumerate(cols)}
sym = np.array([r[0] for r in rows]); A = np.array([r[1:] for r in rows], dtype=float)
g = lambda c: A[:, C[c] - 1]
t = g("t"); ent, ex, hi, lo, fp = g("ent"), g("ex"), g("hi"), g("lo"), g("fpaid")
COST = 0.0012
ret = ex / ent - 1
SPLIT = 1751328000000
days = np.unique(t); di = np.searchsorted(days, t)
# thị trường
btc = sym == "BTCUSDT"
bt = dict(zip(t[btc], np.c_[g("r7")[btc], g("xe20")[btc], g("r1")[btc]]))
breadth = np.array([np.mean(g("xe20")[di == k] > 0) for k in range(len(days))])
fmed = np.array([np.nanmedian(g("f")[di == k]) for k in range(len(days))])
B = breadth[di]; FM = fmed[di]
BR7 = np.array([bt.get(x, [np.nan]*3)[0] for x in t]); BXE = np.array([bt.get(x, [np.nan]*3)[1] for x in t])
def rank(c):
    v = g(c); out = np.full(len(v), np.nan)
    for k in range(len(days)):
        m = (di == k) & ~np.isnan(v)
        if m.sum() >= 20:
            r = v[m].argsort().argsort(); out[np.flatnonzero(m)] = r / (m.sum() - 1)
    return out
def pnl(side):           # side: +1 long, -1 short ; trừ phí + funding (long trả funding dương)
    return side * ret - COST - side * fp
KQ = []
def bao(ten, mask, side, ma=None):
    out = []; rec = {"ma": ma, "ten": ten, "huong": "LONG" if side > 0 else "SHORT"}
    for nm, pm in (("IS", t < SPLIT), ("OOS", t >= SPLIT)):
        m = mask & pm & ~np.isnan(ret)
        if m.sum() < 30: out.append(f"{nm}: n={m.sum()}"); rec[nm] = None; continue
        p = pnl(side)[m]; d = di[m]
        ud = np.unique(d); dm = np.array([p[d == u].mean() for u in ud])
        rng = np.random.default_rng(0); bs = [rng.choice(dm, len(dm)).mean() for _ in range(1000)]
        win = np.mean(p > 0)
        rec[nm] = {"n": int(m.sum()), "ngay": int(len(ud)), "tb_lenh": round(float(p.mean()) * 100, 2), "tb_ngay": round(float(dm.mean()) * 100, 2),
                   "ci": [round(float(np.percentile(bs, 2.5)) * 100, 2), round(float(np.percentile(bs, 97.5)) * 100, 2)], "thang": round(float(win), 3)}
        out.append(f"{nm}: n={m.sum()} ngày={len(ud)} TB/lệnh={p.mean()*100:+.2f}% TB/ngày={dm.mean()*100:+.2f}% CI[{np.percentile(bs,2.5)*100:+.2f},{np.percentile(bs,97.5)*100:+.2f}] thắng={win:.0%}")
    KQ.append(rec); print(f"{ten:<46}", " | ".join(out))
if __name__ == "__main__":
    ALL = np.ones(len(t), bool)
    print("Số quan sát", len(t), "ngày", len(days))
    bao("Mốc: LONG mọi coin", ALL, 1); bao("Mốc: SHORT mọi coin", ALL, -1)
    xe, r7, r1, f, tk, vs, p30 = g("xe20"), g("r7"), g("r1"), g("f"), g("taker"), g("vsurge"), g("pos30")
    bao("A Xu hướng: giá>EMA20d & r7>0 → LONG", (xe > 0) & (r7 > 0), 1)
    bao("A Xu hướng: giá<EMA20d & r7<0 → SHORT", (xe < 0) & (r7 < 0), -1)
    R7, R1, RF, RT = rank("r7"), rank("r1"), rank("f"), rank("taker")
    bao("B Đà 7d: top 10% → LONG", R7 >= 0.9, 1); bao("B Đà 7d: đáy 10% → SHORT", R7 <= 0.1, -1)
    bao("B' Đảo 7d: đáy 10% → LONG", R7 <= 0.1, 1); bao("B' Đảo 7d: top 10% → SHORT", R7 >= 0.9, -1)
    bao("C Đảo 1d: đáy 10% → LONG", R1 <= 0.1, 1); bao("C Đảo 1d: top 10% → SHORT", R1 >= 0.9, -1)
    bao("D Funding ≤ -0,05% → LONG", f <= -0.0005, 1); bao("D Funding ≥ +0,05% → SHORT", f >= 0.0005, -1)
    bao("D' Funding thấp 10% → LONG", RF <= 0.1, 1); bao("D' Funding cao 10% → SHORT", RF >= 0.9, -1)
    bao("E Taker mua cao 10% → LONG", RT >= 0.9, 1); bao("E Taker mua thấp 10% → SHORT", RT <= 0.1, -1)
    bao("F Vol x3 & r1>0 → LONG", (vs >= 3) & (r1 > 0), 1); bao("F Vol x3 & r1<0 → SHORT", (vs >= 3) & (r1 < 0), -1)
    bao("G Đỉnh 30d (pos30≥0,98) → LONG", p30 >= 0.98, 1); bao("G Đáy 30d (pos30≤0,02) → SHORT", p30 <= 0.02, -1)
    bao("H Thị trường: độ rộng>60% & BTC>EMA → LONG", (B > 0.6) & (BXE > 0), 1)
    bao("H Thị trường: độ rộng<40% & BTC<EMA → SHORT", (B < 0.4) & (BXE < 0), -1)
    bao("H BTC thôi: BTC>EMA → LONG BTC", btc & (BXE > 0), 1); bao("H BTC<EMA → SHORT BTC", btc & (BXE < 0), -1)
    import json; json.dump(KQ, open("/tmp/claude-0/all/kq_quy_tac.json", "w"), ensure_ascii=False)
