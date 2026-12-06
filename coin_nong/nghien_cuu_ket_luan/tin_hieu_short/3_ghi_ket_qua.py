import pickle, json, numpy as np
R=pickle.load(open('/tmp/claude-0/sig/rows.pkl','rb')); SPLIT=1751328000000; D=86400000
rng=np.random.default_rng(1)
A=[r for r in R if r['fund0']<0.0005 and r['vol0']>=20e6 and r['glob0'] is not None and r['glob0']==r['glob0'] and r['glob0']>=2]
def st(sel,key):
    v=[(r['t']//D,r[key]) for r in sel if r[key] is not None]
    days={}
    for d,x in v: days.setdefault(d,[]).append(x)
    DD=list(days.values()); xs=np.array([x for _,x in v])
    bs=[np.concatenate([DD[k] for k in rng.integers(0,len(DD),len(DD))]).mean() for _ in range(4000)]
    lo,hi=np.percentile(bs,[5,95])
    tot=sorted(((sum(x),d) for d,x in ((d,days[d]) for d in days)),reverse=True)
    bo3=(xs.sum()-sum(t for t,_ in tot[:3]))/len(xs)
    return {"n":len(v),"so_ngay":len(DD),"tbR":round(float(xs.mean()),3),"ci90":[round(float(lo),3),round(float(hi),3)],
            "thang_pct":round(float((xs>0).mean()*100),1),"bo_3_ngay_tot_nhat_tbR":round(float(bo3),3)}
out={}
for key,ten in (('r0_1.5','vào ngay, TP1.5R'),('r0_2.0','vào ngay, TP2R'),('r1_1.5','trễ 1 giờ, TP1.5R')):
    out[ten]={"trong_mau":st([r for r in A if r['t']<SPLIT],key),"ngoai_mau":st([r for r in A if r['t']>=SPLIT],key)}
t0=min(r['t'] for r in R); t1=max(r['t'] for r in R)
mo={"dinh_nghia":"Coin tăng ≥30%/24h. Tại lúc nóng: funding < 0,05%, volume 24h ≥ 20 triệu USDT, tỷ lệ tài khoản long/short ≥ 2. "
    "Trong 72 giờ sau: nến 1h đóng dưới đáy nến tạo đỉnh → short ở giá mở nến kế tiếp; cắt lỗ đỉnh + 0,5 ATR(1h); chốt 1,5R/2R; giữ tối đa 72 giờ. Đã trừ phí + trượt giá 0,15%/chiều và funding thật.",
    "giai_doan":"Trong mẫu: trước 01/07/2025 · Ngoài mẫu: từ 01/07/2025",
    "so_tin_hieu_moi_thang":round(len([r for r in A if r['t']>=SPLIT])/((t1-SPLIT)/D/30.4),1),
    "ket_qua":out,
    "doi_chung":{"khong_loc_dam_dong_ngoai_mau_tbR":-0.025,"do_dam_dong_luc_gay_thay_vi_luc_nong_ngoai_mau_tbR":0.003},
    "tom_tat":"Lợi thế YẾU, thử nghiệm: +0,10R/lệnh ở cả 2 giai đoạn nhưng trong mẫu chưa chắc chắn thống kê",
    "canh_bao":["Kiểm chứng: +0,10R/lệnh (trong mẫu, 140 lệnh) và +0,11R/lệnh (ngoài mẫu, 208 lệnh), thắng ~56–62%. "
                "Nghĩa là nếu rủi ro 10 USDT/lệnh thì lãi kỳ vọng chỉ ~1 USDT/lệnh – và có thể bằng 0.",
                "Lợi thế mong manh: chỉ xuất hiện khi tỷ lệ long/short ≥ 2; bỏ 3 ngày tốt nhất thì còn rất ít; có quý lỗ. "
                "Đã thử nhiều bộ lọc trước khi chọn bộ này nên kết quả có thể bị thổi phồng.",
                "Chuỗi thua 5–8 lệnh liên tiếp là bình thường. Không tăng khối lượng để gỡ."]}
d=json.load(open('/home/user/thang/coin_nong/ket_luan_kiem_chung.json')); d['tin_hieu_short']=mo
json.dump(d,open('/home/user/thang/coin_nong/ket_luan_kiem_chung.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(mo,ensure_ascii=False,indent=1))
