# 3.3: thử vào sớm hơn cho LONG hồi khi thị trường sập (ngưỡng −12/−15%, lệnh mua chờ ở −20%) – đều kém hơn, không dùng.
import sys, os, numpy as np
sys.path.insert(0,'/tmp/claude-0/hot'); os.chdir('/tmp/claude-0/hot')
import research as R
data=R.load(); H=3600_000; SPLIT=R.SPLIT; FEE=R.FEE_SLIP
b=data['BTCUSDT'][0]; BI={int(t):k for k,t in enumerate(b[:,0])}; BC=b[:,4]
def btc24(t):
    k=BI.get(int(t)); return BC[k]/BC[k-24]-1 if k is not None and k>=24 else None
def sim_long(a,fr,j,e,sl_pct=0.20,max_h=72,intrabar=False):
    sl=e*(1-sl_pct); risk=e-sl
    end=min(len(a),j+max_h)
    for jj in range(j,end):
        o,h,l,c=a[jj,1:5]
        hit=None
        if jj==j and intrabar:
            hit=sl if l<=sl else None
        elif l<=sl: hit=min(o,sl)
        if hit is None and jj==end-1: hit=c
        if hit is not None:
            f=R.funding_sum(fr,a[j,0],a[jj,0]+H)
            return (hit-e-e*FEE-f*e)/risk
    return None
res={}
def add(k,t,v):
    if v is not None: res.setdefault(k,[]).append((t,v))
for sym,(a,fr) in data.items():
    if sym=='BTCUSDT' or len(a)<24*14: continue
    c,t=a[:,4],a[:,0]
    for thr in (-0.12,-0.15,-0.20):
        last=-10**9
        for i in range(24*7,len(a)-1):
            if t[i]-t[i-24]!=24*H: continue
            if c[i]/c[i-24]-1<=thr and i-last>72:
                last=i; bt=btc24(t[i])
                if bt is not None and bt<-0.03:
                    add(f'đóng nến {int(thr*100)}%',t[i],sim_long(a,fr,i+1,a[i+1,1]))
    # intrabar: lệnh mua chờ ở mức -20% so với giá 24h trước; BTC đo ở nến trước (đã biết)
    last=-10**9
    for i in range(24*7,len(a)-1):
        if t[i]-t[i-24]!=24*H: continue
        ref=c[i-24]; lv=ref*0.8
        if a[i,3]<=lv and i-last>72:
            last=i; bt=btc24(t[i-1])
            if bt is not None and bt<-0.03:
                e=min(a[i,1],lv); add('chạm -20% trong nến (BTC nến trước)',t[i],sim_long(a,fr,i,e,intrabar=True))
            bt2=btc24(t[i])
            if bt2 is not None and bt2<-0.03:
                e=min(a[i,1],lv); add('chạm -20% trong nến (BTC cuối nến – nhìn trước)',t[i],sim_long(a,fr,i,e,intrabar=True))
D=86400000
for k,v in res.items():
    out=[]
    for nm,sel in (('IS',[x for x in v if x[0]<SPLIT]),('OOS',[x for x in v if x[0]>=SPLIT])):
        y=np.array([x[1] for x in sel]); days={}
        for tt,x in sel: days.setdefault(tt//D,[]).append(x)
        dm=np.mean([np.mean(z) for z in days.values()])
        out.append(f"{nm} n{len(y):5d} TB {y.mean():+.3f}R theo ngày {dm:+.3f}R thắng {np.mean(y>0)*100:.0f}%")
    print(f"{k:48s} "+' | '.join(out))
