# Quan sát 00:00 & 12:00 UTC cho mọi coin: đặc trưng + giá sau 4h / 24h / 72h (để đo XÁC SUẤT HƯỚNG)
import glob, os, pickle, numpy as np
K = "/tmp/claude-0/hot/k"; F = "/tmp/claude-0/all/f"; H = 3_600_000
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
    e480 = ema(c, 480); e50 = ema(c, 50); e20 = ema(c, 20)
    fr = np.load(f"{F}/{sym}.npy") if os.path.exists(f"{F}/{sym}.npy") else np.zeros((0, 2))
    ft, fv = (fr[:, 0], fr[:, 1]) if len(fr) else (np.zeros(0), np.zeros(0))
    pc = np.concatenate([[c[0]], c[:-1]])
    tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
    # RSI 14 (1h)
    d = np.diff(c, prepend=c[0]); up = np.where(d > 0, d, 0); dn = np.where(d < 0, -d, 0)
    au = ema(up, 27); ad = ema(dn, 27); rsi = 100 - 100/(1 + au/(ad+1e-12))
    idx = np.flatnonzero((t % (12*H) == 11*H))
    for i in idx:
        if i < 720 or i + 72 >= len(a): continue
        if t[i] - t[i-720] != 720*H or t[i+72] - t[i] != 72*H: continue
        v24 = qv[i-23:i+1].sum()
        if v24 < 20e6: continue
        fl = fv[ft <= t[i] + H]
        hi30, lo30 = h[i-719:i+1].max(), l[i-719:i+1].min()
        hi7, lo7 = h[i-167:i+1].max(), l[i-167:i+1].min()
        rows.append((sym, t[i] + H, c[i], c[i+4], c[i+24], c[i+72],
                     c[i]/c[i-4]-1, c[i]/c[i-24]-1, c[i]/c[i-168]-1, c[i]/c[i-720]-1,
                     c[i]/e480[i]-1, c[i]/e50[i]-1, c[i]/e20[i]-1, rsi[i],
                     tb[i-23:i+1].sum()/max(v24, 1), tb[i-3:i+1].sum()/max(qv[i-3:i+1].sum(), 1),
                     v24/(qv[i-191:i-23].sum()/7 + 1), (c[i]-lo30)/(hi30-lo30+1e-12), (c[i]-lo7)/(hi7-lo7+1e-12),
                     tr[i-23:i+1].mean()/c[i], fl[-1] if len(fl) else np.nan, v24))
cols = ["sym","t","ent","c4","c24","c72","r4","r24","r7","r30","xe20d","xe50","xe20","rsi","taker24","taker4","vsurge","pos30","pos7","atrp","f","v24"]
pickle.dump((cols, rows), open("/tmp/claude-0/dh/obs2.pkl", "wb"))
print(len(rows))
