# -*- coding: utf-8 -*-
"""
THEO DÕI KẾT QUẢ THẬT: ghi lại mọi tín hiệu VÀO NGAY phần mềm đã báo (Bảng lệnh) rồi chấm thắng / thua bằng nến 15 phút
thật sau đó – để biết tỷ lệ thắng THỰC TẾ, không chỉ số liệu kiểm chứng quá khứ.

Quy ước chấm (giống kiểm chứng, thận trọng):
  • giá vào = giá lúc phần mềm báo lần đầu; chỉ xét các nến 15 phút MỞ sau lúc đó;
  • cùng một nến chạm cả cắt lỗ và chốt lời → tính chạm cắt lỗ; giá nhảy qua cắt lỗ → khớp ở giá mở nến;
  • quá giờ đóng lệnh mà chưa chạm → đóng ở giá đóng cửa nến cuối;
  • trừ phí + trượt giá ước tính 0,2% giá (taker 2 chiều + trượt); chưa tính funding.
"""
H = 3_600_000
M15 = 15 * 60_000
PHI = 0.002
TOI_DA = 500             # giữ tối đa 500 bản ghi gần nhất
CUNG_TIN_HIEU = 72 * H   # cùng loại + cùng coin trong 72 giờ = cùng một tín hiệu (không ghi lại)
LOI_SAU = 7 * 24 * H     # quá giờ đóng 7 ngày mà vẫn không chấm được (coin hủy niêm yết…) → bỏ


def ghi(nk, rows, now_ms):
    """Thêm các dòng VÀO NGAY của bảng lệnh chưa có vào nhật ký nk (list, sửa tại chỗ). Trả số bản ghi mới."""
    moi = 0
    for r in rows or []:
        if r.get("trang_thai") != "VAO" or not r.get("vao") or not r.get("sl") or r.get("vao") == r.get("sl"):
            continue
        if any(x["loai"] == r["loai"] and x["sym"] == r["sym"] and 0 <= now_ms - x["t"] < CUNG_TIN_HIEU for x in nk):
            continue
        nk.append({"sym": r["sym"], "loai": r["loai"], "lenh": r["lenh"], "t": now_ms, "vao": r["vao"], "sl": r["sl"],
                   "tp": r.get("tp1"), "het": r.get("dong_luc_ms") or now_ms + CUNG_TIN_HIEU,
                   "manh": str(r.get("tin_cay") or "").startswith("⭐"), "kq": None, "R": None, "t_dong": None, "gia_dong": None})
        moi += 1
    if len(nk) > TOI_DA:
        del nk[:len(nk) - TOI_DA]
    return moi


def cham(rec, k15, now_ms):
    """
    rec: một bản ghi đang mở; k15: nến 15 phút thô của Binance từ lúc vào. Trả bản ghi đã đóng (dict mới) hoặc None nếu còn mở.
    """
    d = -1 if rec["lenh"] == "SHORT" else 1
    e, sl, tp, het = rec["vao"], rec["sl"], rec.get("tp"), rec["het"]
    risk = abs(e - sl)
    hit, t_dong = None, None
    for x in k15 or []:
        t0 = int(x[0])
        if t0 < rec["t"] or t0 >= het or t0 + M15 > now_ms:      # nến trước lúc vào / sau giờ đóng / chưa đóng
            continue
        o, h, l, c = float(x[1]), float(x[2]), float(x[3]), float(x[4])
        if d < 0:
            hit = max(o, sl) if h >= sl else (tp if tp and l <= tp else None)
        else:
            hit = min(o, sl) if l <= sl else (tp if tp and h >= tp else None)
        if hit is None and t0 + M15 >= het:
            hit = c
        if hit is not None:
            t_dong = t0 + M15
            break
    if hit is None:
        if now_ms > het + LOI_SAU:
            return dict(rec, kq="LOI", t_dong=now_ms)
        return None
    R = d * (hit - e) / risk - PHI * e / risk
    kq = "SL" if (d < 0 and hit >= sl) or (d > 0 and hit <= sl) else "TP" if tp and ((d < 0 and hit <= tp) or (d > 0 and hit >= tp)) else "HET"
    return dict(rec, kq=kq, R=R, t_dong=t_dong, gia_dong=hit)


def can_cham(nk, now_ms, toi_da=6):
    """Các bản ghi còn mở nên chấm lượt này (cũ nhất trước; mỗi bản ghi tối đa 15 phút một lần)."""
    mo = [x for x in nk if x["kq"] is None and now_ms - x["t"] >= M15 and now_ms - (x.get("t_kt") or 0) >= M15]
    mo.sort(key=lambda x: x.get("t_kt") or 0)
    return mo[:toi_da]


def _nhom(ds):
    dong = [x for x in ds if x["kq"] in ("SL", "TP", "HET")]
    n = len(dong)
    out = {"n": n, "mo": sum(x["kq"] is None for x in ds)}
    if n:
        R = [x["R"] for x in dong]
        out.update(thang_pct=round(100 * sum(r > 0 for r in R) / n, 1), tb_R=round(sum(R) / n, 3), tong_R=round(sum(R), 2))
    return out


TEN = {"tin": "Tin hủy niêm yết", "sap": "Long hồi – thị trường sập", "nong": "Coin nóng gãy đà tăng"}


def thong_ke(nk):
    """Tổng hợp cho giao diện: tất cả, theo loại, tín hiệu ⭐, và 30 lệnh gần nhất."""
    nhom = [{"ten": "Tất cả", **_nhom(nk)}]
    for k, ten in TEN.items():
        ds = [x for x in nk if x["loai"] == k]
        if ds:
            nhom.append({"ten": ten, **_nhom(ds)})
    ds = [x for x in nk if x.get("manh")]
    if ds:
        nhom.append({"ten": "⭐ Short mạnh", **_nhom(ds)})
    gan = sorted(nk, key=lambda x: -x["t"])[:30]
    return {"nhom": nhom, "gan_day": gan, "phi_pct": PHI * 100}
