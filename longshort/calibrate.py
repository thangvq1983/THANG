# -*- coding: utf-8 -*-
"""
Hiệu chuẩn xác suất (lớp 5 của tài liệu): điểm số tự nó không phải xác suất. Hệ thống tra tín hiệu mới trong kho
tín hiệu quá khứ CÙNG LOẠI (cùng hướng, cùng hạng, cùng chế độ thị trường, cùng kiểu thiết lập) và hiển thị:
số tín hiệu, tỷ lệ thắng, lời/lỗ trung bình theo R, khoảng tin cậy 95% của kỳ vọng.
  - Nhóm chỉ được hạng A khi có >= 50 tín hiệu quá khứ và cận dưới khoảng tin cậy vẫn dương sau phí.
  - Nhóm chưa đủ mẫu hiển thị "chưa đủ dữ liệu", tối đa hạng B.
Kho tín hiệu: kết quả backtest (longshort/hieu_chuan.json) + kết quả chạy thử trên giấy (cơ sở dữ liệu).
Dùng: python -m longshort.calibrate ls_bt.jsonl [--tong-toi-thieu 60]   -> ghi longshort/hieu_chuan.json
"""
import argparse
import json
import math
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "hieu_chuan.json")


def summarize(rs):
    rs = [r for r in rs if r is not None]
    n = len(rs)
    if not n:
        return None
    m = st.mean(rs)
    sd = st.pstdev(rs) if n > 1 else 0.0
    half = 1.96 * sd / math.sqrt(n) if n > 1 else None
    return {"n": n, "thang": sum(1 for x in rs if x > 0) / n * 100, "R_tb": m,
            "lo": (m - half) if half is not None else None, "hi": (m + half) if half is not None else None}


def key(d, g, reg, kind):
    return f"{'LONG' if d > 0 else 'SHORT'}|{g}|{reg}|{kind}"


class Calib:
    def __init__(self, table=None):
        self.t = table or {}

    @classmethod
    def load(cls, path=PATH):
        try:
            with open(path, encoding="utf-8") as f:
                return cls(json.load(f))
        except (OSError, ValueError):
            return cls({})

    def lookup(self, d, g, reg, kind):
        """Thống kê đúng nhóm (cùng hướng, hạng, chế độ, kiểu). None nếu chưa có."""
        return (self.t.get("nhom") or {}).get(key(d, g, reg, kind))

    def broad(self, d, g):
        """Thống kê rộng hơn (cùng hướng + hạng) – chỉ để tham khảo khi nhóm hẹp chưa đủ mẫu."""
        return (self.t.get("rong") or {}).get(f"{'LONG' if d > 0 else 'SHORT'}|{g}")

    def meta(self):
        return self.t.get("meta") or {}


def build(rows, min_total=None):
    sig = [r for r in rows if r.get("loai") == "tin_hieu" and r.get("R") is not None and not r.get("bo_qua")]
    if min_total:
        sig = [r for r in sig if abs(r.get("tong") or 0) >= min_total]
    groups, broad = {}, {}
    for r in sig:
        groups.setdefault(key(r["huong"], r["hang"], r["che_do"], r["kieu"]), []).append(r["R"])
        broad.setdefault(f"{'LONG' if r['huong'] > 0 else 'SHORT'}|{r['hang']}", []).append(r["R"])
    ts = [r["t"] for r in sig]
    return {"nhom": {k: summarize(v) for k, v in groups.items()}, "rong": {k: summarize(v) for k, v in broad.items()},
            "tat_ca": summarize([r["R"] for r in sig]),
            "meta": {"so_tin_hieu": len(sig), "tu": min(ts) if ts else None, "den": max(ts) if ts else None,
                     "tong_toi_thieu": min_total}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tep")
    ap.add_argument("--tong-toi-thieu", type=float, default=None)
    ap.add_argument("--ra", default=PATH)
    a = ap.parse_args()
    rows = [json.loads(x) for x in open(a.tep, encoding="utf-8")]
    t = build(rows, a.tong_toi_thieu)
    with open(a.ra, "w", encoding="utf-8") as f:
        json.dump(t, f, ensure_ascii=False, indent=1)
    print(f"Đã ghi {a.ra}: {t['meta']['so_tin_hieu']} tín hiệu, {len(t['nhom'])} nhóm")


if __name__ == "__main__":
    main()
