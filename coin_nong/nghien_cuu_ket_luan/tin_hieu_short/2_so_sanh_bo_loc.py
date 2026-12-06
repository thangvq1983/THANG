import pickle, numpy as np
R=pickle.load(open('/tmp/claude-0/sig/rows.pkl','rb')); SPLIT=1751328000000
rng=np.random.default_rng(1)
def st(sel,key):
    v=[(r['t']//86400000,r[key]) for r in sel if r[key] is not None]
    if len(v)<10: return f'n{len(v)}'
    days={}
    for d,x in v: days.setdefault(d,[]).append(x)
    D=list(days.values()); m=np.mean([x for _,x in v])
    bs=[]
    for _ in range(2000):
        idx=rng.integers(0,len(D),len(D)); xs=np.concatenate([D[k] for k in idx]); bs.append(xs.mean())
    lo,hi=np.percentile(bs,[5,95]); w=np.mean([x>0 for _,x in v])
    return f'n{len(v):4d} {m:+.3f} [{lo:+.3f},{hi:+.3f}] w{w*100:.0f}%'
def run(name,f):
    for key in ('r0_1.5','r0_2.0','r1_1.5','r1_2.0','r2_2.0'):
        A=[r for r in R if f(r)]
        print(f'{name:28s} {key:7s} IS {st([r for r in A if r["t"]<SPLIT],key):38s} OOS {st([r for r in A if r["t"]>=SPLIT],key)}')
run('tất cả',lambda r:True)
run('né (lúc nóng)',lambda r:r['fund0']<0.0005 and r['vol0']>=20e6)
run('né+glob0>=2',lambda r:r['fund0']<0.0005 and r['vol0']>=20e6 and r['glob0'] is not None and r['glob0']>=2)
run('né(gãy)',lambda r:r['fund_b']<0.0005 and r['vol_b']>=20e6)
for g in (1.5,2,2.5):
    run(f'né(gãy)+glob_b>={g}',lambda r,g=g:r['fund_b']<0.0005 and r['vol_b']>=20e6 and r['glob_b'] is not None and r['glob_b']>=g)
run('né0+glob0>=2+glob_b>=2',lambda r:r['fund0']<0.0005 and r['vol0']>=20e6 and r['glob0'] is not None and r['glob0']>=2 and r['glob_b'] is not None and r['glob_b']>=2)
run('né(gãy)+glob0>=2',lambda r:r['fund_b']<0.0005 and r['vol_b']>=20e6 and r['glob0'] is not None and r['glob0']>=2)
