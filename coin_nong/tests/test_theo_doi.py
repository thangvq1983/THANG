# -*- coding: utf-8 -*-
from coin_nong import theo_doi as TD

M = TD.M15
H = TD.H


def nen(t0, ds):
    return [[t0 + i * M, str(o), str(h), str(l), str(c), "0", t0 + (i + 1) * M - 1] for i, (o, h, l, c) in enumerate(ds)]


def dong(**kw):
    r = {"sym": "AUSDT", "lenh": "SHORT", "trang_thai": "VAO", "loai": "nong", "vao": 1.0, "sl": 1.1, "tp1": 0.9,
         "dong_luc_ms": 10 * H, "tin_cay": "⭐ Mạnh"}
    r.update(kw)
    return r


def test_ghi_khong_trung():
    nk = []
    assert TD.ghi(nk, [dong(), dong(trang_thai="CHO", sym="B"), dong(sym="C", sl=None)], 0) == 1
    assert nk[0]["manh"] and nk[0]["tp"] == 0.9 and nk[0]["kq"] is None
    assert TD.ghi(nk, [dong(vao=0.95)], 5 * H) == 0            # cùng tín hiệu trong 72h
    assert TD.ghi(nk, [dong(loai="tin")], 5 * H) == 1


def test_cham_short():
    nk = []
    TD.ghi(nk, [dong()], 1000)
    rec = nk[0]
    k = nen(0, [(1, 1.2, 0.8, 1)]) + nen(M, [(1, 1.05, 0.95, 1), (1, 1.02, 0.89, 0.9)])
    assert TD.cham(rec, k[:2], 2 * M) is None                  # nến trước lúc vào bị bỏ, nến sau chưa chạm
    r = TD.cham(rec, k, 10 * H)
    assert r["kq"] == "TP" and abs(r["R"] - (1 - TD.PHI * 1 / 0.1)) < 1e-9 and r["t_dong"] == 3 * M
    r = TD.cham(rec, nen(M, [(1, 1.15, 0.85, 1)]), 10 * H)     # cùng nến chạm cả hai → thua
    assert r["kq"] == "SL" and r["R"] < -1
    r = TD.cham(rec, nen(M, [(1.2, 1.3, 1.15, 1.2)]), 10 * H)  # nhảy qua cắt lỗ → giá mở
    assert abs(r["gia_dong"] - 1.2) < 1e-12 and r["R"] < -2


def test_cham_het_gio_va_long():
    nk = []
    TD.ghi(nk, [dong(lenh="LONG", loai="sap", sl=0.8, tp1=1.2, dong_luc_ms=1000 + 2 * M)], 1000)
    rec = nk[0]
    r = TD.cham(rec, nen(M, [(1, 1.05, 0.95, 1.02), (1.02, 1.1, 1.0, 1.06)]), 10 * H)
    assert r["kq"] == "HET" and abs(r["gia_dong"] - 1.06) < 1e-12 and r["R"] > 0
    assert TD.cham(rec, [], 2 * M + 8 * 24 * H)["kq"] == "LOI"


def test_thong_ke():
    nk = [{"sym": "A", "loai": "nong", "lenh": "SHORT", "t": i, "manh": i % 2 == 0, "kq": k, "R": R}
          for i, (k, R) in enumerate([("TP", 0.9), ("SL", -1.1), ("TP", 0.9), (None, None)])]
    t = TD.thong_ke(nk)
    a = t["nhom"][0]
    assert (a["n"], a["mo"], a["thang_pct"], a["tong_R"]) == (3, 1, 66.7, 0.7)
    assert any(g["ten"].startswith("⭐") and g["n"] == 2 and g["thang_pct"] == 100.0 for g in t["nhom"])
    assert t["gan_day"][0]["t"] == 3
