import numpy as np, sys
X=float(sys.argv[1]) if len(sys.argv)>1 else 0.10
R=np.load(f'/tmp/claude-0/pre/huong_{int(X*100)}.npy'); SPLIT=1751328000000
t,lab=R[:,0],R[:,1]; F=R[:,2:-1]; r24f=R[:,-1]; COST=0.003
names=['r1h','r4h','r24h','r7d','vitri24','c/e20','e20/e50','c/e200','tb1h','tb4h','tb24h','vol1h_x','bong_tren','bong_duoi','cach_dinh4h','cach_day4h','diem']
# kết quả lệnh LONG: TP +X, SL -X, hết 24h đóng ở giá đóng
pnl=np.where(lab==1,X,np.where(lab==0,-X,np.where(lab==-1,-X,np.clip(r24f,-X,X))))
RL=(pnl-COST)/X; RS=(-pnl-COST)/X
tr=t<SPLIT; te=~tr
for nm,m in (('trong',tr),('ngoài',te)):
    res=(lab[m]>=0); print(f'{nm}: n={m.sum()} chạm +{X:.0%} trước {np.mean(lab[m][res]==1)*100:.1f}% | LONG TB {RL[m].mean():+.3f}R  SHORT TB {RS[m].mean():+.3f}R')
# mỗi đặc trưng: chênh tỷ lệ "lên trước" giữa ngũ phân vị trên/dưới
for j,nm in enumerate(names):
    q=np.quantile(F[tr,j],[0.2,0.8]); out=[]
    for m in (tr,te):
        lo=m&(F[:,j]<=q[0]); hi=m&(F[:,j]>=q[1])
        out.append((RL[lo].mean(),RL[hi].mean()))
    print(f'{nm:12s} LONG R  thấp {out[0][0]:+.3f} cao {out[0][1]:+.3f} | ngoài: thấp {out[1][0]:+.3f} cao {out[1][1]:+.3f}')
