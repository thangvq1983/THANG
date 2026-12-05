import pickle, json, numpy as np
X=pickle.load(open('/tmp/claude-0/oi/feat.pkl','rb')); SPLIT=1751328000000
F={'oi24':'OI thay đổi 24h','oi4':'OI thay đổi 4h','oiv_vol':'OI / khối lượng 24h','taker1':'Mua/bán chủ động 1h',
   'top':'Top trader long/short (vị thế)','glob':'Tỷ lệ tài khoản long/short','glob_d24':'Tỷ lệ tài khoản long/short – thay đổi 24h'}
def st(g):
    r72=np.array([x['r72'] for x in g if x['r72'] is not None and not np.isnan(x['r72'])])
    s1=np.array([x['S1_short_ngay@2.0'] for x in g if x['S1_short_ngay@2.0'] is not None])
    return {'n':len(g),'giam72':round(float(np.mean(r72<0)),3),'tv72':round(float(np.median(r72)),3),
            'squeeze20':round(float(np.mean([x['max_tang_72']>=0.2 for x in g])),3),'shortR':round(float(np.mean(s1)),2)}
out={'mo_ta':'4.321 lần tăng nóng (≥30%/24h) 2024-01..2026-11 có dữ liệu OI 5 phút (data.binance.vision metrics). '
     'giam72 = tỷ lệ giá thấp hơn sau 72h; squeeze20 = tỷ lệ còn tăng thêm ≥20% trong 72h; shortR = lãi/lỗ trung bình (R) của short ngay, cắt lỗ trên đỉnh, chốt 2R, đã trừ phí + funding.',
     'chi_so':{}}
for k,name in F.items():
    v=np.array([x[k] for x in X]); ok=~np.isnan(v); xs=[x for x,o in zip(X,ok) if o]; v=v[ok]
    e=[float(q) for q in np.quantile(v,[0.2,0.4,0.6,0.8])]; nh=[]
    for b in range(5):
        lo=-1e18 if b==0 else e[b-1]; hi=1e18 if b==4 else e[b]
        g=[x for x,y in zip(xs,v) if lo<=y<hi]
        nh.append({'tu':None if b==0 else lo,'den':None if b==4 else hi,'tat_ca':st(g),
                   'trong_mau':st([x for x in g if x['t']<SPLIT]),'ngoai_mau':st([x for x in g if x['t']>=SPLIT])})
    out['chi_so'][k]={'ten':name,'nhom':nh}
    print(k,[ (n['tat_ca']['giam72'],n['tat_ca']['shortR']) for n in nh])
json.dump(out,open('/home/user/thang/coin_nong/oi_kiem_chung.json','w'),ensure_ascii=False,indent=1)
