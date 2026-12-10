import sys, os, pickle, numpy as np
sys.path.insert(0,'/tmp/claude-0/hot'); os.chdir('/tmp/claude-0/hot')
import research as R
data=R.load(); H=3600_000; SPLIT=R.SPLIT; FEE=R.FEE_SLIP
X=pickle.load(open('/tmp/claude-0/oi/feat.pkl','rb'))
def sim(a,fr,j,e,sl,tp1,tp2=None,part=1.0,be=None,mid=False,max_h=72):
    """short. tp1: chốt part ở tp1 (R); phần còn lại ở tp2 (R). be: dời SL về giá vào khi chạm be (R).
       mid=True: vào giữa nến j (nến j chỉ xét SL, thận trọng). Cùng nến chạm SL và TP → SL."""
    risk=sl-e
    if risk<=0: return None
    n=len(a); end=min(n,j+max_h); pnl=0.0; rem=1.0; cur_sl=sl; done1=False
    for jj in range(j,end):
        o,h,l,c=a[jj,1:5]
        if mid and jj==j:
            if h>=cur_sl: return (pnl+rem*(e-cur_sl))/risk - e*FEE/risk
            continue
        if h>=cur_sl:
            px=max(o,cur_sl); pnl+=rem*(e-px); rem=0; break
        if not done1 and l<=e-tp1*risk:
            q=part if tp2 else 1.0
            pnl+=q*tp1*risk; rem-=q; done1=True
            if rem<=1e-9: break
            if be is not None: cur_sl=e
        if done1 and tp2 and l<=e-tp2*risk:
            pnl+=rem*tp2*risk; rem=0; break
        if be is not None and not done1 and l<=e-be*risk: cur_sl=min(cur_sl,e)
    if rem>0: pnl+=rem*(e-a[end-1,4])
    f=R.funding_sum(fr,a[j,0],a[min(end-1,n-1),0]+H)
    return pnl/risk - e*FEE/risk + f*e/risk
V={'TP1R (hiện tại)':dict(tp1=1),'TP0.5R':dict(tp1=0.5),'TP0.75R':dict(tp1=0.75),'TP1.5R':dict(tp1=1.5),
   '½@0.5R+½@1R,BE':dict(tp1=0.5,tp2=1,part=0.5,be=0),'½@0.75R+½@1.5R,BE':dict(tp1=0.75,tp2=1.5,part=0.5,be=0),
   'TP1R+BE@0.5R':dict(tp1=1,be=0.5),'TP1R+BE@0.75R':dict(tp1=1,be=0.75)}
out={}
for f in X:
    if f['sym'] not in data: continue
    g=f.get('glob')
    if not(f['funding']<0.0005 and f['vol24_usdt']>=20e6 and g is not None and g==g and g>=2): continue
    a,fr=data[f['sym']]; i=f['i']; n=len(a); end=min(n-1,i+72); at=R.atr(a)
    pk,pki=a[i,2],i; je=None; pke=None
    for j in range(i+1,end):
        if a[j,2]>pk: pk,pki=a[j,2],j; continue
        if a[j,3]<a[pki,3]: je=j; pke=(pk,pki); break
    if je is None: continue
    pk2,pki2=pke; sl=pk2+0.5*at[je-1]; e=min(a[je,1],a[pki2,3])
    for k,kw in V.items():
        r=sim(a,fr,je,e,sl,mid=True,**kw)
        if r is not None: out.setdefault(k,[]).append((f['t']>=SPLIT,r))
for k,v in out.items():
    v=np.array(v); I=v[v[:,0]==0,1]; O=v[v[:,0]==1,1]
    print(f"{k:22s} trước07/25: thắng {np.mean(I>0)*100:4.1f}% TB {I.mean():+.3f}R | từ07/25: thắng {np.mean(O>0)*100:4.1f}% TB {O.mean():+.3f}R  (n {len(I)}/{len(O)})")
