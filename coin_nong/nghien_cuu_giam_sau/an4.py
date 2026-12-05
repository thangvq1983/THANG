import pickle, sys, numpy as np, pandas as pd
exec(open('an.py').read().split("print('tổng'")[0])
for nm, m0 in (('tất cả', df.giam24 <= 0), ('BTC 24h < −3%', df.btc24 < -0.03), ('BTC 24h ≥ −3%', df.btc24 >= -0.03)):
    for col in ('L1_giu72_sl', 'L1_giu72_sl20', 'L1_giu24_sl', 'giu72'):
        s = []
        for lab, m in (('TRONG', df.IS), ('NGOÀI', ~df.IS)):
            k = (m & m0).values & ~np.isnan(df[col].values.astype(float))
            y = df[col].values.astype(float)
            dd = pd.Series(y[k]).groupby(day[k].values).mean()
            s.append(f'{lab} n{k.sum()} {np.mean(y[k]):+.3f} {boot(y,k)} theo ngày {dd.mean():+.3f}')
        print(f'{nm:14s} {col:14s} ' + ' | '.join(s))
print('SL trung vị %', df.sl_pct.median())
