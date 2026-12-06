from coin_nong import bang_lenh as BL

T = 1_796_000_000_000
H = 3_600_000


def _tin(sym, tt, loai="HUY_SPOT", gia=1.0):
    e = {"sym": sym, "loai": loai, "trang_thai": tt, "gia": gia, "t": T, "phut": 40,
         "vao_tu_ms": T + 30 * 60000, "vao_den_ms": T + 120 * 60000, "huong_dan": ""}
    if tt == "CÓ THỂ SHORT":
        e["ke_hoach"] = {"vao": gia, "sl": gia * 1.15, "sl_pct": 15, "thoat_luc_ms": T + 8 * H, "giu_gio": 8,
                         "rui_ro_usdt": 10.0, "gia_tri_lenh": 60.0, "don_bay_toi_da": 3}
    return [e]


def _nong(sym, tt, kl, gia=1.0, sl=1.2):
    th = {"trang_thai": tt, "dinh": 1.3, "muc_gay": 1.1, "dieu_kien": {"t_nong": T}}
    if tt == "VAO":
        th.update(sl=sl, vao_truoc_ms=T + H, dong_truoc_ms=T + 73 * H)
    return {"sym": sym, "gia": gia, "tin_hieu_short": th, "kl": kl}


def test_ba_loai_va_thu_tu():
    d = {"dang_nong": [_nong("A", "VAO", {"huong": "SHORT", "muc": "short"}),
                       _nong("B", "CHO", {"huong": "ĐỨNG NGOÀI", "muc": "cho"}),
                       _nong("C", "VAO", {"huong": "ĐỨNG NGOÀI", "muc": "cam"})],   # luật cấm thắng → không vào bảng
         "giam_sau": [{"sym": "G", "gia": 2.0, "trong_cua_so": True, "kl": {"huong": "LONG", "muc": "long"},
                       "ke_hoach_long": {"vao": 2.0, "sl": 1.6, "sl_pct": 20, "giu_gio": 72, "thoat_luc_ms": T + 72 * H,
                                         "rui_ro_usdt": 5.0, "gia_tri_lenh": 25.0, "don_bay_toi_da": 2}}]}
    tin = {"X": _tin("X", "CÓ THỂ SHORT"), "Y": _tin("Y", "CHỜ"), "Z": _tin("Z", "HẾT CỬA SỔ")}
    rows = BL.tao(d, tin, 1000, 1)
    got = [(r["sym"], r["lenh"], r["trang_thai"]) for r in rows]
    assert got == [("A", "SHORT", "VAO"), ("G", "LONG", "VAO"), ("X", "SHORT", "VAO"), ("B", "SHORT", "CHO"), ("Y", "SHORT", "CHO")]
    a = rows[0]
    assert a["sl"] == 1.2 and abs(a["tp1"] - (1 - 1.0 * 0.2)) < 1e-12 and a["vao_truoc_ms"] == T + H
    assert rows[3]["vao"] == 1.1 and rows[3]["vao_truoc_ms"] == T + 72 * H


def test_gia_da_vuot_cat_lo_thi_bo():
    d = {"dang_nong": [_nong("A", "VAO", {"huong": "SHORT", "muc": "short"}, gia=1.3, sl=1.2)]}
    assert BL.tao(d, {}, 1000, 1) == []


def test_huy_hop_dong_chan_coin():
    d = {"giam_sau": [{"sym": "G", "gia": 2.0, "trong_cua_so": True, "kl": {"huong": "LONG"},
                       "ke_hoach_long": {"vao": 2.0, "sl": 1.6, "sl_pct": 20, "giu_gio": 72, "thoat_luc_ms": T,
                                         "rui_ro_usdt": 5.0, "gia_tri_lenh": 25.0, "don_bay_toi_da": 2}}]}
    assert BL.tao(d, {"G": _tin("G", "CHỈ ĐỂ BIẾT", loai="HUY_FUTURES")}, 1000, 1) == []
