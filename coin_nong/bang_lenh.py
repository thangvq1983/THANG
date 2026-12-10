# -*- coding: utf-8 -*-
"""
BẢNG LỆNH: gom mọi coin đang có tín hiệu ĐÃ KIỂM CHỨNG vào một bảng, ghi rõ điểm vào / cắt lỗ / chốt lời / giờ đóng.

Chỉ 3 loại tín hiệu (giống thẻ "Nên làm gì?"):
  • SHORT sau tin hủy niêm yết spot (vào 30–120 phút sau tin, cắt lỗ +15%, giữ 8 giờ)
  • LONG hồi khi cả thị trường sập (trong 2 giờ đầu, cắt lỗ −20%, giữ 72 giờ)
  • SHORT coin nóng đã gãy đà tăng (thử nghiệm; cắt lỗ trên đỉnh, chốt lời 1R, tối đa 72 giờ)
Mỗi loại có hai trạng thái: VAO (vào ngay) và CHO (chưa vào – ghi rõ điều kiện vào).
Phiếu tổng hợp, dấu hiệu sắp giảm, báo sớm KHÔNG vào bảng: không có lãi ổn định qua kiểm chứng.
"""
from coin_nong import ket_luan as KL
from coin_nong import tin_hieu_short as THS

H = 3_600_000
CU_PHUT = 15          # dữ liệu cũ hơn 15 phút: không hiện "VÀO NGAY" (giá và hạn vào có thể đã sai)
NGUON = {
    "tin": ("Tin hủy niêm yết spot", "Đã kiểm chứng, mẫu nhỏ (24 tin)"),
    "sap": ("Long hồi – cả thị trường sập", "Thử nghiệm: lãi dồn vào vài cú sập lớn"),
    "nong": ("Coin nóng gãy đà tăng", "Thử nghiệm: lợi thế yếu"),
}


def _dong(sym, lenh, tt, loai, gia, **kw):
    ten, tin_cay = NGUON[loai]
    r = {"sym": sym, "lenh": lenh, "trang_thai": tt, "loai": loai, "nguon": ten, "tin_cay": tin_cay, "gia": gia,
         "vao": None, "vao_tu_ms": None, "vao_truoc_ms": None, "dieu_kien": None, "sl": None, "sl_pct": None,
         "tp1": None, "tp2": None, "dong_luc_ms": None, "giu_gio": None, "rui_ro_usdt": None,
         "gia_tri_lenh": None, "don_bay": None}
    r.update(kw)
    return r


def _manh(th):
    """⭐ tín hiệu short mạnh (tỷ lệ long/short lúc nóng ≥ 3): ghi đè độ tin cậy."""
    return {"tin_cay": "⭐ Mạnh: thắng ~68%, +0,31R/lệnh (62 lệnh)"} if th.get("manh") else {}


def du_lieu_cu(d, now_ms):
    t = d.get("time")
    return bool(now_ms and t and now_ms - t > CU_PHUT * 60_000)


def tao(d, tin, von, rr, now_ms=None):
    """
    d: dữ liệu danh sách (mỗi dòng đã có 'kl' = nhan_ngan); tin: {sym: [sự kiện tin]}; von/rr: vốn, % rủi ro cài đặt.
    now_ms: bỏ dòng VÀO NGAY đã quá hạn vào, và mọi dòng VÀO NGAY khi dữ liệu thị trường cũ hơn 15 phút.
    Trả danh sách dòng, VÀO NGAY trước, rồi CHỜ.
    """
    out = {}
    # 1) tin hủy niêm yết – ưu tiên cao nhất (giống ket_luan)
    for sym in sorted(tin):
        k = KL.ket_luan({}, None, tin[sym])
        e = k.get("tin")
        if not e:
            continue
        if k["huong"] == "SHORT" and e.get("ke_hoach"):
            p = e["ke_hoach"]
            out[sym] = _dong(sym, "SHORT", "VAO", "tin", e.get("gia"), vao=p["vao"], vao_truoc_ms=e.get("vao_den_ms"),
                             dieu_kien="Vào ngay ở giá hiện tại", sl=p["sl"], sl_pct=p["sl_pct"],
                             dong_luc_ms=p["thoat_luc_ms"], giu_gio=p["giu_gio"], rui_ro_usdt=p["rui_ro_usdt"],
                             gia_tri_lenh=p["gia_tri_lenh"], don_bay=p["don_bay_toi_da"])
        elif k["muc"] == "cho":
            out[sym] = _dong(sym, "SHORT", "CHO", "tin", e.get("gia"), vao_tu_ms=e.get("vao_tu_ms"),
                             vao_truoc_ms=e.get("vao_den_ms"), sl_pct=15.0, giu_gio=8,
                             dieu_kien="Chờ đến giờ vào (30–120 phút sau tin), phần mềm sẽ báo")
        else:
            out[sym] = None                      # tin khác (hủy hợp đồng…) → không vào coin này
    # 2) giảm sâu khi cả thị trường sập
    for r in d.get("giam_sau") or []:
        sym, p, kl = r["sym"], r.get("ke_hoach_long"), r.get("kl") or {}
        if sym in out or not (r.get("trong_cua_so") and p and kl.get("huong") == "LONG"):
            continue
        out[sym] = _dong(sym, "LONG", "VAO", "sap", r.get("gia"), vao=p["vao"], dieu_kien="Vào ngay ở giá hiện tại",
                         sl=p["sl"], sl_pct=p["sl_pct"], tp1=p.get("tp"), dong_luc_ms=p["thoat_luc_ms"], giu_gio=p["giu_gio"],
                         rui_ro_usdt=p["rui_ro_usdt"], gia_tri_lenh=p["gia_tri_lenh"], don_bay=p["don_bay_toi_da"])
    # 3) coin nóng gãy đà tăng
    for lst in ("dang_nong", "da_nong"):
        for r in d.get(lst) or []:
            sym, th, kl = r["sym"], r.get("tin_hieu_short") or {}, r.get("kl") or {}
            if sym in out:
                continue
            if th.get("trang_thai") == "VAO" and kl.get("huong") == "SHORT":
                p = THS.ke_hoach(th, r.get("gia"), von, min(rr, 0.5))
                if not p:
                    continue
                out[sym] = _dong(sym, "SHORT", "VAO", "nong", r.get("gia"), vao=p["vao"], vao_truoc_ms=p["vao_truoc_ms"], **_manh(th),
                                 dieu_kien="Vào ngay ở giá hiện tại", sl=p["sl"], sl_pct=p["sl_pct"], tp1=p["tp1"],
                                 tp2=p["tp2"], dong_luc_ms=p["dong_truoc_ms"], giu_gio=72, rui_ro_usdt=p["rui_ro_usdt"],
                                 gia_tri_lenh=p["gia_tri_lenh"], don_bay=p["don_bay_toi_da"])
            elif th.get("trang_thai") == "CHO" and kl.get("muc") == "cho":
                t0 = (th.get("dieu_kien") or {}).get("t_nong")
                p = THS.ke_hoach(th, None, von, min(rr, 0.5)) or {}
                out[sym] = _dong(sym, "SHORT", "CHO", "nong", r.get("gia"), vao=th.get("muc_gay"), **_manh(th),
                                 vao_truoc_ms=None if t0 is None else t0 + THS.CUA_SO * H,
                                 dieu_kien=f"Đặt LỆNH CHỜ BÁN (Stop Market) tại {th.get('muc_gay', 0):.6g} – giá thủng là khớp, "
                                           "không đợi nến đóng. Có mức mới thì hủy, đặt lại",
                                 sl=p.get("sl", th.get("sl_cho") or th.get("dinh")), sl_pct=p.get("sl_pct"), tp1=p.get("tp1"),
                                 tp2=p.get("tp2"), giu_gio=72, rui_ro_usdt=p.get("rui_ro_usdt"),
                                 gia_tri_lenh=p.get("gia_tri_lenh"), don_bay=p.get("don_bay_toi_da"))
    cu = du_lieu_cu(d, now_ms)
    rows = [r for r in out.values() if r and not (r["trang_thai"] == "VAO" and now_ms and
                                                   (cu or (r["vao_truoc_ms"] and now_ms > r["vao_truoc_ms"])))]
    rows.sort(key=lambda r: (r["trang_thai"] != "VAO", r["loai"], not r["tin_cay"].startswith("⭐"), r["sym"]))
    return rows
