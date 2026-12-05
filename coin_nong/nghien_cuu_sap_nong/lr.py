import numpy as np
X=np.load('/tmp/claude-0/pre/X.npy'); G=np.load('/tmp/claude-0/pre/G.npy')
SPLIT=1751328000000; t=X[:,0]; y=(X[:,15]>=0.30).astype(float)
cols=[0,1,2,3,4,5,6,7,8,9,10,11,13]   # bỏ age (tuổi theo dữ liệu, không chính xác)
Z=G[:,cols]; tr=t<SPLIT; te=~tr
mu=Z[tr].mean(0); sd=Z[tr].std(0)+1e-9; Zs=(Z-mu)/sd
Zs=np.column_stack([Zs, Zs[:,[0,1,2,7,10]]**2])
A=np.column_stack([np.ones(len(Zs)),Zs])
w=np.zeros(A.shape[1]); Atr=A[tr]; ytr=y[tr]
for it in range(400):
    p=1/(1+np.exp(-Atr@w)); g=Atr.T@(p-ytr)/len(ytr)+1e-4*w; 
    # Newton-ish: dùng Hessian
    Hs=(Atr*(p*(1-p))[:,None]).T@Atr/len(ytr)+1e-4*np.eye(len(w))
    w-=np.linalg.solve(Hs,g)
    if it>15: break
s=A@w; p=1/(1+np.exp(-s))
def auc(sc,yy):
    o=np.argsort(sc); r=np.empty(len(sc)); r[o]=np.arange(len(sc)); n1=yy.sum(); n0=len(yy)-n1
    return (r[yy==1].sum()-n1*(n1-1)/2)/(n1*n0)
print('AUC trong %.3f ngoài %.3f'%(auc(s[tr],y[tr]),auc(s[te],y[te])))
# top-k mỗi thời điểm
for part,m in (('trong',tr),('ngoài',te)):
    tt=t[m]; ss=s[m]; yy=y[m]; r24f=X[m,18]; fl=X[m,17]; fh=X[m,16]; r24=X[m,1]
    o=np.lexsort((-ss,tt)); tt,ss,yy,r24f,fl,fh,r24=tt[o],ss[o],yy[o],r24f[o],fl[o],fh[o],r24[o]
    first=np.r_[True,tt[1:]!=tt[:-1]]; grp=np.cumsum(first)-1; start=np.flatnonzero(first); rank=np.arange(len(tt))-start[grp]
    for k in (1,5,10):
        mk=rank<k
        print(f'{part} top{k}: n={mk.sum()} tăng≥30%/24h={yy[mk].mean()*100:.1f}%  r24 tới TB={np.mean(r24f[mk])*100:+.2f}% trung vị={np.median(r24f[mk])*100:+.2f}%  giảm≥20%={np.mean(fl[mk]<=-0.2)*100:.1f}%  đã tăng24h TB={np.mean(r24[mk])*100:.0f}%')
    # loại coin đã tăng >15%/24h (sắp nóng, chưa nóng)
    mm=r24<0.15
    tt2,ss2=tt[mm],ss[mm]; first=np.r_[True,tt2[1:]!=tt2[:-1]]; grp=np.cumsum(first)-1; start=np.flatnonzero(first); rank=np.arange(len(tt2))-start[grp]
    for k in (1,5,10):
        mk=rank<k
        print(f'{part} CHƯA NÓNG top{k}: tăng≥30%={yy[mm][mk].mean()*100:.1f}% r24 tới TB={np.mean(r24f[mm][mk])*100:+.2f}% trung vị={np.median(r24f[mm][mk])*100:+.2f}% giảm≥20%={np.mean(fl[mm][mk]<=-0.2)*100:.1f}%')
np.save('/tmp/claude-0/pre/w.npy',np.r_[w]); np.save('/tmp/claude-0/pre/musd.npy',np.r_[mu,sd])
print('w',np.round(w,3))
