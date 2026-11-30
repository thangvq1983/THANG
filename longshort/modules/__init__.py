# -*- coding: utf-8 -*-
"""Năm module phân tích độc lập. Mỗi module là hàm thuần: nhận dữ liệu đã chuẩn bị, trả về
{"diem": -100..+100, "ly_do": [...], "chi_tiet": {...}, "du_lieu_du": bool}. Không gọi mạng, không đọc cơ sở dữ liệu."""


def clamp(x, lo=-100, hi=100):
    return max(lo, min(hi, x))


def result(diem, ly_do, chi_tiet=None, du=True):
    return {"diem": int(round(clamp(diem))), "ly_do": ly_do, "chi_tiet": chi_tiet or {}, "du_lieu_du": du}
