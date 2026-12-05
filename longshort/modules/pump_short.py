# -*- coding: utf-8 -*-
"""
Module 5 – Coin tăng nóng (chỉ tìm điểm SHORT, điểm từ -100 đến 0, không bao giờ cho điểm Long).
  Vào danh sách: tăng > 30% trong 24 giờ và RVOL D1 > 3.
  Dấu hiệu cạn đà (-25 mỗi dấu hiệu, tối đa -100):
    - Nến cao trào: nến H1 có bóng trên dài hơn thân, khối lượng cao nhất 7 ngày (trong 6 nến H1 gần nhất)
    - Phân kỳ: giá lập đỉnh mới trên H1 nhưng CVD spot và OI đều thấp hơn đỉnh trước
    - Funding ở phân vị trên 95 của chính coin
    - Thanh lý short vừa tăng vọt rồi tắt (chỉ khi chạy trực tiếp)
    - Gãy cấu trúc: nến H1 đóng cửa dưới đáy cao gần nhất
  KÍCH HOẠT khi có ít nhất 3 dấu hiệu và BẮT BUỘC có "Gãy cấu trúc".
  Chặn: không Short khi OI và giá còn cùng tăng đều (đà tăng vẫn có tiền mới đỡ).
  Chặn (kiểm chứng 4.325 lần tăng nóng 2024–2026, coin_nong/): funding ≥ 0,05%/8h
  và volume 24h < 20 triệu USDT – short lỗ trung bình ở cả hai giai đoạn kiểm chứng.
"""
import bisect

from longshort import features as F
from longshort.modules import result
from longshort.modules.derivatives import oi_change


def _cum(cs):
    out, s = [], 0.0
    for c in cs:
        s += F.delta(c)
        out.append((c["t"], s))
    return out


def _at(series, t):
    ts = [x[0] for x in series]
    i = bisect.bisect_right(ts, t) - 1
    return series[i][1] if i >= 0 else None


def score(snap, cfg):
    P = cfg["coin_nong"]
    tk = snap.get("ticker") or {}
    k1h, k1d = snap.get("k1h") or [], snap.get("k1d") or []
    p24 = tk.get("pct24")
    vol24 = tk.get("vol24")
    if len(k1h) < 170 or len(k1d) < 21 or p24 is None:
        return result(0, ["thiếu dữ liệu cho module coin tăng nóng"], {"trong_danh_sach": False, "kich_hoat": False},
                      du=True)
    avg_d1 = sum(c["qv"] for c in k1d[-21:-1]) / 20
    rv_d1 = vol24 / avg_d1 if avg_d1 and vol24 else None
    in_list = p24 > P["tang_24h_pct"] and rv_d1 is not None and rv_d1 > P["rvol_d1"]
    det = {"trong_danh_sach": in_list, "rvol_d1": rv_d1, "dau_hieu": [], "kich_hoat": False}
    if not in_list:
        return result(0, [f"Không phải coin tăng nóng ({p24:+.1f}%/24h, RVOL D1 {rv_d1 or 0:.1f})"], det)
    fnow, fmax, vmin = snap.get("funding_now"), float(P.get("funding_chan_pct", 0.05)), float(P.get("volume_chan_usdt", 20e6))
    blocks = []
    if fnow is not None and fnow >= fmax:
        blocks.append(f"CHẶN: funding {fnow:+.3f}%/8h ≥ {fmax:g}% – lịch sử short coin nóng funding cao lỗ trung bình")
    if vol24 is not None and vol24 < vmin:
        blocks.append(f"CHẶN: volume 24h {vol24 / 1e6:.1f}M < {vmin / 1e6:g}M USDT – thanh khoản mỏng, lịch sử short lỗ trung bình")
    if blocks:
        det["chan"] = True
        return result(0, blocks, det)
    signs, why = [], []
    # 1) nến cao trào
    vmax7 = max(c["qv"] for c in k1h[-168:])
    for c in k1h[-P["cao_trao_so_nen"]:]:
        body = abs(c["c"] - c["o"])
        upper = c["h"] - max(c["c"], c["o"])
        if upper > body and c["qv"] >= vmax7:
            signs.append("cao_trao")
            why.append("Nến H1 cao trào: bóng trên dài hơn thân, khối lượng cao nhất 7 ngày")
            break
    # 2) phân kỳ: đỉnh mới H1 nhưng CVD spot và OI thấp hơn đỉnh trước
    recent = k1h[-6:]
    prev = k1h[-48:-6]
    if prev and recent:
        new_i = max(range(len(recent)), key=lambda i: recent[i]["h"])
        old_i = max(range(len(prev)), key=lambda i: prev[i]["h"])
        new_c, old_c = recent[new_i], prev[old_i]
        if new_c["h"] > old_c["h"]:
            s1h = snap.get("s1h") or []
            cv = _cum(s1h) if s1h else None
            oi = sorted(snap.get("oi") or [])
            cvd_lower = cv is not None and (_at(cv, new_c["t"]) or 0) < (_at(cv, old_c["t"]) or 0)
            oi_new, oi_old = _at(oi, new_c["T"]), _at(oi, old_c["T"])
            oi_lower = oi_new is not None and oi_old is not None and oi_new < oi_old
            if cvd_lower and oi_lower:
                signs.append("phan_ky")
                why.append("Giá lập đỉnh mới H1 nhưng CVD spot và OI đều thấp hơn đỉnh trước")
    # 3) funding cực đoan
    fh = [r for _, r in snap.get("funding") or []]
    fp = F.percentile_rank(fh, snap.get("funding_now")) if len(fh) >= 20 else None
    if fp is not None and fp > P["funding_phan_vi"]:
        signs.append("funding")
        why.append(f"Funding ở phân vị {fp:.0f} của chính coin")
    # 4) thanh lý short tắt (chỉ khi chạy trực tiếp)
    lq = snap.get("liq")
    if lq and len(lq.get("short", [])) >= 24:
        sh = lq["short"][-24:]
        peak = max(sh)
        if peak > 0 and sh[-1] < 0.3 * peak and sh.index(peak) < len(sh) - 1:
            signs.append("thanh_ly_tat")
            why.append("Thanh lý short vừa tăng vọt rồi tắt (giảm > 70% so với giờ đỉnh)")
    # 5) gãy cấu trúc H1
    st = F.structure(k1h, 3, 3)
    if st["pha_xuong"]:
        signs.append("gay_cau_truc")
        why.append("Nến H1 đóng cửa dưới đáy cao gần nhất – gãy cấu trúc")
    n = len(signs)
    det["dau_hieu"] = signs
    o4 = oi_change(snap.get("oi"), 4)
    p4 = F.pct(k1h[-1]["c"], k1h[-5]["c"])
    if o4 is not None and p4 is not None and o4 > 0 and p4 > 0:
        why.append(f"CHẶN: OI ({o4:+.1f}%) và giá ({p4:+.1f}%) 4h còn cùng tăng – đà tăng vẫn có tiền mới đỡ")
        det["chan"] = True
        return result(0, why, det)
    det["kich_hoat"] = n >= P["dau_hieu_toi_thieu"] and "gay_cau_truc" in signs
    sc = P["diem_moi_dau_hieu"] * n
    why.insert(0, f"Coin tăng nóng {p24:+.1f}%/24h (RVOL D1 {rv_d1:.1f}) – {n} dấu hiệu cạn đà"
                  + (" – ĐÃ KÍCH HOẠT" if det["kich_hoat"] else " – chưa kích hoạt"))
    return result(sc, why, det)
