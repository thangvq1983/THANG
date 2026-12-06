# -*- coding: utf-8 -*-
"""
Tổng hợp cho MỌI coin: chỉ số Binance từ nến 1h, phiếu từ 6 chỉ số phổ biến, và quyết định cuối LONG / SHORT / CHỜ.

Kiểm chứng (coin_nong/nghien_cuu_toan_thi_truong, 758 coin, 2024-01..2026-11, quyết định lúc 00:00 UTC, giữ 24h,
đã trừ phí + funding): KHÔNG quy tắc nào trong 22 quy tắc phổ biến, và cả cách gộp phiếu, có lãi ổn định ở cả hai
giai đoạn. Vì vậy phiếu chỉ để THAM KHẢO; quyết định LONG / SHORT chỉ đến từ các tín hiệu đã kiểm chứng riêng
(tín hiệu SHORT coin nóng, tin hủy niêm yết spot, long hồi khi cả thị trường sập). Còn lại: CHỜ.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
VOL_MIN = 20e6
_KC = None
_DH = None


def load_kiem_chung():
    global _KC
    if _KC is None:
        try:
            with open(os.path.join(HERE, "tong_hop_kiem_chung.json"), encoding="utf-8") as f:
                _KC = json.load(f)
        except (OSError, ValueError):
            _KC = {}
    return _KC


def load_dau_hieu():
    global _DH
    if _DH is None:
        try:
            with open(os.path.join(HERE, "dau_hieu_kiem_chung.json"), encoding="utf-8") as f:
                _DH = json.load(f)
        except (OSError, ValueError):
            _DH = {}
    return _DH


def _ema_cuoi(v, n):
    k = 2 / (n + 1)
    e = v[0]
    for x in v[1:]:
        e = e + k * (x - e)
    return e


def chi_so(k):
    """Chỉ số từ nến 1h đã đóng (giống định nghĩa trong kiểm chứng). None nếu thiếu dữ liệu."""
    n = len(k)
    if n < 30:
        return None
    c = k[-1]["c"]
    r = lambda h: c / k[-1 - h]["c"] - 1 if n > h and k[-1 - h]["c"] else None
    qv24 = sum(x["qv"] for x in k[-24:])
    tb24 = sum(x.get("tb", 0) for x in k[-24:])
    out = {"r4": r(4), "r24": r(24), "r7": r(168),
           "xe20": c / _ema_cuoi([x["c"] for x in k], 480) - 1 if n >= 480 else None,
           "taker": tb24 / qv24 if qv24 > 0 else None,
           "vsurge": qv24 / (sum(x["qv"] for x in k[-192:-24]) / 7 + 1) if n >= 192 else None,
           "pos30": None, "atrp": None}
    if n >= 720:
        hi, lo = max(x["h"] for x in k[-720:]), min(x["l"] for x in k[-720:])
        out["pos30"] = (c - lo) / (hi - lo) if hi > lo else 0.5
    tr = [max(b["h"] - b["l"], abs(b["h"] - a["c"]), abs(b["l"] - a["c"])) for a, b in zip(k[-25:-1], k[-24:])]
    out["atrp"] = sum(tr) / len(tr) / c if tr and c else None
    return out


def phan_vi(gia_tri, mau):
    """Tỷ lệ phần tử của mẫu (đã sắp xếp) nhỏ hơn gia_tri – dùng để xếp hạng so với cả thị trường."""
    if gia_tri is None or not mau:
        return None
    lo, hi = 0, len(mau)
    while lo < hi:
        m = (lo + hi) // 2
        if mau[m] < gia_tri:
            lo = m + 1
        else:
            hi = m
    return lo / len(mau)


def mau_xep_hang(rows):
    """Mẫu đã sắp xếp của r7 / funding / taker trong các coin đủ thanh khoản (≥ 20 triệu USDT/24h)."""
    ok = [r for r in rows if (r.get("vol24") or 0) >= VOL_MIN]
    return {key: sorted(r[key] for r in ok if r.get(key) is not None) for key in ("r7", "funding", "taker", "r24", "vsurge")}


def hang(gia_tri, mau):
    """Hạng phần trăm giống pandas rank(pct=True) (hạng trung bình khi bằng nhau) – đúng cách xếp hạng trong kiểm chứng."""
    if gia_tri is None or not mau:
        return None
    lo, hi = 0, len(mau)
    while lo < hi:
        m = (lo + hi) // 2
        if mau[m] < gia_tri:
            lo = m + 1
        else:
            hi = m
    a, hi = lo, len(mau)
    while lo < hi:
        m = (lo + hi) // 2
        if mau[m] <= gia_tri:
            lo = m + 1
        else:
            hi = m
    b = lo
    if b == a:                      # giá trị không có trong mẫu (coin < 20 triệu USDT) – xếp như phần tử thêm vào
        return (a + 1) / (len(mau) + 1)
    return (a + (b - a + 1) / 2) / len(mau)


DH_TEN = {"tang24": "Tăng mạnh nhất 24h", "vol": "Volume đột biến", "fund": "Funding âm nhất"}


def dau_hieu(r, mau):
    """3 dấu hiệu báo trước giá GIẢM trong 4h (đã kiểm chứng ở cả hai giai đoạn). Chỉ cho coin volume 24h ≥ 20 triệu USDT."""
    if (r.get("vol24") or 0) < VOL_MIN or not mau:
        return None
    ha, hv, hf = hang(r.get("r24"), mau.get("r24")), hang(r.get("vsurge"), mau.get("vsurge")), hang(r.get("funding"), mau.get("funding"))
    ds = [{"ma": "tang24", "ten": DH_TEN["tang24"], "gia_tri": _p(r.get("r24")), "hang": ha, "dat": ha is not None and ha >= 0.9,
           "dk": "thay đổi 24h thuộc 10% coin tăng mạnh nhất"},
          {"ma": "vol", "ten": DH_TEN["vol"], "gia_tri": "–" if r.get("vsurge") is None else f"x{r['vsurge']:.1f} so với TB 7 ngày",
           "hang": hv, "dat": hv is not None and hv >= 0.9, "dk": "volume 24h so với trung bình 7 ngày thuộc 10% cao nhất"},
          {"ma": "fund", "ten": DH_TEN["fund"], "gia_tri": f"{(r.get('funding') or 0) * 100:.4f}%", "hang": hf,
           "dat": hf is not None and hf <= 0.1, "dk": "funding thuộc 10% thấp nhất (đám đông short nặng nhất)"}]
    so = sum(1 for x in ds if x["dat"])
    return {"so": so, "ma": [x["ma"] for x in ds if x["dat"]], "ds": ds}


def thong_ke_dau_hieu(so):
    """Số liệu kiểm chứng ứng với số dấu hiệu (2 hoặc 3)."""
    for m in load_dau_hieu().get("muc") or []:
        if m.get("ma") == str(so):
            return m
    return None


def _p(x, d=1):
    return "–" if x is None else f"{x * 100:+.{d}f}%"


def phieu(r, mau, thi_truong):
    """6 phiếu giống hệt cách gộp đã kiểm chứng: +1 nghiêng LONG, −1 nghiêng SHORT, 0 trung lập."""
    ct = []

    def them(ten, gia_tri, huong, y):
        ct.append({"ten": ten, "gia_tri": gia_tri, "huong": huong, "y": y})

    xe, r7 = r.get("xe20"), r.get("r7")
    h = 1 if xe is not None and r7 is not None and xe > 0 and r7 > 0 else -1 if xe is not None and r7 is not None and xe < 0 and r7 < 0 else 0
    them("Xu hướng coin", f"giá {_p(xe)} so với EMA 20 ngày · 7 ngày {_p(r7)}", h,
         "trên EMA và tăng 7 ngày → LONG; dưới EMA và giảm 7 ngày → SHORT")
    pv = phan_vi(r7, mau.get("r7"))
    them("Đà 7 ngày so với thị trường", "–" if pv is None else f"mạnh hơn {pv * 100:.0f}% số coin",
         0 if pv is None else 1 if pv >= 0.8 else -1 if pv <= 0.2 else 0, "top 20% → LONG; đáy 20% → SHORT")
    pf = phan_vi(r.get("funding"), mau.get("funding"))
    them("Funding (ngược đám đông)", f"{(r.get('funding') or 0) * 100:.4f}%",
         0 if pf is None else 1 if pf <= 0.2 else -1 if pf >= 0.8 else 0,
         "funding thấp nhất 20% (đám đông short) → LONG; cao nhất 20% → SHORT")
    pt = phan_vi(r.get("taker"), mau.get("taker"))
    them("Mua/bán chủ động 24h", "–" if r.get("taker") is None else f"mua {r['taker'] * 100:.1f}% khối lượng",
         0 if pt is None else 1 if pt >= 0.8 else -1 if pt <= 0.2 else 0, "mua chủ động top 20% → LONG; đáy 20% → SHORT")
    tt = thi_truong or {}
    br, bx = tt.get("ty_le_tren_ema20d"), ((tt.get("btc") or {}).get("xe20"))
    them("Thị trường chung", "–" if br is None else f"{br * 100:.0f}% coin trên EMA 20 ngày · BTC {_p(bx)} so với EMA",
         0 if br is None or bx is None else 1 if br > 0.6 and bx > 0 else -1 if br < 0.4 and bx < 0 else 0,
         ">60% coin trên EMA và BTC trên EMA → LONG; <40% và BTC dưới EMA → SHORT")
    b7 = (tt.get("btc") or {}).get("r7")
    them("BTC 7 ngày", _p(b7), 0 if b7 is None else 1 if b7 > 0 else -1, "BTC tăng 7 ngày → LONG; giảm → SHORT")
    d = sum(x["huong"] for x in ct)
    return {"diem": d, "chi_tiet": ct,
            "nghieng": "LONG" if d >= 2 else "SHORT" if d <= -2 else "TRUNG LẬP"}


def quyet_dinh(kl, ph=None):
    """
    Quyết định cuối. kl: kết luận của coin (ket_luan / nhan_ngan) – chỉ chứa LONG/SHORT khi có tín hiệu đã kiểm chứng.
    ph: phiếu tổng hợp (chỉ tham khảo).
    """
    kl = kl or {}
    kc = (load_kiem_chung().get("phieu") or {}).get("tom_tat") or "gộp phiếu không có lãi ổn định qua kiểm chứng"
    if kl.get("huong") in ("LONG", "SHORT"):
        return {"lenh": kl["huong"], "nhan": kl.get("nhan"), "nguon": "Tín hiệu đã kiểm chứng riêng",
                "ly_do": "Có tín hiệu đã kiểm chứng – xem thẻ Kết luận để biết điểm vào, cắt lỗ, chốt lời."}
    if kl.get("muc") == "cam":
        return {"lenh": "KHÔNG VÀO", "nhan": kl.get("nhan"), "nguon": "Luật né đã kiểm chứng",
                "ly_do": "Coin này nằm trong nhóm dễ thua lỗ – không mở lệnh."}
    y = "Chưa có tín hiệu đã kiểm chứng – chưa vào lệnh."
    if ph and ph.get("nghieng") != "TRUNG LẬP":
        y += f" Phiếu tổng hợp {ph['diem']:+d} nghiêng {ph['nghieng']}, nhưng chỉ để tham khảo: {kc}."
    return {"lenh": "CHỜ", "nhan": kl.get("nhan") or "CHỜ – chưa có tín hiệu", "nguon": "Không có tín hiệu", "ly_do": y}
