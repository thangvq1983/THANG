import sys,os,pickle,numpy as np
sys.path.insert(0,'/home/user/thang'); sys.path.insert(0,'/tmp/claude-0/hot')
from coin_nong import tin_hieu_short as T
os.chdir('/tmp/claude-0/hot'); import research as R
data=R.load(); rows=pickle.load(open('/tmp/claude-0/sig/rows.pkl','rb'))
X={(f['sym'],f['i']):f for f in pickle.load(open('/tmp/claude-0/oi/feat.pkl','rb'))}
bad=0;cnt={}
for r in rows[:4207]:
    a,fr=data[r['sym']]; at=R.atr(a)
    k=[{"t":int(x[0]),"o":x[1],"h":x[2],"l":x[3],"c":x[4],"qv":x[5]} for x in a[:r['j']+1]]
    i0=r['i']
    for d in (0,1,2):
        kk=[{"t":int(x[0]),"o":x[1],"h":x[2],"l":x[3],"c":x[4],"qv":x[5]} for x in a[:r['j']+1+d]]
        s=T.danh_gia(kk,i0,r['fund0'],r['glob0'])
        cnt[(d,s['trang_thai'])]=cnt.get((d,s['trang_thai']),0)+1
    s=T.danh_gia(k,i0,r['fund0'],r['glob0'])
    # pre-break
    s0=T.danh_gia(k[:-1],i0,r['fund0'],r['glob0'])
    cnt[('pre',s0['trang_thai'])]=cnt.get(('pre',s0['trang_thai']),0)+1
    if s['trang_thai']=='VAO':
        # sl compare
        pk=max(x['h'] for x in k[i0:])
        if abs(s['sl']-(s['dinh']+0.5*at[r['j']]))/s['sl']>1e-6 or abs(s['vol0'] if False else 0)>0: bad+=1
print(cnt,'bad',bad)
