import numpy as np, sys, os
sys.path.insert(0,'/home/user/thang')
from coin_nong import nghien_cuu_lib as R
exec(open('/tmp/claude-0/pre/build.py').read().split("rows=[]")[1].split("for sym,(a,_) in data.items():")[0])  # helper funcs
os.chdir('/tmp/claude-0/hot')
data=R.load('/tmp/claude-0/hot'); H=3_600_000
btc=data['BTCUSDT'][0]; btc_t={int(t):i for i,t in enumerate(btc[:,0])}; bc=btc[:,4]
w=np.load('/tmp/claude-0/pre/w.npy'); ms=np.load('/tmp/claude-0/pre/musd.npy'); mu,sd=ms[:13],ms[13:]
SPLIT=1751328000000
def feats(a):
    t,o,h,l,c,qv,tb=[a[:,k] for k in range(7)]; n=len(a)
    v4=roll_sum(qv,4); v24=roll_sum(qv,24); v7=roll_sum(qv,168); tb4=roll_sum(tb,4); tb24=roll_sum(tb,24)
    hi72=roll_max(h,72); lo72=roll_min(l,72); hi30=roll_max(h,720); lo30=roll_min(l,720)
    pc=np.r_[c[0],c[:-1]]; tr=np.maximum(h-l,np.maximum(abs(h-pc),abs(l-pc)))
    atr24=roll_sum(tr,24)/24; atr168=roll_sum(tr,168)/168
    i=np.arange(n); im=lambda k: np.maximum(i-k,0)
    bi=np.array([btc_t.get(int(x),-1) for x in t]); b24=np.where(bi>=24,bc[np.maximum(bi,24)]/bc[np.maximum(bi-24,0)]-1,0)
    F=np.column_stack([c/c[im(24)]-1,c/c[im(4)]-1,c/c[im(168)]-1,v4/(v7[im(4)]/42+1e-9),v24/(v7/7+1e-9),tb4/(v4+1e-9),tb24/(v24+1e-9),
                       (hi72-lo72)/c,c/hi30-1,c/lo30-1,atr24/(atr168+1e-12),np.log10(v24+1),b24])
    G=F.copy()
    for j in [3,4,10]: G[:,j]=np.log(np.clip(G[:,j],1e-3,1e3))
    G[:,9]=np.log1p(np.clip(G[:,9],-0.99,50)); G[:,7]=np.log(np.clip(G[:,7],1e-3,10))
    for j in [0,1,2,12]: G[:,j]=np.clip(G[:,j],-0.9,3)
    Z=(G-mu)/sd; Z=np.column_stack([Z,Z[:,[0,1,2,7,10]]**2]); s=np.c_[np.ones(n),Z]@w
    s[:720]=-99; s[~np.isfinite(s)]=-99
    return s, atr24, F[:,0]
# điểm mọi coin mọi giờ -> xếp hạng theo giờ
S={}; T=set()
for sym,(a,fr) in data.items():
    if len(a)<24*40: continue
    s,at,r24=feats(a); S[sym]=(s,at,r24)
times={}
for sym,(s,at,r24) in S.items():
    a=data[sym][0]
    for i in np.flatnonzero((s>-99)&(r24<0.30)&(r24>=-0.10)):
        if i%2: continue
        times.setdefault(int(a[i,0]),[]).append((s[i],sym,i))
res={}
for K in (3,10):
  for rule in ('ngay','pha_dinh24'):
    for tp in (2.0,3.0):
      out={'trong':[], 'ngoai':[]}; busy={}
      for tm in sorted(times):
        for sc_,sym,i in sorted(times[tm],reverse=True)[:K]:
            if busy.get(sym,-1)>=i: continue
            a,fr=data[sym]; s,at,_=S[sym]; n=len(a)
            if rule=='ngay': j=i
            else:
                j=None; hi=a[i-23:i+1,2].max()
                for k in range(i+1,min(n-1,i+12)):
                    if a[k,4]>hi: j=k;break
                if j is None: continue
            if j+1>=n: continue
            sl=a[j+1,1]-2*at[j]
            r=R.sim(a,fr,j+1,1,sl,tp,48)
            if r is None: continue
            busy[sym]=j+48
            out['trong' if tm<SPLIT else 'ngoai'].append(r)
      print(K,rule,tp,{k:R.stats(v) for k,v in out.items()},flush=True)
