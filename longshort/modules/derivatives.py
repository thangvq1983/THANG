# -*- coding: utf-8 -*-
"""
Module 3 – Phái sinh: tổ hợp giá và OI trong 4 giờ, điều chỉnh theo funding (phân vị 30 ngày của chính coin đó),
đợt thanh lý lớn (chỉ khi chạy trực tiếp có luồng thanh lý), tâm lý tài khoản nhỏ vs tài khoản lớn.
  Giá tăng + OI tăng +30 | Giá giảm + OI tăng -30 | Giá tăng + OI giảm -10 | Giá giảm + OI giảm +10
  Funding phân vị > 90: -25 | < 10: +25
  Thanh lý long lớn (phân vị > 95) và giá ngừng giảm +25 | thanh lý short lớn và giá ngừng tăng -25
  Nhỏ lẻ nghiêng mạnh long trong khi tài khoản lớn không theo -20 | ngược lại +20
"""
from longshort import features as F
from longshort.modules import result


def oi_change(oi_pts, hours):
    pts = [v for _, v in sorted(oi_pts or [])]
    if len(pts) <= hours:
        return None
    return F.pct(pts[-1], pts[-1 - hours])


def score(snap, cfg):
    P = cfg["phai_sinh"]
    k1h = snap.get("k1h") or []
    oi = snap.get("oi") or []
    if len(k1h) < 10 or len(oi) < 6:
        return result(0, ["thiếu dữ liệu OI / nến 1h"], du=False)
    s, why = 0, []
    p4 = F.pct(k1h[-1]["c"], k1h[-5]["c"])
    o4 = oi_change(oi, 4)
    det = {"gia_4h": p4, "oi_4h": o4, "oi_24h": oi_change(oi, 24)}
    up, dn = p4 is not None and p4 >= P["gia_doi_pct"], p4 is not None and p4 <= -P["gia_doi_pct"]
    ou, od = o4 is not None and o4 >= P["oi_doi_pct"], o4 is not None and o4 <= -P["oi_doi_pct"]
    D = P["diem_gia_oi"]
    if up and ou:
        s += D["tang_tang"]
        why.append(f"Giá {p4:+.1f}% và OI {o4:+.1f}% (4h) cùng tăng – tiền mới vào phe long ({D['tang_tang']:+d})")
    elif dn and ou:
        s += D["giam_tang"]
        why.append(f"Giá {p4:+.1f}%, OI {o4:+.1f}% (4h) – tiền mới vào phe short ({D['giam_tang']:+d})")
    elif up and od:
        s += D["tang_giam"]
        why.append(f"Giá {p4:+.1f}%, OI {o4:+.1f}% (4h) – short đóng lệnh, đà tăng yếu ({D['tang_giam']:+d})")
    elif dn and od:
        s += D["giam_giam"]
        why.append(f"Giá {p4:+.1f}%, OI {o4:+.1f}% (4h) – long đóng lệnh, đà giảm yếu ({D['giam_giam']:+d})")
    # funding: phân vị của mức hiện tại trong 30 ngày của chính coin
    fh = [r for _, r in snap.get("funding") or []]
    fnow = snap.get("funding_now")
    fp = F.percentile_rank(fh, fnow) if len(fh) >= 20 and fnow is not None else None
    det["funding"], det["funding_phan_vi"] = fnow, fp
    if fp is not None:
        if fp > P["funding_phan_vi_cao"]:
            s -= P["diem_funding"]
            why.append(f"Funding {fnow:+.4f}%/8h ở phân vị {fp:.0f} của 30 ngày – phe long quá đông (−{P['diem_funding']})")
        elif fp < P["funding_phan_vi_thap"]:
            s += P["diem_funding"]
            why.append(f"Funding {fnow:+.4f}%/8h ở phân vị {fp:.0f} của 30 ngày – phe short quá đông (+{P['diem_funding']})")
    # thanh lý (chỉ khi chạy trực tiếp)
    lq = snap.get("liq")
    if lq and len(lq.get("long", [])) >= 24:
        stopped_fall = k1h[-1]["c"] >= k1h[-1]["o"] and k1h[-1]["l"] >= k1h[-2]["l"]
        stopped_rise = k1h[-1]["c"] <= k1h[-1]["o"] and k1h[-1]["h"] <= k1h[-2]["h"]
        pl = F.percentile_rank(lq["long"][:-1], lq["long"][-1])
        ps = F.percentile_rank(lq["short"][:-1], lq["short"][-1])
        if pl is not None and pl > P["thanh_ly_phan_vi"] and stopped_fall:
            s += P["diem_thanh_ly"]
            why.append(f"Vừa có đợt thanh lý long lớn và giá ngừng giảm (+{P['diem_thanh_ly']})")
        if ps is not None and ps > P["thanh_ly_phan_vi"] and stopped_rise:
            s -= P["diem_thanh_ly"]
            why.append(f"Vừa có đợt thanh lý short lớn và giá ngừng tăng (−{P['diem_thanh_ly']})")
    # nhỏ lẻ vs tài khoản lớn
    acc = snap.get("ls_acc") or []
    top = snap.get("ls_top") or []
    if acc and top:
        a, t = acc[-1][1], top[-1][1]
        det["ls_tai_khoan"], det["ls_top"] = a, t
        if a >= P["nho_le_long"] and t <= 1.0:
            s -= P["diem_nho_le"]
            why.append(f"Nhỏ lẻ nghiêng long (L/S tài khoản {a:.2f}) trong khi top trader không theo ({t:.2f}) (−{P['diem_nho_le']})")
        elif a <= P["nho_le_short"] and t >= 1.0:
            s += P["diem_nho_le"]
            why.append(f"Nhỏ lẻ nghiêng short (L/S tài khoản {a:.2f}) trong khi top trader không theo ({t:.2f}) (+{P['diem_nho_le']})")
    if not why:
        why.append("Phái sinh trung tính (0)")
    return result(s, why, det)
