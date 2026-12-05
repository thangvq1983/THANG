import pickle,numpy as np,pandas as pd
from sklearn.linear_model import Ridge
from sklearn.ensemble import HistGradientBoostingRegressor as GB
df=pd.DataFrame(pickle.load(open('feat.pkl','rb')))
SPLIT=1751328000000
F=['tang24','r7d_tu_day','vol_x','cach_dinh24','funding','taker_mua','tuoi_ngay','btc24','vol24_usdt','gio','oi24','oi4','oiv_vol','taker1','taker4','top','top_d24','glob','glob_d24','topacc']
X=df[F].copy(); X['vol24_usdt']=np.log(X['vol24_usdt']); X['tuoi_ngay']=np.log1p(X['tuoi_ngay']); X['gio']=np.sin(X['gio']/24*2*np.pi)
X=X.clip(X.quantile(.01),X.quantile(.99),axis=1).fillna(X.median())
mo=pd.to_datetime(df.t,unit='ms').dt.to_period('M')
T=[c for c in df.columns if '@' in c]
def rep(name,pred,y,mask):
    p=pred[mask]; yy=y[mask]; ok=~np.isnan(yy); p,yy=p[ok],yy[ok]
    q=np.quantile(p,[.8]); top=yy[p>=q[0]]
    return f'{name}: all {yy.mean():+.3f} (n{len(yy)}) | top20% {top.mean():+.3f} t={top.mean()/top.std()*np.sqrt(len(top)):+.1f} n{len(top)}'
for tgt in T:
    y=df[tgt].values.astype(float)
    # 1) chia đôi cố định
    tr=(df.t<SPLIT).values&~np.isnan(y); te=(df.t>=SPLIT).values
    out=[]
    for nm,mdl in (('ridge',Ridge(alpha=10)),('gb',GB(max_depth=3,max_iter=150,learning_rate=.05,min_samples_leaf=40))):
        mdl.fit(X[tr],y[tr]); out.append(rep(nm,mdl.predict(X),y,te))
    # 2) walk-forward theo tháng (huấn luyện mọi tháng trước, ≥ 6 tháng)
    pr=np.full(len(df),np.nan); months=sorted(mo.unique())
    for m in months[6:]:
        trm=(mo<m).values&~np.isnan(y); tem=(mo==m).values
        if tem.sum()==0: continue
        g=GB(max_depth=3,max_iter=150,learning_rate=.05,min_samples_leaf=40).fit(X[trm],y[trm]); pr[tem]=g.predict(X[tem])
    ok=~np.isnan(pr); out.append(rep('wf-gb',pr,y,ok))
    print(tgt,' || '.join(out))
