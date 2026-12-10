import sys, os, pickle, numpy as np
exec(open('tp_short.py').read().split("V={")[0])
b=data['BTCUSDT'][0]; BI={int(t):k for k,t in enumerate(b[:,0])}; BC=b[:,4]
rows=[]
for f in X:
    if f['sym'] not in data: continue
    g=f.get('glob')
    if not(f['funding']<0.0005 and f['vol24_usdt']>=20e6 and g is not None and g==g and g>=2): continue
    a,fr=data[f['sym']]; i=f['i']; n=len(a); end=min(n-1,i+72); at=R.atr(a)
    pk,pki=a[i,2],i; je=None
    for j in range(i+1,end):
        if a[j,2]>pk: pk,pki=a[j,2],j; continue
        if a[j,3]<a[pki,3]: je=j; break
    if je is None: continue
    sl=pk+0.5*at[je-1]; e=min(a[je,1],a[pki,3]); r=sim(a,fr,je,e,sl,1,mid=True)
    k=BI.get(int(a[je-1,0])); bt=BC[k]/BC[k-24]-1 if k and k>=24 else 0
    rows.append(dict(t=f['t'],r=r,slp=(sl-e)/e,glob=g,gio=je-i,btc=bt,tang=f['tang24'],fund=f['funding']))
def show(nm,sel):
    I=np.array([x['r'] for x in sel if x['t']<SPLIT]); O=np.array([x['r'] for x in sel if x['t']>=SPLIT])
    print(f"{nm:30s} trước: n{len(I):3d} thắng {np.mean(I>0)*100:3.0f}% {I.mean():+.3f}R | sau: n{len(O):3d} thắng {np.mean(O>0)*100:3.0f}% {O.mean():+.3f}R")
show('tất cả',rows)
q=np.percentile([x['slp'] for x in rows],[33,67])
show('cắt lỗ hẹp (1/3 thấp)',[x for x in rows if x['slp']<=q[0]]); show('cắt lỗ giữa',[x for x in rows if q[0]<x['slp']<=q[1]]); show('cắt lỗ rộng',[x for x in rows if x['slp']>q[1]])
show('glob>=2.5',[x for x in rows if x['glob']>=2.5]); show('glob>=3',[x for x in rows if x['glob']>=3])
show('gãy trong 12h đầu',[x for x in rows if x['gio']<=12]); show('gãy sau 12h',[x for x in rows if x['gio']>12])
show('BTC 24h <0',[x for x in rows if x['btc']<0]); show('BTC 24h >=0',[x for x in rows if x['btc']>=0])
show('tăng lúc nóng <50%',[x for x in rows if x['tang']<0.5]); show('tăng lúc nóng >=50%',[x for x in rows if x['tang']>=0.5])
show('funding <0',[x for x in rows if x['fund']<0]); show('funding >=0',[x for x in rows if x['fund']>=0])
