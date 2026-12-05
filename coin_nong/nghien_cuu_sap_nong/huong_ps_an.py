import numpy as np
O=np.load('/tmp/claude-0/pre/huong_ps.npy'); SPLIT=1751328000000; X=0.10; COST=0.003
t,lab,r24f=O[:,0],O[:,1],O[:,19]
pnl=np.where(lab==1,X,np.where(lab==0,-X,np.where(lab==-1,-X,np.clip(r24f,-X,X))))
RL=(pnl-COST)/X; RS=(-pnl-COST)/X; tr=t<SPLIT; te=~tr
print('tổng: LONG trong %+.3f ngoài %+.3f | SHORT trong %+.3f ngoài %+.3f'%(RL[tr].mean(),RL[te].mean(),RS[tr].mean(),RS[te].mean()))
names=['OI 4h','OI 24h','top trader vị thế L/S','top trader tài khoản L/S','toàn TT tài khoản L/S','Δ top vị thế 24h','Δ toàn TT 24h','taker mua/bán 1h','taker 4h','funding','top/đám đông']
for j,nm in enumerate(names):
    v=O[:,20+j]; ok=np.isfinite(v)
    q=np.quantile(v[tr&ok],[0.2,0.8]); s=[]
    for m in (tr,te):
        lo=m&ok&(v<=q[0]); hi=m&ok&(v>=q[1])
        s.append((RL[lo].mean(),RL[hi].mean(),RS[lo].mean(),RS[hi].mean(),np.mean(lab[lo&(lab>=0)]==1),np.mean(lab[hi&(lab>=0)]==1)))
    print(f'{nm:24s} q20={q[0]:.4g} q80={q[1]:.4g} | LONG thấp/cao trong {s[0][0]:+.3f}/{s[0][1]:+.3f} ngoài {s[1][0]:+.3f}/{s[1][1]:+.3f} | SHORT thấp/cao trong {s[0][2]:+.3f}/{s[0][3]:+.3f} ngoài {s[1][2]:+.3f}/{s[1][3]:+.3f} | lên trước {s[0][4]*100:.0f}/{s[0][5]*100:.0f} {s[1][4]*100:.0f}/{s[1][5]*100:.0f}')
