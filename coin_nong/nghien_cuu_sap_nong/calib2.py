import numpy as np, json
X=np.load('/tmp/claude-0/pre/X.npy'); G=np.load('/tmp/claude-0/pre/G.npy'); w=np.load('/tmp/claude-0/pre/w.npy'); ms=np.load('/tmp/claude-0/pre/musd.npy')
SPLIT=1751328000000; t=X[:,0]
cols=[0,1,2,3,4,5,6,7,8,9,10,11,13]; mu,sd=ms[:13],ms[13:]
Z=(G[:,cols]-mu)/sd; Z=np.column_stack([Z,Z[:,[0,1,2,7,10]]**2]); s=np.c_[np.ones(len(Z)),Z]@w
m=(X[:,1]<0.30)&(X[:,1]>=-0.10)
out={}
for part,mm in (('trong_mau',m&(t<SPLIT)),('ngoai_mau',m&(t>=SPLIT))):
    ss=s[mm]; up=X[mm,15]>=0.30; dn=X[mm,17]<=-0.20; r=X[mm,18]; up10=X[mm,16]>=0.10; dn10=X[mm,17]<=-0.10
    out[part]={'ty_le_goc_tang30':float(up.mean()),'ty_le_goc_giam20':float(dn.mean())}
# ngưỡng điểm theo phân vị (toàn bộ ngoài mẫu, coin chưa nóng)
mm=m&(t>=SPLIT); ss=s[mm]
qs=[0,0.5,0.8,0.9,0.95,0.98,0.99,0.995,0.999,1]
edges=[float(x) for x in np.quantile(ss,qs)]
bins=[]
for part,pm in (('trong_mau',m&(t<SPLIT)),('ngoai_mau',m&(t>=SPLIT))):
    sp=s[pm]; up=X[pm,15]>=0.30; dn=X[pm,17]<=-0.20; r=X[pm,18]; uh=X[pm,16]; dl=X[pm,17]
    for k in range(len(edges)-1):
        b=(sp>=edges[k])&(sp<edges[k+1]+(1e-9 if k==len(edges)-2 else 0))
        if part=='trong_mau': bins.append({'tu':edges[k],'den':edges[k+1],'phan_vi':[qs[k],qs[k+1]]})
        bins[k][part]={'n':int(b.sum()),'tang30':float(up[b].mean()),'giam20':float(dn[b].mean()),'tang10':float((uh[b]>=0.10).mean()),
                       'giam10':float((dl[b]<=-0.10).mean()),'r24_tb':float(r[b].mean()),'r24_tv':float(np.median(r[b]))}
for b in bins: print(b['phan_vi'], {k:(b[k]['n'],round(b[k]['tang30']*100,1),round(b[k]['giam20']*100,1),round(b[k]['r24_tv']*100,2),round(b[k]['r24_tb']*100,2)) for k in ('trong_mau','ngoai_mau')})
json.dump({'w':w.tolist(),'mu':mu.tolist(),'sd':sd.tolist(),'bins':bins,'goc':out},open('/tmp/claude-0/pre/model2.json','w'))
