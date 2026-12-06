# Xây bảng quan sát hằng ngày (00:00 UTC) cho MỌI coin: đặc trưng tại lúc quyết định + lợi nhuận 24h sau (đã trừ phí, funding)
import glob, os, sys, pickle, numpy as np
K = "/tmp/claude-0/hot/k"; F = "/tmp/claude-0/all/f"
H = 3_600_000; D = 24 * H
EXCL = {"XAUUSDT","XAGUSDT","PAXGUSDT","XAUTUSDT","USDCUSDT","FDUSDUSDT","BTCDOMUSDT","USDPUSDT","TUSDUSDT"}
def ema(x, n):
    k = 2/(n+1); out = np.empty_like(x); e = x[0]
    for i, v in enumerate(x):
        e = v if i == 0 else e + k*(v-e); out[i] = e
    return out
rows = []
for f in sorted(glob.glob(K + "/*.npy")):
    sym = os.path.basename(f)[:-4]
    if sym in EXCL: continue
    a = np.load(f)
    if len(a) < 24*40: continue
    t, o, h, l, c, qv, tb = [a[:, j] for j in range(7)]
    # bỏ chỗ hở dữ liệu: yêu cầu nến liên tục
    e480 = ema(c, 480)                     # ~EMA 20 ngày
    fr = np.load(f"{F}/{sym}.npy") if os.path.exists(f"{F}/{sym}.npy") else np.zeros((0, 2))
    ft, fv = (fr[:, 0], fr[:, 1]) if len(fr) else (np.zeros(0), np.zeros(0))
    pc = np.concatenate([[c[0]], c[:-1]])
    tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
    idx = np.flatnonzero((t % D == D - H))     # nến 23:00 đóng lúc 00:00 → quyết định lúc 00:00
    for i in idx:
        if i < 24*30 or i + 24 >= len(a): continue
        if t[i] - t[i-720] != 720*H or t[i+24] - t[i] != 24*H: continue
        v24 = qv[i-23:i+1].sum()
        if v24 < 20e6: continue
        ent, ex = c[i], c[i+24]
        # funding trong thời gian giữ: các kỳ có thời điểm (t[i]+H, t[i]+25H]
        m = (ft > t[i] + H - 1) & (ft <= t[i] + 25*H)
        fpaid = fv[m].sum()
        fl = fv[ft <= t[i] + H]
        f_last = fl[-1] if len(fl) else np.nan
        f_avg3 = fl[-3:].mean() if len(fl) >= 3 else np.nan
        hi30, lo30 = h[i-719:i+1].max(), l[i-719:i+1].min()
        rows.append((sym, t[i] + H, ent, ex, h[i+1:i+25].max(), l[i+1:i+25].min(), fpaid,
                     c[i]/c[i-24]-1, c[i]/c[i-168]-1, c[i]/c[i-720]-1, c[i]/e480[i]-1,
                     tb[i-23:i+1].sum()/max(v24, 1), v24/ (qv[i-191:i-23].sum()/7 + 1), (c[i]-lo30)/(hi30-lo30+1e-12),
                     tr[i-23:i+1].mean()/c[i], f_last, f_avg3, v24, c[i]/c[i-4]-1))
cols = ["sym","t","ent","ex","hi","lo","fpaid","r1","r7","r30","xe20","taker","vsurge","pos30","atrp","f","f3","v24","r4"]
pickle.dump((cols, rows), open("/tmp/claude-0/all/obs.pkl", "wb"))
print(len(rows))
