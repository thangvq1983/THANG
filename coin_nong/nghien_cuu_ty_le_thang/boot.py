exec(open('loc_short.py').read().split("def show")[0])
rng=np.random.default_rng(1); D=86400000
def ci(sel):
    days={}
    for x in sel: days.setdefault(x['t']//D,[]).append(x['r'])
    DD=list(days.values()); bs=[np.concatenate([DD[k] for k in rng.integers(0,len(DD),len(DD))]).mean() for _ in range(4000)]
    y=np.array([x['r'] for x in sel]); return f"n{len(y)} thắng {np.mean(y>0)*100:.0f}% TB {y.mean():+.3f}R KTC90 [{np.percentile(bs,5):+.2f},{np.percentile(bs,95):+.2f}] ngày {len(DD)}"
for nm,f in (('glob>=3',lambda x:x['glob']>=3),('2<=glob<3',lambda x:x['glob']<3)):
    s=[x for x in rows if f(x)]
    print(nm,'| trước',ci([x for x in s if x['t']<SPLIT]),'| sau',ci([x for x in s if x['t']>=SPLIT]),'| tất cả',ci(s))
import collections
s=[x for x in rows if x['glob']>=3]
yr=collections.defaultdict(list)
for x in s: yr[(x['t']//D)//182].append(x['r'])
print('theo nửa năm:',[f"{np.mean(v):+.2f}({len(v)})" for k,v in sorted(yr.items())])
