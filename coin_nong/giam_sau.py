# -*- coding: utf-8 -*-
"""
COIN GIẢM SÂU – có hồi mạnh không?

Một lần giảm sâu: nến 1h đóng cửa thấp hơn ≥20% so với 24 giờ trước (lần đầu trong 72 giờ). Kiểm chứng trên 5.981 lần
(2024-01 → 2026-11, mọi cặp USDT-M kể cả coin đã hủy niêm yết, có phí + trượt giá + funding) – coin_nong/giam_sau_kiem_chung.json:

- Coin giảm RIÊNG LẺ (BTC 24h ≥ −3%): chỉ ~42% số lần giá cao hơn sau 72h, trung vị −3% → không có lợi thế long hồi.
- Coin giảm vì CẢ THỊ TRƯỜNG SẬP (BTC 24h < −3%): ~71% số lần cao hơn sau 72h, trung vị +9%. Đúng quy tắc phần mềm dùng
  (long ngay, cắt lỗ −20%, giữ 72h): +0,21R (trong mẫu, khoảng tin cậy còn chạm âm) / +0,40R (ngoài mẫu) mỗi lệnh. Nhưng lãi
  dồn vào vài cú sập lớn (tính theo ngày chỉ +0,05R / +0,13R, ~50% số ngày có lãi), nhiều coin sập CÙNG LÚC nên rủi ro
  thật là một khoản chung → phần mềm chia 1% vốn cho mọi coin cùng đợt (mỗi coin tối đa 0,5%), chỉ trong 2 giờ đầu.
- SHORT tiếp diễn sau khi giảm sâu: lỗ ở cả hai giai đoạn (thị trường sập: −0,39R / −0,47R) → không short coin vừa giảm sâu.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
H = 3_600_000
NGUONG = -0.20
TP_PCT = 20.0      # 3.4: chốt lời +20% (1R): thắng 70% / 67%, +0,29R ở cả 2 giai đoạn – ổn định hơn giữ đủ 72h


def load_kiem_chung():
    with open(os.path.join(HERE, "giam_sau_kiem_chung.json"), encoding="utf-8") as f:
        return json.load(f)


def su_kien_giam(k, gio=72):
    """Chỉ số nến 1h của lần giảm sâu gần nhất trong `gio` giờ qua (lần đầu trong 72h, như kiểm chứng), hoặc None."""
    n = len(k)
    last = None
    for i in range(max(24, n - gio - 72), n):
        if k[i]["t"] - k[i - 24]["t"] != 24 * H or k[i - 24]["c"] <= 0:
            continue
        if k[i]["c"] / k[i - 24]["c"] - 1 <= NGUONG and (last is None or i - last > 72):
            last = i
    return last if last is not None and last >= n - gio else None


DOT_GIO = 24        # các coin sập do thị trường trong 24 giờ qua tính là CÙNG MỘT ĐỢT


def chia_rui_ro(rows, tong_pct=1.0):
    """
    Nhiều coin sập CÙNG ĐỢT là cùng một rủi ro: chia tổng tối đa `tong_pct`% vốn cho MỌI coin của đợt (mọi coin sập
    do thị trường trong 24 giờ qua, kể cả coin đã hết giờ vào) – coin vào sau không được thêm phần rủi ro mới.
    """
    dot = [r for r in rows if r.get("nhom_giam") == "thi_truong_sap" and (r.get("gio_tu_su_kien") or 0) < DOT_GIO]
    ds = [r for r in dot if r.get("trong_cua_so") and r.get("ke_hoach_long")]
    if not ds:
        return
    tran = tong_pct / len(dot)
    for r in ds:
        r["ke_hoach_long"]["so_coin_cung_dot"] = len(dot)
    for r in ds:
        kh = r["ke_hoach_long"]
        if kh["rui_ro_pct"] > tran:
            f = tran / kh["rui_ro_pct"]
            kh.update(rui_ro_pct=tran, rui_ro_usdt=kh["rui_ro_usdt"] * f, gia_tri_lenh=kh["gia_tri_lenh"] * f)


def danh_gia(k, i0, row, btc24_luc_do, K, von=1000.0, rui_ro_pct=1.0, now_ms=None):
    """Thông tin một coin giảm sâu cho danh sách và thẻ kết luận."""
    Q = K["quy_tac"]
    e = k[i0]["c"]
    giam = e / k[i0 - 24]["c"] - 1
    gio_tu = len(k) - 1 - i0                       # 0 = nến giảm sâu là nến 1h vừa đóng
    nhom = "thi_truong_sap" if btc24_luc_do < Q["btc24_toi_da"] else "rieng_coin"
    G = K["nhom"][nhom]
    ls = G["tat_ca"]          # không tách theo độ sâu: nhóm giảm ≥30% chủ yếu đến từ 1–2 cú sập lớn (ít ngày độc lập)
    day = min(x["l"] for x in k[i0:])
    gia = row.get("gia") or k[-1]["c"]
    trong_cua_so = nhom == "thi_truong_sap" and gio_tu < Q["vao_trong_gio"]
    canh_bao = []
    if (row.get("vol24") or 0) < 20e6:
        canh_bao.append("Volume 24h < 20 triệu USDT: thanh khoản mỏng, trượt giá lớn")
    ke_hoach = None
    if trong_cua_so and gia:                      # chỉ có kế hoạch khi còn trong 2 giờ đầu – quá giờ là hết lợi thế
        rr = min(rui_ro_pct, 0.5)                  # lợi thế yếu: rủi ro tối đa 0,5% vốn
        sl_pct = Q["sl_pct"] / 100
        ke_hoach = {"vao": gia, "sl": gia * (1 - sl_pct), "sl_pct": Q["sl_pct"], "tp": gia * (1 + TP_PCT / 100), "tp_pct": TP_PCT,
                    "giu_gio": Q["giu_gio"],
                    "thoat_luc_ms": (now_ms or k[-1]["t"] + H) + Q["giu_gio"] * H, "rui_ro_pct": rr,
                    "rui_ro_usdt": von * rr / 100, "gia_tri_lenh": von * rr / 100 / (sl_pct + 0.003),
                    "don_bay_toi_da": max(1, min(3, int(1 / (2 * (sl_pct + 0.003) + 0.025))))}
    return dict(row, gio_tu_su_kien=gio_tu, giam_luc_phat_hien=giam, gia_luc_phat_hien=e, btc24_luc_do=btc24_luc_do,
                nhom_giam=nhom, ten_nhom="Cả thị trường sập" if nhom == "thi_truong_sap" else "Giảm riêng lẻ",
                day_sau_giam=day, cach_day=gia / day - 1 if day else None, so_voi_luc_phat_hien=gia / e - 1,
                trong_cua_so=trong_cua_so, lich_su=ls, canh_bao=canh_bao, ke_hoach_long=ke_hoach)
