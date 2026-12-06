# Ghi coin_nong/bat_dau_kiem_chung.json – coin BẮT ĐẦU chạy mạnh (±10% trong 4h) rồi sao?
import pickle, numpy as np, pandas as pd, json
R=pickle.load(open("/tmp/claude-0/bd/ev.pkl","rb")); d=pickle.load(open("/tmp/claude-0/bd/d.pkl","rb"))
C=0.003; rng=np.random.default_rng(5); TH=0.10
def sim(r, side, k=2.0, tp=2.0, H=24):
    hi,lo,cc=R[r][24],R[r][25],R[r][26]; e=d.ent.iat[r]; a=max(d.atrp.iat[r],0.002)*e*k; c=C*e/a
    for j in range(H):
        if side==1:
            if lo[j]<=e-a: return -1-c
            if hi[j]>=e+tp*a: return tp-c
        else:
            if hi[j]>=e+a: return -1-c
            if lo[j]<=e-tp*a: return tp-c
    return side*(cc[H-1]-e)/a-c
def ci(x,g):
    s=pd.DataFrame({"x":x,"g":g}).groupby("g").x.agg(["sum","count"]);S,N=s["sum"].values,s["count"].values;n=len(S)
    b=[S[j].sum()/N[j].sum() for j in (rng.integers(0,n,n) for _ in range(1000))];return [round(float(v),3) for v in np.percentile(b,[2.5,97.5])]
so_ngay=(d.t.max()-d.t.min())/86400000
J={"dinh_nghia":"Nến 1h vừa đóng cửa cao (thấp) hơn giá 4 giờ trước từ 10% trở lên, coin chưa tăng ≥30% (chưa giảm ≥20%) trong 24h, volume 24h ≥ 20 triệu USDT, lần đầu trong 24 giờ. 935 coin USDT vĩnh cửu Binance 2024-01 → 2026-11 (gồm coin đã hủy niêm yết).",
   "giai_doan":"trước = 2024-01 → 2025-06 · sau = 2025-07 → 2026-11","chi_phi":"Lệnh thử: vào ở giá mở nến kế tiếp, cắt lỗ 2 ATR(1h), chốt lời 2R, giữ tối đa 24 giờ; trừ phí + trượt giá 0,30%.",
   "nguong":TH,"so_moi_ngay":0,"nhom":{}}
tong=0
for dd,ten in ((1,"tang"),(-1,"giam")):
    o={}
    for g,gn in (("A","truoc"),("B","sau")):
        m=(d.v24>=20e6)&(d.d==dd)&(d.r4.abs()>=TH)&(d.gd==g); x=d[m]; idx=np.flatnonzero(m.values)
        tong+=len(x)
        th=np.array([sim(i,dd) for i in idx]); ng=np.array([sim(i,-dd) for i in idx]); dy=d.ngay.values[idx]
        o[gn]=dict(n=int(len(x)),
            tiep10=round(float((dd*np.where(dd==1,x.mx24,x.mn24)>=0.10).mean()),3),
            quay10=round(float((dd*np.where(dd==1,x.mn24,x.mx24)<=-0.10).mean()),3),
            cung_huong24=round(float((dd*x.r24h>0).mean()),3), tv24=round(float(np.median(x.r24h))*100,2),
            theo=dict(tbR=round(float(th.mean()),3),ci95=ci(th,dy),thang=round(float((th>0).mean()),3)),
            nguoc=dict(tbR=round(float(ng.mean()),3),ci95=ci(ng,dy),thang=round(float((ng>0).mean()),3)))
    J["nhom"][ten]=o
J["so_moi_ngay"]=round(tong/so_ngay,1)
J["ket_luan"]=("Lúc coin MỚI BẮT ĐẦU chạy mạnh, khả năng chạy tiếp thêm 10% và khả năng quay đầu 10% trong 24 giờ gần ngang nhau. "
  "Vào lệnh theo hướng chạy hay ngược hướng đều KHÔNG có lãi ổn định sau phí ở cả hai giai đoạn (đã thử thêm ngưỡng 5/8/12%, volume đột biến, hướng BTC, xu hướng 7 ngày, mua/bán chủ động, funding). "
  "Vì vậy phần mềm chỉ BÁO SỚM để bạn theo dõi – không gắn nhãn LONG/SHORT.")
json.dump(J,open("/home/user/thang/coin_nong/bat_dau_kiem_chung.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(json.dumps(J["nhom"],ensure_ascii=False,indent=0)[:2500]); print(J["so_moi_ngay"])
