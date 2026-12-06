# -*- coding: utf-8 -*-
"""
KẾT LUẬN LONG / SHORT cho từng coin – gộp mọi chỉ số, nhưng chỉ ra lệnh theo những gì ĐÃ KIỂM CHỨNG.

Bằng chứng (coin_nong/ket_luan_kiem_chung.json, 4.321 lần tăng nóng 2024–2026, chia trong/ngoài mẫu tại 2025-07-01):
- Sau tăng nóng, giá thấp hơn sau 72h ~61–70% số lần (nghiêng GIẢM) nhưng ~37–44% số lần còn tăng thêm ≥20%
  trước đó → short bị quét cắt lỗ; trung bình sau phí ≈ 0 đến âm ở mọi cách short.
- Mọi cách LONG coin nóng đều âm ngoài mẫu → không bao giờ kết luận LONG coin nóng.
- Gộp 20 chỉ số thành điểm: đẹp trong mẫu, về ≈0 ngoài mẫu → các chỉ số chỉ dùng để giải thích, không đổi kết luận.
- Luật né đứng vững 2 giai đoạn: funding ≥ 0,05% hoặc volume 24h < 20 triệu USDT → không short.
- Lợi thế duy nhất: SHORT sau tin hủy niêm yết spot (vào 30–120 phút sau tin, giữ 8h, cắt lỗ +15%).
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FUNDING_CAO = 0.0005
THANH_KHOAN_THAP = 20e6
CO_SO_GIAM72 = 0.67          # tỉ lệ "giá thấp hơn sau 72h" của mọi lần tăng nóng


def load_kiem_chung():
    with open(os.path.join(HERE, "ket_luan_kiem_chung.json"), encoding="utf-8") as f:
        return json.load(f)


_TH = None


def _kiem_chung_short():
    """Số liệu kiểm chứng tín hiệu short (đọc một lần – nhan_ngan gọi cho mọi dòng danh sách)."""
    global _TH
    if _TH is None:
        _TH = load_kiem_chung().get("tin_hieu_short") or {}
    return _TH


def _pct(x, d=0):
    return "–" if x is None else f"{x * 100:+.{d}f}%"


def _dong(ten, gia_tri, nghieng, bang_chung):
    """nghieng: 'SHORT' (ủng hộ giảm), 'LONG' (ủng hộ tăng / chống short), 'CAM' (cấm short), '' (trung tính)."""
    return {"chi_so": ten, "gia_tri": gia_tri, "nghieng": nghieng, "bang_chung": bang_chung}


def bang_chi_so(info, lmb, ema20=None, gia=None):
    """Bảng chấm từng chỉ số: giá trị, nghiêng về đâu, bằng chứng lịch sử."""
    rows = []
    info = info or {}
    f = info.get("dac_trung") or {}
    tang = f.get("tang24", info.get("tang_luc_nong"))
    if tang is not None:
        if tang >= 0.5:
            rows.append(_dong("Mức tăng 24h", _pct(tang), "SHORT", "Tăng ≥50%: 72–81% số lần giá thấp hơn sau 72h (nhóm 30–50%: 66%)"))
        else:
            rows.append(_dong("Mức tăng 24h", _pct(tang), "", "Tăng 30–50%: 66% số lần giá thấp hơn sau 72h – mức chung"))
    fund = info.get("funding")
    if fund is not None:
        if fund >= FUNDING_CAO:
            rows.append(_dong("Funding", f"{fund * 100:.3f}%", "CAM", "≥0,05%: short giữ 7 ngày lỗ trung bình ở cả 2 giai đoạn – bị ép giá"))
        elif fund < 0:
            rows.append(_dong("Funding", f"{fund * 100:.3f}%", "LONG", "Âm: phe short đang đông và trả phí – dễ bị ép short"))
        else:
            rows.append(_dong("Funding", f"{fund * 100:.3f}%", "", "Bình thường"))
    vol = info.get("vol24")
    if vol:
        rows.append(_dong("Volume 24h", f"{vol / 1e6:,.0f} triệu USDT", "CAM" if vol < THANH_KHOAN_THAP else "",
                          "< 20 triệu: short lỗ trung bình ở cả 2 giai đoạn, trượt giá lớn" if vol < THANH_KHOAN_THAP
                          else "Đủ thanh khoản"))
    tuoi = f.get("tuoi_ngay")
    if tuoi is not None and tuoi < 60:
        rows.append(_dong("Tuổi coin", f"{tuoi:.0f} ngày", "", "Coin mới < 60 ngày: biến động cực mạnh, thống kê không ổn định"))
    cd = info.get("cach_dinh", f.get("cach_dinh24"))
    if cd is not None:
        rows.append(_dong("Cách đỉnh", _pct(cd, 1), "SHORT" if cd <= -0.10 else "",
                          "Đã rời đỉnh ≥10%: đà tăng đã gãy" if cd <= -0.10 else "Còn sát đỉnh: đà tăng chưa gãy"))
    if ema20 and gia:
        duoi = gia < ema20
        rows.append(_dong("Giá so với EMA20 (1h)", "DƯỚI" if duoi else "TRÊN", "SHORT" if duoi else "LONG",
                          "Dưới EMA20: đà tăng đã gãy (điều kiện tối thiểu nếu muốn short)" if duoi
                          else "Trên EMA20: còn đà tăng – short lúc này hay bị ép"))
    ls = (info.get("lich_su") or {})
    if ls.get("giam_72h") is not None:
        g = ls["giam_72h"]
        rows.append(_dong("Nhóm lịch sử giống nhất", f"{g * 100:.0f}% giảm sau 72h", "SHORT" if g >= 0.70 else "",
                          f"Trung vị 72h {_pct(ls.get('trungvi_72h'))}; còn tăng thêm ≥20%: "
                          + ("–" if ls.get("tang_them_20") is None else f"{ls.get('tang_them_20') * 100:.0f}%")))
    nhom = (lmb or {}).get("nhom") or {}
    ct = (lmb or {}).get("chi_so") or {}
    for k, ten, fmt in (("oi24", "OI thay đổi 24h", lambda v: _pct(v)), ("oi4", "OI thay đổi 4h", lambda v: _pct(v)),
                        ("glob", "Tài khoản long/short", lambda v: f"{v:.2f}"), ("taker1", "Mua/bán chủ động 1h", lambda v: f"{v:.2f}")):
        v = ct.get(k)
        if v is None:
            continue
        g = nhom.get(k)
        if g:
            p = (g.get("tat_ca") or {}).get("giam72")
            sq = (g.get("tat_ca") or {}).get("squeeze20")
            ng = "SHORT" if p is not None and p >= 0.70 else "LONG" if p is not None and p <= 0.63 else ""
            rows.append(_dong(ten, fmt(v), ng, f"Nhóm {g['nhom']}/5: {p * 100:.0f}% giảm sau 72h, {sq * 100:.0f}% còn tăng ≥20%"
                              if p is not None and sq is not None else f"Nhóm {g['nhom']}/5"))
        else:
            rows.append(_dong(ten, fmt(v), "", "Chỉ để biết lực mua bán"))
    return rows


def bang_giam(info):
    """Bảng chỉ số cho coin giảm sâu."""
    rows = []
    g = info.get("giam_luc_phat_hien")
    if g is not None:
        rows.append(_dong("Mức giảm 24h lúc phát hiện", _pct(g), "",
                          "Giảm càng sâu thì hồi càng mạnh trong mẫu, nhưng nhóm ≥30% chủ yếu từ 1–2 cú sập lớn – không dùng để chấm"))
    b = info.get("btc24_luc_do")
    if b is not None:
        rows.append(_dong("BTC 24h lúc đó", _pct(b, 1), "LONG" if b < -0.03 else "CAM",
                          "BTC < −3%: cả thị trường sập – nhóm có hồi" if b < -0.03 else "Coin giảm riêng lẻ – nhóm không có lợi thế hồi"))
    h = info.get("gio_tu_su_kien")
    if h is not None:
        rows.append(_dong("Thời gian từ lúc giảm sâu", f"{h} giờ", "LONG" if h < 2 else "",
                          "Trong 2 giờ đầu" if h < 2 else "Vào trễ: lợi thế gần như mất"))
    cd = info.get("cach_day")
    if cd is not None:
        rows.append(_dong("Đã bật khỏi đáy", _pct(cd, 1), "", "Giá hiện tại so với đáy thấp nhất từ lúc giảm sâu"))
    fund = info.get("funding")
    if fund is not None:
        rows.append(_dong("Funding", f"{fund * 100:.3f}%", "LONG" if fund < 0 else "",
                          "Âm: phe short đông – dễ bị ép ngược" if fund < 0 else "Bình thường"))
    vol = info.get("vol24")
    if vol:
        rows.append(_dong("Volume 24h", f"{vol / 1e6:,.0f} triệu USDT", "",
                          "< 20 triệu: thanh khoản mỏng, trượt giá lớn" if vol < THANH_KHOAN_THAP else "Đủ thanh khoản"))
    return rows


def ket_luan(info, lmb=None, tin=None, ema20=None, gia=None):
    """
    info: dòng của coin trong danh sách (có 'danh_sach': sap_nong / dang_nong / da_nong) hoặc None.
    lmb : kết quả luc_mua_ban (chi_so, nhom).   tin: danh sách sự kiện tin sàn của coin này.
    Trả: huong (SHORT / LONG / ĐỨNG NGOÀI), nhan, muc (short / long / cho / cam / dung), ly_do, neu_bat_buoc, bang, diem.
    LONG chỉ có ở danh sách GIẢM SÂU (cả thị trường sập, trong 2 giờ đầu) – không bao giờ LONG coin nóng.
    """
    info = info or {}
    ds = info.get("danh_sach")
    bang = bang_chi_so(info, lmb, ema20, gia) if ds in ("dang_nong", "da_nong") else []
    diem = {"SHORT": sum(r["nghieng"] == "SHORT" for r in bang), "LONG": sum(r["nghieng"] == "LONG" for r in bang),
            "CAM": sum(r["nghieng"] == "CAM" for r in bang)}
    base = {"bang": bang, "diem": diem}

    # 1) Tin sàn – kịch bản duy nhất có lợi thế đã kiểm chứng
    for e in sorted(tin or [], key=lambda x: -x.get("t", 0)):
        if e.get("loai") == "HUY_SPOT" and e.get("trang_thai") == "CÓ THỂ SHORT":
            return dict(base, huong="SHORT", muc="short", nhan="SHORT – theo tin hủy niêm yết spot",
                        do_tin_cay="Có kiểm chứng: +6,2%/lệnh ngoài mẫu (sau phí), mẫu nhỏ 24 tin",
                        ly_do=[e.get("huong_dan") or "", "Đây là kịch bản duy nhất dương ở cả hai giai đoạn kiểm chứng."],
                        neu_bat_buoc="Rủi ro nhỏ (≤1% vốn), luôn đặt cắt lỗ +15%, đóng lệnh sau 8 giờ.", tin=e)
        if e.get("loai") == "HUY_SPOT" and e.get("trang_thai") == "CHỜ":
            return dict(base, huong="ĐỨNG NGOÀI", muc="cho", nhan="CHỜ SHORT – tin hủy niêm yết",
                        do_tin_cay="Có kiểm chứng (mẫu nhỏ)", ly_do=[e.get("huong_dan") or ""],
                        neu_bat_buoc="Không vào sớm: những phút đầu giá hay hồi kỹ thuật.", tin=e)
        if e.get("loai") == "HUY_FUTURES" and e.get("phut", 0) < 7 * 1440:
            return dict(base, huong="ĐỨNG NGOÀI", muc="cam", nhan="ĐỨNG NGOÀI – hợp đồng sắp bị đóng",
                        do_tin_cay="Theo thông báo của Binance", ly_do=[e.get("huong_dan") or ""],
                        neu_bat_buoc="Đóng vị thế đang có, không mở lệnh mới.", tin=e)

    # 2) Coin giảm sâu
    if ds == "giam_sau":
        ls = info.get("lich_su") or {}
        bang = bang_giam(info)
        base = {"bang": bang, "diem": {"SHORT": sum(r["nghieng"] == "SHORT" for r in bang),
                                       "LONG": sum(r["nghieng"] == "LONG" for r in bang), "CAM": 0}}
        so = (f"{ls.get('n', 0):,} lần tương tự: {ls.get('cao_hon_72h', 0) * 100:.0f}% giá cao hơn sau 72h, "
              f"{ls.get('hoi20_72h', 0) * 100:.0f}% hồi ≥20%, nhưng {ls.get('giam_them20_72h', 0) * 100:.0f}% giảm thêm ≥20%.")
        khong_short = "Short tiếp sau khi giảm sâu: lỗ ở cả hai giai đoạn kiểm chứng (−0,31R / −0,16R mỗi lệnh)."
        if info.get("trong_cua_so"):
            return dict(base, huong="LONG", muc="long", nhan="LONG HỒI – thử nghiệm (cả thị trường sập)",
                        do_tin_cay="Lợi thế YẾU: dương ở cả 2 giai đoạn nhưng dồn vào vài cú sập lớn",
                        ly_do=[so, "Long ngay, giữ 72h: +6,3% (trong mẫu) / +11,4% (ngoài mẫu) mỗi lệnh; tính theo ngày chỉ +2,1%, "
                                   "khoảng 55% số ngày sập có lãi.", "Vào trễ quá 2 giờ thì lợi thế gần như mất.", khong_short],
                        neu_bat_buoc="Rủi ro ≤0,5% vốn, cắt lỗ −20%, giữ tối đa 72 giờ rồi đóng. Nên chia nhỏ cho nhiều coin cùng lúc thay vì dồn một coin.")
        if info.get("nhom_giam") == "thi_truong_sap":
            return dict(base, huong="ĐỨNG NGOÀI", muc="dung", nhan="ĐỨNG NGOÀI – đã quá 2 giờ sau cú sập",
                        do_tin_cay="Vào trễ: lợi thế kiểm chứng gần như mất", ly_do=[so, khong_short],
                        neu_bat_buoc="Không đuổi theo. Chờ lần sập kế tiếp – phần mềm sẽ báo.")
        return dict(base, huong="ĐỨNG NGOÀI", muc="cam", nhan="ĐỨNG NGOÀI – KHÔNG LONG, KHÔNG SHORT",
                    do_tin_cay="Coin giảm riêng lẻ: không có lợi thế hồi",
                    ly_do=[so, "Coin giảm riêng (BTC không sập) thường có lý do riêng: tin xấu, xả hàng, hủy niêm yết…", khong_short],
                    neu_bat_buoc="Không bắt đáy coin giảm riêng lẻ.")

    # 3) Coin đang / đã nóng
    if ds in ("dang_nong", "da_nong"):
        ls = info.get("lich_su") or {}
        g72, sq = ls.get("giam_72h"), ls.get("tang_them_20")
        so = (f"Nhóm lịch sử giống nhất: {g72 * 100:.0f}% số lần giá thấp hơn sau 72h"
              + (f", nhưng {sq * 100:.0f}% số lần còn tăng thêm ≥20% trước đó." if sq is not None else ".")) if g72 is not None else None
        ly_do = [x for x in (so,) if x]
        if diem["CAM"]:
            cam = [r["chi_so"] + ": " + r["bang_chung"] for r in bang if r["nghieng"] == "CAM"]
            return dict(base, huong="ĐỨNG NGOÀI", muc="cam", nhan="ĐỨNG NGOÀI – KHÔNG SHORT, KHÔNG LONG",
                        do_tin_cay="Luật né đã kiểm chứng ở cả 2 giai đoạn",
                        ly_do=cam + ly_do + ["Long coin nóng: âm ở mọi cách vào đã kiểm chứng."],
                        neu_bat_buoc="Không có chiều nào đáng vào. Bỏ qua coin này.")
        th = info.get("tin_hieu_short") or {}
        tk = _kiem_chung_short()
        so_th = tk.get("tom_tat") or "Lợi thế YẾU, chưa chắc chắn"
        if th.get("trang_thai") == "VAO":
            return dict(base, huong="SHORT", muc="short", nhan="SHORT – tín hiệu gãy cấu trúc (thử nghiệm)",
                        do_tin_cay=so_th, tin_hieu=th,
                        ly_do=th.get("ly_do", []) + (tk.get("canh_bao") or []) + ly_do,
                        neu_bat_buoc=f"Vào short ngay (chậm nhất 1 giờ sau tín hiệu). Cắt lỗ {th.get('sl', 0):.6g} (đỉnh + 0,5 ATR), "
                                     "chốt lời 1,5R (hoặc 2R), đóng lệnh sau tối đa 72 giờ. Rủi ro ≤0,5% vốn mỗi lệnh.")
        if th.get("trang_thai") == "CHO":
            return dict(base, huong="ĐỨNG NGOÀI", muc="cho", nhan=th.get("nhan") or "CHỜ SHORT",
                        do_tin_cay=so_th, tin_hieu=th, ly_do=th.get("ly_do", []) + ly_do,
                        neu_bat_buoc="Chưa vào. Phần mềm sẽ báo khi nến 1h đóng dưới mức gãy (cần bấm 🔄 nếu đang ở chế độ thủ công).")
        if th.get("trang_thai") in ("NE", "QUA", "HET"):
            ly_do = ly_do + [f"Tín hiệu short: {th.get('nhan')} – " + "; ".join(th.get("ly_do") or [])]
        duoi = bool(ema20 and gia and gia < ema20)
        ly_do += ["Long coin nóng: âm ở mọi cách vào đã kiểm chứng (long hồi EMA20: −0,10R/lệnh ngoài mẫu).",
                  "Short coin nóng: trung bình sau phí ≈ 0 đến âm – chưa có lợi thế; gộp 20 chỉ số cũng không cải thiện ngoài mẫu."]
        return dict(base, huong="ĐỨNG NGOÀI", muc="dung", nhan="ĐỨNG NGOÀI – nghiêng SHORT",
                    do_tin_cay="Hướng giảm có thật nhưng lãi sau phí ≈ 0",
                    ly_do=ly_do,
                    neu_bat_buoc=("Nếu vẫn muốn vào: CHỈ SHORT (giá đã dưới EMA20 1h – đà đã gãy), cắt lỗ trên đỉnh 24h + 2 ATR, "
                                  "rủi ro ≤0,5% vốn. Kỳ vọng lịch sử ≈ 0R/lệnh." if duoi else
                                  "Nếu vẫn muốn vào: CHỈ SHORT và chờ giá đóng nến 1h dưới EMA20 (hiện còn trên – short lúc này "
                                  "hay bị ép), cắt lỗ trên đỉnh 24h + 2 ATR, rủi ro ≤0,5% vốn."))

    # 4) Sắp nóng / còn lại
    if ds == "sap_nong":
        return dict(base, huong="ĐỨNG NGOÀI", muc="cho", nhan="ĐỨNG NGOÀI – chờ coin nóng thật",
                    do_tin_cay="Mô hình đoán được ĐỘ MẠNH biến động, không đoán được chiều",
                    ly_do=["Long trước trong nhóm 'sắp nóng': −0,04 đến −0,13R/lệnh ở cả hai giai đoạn."],
                    neu_bat_buoc="Đưa vào danh sách theo dõi; khi coin tăng ≥30%/24h phần mềm sẽ báo.")
    return dict(base, huong="ĐỨNG NGOÀI", muc="dung", nhan="ĐỨNG NGOÀI – không phải coin nóng",
                do_tin_cay="", ly_do=["Phần mềm chỉ đánh giá coin sắp / đang / đã tăng nóng."], neu_bat_buoc="")


def nhan_ngan(info, tin=None):
    """Nhãn gọn cho danh sách (không cần OI / EMA)."""
    k = ket_luan(info, None, tin)
    return {"huong": k["huong"], "muc": k["muc"], "nhan": k["nhan"]}
