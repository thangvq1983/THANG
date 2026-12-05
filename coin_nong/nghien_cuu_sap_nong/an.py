import numpy as np
X=np.load('/tmp/claude-0/pre/X.npy')
SPLIT=1751328000000
t=X[:,0]; y=(X[:,15]>=0.30).astype(float)
names=['r24','r4','r7d','vol4x','vol24x','tb4','tb24','range72','dhi30','dlo30','atrx','logv24','age','btc24']
F=X[:,1:15].copy()
# biến đổi ổn định
def tf(F):
    G=F.copy()
    for j in [3,4,10]: G[:,j]=np.log(np.clip(G[:,j],1e-3,1e3))
    G[:,9]=np.log1p(np.clip(G[:,9],-0.99,50))
    G[:,7]=np.log(np.clip(G[:,7],1e-3,10))
    for j in [0,1,2,13]: G[:,j]=np.clip(G[:,j],-0.9,3)
    G[:,12]=np.minimum(G[:,12],365)/365
    return G
G=tf(F)
tr=t<SPLIT; te=~tr
print('base rate trong/ngoài mẫu: %.3f%% %.3f%%'%(y[tr].mean()*100,y[te].mean()*100), 'n',tr.sum(),te.sum())
# đơn biến: tỷ lệ nhãn theo thập phân vị
for j,nm in enumerate(names):
    q=np.quantile(G[tr,j],np.linspace(0,1,11)); 
    b=np.clip(np.searchsorted(q,G[:,j])-1,0,9)
    a=[y[tr&(b==k)].mean()*100 for k in range(10)]; c=[y[te&(b==k)].mean()*100 for k in range(10)]
    print(f'{nm:8s}', ' '.join(f'{x:4.2f}' for x in a),' | ',' '.join(f'{x:4.2f}' for x in c))
np.save('/tmp/claude-0/pre/G.npy',G)
