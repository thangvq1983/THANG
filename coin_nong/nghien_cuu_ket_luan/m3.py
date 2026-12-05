exec(open('m.py').read().split("T=[c for c")[0])
day=pd.to_datetime(df.t,unit='ms').dt.floor('D')
def boot(y,keep,n=2000):
    d=pd.DataFrame({'y':y[keep],'d':day[keep].values}).dropna(); g=d.groupby('d').y.agg(['sum','count'])
    idx=np.random.default_rng(1).integers(0,len(g),(n,len(g))); m=g['sum'].values[idx].sum(1)/g['count'].values[idx].sum(1)
    return np.round(np.percentile(m,[5,95]),3)
IS=(df.t<SPLIT).values; OOS=~IS
avoid=(df.funding>=0.0005)|(df.vol24_usdt<20e6)
for tgt in ['S1_short_ngay@2.0','S3_short_duoi_ema20@2.0','S2_short_can_da@2.0']:
    y=df[tgt].values.astype(float)
    pts=[];rules=[]
    for f in F:
        if f in('funding','vol24_usdt'):continue
        v=df[f].values.astype(float); med=np.nanmedian(v[IS])
        hi=IS&(v>=med)&~avoid; lo=IS&(v<med)&~avoid
        d=np.nanmean(y[hi])-np.nanmean(y[lo])
        if abs(d)>=0.06:
            rules.append((f,'>=' if d>0 else '<',round(med,4),round(d,3)))
            pts.append(np.where(np.isnan(v),0,((v>=med) if d>0 else (v<med)).astype(int)))
    S=np.sum(pts,0)
    print(tgt,'rules',rules)
    for k in range(0,len(pts)+1):
        for nm,m in(('IS',IS),('OOS',OOS)):
            sel=m&~avoid.values&(S>=k)
            if sel.sum()>=40: print(f'  điểm≥{k} {nm}: n{sel.sum()} R {np.nanmean(y[sel]):+.3f} CI{boot(y,sel)} giảm72 {np.mean(df.r72[sel]<0):.0%}')
