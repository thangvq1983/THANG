# 3.3: so sánh vào sớm (lệnh chờ bán tại mức gãy, khớp trong nến) với đợi nến 1h đóng – cùng bộ lọc tín hiệu short.
import sys, os, pickle, numpy as np
sys.path.insert(0,'/tmp/claude-0/hot'); os.chdir('/tmp/claude-0/hot')
import research as R
data=R.load(); H=3600_000; SPLIT=R.SPLIT
X=pickle.load(open('/tmp/claude-0/oi/feat.pkl','rb'))
FEE=R.FEE_SLIP
def sim_at(a,fr,j,e,sl,tp_r,cons=True,max_h=72):
    """short vào giữa nến j ở giá e. Nến j: chạm SL nếu h>=sl (thận trọng: không biết thứ tự); TP chỉ tính từ nến sau."""
    risk=sl-e
    if risk<=0: return None
    tp=e-tp_r*risk
    for jj in range(j,min(len(a),j+max_h)):
        o,h,l,c=a[jj,1:5]
        if jj==j:
            hit=sl if (cons and h>=sl) else None
        else:
            hit=max(o,sl) if h>=sl else tp if l<=tp else None
        if hit is None and jj==min(len(a),j+max_h)-1: hit=c
        if hit is not None:
            f=R.funding_sum(fr,a[j,0],a[jj,0]+H)
            return (e-hit - e*FEE + f*e)/risk
    return None
rows=[]
for f in X:
    if f['sym'] not in data: continue
    g=f.get('glob')
    if not(f['funding']<0.0005 and f['vol24_usdt']>=20e6 and g is not None and g==g and g>=2): continue
    a,fr=data[f['sym']]; i=f['i']; n=len(a); end=min(n-1,i+72); at=R.atr(a)
    pk,pki=a[i,2],i; je=None; jc=None; pke=None
    for j in range(i+1,end):
        if a[j,2]>pk: pk,pki=a[j,2],j; continue
        if je is None and a[j,3]<a[pki,3]: je=j; pke=(pk,pki)
        if a[j,4]<a[pki,3]: jc=j; break
    o={'t':f['t'],'sym':f['sym']}
    if jc is not None:
        sl=pk+0.5*at[jc]; e=a[jc+1,1] if jc+1<n else None
        o['base']=R.sim(a,fr,jc+1,-1,sl,1.0); o['base15']=R.sim(a,fr,jc+1,-1,sl,1.5)
        o['tut_base']=e/pk-1 if e else None
    if je is not None:
        pk2,pki2=pke; sl=pk2+0.5*at[je-1]; lv=a[pki2,3]; e=min(a[je,1],lv)
        o['som']=sim_at(a,fr,je,e,sl,1.0); o['som15']=sim_at(a,fr,je,e,sl,1.5)
        o['som_lac']=sim_at(a,fr,je,e,sl,1.0,cons=False)
        o['tut_som']=e/pk2-1
        o['gay_that']= jc==je
    rows.append(o)
def st(sel,k):
    v=np.array([r[k] for r in sel if r.get(k) is not None])
    if not len(v): return 'n0'
    return f"n{len(v):4d} TB {v.mean():+.3f}R thắng {np.mean(v>0)*100:4.1f}%"
for k in ('base','base15','som','som15','som_lac'):
    print(f"{k:8s} IS {st([r for r in rows if r['t']<SPLIT],k):32s} OOS {st([r for r in rows if r['t']>=SPLIT],k)}")
for k in ('tut_base','tut_som'):
    v=np.array([r[k] for r in rows if r.get(k) is not None]); print(k,'giá vào so với đỉnh: trung vị %.1f%%'%(np.median(v)*100))
print('gãy thật cùng nến', np.mean([r['gay_that'] for r in rows if 'gay_that' in r]))
