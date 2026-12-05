# Tạo bảng đặc trưng mỗi 2 giờ cho mọi coin + nhãn "tăng nóng trong 24h tới"
import glob, os, sys, numpy as np, pickle
sys.path.insert(0,'/home/user/thang')
from coin_nong import nghien_cuu_lib as R
H=3_600_000
os.chdir('/tmp/claude-0/hot')
data=R.load('/tmp/claude-0/hot') if R.load.__code__.co_argcount else R.load()
btc=data['BTCUSDT'][0]; btc_t={int(t):i for i,t in enumerate(btc[:,0])}; bc=btc[:,4]
rows=[]
def roll_sum(x,n):
    c=np.concatenate([[0],np.cumsum(x)]); out=np.full(len(x),np.nan); out[n-1:]=c[n:]-c[:-n]; return out
def roll_max(x,n):
    from numpy.lib.stride_tricks import sliding_window_view as sw
    out=np.full(len(x),np.nan); 
    if len(x)>=n: out[n-1:]=sw(x,n).max(1)
    return out
def roll_min(x,n):
    from numpy.lib.stride_tricks import sliding_window_view as sw
    out=np.full(len(x),np.nan)
    if len(x)>=n: out[n-1:]=sw(x,n).min(1)
    return out
for sym,(a,_) in data.items():
    n=len(a)
    if n<24*40: continue
    t,o,h,l,c,qv,tb=[a[:,k] for k in range(7)]
    v4=roll_sum(qv,4); v24=roll_sum(qv,24); v7=roll_sum(qv,168)
    tb4=roll_sum(tb,4); tb24=roll_sum(tb,24)
    hi72=roll_max(h,72); lo72=roll_min(l,72); hi30=roll_max(h,720); lo30=roll_min(l,720)
    tr=np.maximum(h-l,np.maximum(abs(h-np.r_[c[0],c[:-1]]),abs(l-np.r_[c[0],c[:-1]])))
    atr24=roll_sum(tr,24)/24; atr168=roll_sum(tr,168)/168
    # nhãn: max close trong 24h tới / close hiện tại
    from numpy.lib.stride_tricks import sliding_window_view as sw
    fut=np.full(n,np.nan); fut[:n-24]=sw(c[1:],24).max(1)[:n-24]/c[:n-24]-1
    futh=np.full(n,np.nan); futh[:n-24]=sw(h[1:],24).max(1)[:n-24]/c[:n-24]-1
    futl=np.full(n,np.nan); futl[:n-24]=sw(l[1:],24).min(1)[:n-24]/c[:n-24]-1
    r24f=np.full(n,np.nan); r24f[:n-24]=c[24:]/c[:n-24]-1
    idx=np.arange(720,n-24,2)
    ok=(t[idx]-t[idx-720])==720*H
    idx=idx[ok]
    if not len(idx): continue
    bi=np.array([btc_t.get(int(x),-1) for x in t[idx]])
    b24=np.where(bi>=24,bc[np.maximum(bi,24)]/bc[np.maximum(bi-24,0)]-1,0)
    f=np.column_stack([
        t[idx],
        c[idx]/c[idx-24]-1, c[idx]/c[idx-4]-1, c[idx]/c[idx-168]-1,
        v4[idx]/(v7[idx-4]/42+1e-9), v24[idx]/(v7[idx]/7+1e-9),
        tb4[idx]/(v4[idx]+1e-9), tb24[idx]/(v24[idx]+1e-9),
        (hi72[idx]-lo72[idx])/c[idx], c[idx]/hi30[idx]-1, c[idx]/lo30[idx]-1,
        atr24[idx]/(atr168[idx]+1e-12), np.log10(v24[idx]+1), (idx)/24.0, b24,
        fut[idx], futh[idx], futl[idx], r24f[idx]])
    f=np.column_stack([f, np.full(len(idx), hash(sym)%10**9)])
    rows.append(f.astype(np.float64)); 
X=np.concatenate(rows)
X=X[np.isfinite(X).all(1)]
np.save('/tmp/claude-0/pre/X.npy',X)
print(X.shape)
