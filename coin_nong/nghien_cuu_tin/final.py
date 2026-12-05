exec(open('/tmp/claude-0/ann/sim.py').read().split('bad=[e')[0])
bad=[e for e in E if e['typ']=='HUY_SPOT']
import json
res={}
for d in (30,60,120):
    rs=[]
    for e in bad:
        a=series(e['sym'],e['t'])
        if len(a)<1000: continue
        r=trade(e,a,-1,d,480,0.15)
        if r: rs.append((e['t'],r[0]))
    for lab,cond in (('trong_mau',lambda t:t<SPLIT),('ngoai_mau',lambda t:t>=SPLIT),('tat_ca',lambda t:True)):
        v=[x for x in rs if cond(x[0])]; R=np.array([x[1] for x in v])
        cl={}
        for x in v: cl.setdefault(x[0]//60000,[]).append(x[1])
        cm=[np.mean(c) for c in cl.values()]; random.seed(1)
        bs=sorted(np.mean(random.choices(cm,k=len(cm))) for _ in range(2000))
        res[f'{d}_{lab}']={'tb':round(float(R.mean())*100,1),'tv':round(float(np.median(R))*100,1),'thang':round(float((R>0).mean())*100),
          'n':len(R),'so_tin':len(cl),'ktc90':[round(bs[100]*100,1),round(bs[1900]*100,1)],'te_nhat':round(float(R.min())*100,1),
          'cham_sl':int((R<=-0.15).sum())}
    print(d,{k:v for k,v in res.items() if k.startswith(str(d))})
json.dump(res,open('/tmp/claude-0/ann/final.json','w'))
