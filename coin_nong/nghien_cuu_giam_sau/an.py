import pickle, sys, numpy as np, pandas as pd
df = pd.DataFrame(pickle.load(open(sys.argv[1], 'rb')))
SPLIT = 1751328000000
df['IS'] = df.t < SPLIT
day = pd.to_datetime(df.t, unit='ms').dt.floor('D')
def boot(y, keep, n=2000):
    d = pd.DataFrame({'y': y[keep], 'd': day[keep].values}).dropna(); g = d.groupby('d').y.agg(['sum', 'count'])
    if len(g) < 5: return [np.nan, np.nan]
    idx = np.random.default_rng(1).integers(0, len(g), (n, len(g))); m = g['sum'].values[idx].sum(1) / g['count'].values[idx].sum(1)
    return np.round(np.percentile(m, [5, 95]), 3)
print('tổng', len(df), 'IS', df.IS.sum(), 'đã hủy niêm yết sau đó', df.da_huy.sum())
for thr in (-0.20, -0.25, -0.30, -0.40):
    for lab, m in (('TRONG', df.IS), ('NGOÀI', ~df.IS)):
        g = df[m & (df.giam24 <= thr)]
        print(f'giảm≤{thr:.0%} {lab}: n{len(g)} | hồi≥10%/24h {np.mean(g.max_tang_24>=.10):.0%} hồi≥20%/72h {np.mean(g.max_tang_72>=.2):.0%} '
              f'| cao hơn sau 24h {np.nanmean(g.r24>0):.0%} 72h {np.nanmean(g.r72>0):.0%} 7d {np.nanmean(g.r168>0):.0%} | tv72 {np.nanmedian(g.r72):+.1%} tb72 {np.nanmean(g.r72):+.1%} '
              f'| giảm thêm ≥20%/72h {np.mean(g.max_giam_72<=-.2):.0%}')
S = [c for c in df.columns if '@' in c] + ['giu24', 'giu72']
print()
for c in S:
    y = df[c].values.astype(float)
    a = df.IS.values & ~np.isnan(y); b = ~df.IS.values & ~np.isnan(y)
    print(f'{c:22s} TRONG n{a.sum():4d} {np.nanmean(y[a]):+.3f} {boot(y,a)} | NGOÀI n{b.sum():4d} {np.nanmean(y[b]):+.3f} {boot(y,b)}')
