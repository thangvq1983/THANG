import numpy as np
O=np.load('/tmp/claude-0/pre/huong_ps.npy'); SPLIT=1751328000000; X=0.10; COST=0.003
t,lab,r24f=O[:,0],O[:,1],O[:,19]
pnl=np.where(lab==1,X,np.where(lab==0,-X,np.where(lab==-1,-X,np.clip(r24f,-X,X))))
RL=(pnl-COST)/X; RS=(-pnl-COST)/X; tr=t<SPLIT; te=~tr
F=np.column_stack([O[:,2:19],O[:,20:31]]); F=np.where(np.isfinite(F),F,np.nan)
# chặn đuôi theo phân vị trong mẫu, chuẩn hóa
lo=np.nanquantile(F[tr],0.01,axis=0); hi=np.nanquantile(F[tr],0.99,axis=0); F=np.clip(F,lo,hi)
mu=np.nanmean(F[tr],0); sd=np.nanstd(F[tr],0)+1e-12; Z=np.nan_to_num((F-mu)/sd)
A=np.c_[np.ones(len(Z)),Z]
def ridge(y,lam=50.0):
    return np.linalg.solve(A[tr].T@A[tr]+lam*np.eye(A.shape[1]),A[tr].T@y[tr])
def auc(sc,yy):
    o=np.argsort(sc); r=np.empty(len(sc)); r[o]=np.arange(len(sc)); n1=yy.sum(); n0=len(yy)-n1
    return (r[yy==1].sum()-n1*(n1-1)/2)/(n1*n0)
for name,y in (('lãi LONG (R)',RL),('lên trước (0/1)',(lab==1).astype(float))):
    w=ridge(y); p=A@w
    res=lab>=0
    print(name,'AUC lên-trước trong %.3f ngoài %.3f'%(auc(p[tr&res],lab[tr&res]==1),auc(p[te&res],lab[te&res]==1)))
    for q in (0.05,0.1,0.2):
        a,b=np.quantile(p[tr],[q,1-q])
        L=p>=b; S=p<=a
        print(f'   top/bottom {q:.0%}: LONG trong {RL[tr&L].mean():+.3f} ngoài {RL[te&L].mean():+.3f} (n={ (te&L).sum()}) | SHORT trong {RS[tr&S].mean():+.3f} ngoài {RS[te&S].mean():+.3f} (n={(te&S).sum()})')
# thêm: tháng nào cũng ổn? (LONG top10% theo mô hình lãi LONG)
w=ridge(RL); p=A@w; b=np.quantile(p[tr],0.9); L=te&(p>=b)
import datetime as dt
mo=np.array([dt.datetime.fromtimestamp(x/1000,dt.timezone.utc).strftime('%Y-%m') for x in t])
print('theo tháng (ngoài mẫu, LONG top10%):',' '.join(f'{m[2:]}:{RL[L&(mo==m)].mean():+.2f}' for m in sorted(set(mo[L]))))
