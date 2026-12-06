# -*- coding: utf-8 -*-
"""
BÁO SỚM: coin BẮT ĐẦU chạy mạnh – đúng định nghĩa đã kiểm chứng (coin_nong/bat_dau_kiem_chung.json):

  nến 1h vừa đóng cửa cao (thấp) hơn giá 4 giờ trước từ 10% trở lên, coin chưa tăng ≥30% (chưa giảm ≥20%) trong 24h,
  volume 24h ≥ 20 triệu USDT, là lần ĐẦU TIÊN trong 24 giờ coin chạy ≥5%/4h (như nghiên cứu) – tức là một cú bật / sập
  đột ngột, không phải tăng dần.

Kiểm chứng 935 coin 2024-01 → 2026-11: lúc này khả năng chạy tiếp 10% và quay đầu 10% gần ngang nhau, vào lệnh theo
hay ngược hướng đều không có lãi ổn định sau phí → chỉ BÁO SỚM để theo dõi, không phải lệnh LONG/SHORT.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
H = 3_600_000
NGUONG = 0.10          # mức chạy trong 4 giờ để báo
NGUONG_CHUOI = 0.05    # mức tính "lần trước" (giống nghiên cứu)
VOL_MIN = 20e6
GIO_HIEN = 3           # hiện trên danh sách trong 3 giờ sau khi phát hiện


def load_kiem_chung():
    with open(os.path.join(HERE, "bat_dau_kiem_chung.json"), encoding="utf-8") as f:
        return json.load(f)


def su_kien(k, gia=None):
    """Lần BẮT ĐẦU CHẠY gần nhất (±10%/4h) nếu nến đó đóng trong GIO_HIEN giờ qua, hoặc None."""
    n = len(k)
    last = {1: None, -1: None}
    best = None
    for i in range(24, n):
        if k[i]["t"] - k[i - 24]["t"] != 24 * H or not k[i - 4]["c"] or not k[i - 24]["c"]:
            continue
        r4 = k[i]["c"] / k[i - 4]["c"] - 1
        d = 1 if r4 >= NGUONG_CHUOI else -1 if r4 <= -NGUONG_CHUOI else 0
        if not d:
            continue
        r24 = k[i]["c"] / k[i - 24]["c"] - 1
        if (d == 1 and r24 >= 0.30) or (d == -1 and r24 <= -0.20):
            continue
        if last[d] is not None and i - last[d] <= 24:
            continue
        last[d] = i
        v24 = sum(x["qv"] for x in k[i - 23:i + 1])
        if abs(r4) >= NGUONG and v24 >= VOL_MIN and n - 1 - i < GIO_HIEN:
            best = (i, d, r4, r24, v24)
    if best is None:
        return None
    i, d, r4, r24, v24 = best
    g = gia or k[-1]["c"]
    return {"huong": "tang" if d == 1 else "giam", "r4": r4, "r24": r24, "vol24": v24, "gio": n - 1 - i,
            "t": k[i]["t"] + H, "gia_luc_bao": k[i]["c"], "so_voi_luc_bao": g / k[i]["c"] - 1}
