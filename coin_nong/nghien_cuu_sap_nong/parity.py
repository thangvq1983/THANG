import numpy as np, sys, json, os, random
sys.path.insert(0,'/home/user/thang')
src=open('/tmp/claude-0/pre/sim.py').read().split("# điểm mọi coin")[0]
exec(src)
from coin_nong import du_bao as DB
M=DB.load_model()
random.seed(1); worst=0; cnt=0; fx=None
for sym in random.sample(sorted(data),25):
    a=data[sym][0]
    if len(a)<1500: continue
    s,_,_=feats(a)
    for i in random.sample(range(800,len(a)),8):
        k=[{"o":r[1],"h":r[2],"l":r[3],"c":r[4],"qv":r[5],"tb":r[6]} for r in a[i-720:i+1]]
        bi=btc_t.get(int(a[i,0]),-1); b24=bc[bi]/bc[bi-24]-1 if bi>=24 else 0
        p=DB.score(DB.features(k,b24),M); worst=max(worst,abs(p-s[i])); cnt+=1
        if fx is None or s[i]>fx["score"]: fx={"k":[[r["o"],r["h"],r["l"],r["c"],r["qv"],r["tb"]] for r in k],"btc24":b24,"score":float(s[i])}
print(cnt,'chênh lệch lớn nhất',worst)
json.dump(fx,open('/home/user/thang/coin_nong/tests/mau_du_bao.json','w'))
