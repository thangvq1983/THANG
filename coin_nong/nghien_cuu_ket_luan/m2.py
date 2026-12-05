exec(open('m.py').read().split("T=[c for c")[0])
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
Z=pd.DataFrame(StandardScaler().fit(X[(df.t<SPLIT).values]).transform(X),columns=F)
day=pd.to_datetime(df.t,unit='ms').dt.floor('D')
def boot(y,keep,n=2000,seed=1):
    d=pd.DataFrame({'y':y[keep],'d':day[keep].values}).dropna(); g=d.groupby('d').y.agg(['sum','count'])
    rng=np.random.default_rng(seed); idx=rng.integers(0,len(g),(n,len(g)))
    m=g['sum'].values[idx].sum(1)/g['count'].values[idx].sum(1); return np.percentile(m,[5,95])
for tgt in ['S1_short_ngay@2.0','S2_short_can_da@2.0','S3_short_duoi_ema20@2.0','S3_short_duoi_ema20@1.5','S4_long_pha_dinh@2.0','S5_long_hoi_ema20@2.0']:
    y=df[tgt].values.astype(float)
    tr=(df.t<SPLIT).values&~np.isnan(y); te=(df.t>=SPLIT).values&~np.isnan(y)
    r=Ridge(alpha=10).fit(Z[tr],y[tr]); p=r.predict(Z)
    coef=sorted(zip(F,r.coef_),key=lambda x:-abs(x[1]))[:6]
    # walk-forward ridge theo tháng
    pr=np.full(len(df),np.nan)
    for m in sorted(mo.unique())[6:]:
        a=(mo<m).values&~np.isnan(y); b=(mo==m).values
        if b.sum(): pr[b]=Ridge(alpha=10).fit(Z[a],y[a]).predict(Z[b])
    ok=~np.isnan(pr)&~np.isnan(y); q=np.nanquantile(pr[ok],.8)
    k1=te&(p>=np.quantile(p[te],.8)); k2=ok&(pr>=q)
    # nửa sau ngoài mẫu
    late=(df.t>=1767225600000).values
    print(f'{tgt}\n  IS-fit top20 OOS {np.nanmean(y[k1]):+.3f} CI90 {boot(y,k1)} | OOS 2026 only {np.nanmean(y[k1&late]):+.3f} n{(k1&late).sum()}'
          f'\n  WF-ridge top20 {np.nanmean(y[k2]):+.3f} CI90 {boot(y,k2)} n{k2.sum()}'
          f'\n  coef {[(c,round(v,3)) for c,v in coef]}')
