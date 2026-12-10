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


MANH_TXT = ("⭐ Tín hiệu MẠNH (tỷ lệ long/short lúc nóng ≥ 3): kiểm chứng 62 lệnh thắng ~68%, +0,31R mỗi lệnh, "
            "dương ở cả 2 giai đoạn – mẫu nhỏ, ngưỡng chọn sau khi xem dữ liệu")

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


def _g(x):
    """Giá gọn 6 chữ số có nghĩa."""
    return f"{x:.6g}"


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

    # 1) Tin sàn. Hợp đồng sắp bị đóng (tin hủy futures trong 7 ngày) chặn mọi lệnh, kể cả khi có tin hủy spot mới hơn.
    for e in sorted(tin or [], key=lambda x: -x.get("t", 0)):
        if e.get("loai") == "HUY_FUTURES" and e.get("phut", 0) < 7 * 1440:
            return dict(base, huong="ĐỨNG NGOÀI", muc="cam", nhan="KHÔNG VÀO LỆNH – hợp đồng sắp bị đóng",
                        do_tin_cay="Theo thông báo của Binance", ly_do=[e.get("huong_dan") or ""],
                        neu_bat_buoc="Đóng vị thế đang có. Không mở lệnh mới.", tin=e)
    for e in sorted(tin or [], key=lambda x: -x.get("t", 0)):
        if e.get("loai") == "HUY_SPOT" and e.get("trang_thai") == "CÓ THỂ SHORT":
            return dict(base, huong="SHORT", muc="short", nhan="SHORT NGAY – tin hủy niêm yết spot",
                        do_tin_cay="Thử nghiệm: trung bình +4% đến +7% mỗi lệnh sau phí, nhưng mẫu rất nhỏ (24 tin) và ở giai đoạn 2024-01→2025-06 khoảng tin cậy còn chạm âm – kết quả thật có thể kém hơn nhiều",
                        ly_do=[e.get("huong_dan") or "", "Giai đoạn 2025-07 → nay: có lãi rõ. Giai đoạn 2024-01 → 2025-06: lãi trung bình dương nhưng chưa chắc chắn (mẫu nhỏ)."],
                        neu_bat_buoc="Điểm vào: SHORT ngay ở giá hiện tại" + (f" (~{_g(gia)})" if gia else "")
                                     + ". Cắt lỗ: cao hơn giá vào 15%" + (f" ({_g(gia * 1.15)})" if gia else "")
                                     + ". Sau 8 giờ kể từ lúc vào thì đóng lệnh, dù lãi hay lỗ. Rủi ro tối đa 0,5% vốn.", tin=e)
        if e.get("loai") == "HUY_SPOT" and e.get("trang_thai") == "CHỜ":
            return dict(base, huong="ĐỨNG NGOÀI", muc="cho", nhan="CHỜ SHORT – tin hủy niêm yết, chưa vào",
                        do_tin_cay="Đã kiểm chứng (mẫu nhỏ)", ly_do=[e.get("huong_dan") or ""],
                        neu_bat_buoc="Chưa vào lệnh. Điểm vào: từ 30 đến 120 phút sau tin – phần mềm sẽ báo. "
                                     "Những phút đầu giá hay hồi lên.", tin=e)

    # 2) Coin giảm sâu
    if ds == "giam_sau":
        ls = info.get("lich_su") or {}
        bang = bang_giam(info)
        base = {"bang": bang, "diem": {"SHORT": sum(r["nghieng"] == "SHORT" for r in bang),
                                       "LONG": sum(r["nghieng"] == "LONG" for r in bang), "CAM": 0}}
        so = (f"{ls.get('n', 0):,} lần tương tự: {ls.get('cao_hon_72h', 0) * 100:.0f}% giá cao hơn sau 72h, "
              f"{ls.get('hoi20_72h', 0) * 100:.0f}% hồi ≥20%, nhưng {ls.get('giam_them20_72h', 0) * 100:.0f}% giảm thêm ≥20%.")
        khong_short = "Không short tiếp: lỗ ở cả hai giai đoạn kiểm chứng (khi cả thị trường sập: −0,39R / −0,47R mỗi lệnh)."
        if info.get("trong_cua_so"):
            return dict(base, huong="LONG", muc="long", nhan="LONG HỒI NGAY – thử nghiệm (cả thị trường sập)",
                        do_tin_cay="Lợi thế YẾU: có lãi ở cả 2 giai đoạn nhưng dồn vào vài cú sập lớn",
                        ly_do=[so, "Đúng cách vào này (long ngay, cắt lỗ −20%, chốt lời +20%, tối đa 72 giờ): thắng 70% / 67%, +0,29R mỗi lệnh ở cả hai giai đoạn "
                                   "(không chốt lời, giữ đủ 72 giờ: thắng 69% / 64%, +0,21R / +0,40R – lãi tương đương nhưng thất thường hơn). "
                                   "Lãi vẫn dồn vào vài cú sập lớn: tính theo ngày chỉ khoảng +0,07R / +0,08R, gần một nửa số ngày sập bị lỗ.", "Vào trễ quá 2 giờ thì gần như hết lợi thế.",
                               khong_short],
                        neu_bat_buoc="Điểm vào: LONG ngay ở giá hiện tại" + (f" (~{_g(gia)})" if gia else "")
                                     + ". Cắt lỗ: thấp hơn giá vào 20%" + (f" ({_g(gia * 0.8)})" if gia else "")
                                     + ". Chốt lời: cao hơn giá vào 20%" + (f" ({_g(gia * 1.2)})" if gia else "")
                                     + "; chưa chạm thì đóng lệnh sau 72 giờ. Rủi ro tối đa 0,5% vốn; "
                                       "nên chia nhỏ cho nhiều coin thay vì dồn một coin.")
        if info.get("nhom_giam") == "thi_truong_sap":
            return dict(base, huong="ĐỨNG NGOÀI", muc="dung", nhan="ĐỨNG NGOÀI – đã quá 2 giờ sau cú sập",
                        do_tin_cay="Vào trễ thì gần như hết lợi thế", ly_do=[so, khong_short],
                        neu_bat_buoc="Không còn điểm vào. Không đuổi theo – chờ lần sập sau, phần mềm sẽ báo.")
        return dict(base, huong="ĐỨNG NGOÀI", muc="cam", nhan="KHÔNG VÀO LỆNH – coin giảm riêng lẻ",
                    do_tin_cay="Coin giảm riêng lẻ: không có lợi thế hồi",
                    ly_do=[so, "Coin giảm riêng (BTC không sập) thường có lý do riêng: tin xấu, xả hàng, hủy niêm yết…", khong_short],
                    neu_bat_buoc="Không bắt đáy, không short tiếp.")

    # 3) Coin đang / đã nóng
    if ds in ("dang_nong", "da_nong"):
        ls = info.get("lich_su") or {}
        g72, sq = ls.get("giam_72h"), ls.get("tang_them_20")
        so = (f"Các lần tương tự: {g72 * 100:.0f}% giá thấp hơn sau 72h"
              + (f", nhưng {sq * 100:.0f}% còn tăng thêm ≥20% trước đó." if sq is not None else ".")) if g72 is not None else None
        ly_do = [x for x in (so,) if x]
        th = info.get("tin_hieu_short") or {}
        tk = _kiem_chung_short()
        so_th = tk.get("tom_tat") or "Lợi thế YẾU, chưa chắc chắn"
        if th.get("manh"):
            so_th = MANH_TXT
        if diem["CAM"]:
            cam = [r["chi_so"] + ": " + r["bang_chung"] for r in bang if r["nghieng"] == "CAM"]
            return dict(base, huong="ĐỨNG NGOÀI", muc="cam", nhan="KHÔNG VÀO LỆNH – dễ bị ép giá",
                        do_tin_cay="Luật né đã kiểm chứng ở cả 2 giai đoạn",
                        ly_do=cam + ly_do + ["Long coin nóng: lỗ ở mọi cách vào đã kiểm chứng."]
                        + (["Có tín hiệu short gãy đà tăng nhưng bị bỏ qua cho an toàn: chỉ số hiện tại nằm trong nhóm dễ bị ép giá."] if th.get("trang_thai") == "VAO" else []),
                        neu_bat_buoc="Không short, không long coin này. Bỏ qua.")
        g_ht = gia or info.get("gia")
        sl0 = th.get("sl") or 0
        if th.get("trang_thai") == "VAO" and not (g_ht and g_ht < sl0 <= g_ht * 1.5):
            vi_sao = (f"Giá hiện tại đã cao hơn mức cắt lỗ {_g(sl0)}: vào lúc này là chạm cắt lỗ ngay." if g_ht and sl0 <= g_ht
                      else f"Cắt lỗ {_g(sl0)} cách giá hiện tại quá xa (hơn 50%): rủi ro quá lớn." if g_ht
                      else "Chưa có giá hiện tại để tính điểm vào.")
            return dict(base, huong="ĐỨNG NGOÀI", muc="dung", nhan="BỎ – điểm vào SHORT không còn hợp lệ",
                        do_tin_cay=so_th, tin_hieu=th,
                        ly_do=[vi_sao] + ly_do,
                        neu_bat_buoc="Không vào lệnh. Bỏ tín hiệu này.")
        if th.get("trang_thai") == "VAO":
            sl = th.get("sl") or 0
            r = sl - gia if gia else 0
            if gia and r > 0:
                vao = (f"Điểm vào: SHORT ngay ở giá hiện tại (~{_g(gia)}), chậm nhất trước giờ ghi trong khung bên dưới. Cắt lỗ: {_g(sl)}. "
                       f"Chốt lời: {_g(gia - 1.0 * r)} (hoặc {_g(gia - 1.5 * r)}). ")
            else:
                vao = f"Điểm vào: SHORT ngay, chậm nhất trước giờ ghi trong khung bên dưới. Cắt lỗ: {_g(sl)}. Chốt lời: 1 lần khoảng cắt lỗ (hoặc 1,5 lần). "
            return dict(base, huong="SHORT", muc="short",
                        nhan=("⭐ " if th.get("manh") else "") + ("SHORT NGAY – giá vừa thủng mức gãy (thử nghiệm)" if th.get("vao_som")
                                                                 else "SHORT NGAY – coin đã gãy đà tăng (thử nghiệm)"),
                        do_tin_cay=so_th, tin_hieu=th,
                        ly_do=th.get("ly_do", []) + (tk.get("canh_bao") or []) + ly_do,
                        neu_bat_buoc=vao + "Quá 72 giờ chưa chạm thì đóng lệnh. Rủi ro tối đa 0,5% vốn.")
        if th.get("trang_thai") == "CHO":
            return dict(base, huong="ĐỨNG NGOÀI", muc="cho", nhan=("⭐ " if th.get("manh") else "") + "CHỜ SHORT – đặt sẵn lệnh chờ bán",
                        do_tin_cay=so_th, tin_hieu=th, ly_do=th.get("ly_do", []) + ly_do,
                        neu_bat_buoc=f"Đặt sẵn LỆNH CHỜ BÁN (Sell Stop) tại {_g(th.get('muc_gay') or 0)}"
                                     + (f", cắt lỗ {_g(th['sl_cho'])}" if th.get("sl_cho") else "") + ", "
                                     "chốt lời 1 lần khoảng cắt lỗ. Giá thủng mức này là khớp ngay – không cần đợi nến đóng. "
                                     "Giá lập đỉnh mới thì phần mềm báo mức mới: hủy lệnh chờ cũ, đặt lại.")
        if th.get("trang_thai") in ("NE", "QUA", "HET"):
            ly_do = ly_do + [f"{th.get('nhan')}: " + "; ".join(th.get("ly_do") or [])]
        ly_do += ["Long coin nóng: lỗ ở mọi cách vào đã kiểm chứng.",
                  "Short khi chưa có tín hiệu: lịch sử chỉ hòa vốn hoặc lỗ sau phí."]
        return dict(base, huong="ĐỨNG NGOÀI", muc="dung", nhan="ĐỨNG NGOÀI – chưa có điểm vào",
                    do_tin_cay="Giá hay giảm sau khi nóng, nhưng short lúc này chỉ hòa vốn sau phí",
                    ly_do=ly_do,
                    neu_bat_buoc="Chưa vào lệnh. Không long. Chỉ short khi phần mềm báo tín hiệu SHORT.")

    # 4) Sắp nóng / còn lại
    if ds == "sap_nong":
        return dict(base, huong="ĐỨNG NGOÀI", muc="cho", nhan="THEO DÕI – chưa có điểm vào",
                    do_tin_cay="Phần mềm đoán được giá sắp biến động mạnh, không đoán được lên hay xuống",
                    ly_do=["Long trước khi coin nóng: lỗ −0,04 đến −0,13R mỗi lệnh ở cả hai giai đoạn."],
                    neu_bat_buoc="Chưa vào lệnh. Khi coin tăng ≥30%/24h phần mềm sẽ báo.")
    return dict(base, huong="ĐỨNG NGOÀI", muc="dung", nhan="CHỜ – chưa có tín hiệu đã kiểm chứng",
                do_tin_cay="Long hay short coin này lúc này: kiểm chứng trên mọi coin cho thấy không có lợi thế sau phí",
                ly_do=["Tín hiệu đã kiểm chứng chỉ có ở coin đang / đã tăng nóng, coin giảm sâu khi cả thị trường sập "
                       "và tin hủy niêm yết. Coin này hiện không thuộc nhóm nào.",
                       "Đã thử 22 quy tắc phổ biến (xu hướng, đà, funding, mua/bán chủ động, phá đỉnh/đáy, thị trường chung) và "
                       "cách gộp phiếu trên 758 coin 2024–2026: không quy tắc nào có lãi ổn định ở cả hai giai đoạn."],
                neu_bat_buoc="Chưa vào lệnh. Phần mềm sẽ báo khi coin này có tín hiệu.")


def nhan_ngan(info, tin=None):
    """Nhãn gọn cho danh sách (không cần OI / EMA)."""
    k = ket_luan(info, None, tin)
    return {"huong": k["huong"], "muc": k["muc"], "nhan": k["nhan"]}
