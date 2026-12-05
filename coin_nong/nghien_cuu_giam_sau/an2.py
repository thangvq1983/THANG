import pickle, sys, numpy as np, pandas as pd
exec(open('an.py').read().split("print('tổng'")[0])
q = pd.to_datetime(df.t, unit='ms').dt.to_period('Q')
print('giu72 theo quý:', ' '.join(f'{k}:{v:+.1%}(n{n})' for k, v, n in zip(*[list(x) for x in zip(*[(k, g.giu72.mean(), len(g)) for k, g in df.groupby(q)])])))
y = df.giu72.values
print('phân bố giu72: lỗ >20%', f'{np.mean(y<-.2):.0%}', 'lỗ >40%', f'{np.mean(y<-.4):.0%}', 'lãi >20%', f'{np.mean(y>.2):.0%}', 'trung vị', f'{np.median(y):+.1%}')
B = [('giảm 20–25%', lambda d: d.giam24 > -0.25), ('giảm 25–30%', lambda d: (d.giam24 <= -0.25) & (d.giam24 > -0.30)), ('giảm ≥30%', lambda d: d.giam24 <= -0.30),
     ('BTC 24h < −3% (cả thị trường sập)', lambda d: d.btc24 < -0.03), ('BTC 24h ≥ −3% (riêng coin)', lambda d: d.btc24 >= -0.03),
     ('funding < 0', lambda d: d.funding < 0), ('funding ≥ 0', lambda d: d.funding >= 0),
     ('vol24 < 20M', lambda d: d.vol24 < 20e6), ('vol24 ≥ 20M', lambda d: d.vol24 >= 20e6),
     ('coin < 60 ngày', lambda d: d.tuoi < 60), ('coin ≥ 1 năm', lambda d: d.tuoi >= 365),
     ('cách đỉnh 30 ngày ≤ −50%', lambda d: d.tu_dinh30 <= -0.5), ('cách đỉnh 30 ngày > −50%', lambda d: d.tu_dinh30 > -0.5),
     ('vol gấp ≥ 5 lần', lambda d: d.vol_x >= 5), ('vol gấp < 2 lần', lambda d: d.vol_x < 2),
     ('rơi 4h ≤ −15% (đang rơi nhanh)', lambda d: d.giam4 <= -0.15), ('đã bật khỏi đáy ≥ 10%', lambda d: d.cach_day24 >= 0.10),
     ('bán chủ động 4h > 55%', lambda d: d.taker4 < 0.45)]
print()
for nm, f in B:
    s = []
    for lab, m in (('TRONG', df.IS), ('NGOÀI', ~df.IS)):
        g = df[m & f(df)]; k = (m & f(df)).values
        s.append(f'{lab} n{len(g):4d} giu72 {g.giu72.mean():+.1%} {boot(df.giu72.values, k)} hồi≥20% {np.mean(g.max_tang_72>=.2):.0%} L3 {g["L3_pha_cau_truc@2.0"].mean():+.2f}R shortTiep {g["S1_short_tiep@2.0"].mean():+.2f}R')
    print(f'{nm:36s} | ' + ' | '.join(s))
