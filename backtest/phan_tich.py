# -*- coding: utf-8 -*-
"""
Phân tích kết quả backtest (file .jsonl của backtest/chay.py):
  - hiệu quả của quy tắc "tín hiệu đã xác nhận" hiện tại, theo chiều LONG / SHORT;
  - mỗi lớp phân tích có dự báo đúng hướng không (chia nhóm theo giá trị -> lợi nhuận TB sau 4/12/24h, R của kế hoạch);
  - thử nhiều bộ quy tắc khác nhau (ngưỡng điểm, hướng, dòng tiền, khung 4h, xác nhận nến 1h, vùng vào...).
Mỗi coin + chiều chỉ tính 1 tín hiệu trong mỗi 4 giờ (như phần mềm chống báo trùng).
Dùng: python backtest/phan_tich.py ket_qua.jsonl
"""
import json
import statistics as st
import sys

H = 3600_000


def load(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for ln in f:
            r = json.loads(ln)
            if "error" in r or not r.get("o"):
                continue
            rows.append(r)
    rows.sort(key=lambda r: r["t"])
    return rows


def dedupe(rows, hours=4):
    last, out = {}, []
    for r in rows:
        k = (r["s"], r["side"])
        if k in last and r["t"] - last[k] < hours * H:
            continue
        last[k] = r["t"]
        out.append(r)
    return out


def stats(rows):
    if not rows:
        return None
    rs = [r["o"].get("plan_r") for r in rows if r["o"].get("plan_filled") and r["o"].get("plan_r") is not None]
    r12 = [r["o"]["ret_12h"] for r in rows if r["o"].get("ret_12h") is not None]
    r24 = [r["o"]["ret_24h"] for r in rows if r["o"].get("ret_24h") is not None]
    r4 = [r["o"]["ret_4h"] for r in rows if r["o"].get("ret_4h") is not None]
    return {"n": len(rows), "khop": len(rs),
            "thang_kh": (sum(1 for x in rs if x > 0) / len(rs) * 100) if rs else None,
            "R_tb": st.mean(rs) if rs else None, "R_tong": sum(rs) if rs else 0.0,
            "ret4": st.mean(r4) if r4 else None, "ret12": st.mean(r12) if r12 else None,
            "ret24": st.mean(r24) if r24 else None,
            "dung12": (sum(1 for x in r12 if x > 0) / len(r12) * 100) if r12 else None}


def fmt(s):
    if not s:
        return "  (không có mẫu)"

    def f(v, d=2, suf=""):
        return "–" if v is None else f"{v:+.{d}f}{suf}"

    def p(v):
        return "–" if v is None else f"{v:.0f}%"
    return (f"n={s['n']:5d} | khớp KH {s['khop']:5d} | thắng {p(s['thang_kh']):>4s} | R TB {f(s['R_tb'])} | "
            f"R tổng {s['R_tong']:+7.1f} | giá sau 4h {f(s['ret4'], 2, '%')} 12h {f(s['ret12'], 2, '%')} "
            f"24h {f(s['ret24'], 2, '%')} | đúng hướng 12h {p(s['dung12'])}")


def bins(rows, key, edges, title):
    print(f"\n  {title}")
    for lo, hi in zip(edges[:-1], edges[1:]):
        sub = [r for r in rows if key(r) is not None and lo <= key(r) < hi]
        print(f"    [{lo:>6} ; {hi:<6}) {fmt(stats(sub))}")


def main(path):
    rows = load(path)
    print(f"Bản ghi hợp lệ: {len(rows)}")
    for side in ("SHORT", "LONG"):
        R = [r for r in rows if r["side"] == side]
        Rd = dedupe(R)
        print("\n" + "=" * 110 + f"\n{side}: {len(R)} lượt coin-giờ trong danh sách, {len(Rd)} sau chống trùng 4h")
        print("  Tất cả ứng viên (không lọc):        ", fmt(stats(Rd)))
        print("  Đã xác nhận (quy tắc hiện tại):     ", fmt(stats(dedupe([r for r in R if r["ok"]]))))
        for lb in sorted({r["ket_luan"] for r in R if r.get("ket_luan")}):
            print(f"  Nhãn {lb:22s}", fmt(stats(dedupe([r for r in R if r["ket_luan"] == lb]))))
        bins(Rd, lambda r: r["score"], [0, 40, 50, 55, 60, 65, 70, 80, 101], "Theo ĐIỂM TỔNG HỢP")
        bins(Rd, lambda r: r.get("score_goc"), [0, 30, 45, 60, 75, 101], "Theo ĐIỂM BỘ QUÉT (điểm gốc)")
        bins(Rd, lambda r: r["c"]["huong"], [-100, -40, -15, 0, 15, 40, 101], "Theo HƯỚNG KỸ THUẬT (dấu + = cùng chiều lệnh)")
        bins(Rd, lambda r: r["c"]["mtf"], [-100, -30, -10, 0, 10, 30, 101], "Theo ĐỒNG THUẬN ĐA KHUNG (cùng chiều +)")
        bins(Rd, lambda r: r["c"]["tf4"], [-1.01, -0.3, 0, 0.3, 1.01], "Theo KHUNG 4H (cùng chiều +)")
        bins(Rd, lambda r: r["c"]["flow"], [-100, -40, -15, 15, 40, 101], "Theo DÒNG TIỀN (CVD + top trader, cùng chiều +)")
        for k in ("zone", "c1h", "rr", "btc", "label", "noflag"):
            print(f"  Điều kiện {k:6s} = đúng: ", fmt(stats([r for r in Rd if r["c"][k]])))
            print(f"  Điều kiện {k:6s} = sai : ", fmt(stats([r for r in Rd if not r["c"][k]])))
    return rows


if __name__ == "__main__":
    main(sys.argv[1])


# ---------------------------------------------------------------- tìm bộ quy tắc (có kiểm tra ngoài mẫu)
def rule_ok(r, q):
    c = r["c"]
    return (r["score"] >= q["diem"] and c["huong"] >= q["huong"] and (not q["tf4"] or c["tf4"] >= 0)
            and (q["flow"] is None or (c["flow"] is not None and c["flow"] >= q["flow"]))
            and (not q["zone"] or c["zone"]) and (not q["c1h"] or c["c1h"]) and (not q["rr"] or c["rr"])
            and (not q["label"] or c["label"]) and c["noflag"] and (not q["btc"] or c["btc"]))


def grid():
    import itertools
    for diem, huong, tf4, flow, zone, c1h, rr, label, btc in itertools.product(
            (50, 55, 60, 65, 70), (-100, 0, 15, 30), (False, True), (None, -15, 0, 15), (False, True), (False, True),
            (False, True), (False, True), (True,)):
        yield dict(diem=diem, huong=huong, tf4=tf4, flow=flow, zone=zone, c1h=c1h, rr=rr, label=label, btc=btc)


def search(rows, split_t, min_n=25):
    out = {}
    for side in ("SHORT", "LONG"):
        R = [r for r in rows if r["side"] == side]
        train = [r for r in R if r["t"] < split_t]
        test = [r for r in R if r["t"] >= split_t]
        res = []
        for q in grid():
            a = stats(dedupe([r for r in train if rule_ok(r, q)]))
            if not a or a["khop"] < min_n or a["R_tb"] is None:
                continue
            res.append((a["R_tb"], q, a))
        res.sort(key=lambda x: -x[0])
        print("\n" + "=" * 110 + f"\n{side}: 10 bộ quy tắc tốt nhất trên GIAI ĐOẠN ĐẦU (≥{min_n} lệnh khớp) và kết quả NGOÀI MẪU")
        best = []
        for _, q, a in res[:10]:
            b = stats(dedupe([r for r in test if rule_ok(r, q)]))
            print(f"  {q}\n     trong mẫu : {fmt(a)}\n     ngoài mẫu : {fmt(b)}")
            best.append((q, a, b))
        out[side] = best
    return out


def summarize_current(rows, split_t):
    for side in ("SHORT", "LONG"):
        R = [r for r in rows if r["side"] == side]
        for name, sub in (("giai đoạn đầu", [r for r in R if r["t"] < split_t]), ("giai đoạn sau", [r for r in R if r["t"] >= split_t])):
            print(f"  {side} quy tắc hiện tại – {name}: {fmt(stats(dedupe([r for r in sub if r['ok']])))}")


if __name__ == "__main__" and len(sys.argv) > 2:
    rows_ = load(sys.argv[1])
    split = int(sys.argv[2])
    summarize_current(rows_, split)
    search(rows_, split)
