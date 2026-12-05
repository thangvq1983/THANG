# -*- coding: utf-8 -*-
"""
Điểm "SẮP BIẾN ĐỘNG MẠNH" (sắp tăng nóng) cho một coin từ 721+ nến 1h đã đóng – Python thuần, không cần numpy.

Mô hình hồi quy logistic, học trên 6 triệu thời điểm (mọi coin USDT, mỗi 2 giờ, 2024-01..2025-06) với nhãn
"giá đóng cao nhất trong 24h tới ≥ +30%"; hiệu chuẩn trên 2025-07..2026-11 cho coin có 24h qua từ −10% đến +30% (coin_nong/mo_hinh_sap_nong.json).
Kết quả kiểm chứng: xếp hạng tốt (AUC ~0,85 ngoài mẫu) nhưng coin điểm cao cũng hay GIẢM MẠNH – mô hình báo trước
BIẾN ĐỘNG, không báo HƯỚNG. Long/short theo điểm này đều lỗ sau phí -> chỉ dùng làm danh sách theo dõi.
"""
import bisect
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CAN = 721                      # số nến 1h đã đóng cần có (30 ngày + 1)


def trong_pham_vi(tang24, M):
    """Chỉ chấm coin đi ngang/tăng nhẹ: coin vừa sập mạnh cũng có điểm biến động cao nhưng không phải 'sắp tăng nóng'."""
    L = M.get("loc") or {"tang24_tu": -0.10, "tang24_duoi": 0.30}
    return L["tang24_tu"] <= tang24 < L["tang24_duoi"]


def load_model():
    with open(os.path.join(HERE, "mo_hinh_sap_nong.json"), encoding="utf-8") as f:
        return json.load(f)


def _clip(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def features(k, btc24=0.0):
    """k: list nến 1h ĐÃ ĐÓNG {o,h,l,c,qv,tb}; dùng nến cuối làm thời điểm i. Trả 13 đặc trưng thô (giống nghiên cứu)."""
    n = len(k)
    if n < CAN:
        return None
    i = n - 1
    c = k[i]["c"]
    qv = [x["qv"] for x in k]
    s = lambda a, b: sum(qv[a:b + 1])                     # tổng qv từ a đến b (gồm b)
    v4, v24, v7 = s(i - 3, i), s(i - 23, i), s(i - 167, i)
    v7_4 = s(i - 171, i - 4)
    tb4 = sum(x["tb"] for x in k[i - 3:i + 1])
    tb24 = sum(x["tb"] for x in k[i - 23:i + 1])
    hi72 = max(x["h"] for x in k[i - 71:i + 1])
    lo72 = min(x["l"] for x in k[i - 71:i + 1])
    hi30 = max(x["h"] for x in k[i - 719:i + 1])
    lo30 = min(x["l"] for x in k[i - 719:i + 1])

    def tr(j):
        pc = k[j - 1]["c"]
        return max(k[j]["h"] - k[j]["l"], abs(k[j]["h"] - pc), abs(k[j]["l"] - pc))
    atr24 = sum(tr(j) for j in range(i - 23, i + 1)) / 24
    atr168 = sum(tr(j) for j in range(i - 167, i + 1)) / 168
    return [c / k[i - 24]["c"] - 1, c / k[i - 4]["c"] - 1, c / k[i - 168]["c"] - 1,
            v4 / (v7_4 / 42 + 1e-9), v24 / (v7 / 7 + 1e-9), tb4 / (v4 + 1e-9), tb24 / (v24 + 1e-9),
            (hi72 - lo72) / c, c / hi30 - 1, c / lo30 - 1, atr24 / (atr168 + 1e-12), math.log10(v24 + 1), btc24]


def score(f, M):
    g = list(f)
    for j in (3, 4, 10):
        g[j] = math.log(_clip(g[j], 1e-3, 1e3))
    g[9] = math.log1p(_clip(g[9], -0.99, 50))
    g[7] = math.log(_clip(g[7], 1e-3, 10))
    for j in (0, 1, 2, 12):
        g[j] = _clip(g[j], -0.9, 3)
    z = [(g[j] - M["mu"][j]) / M["sd"][j] for j in range(13)]
    z += [z[j] ** 2 for j in (0, 1, 2, 7, 10)]
    w = M["w"]
    return w[0] + sum(a * b for a, b in zip(w[1:], z))


def calib(sc, M):
    """Xác suất lịch sử (giai đoạn 2025-07..2026-11) của nhóm điểm: tăng ≥30% / giảm ≥20% trong 24h tới…"""
    bins = M["bins"]
    edges = [b["tu"] for b in bins]
    i = max(0, min(len(bins) - 1, bisect.bisect_right(edges, sc) - 1))
    b = bins[i]
    o = b["ngoai_mau"]
    return {"phan_vi": b["phan_vi"], "tang30": o["tang30"], "giam20": o["giam20"], "tang10": o["tang10"], "giam10": o["giam10"],
            "r24_tv": o["r24_tv"], "r24_tb": o["r24_tb"], "n": o["n"], "trong_mau_tang30": b["trong_mau"]["tang30"],
            "trong_mau_giam20": b["trong_mau"]["giam20"], "goc_tang30": M["goc"]["ngoai_mau"]["ty_le_goc_tang30"],
            "goc_giam20": M["goc"]["ngoai_mau"]["ty_le_goc_giam20"]}
