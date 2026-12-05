import pickle, sys, numpy as np, pandas as pd
exec(open('an.py').read().split("print('tổng'")[0])
c = df[df.btc24 < -0.03].copy()
c['ngay'] = day[c.index]
print('số ngày sập riêng biệt', c.ngay.nunique(), 'IS', c[c.IS].ngay.nunique(), 'OOS', c[~c.IS].ngay.nunique())
g = c.groupby('ngay').agg(n=('giu72', 'size'), tb=('giu72', 'mean'), btc=('btc24', 'mean')).sort_values('n', ascending=False)
print(g.head(12).to_string())
# bỏ lần lượt ngày lớn nhất
for k in (1, 3, 5):
    top = set(g.index[:k]); m = ~c.ngay.isin(top)
    print(f'bỏ {k} ngày nhiều sự kiện nhất: TRONG {c[m & c.IS].giu72.mean():+.1%}  NGOÀI {c[m & ~c.IS].giu72.mean():+.1%}')
# trung bình theo NGÀY (mỗi ngày 1 phiếu)
for lab, m in (('TRONG', c.IS), ('NGOÀI', ~c.IS)):
    d = c[m].groupby('ngay').giu72.mean()
    print(lab, 'TB theo ngày', f'{d.mean():+.1%}', 'ngày dương', f'{(d>0).mean():.0%}', 'số ngày', len(d))
print(c.groupby(pd.to_datetime(c.t, unit='ms').dt.to_period('Q')).giu72.agg(['mean', 'size']).to_string())
# BTC thresholds
for th in (-0.02, -0.03, -0.05, -0.08):
    for lab, m in (('TRONG', df.IS), ('NGOÀI', ~df.IS)):
        k = (m & (df.btc24 < th)).values
        print(f'BTC<{th:.0%} {lab} n{k.sum()} giu24 {df.giu24[k].mean():+.1%} giu72 {df.giu72[k].mean():+.1%} {boot(df.giu72.values,k)} ngày {day[k].nunique()}')
