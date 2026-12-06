# -*- coding: utf-8 -*-
"""
LỰC MUA BÁN của một coin từ dữ liệu phái sinh công khai của Binance (không cần API key):
- OI (open interest – tổng hợp đồng đang mở) và thay đổi 4h / 24h, OI so với khối lượng 24h;
- tỷ lệ mua/bán CHỦ ĐỘNG (taker buy/sell) 1h và 4h;
- tỷ lệ long/short của top trader (theo vị thế) và của toàn bộ tài khoản, kèm thay đổi 24h.

Kiểm chứng trên 4.321 lần tăng nóng 2024–2026 (coin_nong/oi_kiem_chung.json, mã trong coin_nong/nghien_cuu_oi/):
- OI tăng mạnh trong lúc nóng, và đám đông tài khoản nghiêng long, đi cùng tỷ lệ giá thấp hơn sau 72h cao hơn một chút
  (khoảng 60–65% lên 71–73%).
- NHƯNG short theo các chỉ số này vẫn không có lãi ổn định sau phí: các nhóm từ −0,25R đến +0,06R/lệnh.
-> Đây là thông tin để hiểu lực mua bán, không phải tín hiệu vào lệnh.
"""
import json
import os
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
M5 = 300_000
H = 3_600_000
TF_OI = {"5m": "5m", "15m": "15m", "1h": "1h", "4h": "4h", "1d": "1d"}


def load_kiem_chung():
    with open(os.path.join(HERE, "oi_kiem_chung.json"), encoding="utf-8") as f:
        return json.load(f)


def _f(x, k):
    try:
        return float(x.get(k))
    except (TypeError, ValueError):
        return None


def _at(rows, ts, key):
    """Giá trị mới nhất có thời điểm ≤ ts (lệch tối đa 20 phút) – giống cách tính khi kiểm chứng."""
    best = None
    for r in rows:
        t = int(r.get("timestamp") or 0)
        if t <= ts and (best is None or t > best[0]):
            best = (t, _f(r, key))
    if best is None or ts - best[0] > 20 * 60_000:
        return None
    return best[1]


def _tb(rows, t0, t1, key):
    v = [_f(r, key) for r in rows if t0 < int(r.get("timestamp") or 0) <= t1]
    v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else None


def _ti_le(a, b):
    return a / b - 1 if a is not None and b else None


def tinh(oi, glob, top, taker, vol24=None):
    """oi/glob/top/taker: danh sách bản ghi 5 phút của Binance. Trả các chỉ số (None nếu thiếu dữ liệu)."""
    if not oi:
        return None
    T = max(int(r.get("timestamp") or 0) for r in oi)
    now_oi = _at(oi, T, "sumOpenInterest")
    oiv = _at(oi, T, "sumOpenInterestValue")
    g_now = _at(glob, T, "longShortRatio") if glob else None
    g24 = _at(glob, T - 24 * H, "longShortRatio") if glob else None
    t_now = _at(top, T, "longShortRatio") if top else None
    t24 = _at(top, T - 24 * H, "longShortRatio") if top else None
    return {"t": T, "oi": now_oi, "oi_usdt": oiv,
            "oi4": _ti_le(now_oi, _at(oi, T - 4 * H, "sumOpenInterest")),
            "oi24": _ti_le(now_oi, _at(oi, T - 24 * H, "sumOpenInterest")),
            "oiv_vol": (oiv / vol24) if oiv and vol24 else None,
            "taker1": _tb(taker, T - H, T, "buySellRatio") if taker else None,
            "taker4": _tb(taker, T - 4 * H, T, "buySellRatio") if taker else None,
            "top": t_now, "top_d24": (t_now - t24) if t_now is not None and t24 is not None else None,
            "glob": g_now, "glob_d24": (g_now - g24) if g_now is not None and g24 is not None else None,
            "glob_long_pct": _at(glob, T, "longAccount") if glob else None}


def xep_nhom(ct, K):
    """So từng chỉ số với 4.321 lần tăng nóng: trả nhóm (1–5) và thống kê 72h sau của nhóm đó."""
    out = {}
    for k, spec in K["chi_so"].items():
        v = (ct or {}).get(k)
        if v is None:
            continue
        for i, g in enumerate(spec["nhom"]):
            if (g["tu"] is None or v >= g["tu"]) and (g["den"] is None or v < g["den"]):
                out[k] = {"ten": spec["ten"], "nhom": i + 1, "tat_ca": g["tat_ca"], "trong_mau": g["trong_mau"],
                          "ngoai_mau": g["ngoai_mau"]}
                break
    return out


def nhan_dinh(ct):
    """Diễn giải mô tả (không phải tín hiệu) của lực mua bán hiện tại."""
    if not ct:
        return []
    out = []
    oi24, tk, g = ct.get("oi24"), ct.get("taker1"), ct.get("glob")
    if oi24 is not None:
        if oi24 >= 0.4:
            out.append(f"OI tăng mạnh {oi24 * 100:+.0f}%/24h: nhiều hợp đồng mới mở, đòn bẩy dồn vào – biến động hai chiều lớn.")
        elif oi24 <= -0.1:
            out.append(f"OI giảm {oi24 * 100:.0f}%/24h: vị thế đang đóng bớt (chốt lời / thanh lý).")
    if tk is not None:
        if tk >= 1.1:
            out.append(f"Mua chủ động lấn át 1h qua (mua/bán {tk:.2f}).")
        elif tk <= 0.9:
            out.append(f"Bán chủ động lấn át 1h qua (mua/bán {tk:.2f}).")
        else:
            out.append(f"Mua và bán chủ động cân bằng 1h qua ({tk:.2f}).")
    if g is not None:
        if g >= 2:
            out.append(f"Đám đông nghiêng mạnh về LONG ({g:.2f} tài khoản long cho mỗi tài khoản short).")
        elif g <= 0.8:
            out.append(f"Đám đông nghiêng về SHORT ({g:.2f}) – dễ bị ép short nếu giá tiếp tục tăng.")
    return out


class LucMuaBan:
    def __init__(self, cli, ttl=300):
        self.cli, self.ttl = cli, ttl
        self.cache = {}
        self.ccache = {}
        self.K = load_kiem_chung()
        self.lock = threading.Lock()

    def lay(self, s, vol24=None, now=None):
        now = now or time.time()
        hit = self.cache.get(s)
        if hit and now - hit[0] < self.ttl:
            ct = hit[1]
        else:
            oi = self.cli.oi_hist(s, "5m", 300)
            glob = self.cli.global_long_short(s, "5m", 300)
            top = self.cli.top_long_short_position(s, "5m", 300)
            taker = self.cli.taker_ratio(s, "5m", 48)
            ct = tinh(oi, glob, top, taker)
            with self.lock:
                if len(self.cache) > 300:
                    self.cache.clear()
                self.cache[s] = (now, ct)
        if ct is None:
            return None
        ct = dict(ct)
        if vol24 and ct.get("oi_usdt"):
            ct["oiv_vol"] = ct["oi_usdt"] / vol24
        return ct

    def lay_nhe(self, s, now=None):
        """Bản nhẹ cho MỌI coin (2 lần gọi): OI thay đổi 4h/24h + tỷ lệ tài khoản long/short. Không dùng bộ đệm."""
        oi = self.cli.oi_hist(s, "1h", 25)
        glob = self.cli.global_long_short(s, "1h", 2)
        if not oi:
            return None
        T = max(int(r.get("timestamp") or 0) for r in oi)
        now_oi = _at(oi, T, "sumOpenInterest")
        return {"t": T, "oi_usdt": _at(oi, T, "sumOpenInterestValue"),
                "oi4": _ti_le(now_oi, _at(oi, T - 4 * H, "sumOpenInterest")),
                "oi24": _ti_le(now_oi, _at(oi, T - 24 * H, "sumOpenInterest")),
                "glob": _at(glob, max(int(r.get("timestamp") or 0) for r in glob), "longShortRatio") if glob else None}

    def bieu_do(self, s, tf="1h", limit=500):
        """Chuỗi OI (USDT) cho biểu đồ – Binance chỉ giữ 30 ngày gần nhất."""
        p = TF_OI.get(tf, "1h")
        limit = max(30, min(500, int(limit)))
        key = (s, p, limit)
        hit = self.ccache.get(key)
        if hit and time.time() - hit[0] < 60:
            return hit[1]
        rows = self.cli.oi_hist(s, p, limit)
        data = [[int(r["timestamp"]), _f(r, "sumOpenInterestValue")] for r in rows if _f(r, "sumOpenInterestValue") is not None]
        data.sort()
        if len(self.ccache) > 100:
            self.ccache.clear()
        self.ccache[key] = (time.time(), data)
        return data
