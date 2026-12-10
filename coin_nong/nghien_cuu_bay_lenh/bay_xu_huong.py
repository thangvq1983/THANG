import sys, os, numpy as np, itertools, pickle
sys.path.insert(0,'/tmp/claude-0/hot'); os.chdir('/tmp/claude-0/hot')
import research as R
data=R.load(); H=3600_000; SPLIT=R.SPLIT
FEE=(0.02+0.05+0.05)/100      # maker vào + taker ra + trượt 0,05% khi ra
NS=(24,72); AS=(0,1); BS=(2,); TPS=(1,2)
res={}
for sym,(a,fr) in data.items():
    if len(a)<300: continue
    t,o,h,l,c,qv=a[:,0],a[:,1],a[:,2],a[:,3],a[:,4],a[:,5]
    at=R.atr(a); n=len(a); em=R.ema(c,168)
    for i in range(170,n-25,24):                       # đặt lệnh mỗi 24 giờ, hiệu lực 24 giờ
        if t[i]-t[i-168]!=168*H or qv[i-23:i+1].sum()<20e6: continue
        A=at[i]
        for N in NS:
            lo=l[i-N+1:i+1].min(); hi=h[i-N+1:i+1].max()
            for aa in AS:
                for side,L in ((1,lo-aa*A),(-1,hi+aa*A)):
                    if (c[i]-em[i])*side<=0: continue
                    # tìm lúc khớp
                    j=None
                    for jj in range(i+1,i+25):
                        if (side>0 and l[jj]<=L) or (side<0 and h[jj]>=L): j=jj;break
                    for b in BS:
                        for tp in TPS:
                            key=(side,N,aa,b,tp)
                            if j is None: continue
                            e=min(o[j],L) if side>0 else max(o[j],L)
                            sl=e-side*b*A; T=e+side*tp*b*A; risk=b*A
                            r=None
                            for jj in range(j,min(n,j+24)):
                                if jj==j:
                                    if (side>0 and l[jj]<=sl) or (side<0 and h[jj]>=sl): r=-1-e*FEE/risk; break
                                    continue
                                if side>0:
                                    if l[jj]<=sl: r=(min(o[jj],sl)-e)/risk; break
                                    if h[jj]>=T: r=tp; break
                                else:
                                    if h[jj]>=sl: r=(e-max(o[jj],sl))/risk; break
                                    if l[jj]<=T: r=tp; break
                            if r is None: r=side*(c[min(n,j+24)-1]-e)/risk
                            r-=e*FEE/risk
                            res.setdefault(key,[]).append((t[i]>=SPLIT,r,t[i]//86400000))
pickle.dump(res,open('/tmp/claude-0/som/bay2.pkl','wb'))
rows=[]
for k,v in res.items():
    v=np.array(v)
    I=v[v[:,0]==0,1]; O=v[v[:,0]==1,1]
    rows.append((I.mean(),k,len(I),O.mean(),len(O),(I>0).mean(),(O>0).mean()))
rows.sort(reverse=True)
print("hướng N a b tp | IS tbR n thắng | OOS tbR n thắng")
for r in rows[:15]+rows[-3:]:
    print(r[1], f"| {r[0]:+.3f} {r[2]} {r[5]*100:.0f}% | {r[3]:+.3f} {r[4]} {r[6]*100:.0f}%")
print('số cấu hình OOS>0:',sum(r[3]>0 for r in rows),'/',len(rows))
