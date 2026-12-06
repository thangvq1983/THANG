# Sự kiện "bắt đầu tăng / bắt đầu giảm" trên nến 1h, đo kết quả sau đó (đã trừ phí + funding)
import glob, os, pickle, numpy as np
K="/tmp/claude-0/hot/k"; F="/tmp/claude-0/all/f"; H=3_600_000
EXCL={"XAUUSDT","XAGUSDT","PAXGUSDT","XAUTUSDT","USDCUSDT","FDUSDUSDT","BTCDOMUSDT","USDPUSDT","TUSDUSDT"}
btc=np.load(K+"/BTCUSDT.npy"); bt={int(t):c for t,c in zip(btc[:,0],btc[:,4])}
rows=[]
for f in sorted(glob.glob(K+"/*.npy")):
    sym=os.path.basename(f)[:-4]
    if sym in EXCL: continue
    a=np.load(f)
    if len(a)<24*30: continue
    t,o,h,l,c,qv,tb=[a[:,j] for j in range(7)]
    fr=np.load(f"{F}/{sym}.npy") if os.path.exists(f"{F}/{sym}.npy") else np.zeros((0,2))
    ft,fv=(fr[:,0],fr[:,1]) if len(fr) else (np.zeros(0),np.zeros(0))
    cq=np.concatenate([[0],np.cumsum(qv)]); ct=np.concatenate([[0],np.cumsum(tb)])
    pc=np.concatenate([[c[0]],c[:-1]]); tr=np.maximum(h-l,np.maximum(abs(h-pc),abs(l-pc)))
    last={1:-999,-1:-999}
    for i in range(24*8, len(a)-73):
        if t[i]-t[i-24*8]!=24*8*H: continue
        r4=c[i]/c[i-4]-1
        d=1 if r4>=0.05 else -1 if r4<=-0.05 else 0
        if not d: continue
        r24=c[i]/c[i-24]-1
        if d==1 and r24>=0.30: continue          # đã nóng rồi – không phải "bắt đầu"
        if d==-1 and r24<=-0.20: continue
        if i-last[d]<=24: continue               # lần đầu trong 24h
        if t[i+72]-t[i]!=72*H: continue
        last[d]=i
        v24=cq[i+1]-cq[i-23]
        vs4=(cq[i+1]-cq[i-3])/((cq[i-3]-cq[i-3-24*7])/42+1)     # vol 4h so với TB 4h của 7 ngày trước
        tk4=(ct[i+1]-ct[i-3])/max(cq[i+1]-cq[i-3],1)
        r7=c[i]/c[i-168]-1
        atr=tr[i-13:i+1].mean()
        ent=o[i+1]
        b0=bt.get(int(t[i])); b24=bt.get(int(t[i-24]))
        btc24=b0/b24-1 if b0 and b24 else 0
        m=(ft>t[i])&(ft<=t[i]+24*H); f24=fv[m].sum()
        m=(ft>t[i])&(ft<=t[i]+4*H); f4=fv[m].sum()
        fl=fv[ft<=t[i]][-1] if (ft<=t[i]).any() else 0
        hi=h[i+1:i+73]; lo=l[i+1:i+73]; cc=c[i+1:i+73]
        rows.append((sym,int(t[i]),d,r4,r24,r7,v24,vs4,tk4,atr/c[i],btc24,fl,ent,
                     cc[3]/ent-1,cc[23]/ent-1,cc[71]/ent-1,f4,f24,
                     hi.max()/ent-1, lo.min()/ent-1, hi[:24].max()/ent-1, lo[:24].min()/ent-1,
                     h[i-3:i+1].max(), l[i-3:i+1].min(), hi, lo, cc))
pickle.dump(rows,open("/tmp/claude-0/bd/ev.pkl","wb"))
print(len(rows), sum(r[2]==1 for r in rows), sum(r[2]==-1 for r in rows))
