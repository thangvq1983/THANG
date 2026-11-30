# -*- coding: utf-8 -*-
"""
Module 4 – Order flow (dòng lệnh), tính từ khối lượng mua chủ động trong nến (taker buy) của futures và spot.
  - Hấp thụ (theo tài liệu): chỉ xét khi giá trong 0.5 ATR(H1) quanh vùng then chốt. Trong mỗi nến 15 phút của giờ vừa qua:
    |delta| vượt phân vị 90 của 7 ngày nhưng giá đi chưa tới 0.25 ATR(M15) theo hướng delta.
    Delta âm lớn mà giá không giảm = bên mua hấp thụ (+). Delta dương lớn mà giá không tăng = bên bán hấp thụ (−).
    Chỉ tính khi CVD spot 4h không đi ngược kết luận.
  - CVD spot xác nhận hướng giá 8h (±25); phân kỳ giá – CVD spot làm đảo dấu (±30).
  - Không có spot: dùng CVD futures với nửa điểm, không xét phân kỳ.
"""
from longshort import features as F
from longshort.modules import result


def score(snap, cfg, key_levels=()):
    P = cfg["order_flow"]
    k15, k1h = snap.get("k15m") or [], snap.get("k1h") or []
    s1h = snap.get("s1h") or []
    if len(k15) < 300 or len(k1h) < 30:
        return result(0, ["thiếu dữ liệu nến 15m/1h"], du=False)
    s, why, det = 0, [], {}
    price = k1h[-1]["c"]
    atr1 = F.last(F.atr(k1h, 14))
    atr15 = F.last(F.atr(k15, 14))
    near = [lv for lv in key_levels if lv and atr1 and abs(price - lv) <= P["vung_then_chot_atr"] * atr1]
    det["gan_vung"] = near[0] if near else None
    spot_4h = F.cvd_change(s1h, 4) if len(s1h) >= 8 else None
    hist = [abs(F.delta(c)) for c in k15[-(672 + 4):-4]]
    thr = F.quantile(hist, P["delta_phan_vi"]) if len(hist) >= 200 else None
    det["nguong_delta"] = thr
    if near and thr and atr15:
        for c in k15[-4:]:
            d = F.delta(c)
            if abs(d) <= thr:
                continue
            if d < 0 and (c["o"] - c["c"]) < P["gia_di_toi_da_atr15"] * atr15 and not (spot_4h is not None and spot_4h < 0):
                s += P["diem_hap_thu"]
                why.append(f"Hấp thụ ở vùng {near[0]:.6g}: bán chủ động lớn ({d / 1e6:+.2f}M USDT/15 phút) mà giá không giảm – bên mua đỡ (+{P['diem_hap_thu']})")
                break
            if d > 0 and (c["c"] - c["o"]) < P["gia_di_toi_da_atr15"] * atr15 and not (spot_4h is not None and spot_4h > 0):
                s -= P["diem_hap_thu"]
                why.append(f"Hấp thụ ở vùng {near[0]:.6g}: mua chủ động lớn ({d / 1e6:+.2f}M USDT/15 phút) mà giá không tăng – bên bán chặn (−{P['diem_hap_thu']})")
                break
    n = P["cvd_so_gio"]
    p_chg = F.pct(k1h[-1]["c"], k1h[-1 - n]["c"]) if len(k1h) > n else None
    fut = F.cvd_change(k1h, n)
    spot = F.cvd_change(s1h, n) if len(s1h) >= n else None
    det.update(gia_8h=p_chg, cvd_futures_8h=fut, cvd_spot_8h=spot, cvd_spot_4h=spot_4h)
    vol_s = sum(c["qv"] for c in s1h[-n:]) if len(s1h) >= n else 0
    vol_f = sum(c["qv"] for c in k1h[-n:])
    if spot is not None and (not vol_s or abs(spot) < P["cvd_toi_thieu_pct"] / 100 * vol_s):
        spot = 0.0
    if fut is not None and (not vol_f or abs(fut) < P["cvd_toi_thieu_pct"] / 100 * vol_f):
        fut = 0.0
    if p_chg is not None and abs(p_chg) < P["gia_toi_thieu_pct"]:
        p_chg = 0.0
    if p_chg:
        if spot is not None:
            if p_chg > 0 and spot > 0:
                s += P["diem_cvd"]
                why.append(f"CVD spot 8h xác nhận giá tăng ({spot / 1e6:+.2f}M USDT) (+{P['diem_cvd']})")
            elif p_chg < 0 and spot < 0:
                s -= P["diem_cvd"]
                why.append(f"CVD spot 8h xác nhận giá giảm ({spot / 1e6:+.2f}M USDT) (−{P['diem_cvd']})")
            elif p_chg > 0 and spot < 0:
                s -= P["diem_phan_ky"]
                why.append(f"Phân kỳ: giá tăng {p_chg:+.1f}% nhưng CVD spot giảm ({spot / 1e6:+.2f}M USDT) (−{P['diem_phan_ky']})")
            elif p_chg < 0 and spot > 0:
                s += P["diem_phan_ky"]
                why.append(f"Phân kỳ: giá giảm {p_chg:+.1f}% nhưng CVD spot tăng ({spot / 1e6:+.2f}M USDT) (+{P['diem_phan_ky']})")
        elif fut is not None:
            half = P["diem_cvd"] // 2
            if p_chg > 0 and fut > 0:
                s += half
                why.append(f"Không có spot – CVD futures 8h cùng chiều giá tăng (+{half})")
            elif p_chg < 0 and fut < 0:
                s -= half
                why.append(f"Không có spot – CVD futures 8h cùng chiều giá giảm (−{half})")
    if not why:
        why.append("Dòng lệnh trung tính (0)")
    return result(s, why, det)
