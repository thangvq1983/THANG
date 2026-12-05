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


def ket_luan(info, lmb=None, tin=None, ema20=None, gia=None):
    """
    info: dòng của coin trong danh sách (có 'danh_sach': sap_nong / dang_nong / da_nong) hoặc None.
    lmb : kết quả luc_mua_ban (chi_so, nhom).   tin: danh sách sự kiện tin sàn của coin này.
    Trả: huong (SHORT / ĐỨNG NGOÀI), nhan, muc (short / cho / cam / dung), ly_do, neu_bat_buoc, bang, diem.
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

    # 2) Coin đang / đã nóng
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

    # 3) Sắp nóng / còn lại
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
