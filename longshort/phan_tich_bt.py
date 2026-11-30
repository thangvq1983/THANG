# -*- coding: utf-8 -*-
"""
Phân tích kết quả backtest bộ quyết định Long/Short (file .jsonl của longshort/backtest.py).
  - Phễu: bao nhiêu lần vượt ngưỡng bị phủ quyết (và vì sao), bao nhiêu thiết lập, kích hoạt / hết hạn / bị huỷ.
  - Hiệu quả tín hiệu theo ngưỡng tổng điểm, theo hạng, theo hướng, theo kiểu thiết lập, theo chế độ thị trường.
  - Chia đôi thời gian (walk-forward): TRONG MẪU (chọn ngưỡng) và NGOÀI MẪU (kiểm tra lại).
Dùng: python -m longshort.phan_tich_bt ls_bt.jsonl [mốc_chia_ms]
"""
import collections
import json
import sys

from longshort.calibrate import summarize

SPLIT = 1785542400000   # 2026-08-01 UTC


def fmt(s):
    if not s:
        return "(không có mẫu)"
    ci = f" · KTC95 [{s['lo']:+.2f}; {s['hi']:+.2f}]" if s.get("lo") is not None else ""
    return f"n={s['n']:4d} · thắng {s['thang']:3.0f}% · TB {s['R_tb']:+.3f}R · tổng {s['R_tb'] * s['n']:+7.1f}R{ci}"


def main(path, split=SPLIT):
    rows = [json.loads(x) for x in open(path, encoding="utf-8")]
    c = collections.Counter(r["loai"] for r in rows)
    print("PHỄU (cả kỳ):", dict(c))
    veto = collections.Counter()
    for r in rows:
        if r["loai"] == "phu_quyet":
            for v in r.get("ly_do", [])[:1]:
                veto[v.split("(")[0].split(":")[0].strip()[:60]] += 1
    print("\nLý do phủ quyết hay gặp nhất (lần vượt ngưỡng bị chặn, tính theo giờ):")
    for k, v in veto.most_common(12):
        print(f"  {v:6d}  {k}")
    sig = [r for r in rows if r["loai"] == "tin_hieu" and r.get("R") is not None and not r.get("bo_qua")]
    print(f"\nTín hiệu có kết quả: {len(sig)}")

    def show(title, sel):
        a = [r["R"] for r in sel if r["t"] < split]
        b = [r["R"] for r in sel if r["t"] >= split]
        print(f"  {title}\n     cả kỳ      {fmt(summarize([r['R'] for r in sel]))}\n     trong mẫu  {fmt(summarize(a))}"
              f"\n     ngoài mẫu  {fmt(summarize(b))}")
    show("TẤT CẢ tín hiệu (ngưỡng thử 25)", sig)
    print("\nTheo ngưỡng |tổng điểm| lúc tạo thiết lập:")
    for th in (25, 30, 35, 40, 50, 60):
        show(f"|tổng| >= {th}", [r for r in sig if abs(r["tong"]) >= th])
    print("\nTheo hướng:")
    for d, n in ((1, "LONG"), (-1, "SHORT")):
        show(n, [r for r in sig if r["huong"] == d])
    print("\nTheo hạng (thô, trước hiệu chuẩn):")
    for g in "ABC":
        show(f"Hạng {g}", [r for r in sig if r.get("hang") == g])
    print("\nTheo kiểu thiết lập:")
    for k, _ in collections.Counter(r["kieu"] for r in sig).most_common():
        show(k, [r for r in sig if r["kieu"] == k])
    print("\nTheo chế độ thị trường:")
    for k, _ in collections.Counter(r["che_do"] for r in sig).most_common():
        show(k, [r for r in sig if r["che_do"] == k])
    print("\nKết quả thoát lệnh:", dict(collections.Counter(r["ket_qua"] for r in sig)))
    hold = [r["gio_giu"] for r in sig]
    if hold:
        print(f"Giữ lệnh trung bình {sum(hold) / len(hold):.1f} giờ; chờ kích hoạt TB "
              f"{sum(r['cho_gio'] for r in sig) / len(sig):.1f} giờ")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else SPLIT)
