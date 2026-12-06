import pickle, numpy as np, pandas as pd, os
cols, rows = pickle.load(open("obs2.pkl","rb")); d = pd.DataFrame(rows, columns=cols)
H=3_600_000; out=np.zeros(len(d)); out24=np.zeros(len(d))
for sym, g in d.groupby("sym"):
    p=f"/tmp/claude-0/all/f/{sym}.npy"
    if not os.path.exists(p): continue
    fr=np.load(p); ft,fv=fr[:,0],fr[:,1]; cs=np.concatenate([[0],np.cumsum(fv)])
    t=g.t.values
    a=np.searchsorted(ft,t,side="right"); b=np.searchsorted(ft,t+4*H,side="right"); c=np.searchsorted(ft,t+24*H,side="right")
    out[g.index]=cs[b]-cs[a]; out24[g.index]=cs[c]-cs[a]
pickle.dump((out,out24),open("fund4.pkl","wb")); print((out!=0).mean())
