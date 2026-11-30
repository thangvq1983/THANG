# -*- coding: utf-8 -*-
"""
Phân tích kết quả kiểm chứng 6 tiêu chí (file .jsonl của backtest/kiem_chung_6tc.py).
- Mỗi coin + hướng chỉ tính 1 tín hiệu trong 8 giờ (không đếm trùng khi tín hiệu kéo dài nhiều giờ).
- R = lời/lỗ theo bội số rủi ro (1R = khoảng cách vào lệnh -> SL), đã trừ phí + trượt giá.
- Chia đôi thời gian: TRONG MẪU (tìm quy tắc) và NGOÀI MẪU (kiểm tra lại) – chỉ tin quy tắc giữ được hiệu quả ngoài mẫu.
Dùng: python backtest/phan_tich_6tc.py 6tc.jsonl [mốc_chia_ms]
"""
import itertools
import json
import statistics as st
import sys

H = 3600_000
SPLIT = 1785542400000  # 2026-08-01 00:00 UTC


def load(path):
    rows = [json.loads(x) for x in open(path)]
    rows.sort(key=lambda r: r["t"])
    return rows


def dedupe(rows, hours=8):
    last, out = {}, []
    for r in rows:
        k = (r["s"], r["side"])
        if k in last and r["t"] - last[k] < hours * H:
            continue
        last[k] = r["t"]
        out.append(r)
    return out


def stats(rows, key="r_ql"):
    if not rows:
        return None
    rs = [r[key] for r in rows]
    return {"n": len(rs), "win": sum(1 for x in rs if x > 0) / len(rs) * 100, "avg": st.mean(rs), "sum": sum(rs),
            "ret24": st.mean([r["ret24"] for r in rows if r["ret24"] is not None] or [0]),
            "dung24": sum(1 for r in rows if (r["ret24"] or 0) > 0) / len(rows) * 100}


def fmt(s):
    if not s:
        return "(không có mẫu)"
    return (f"n={s['n']:5d} thắng {s['win']:4.0f}% R TB {s['avg']:+.3f} tổng {s['sum']:+8.1f} | "
            f"giá sau 24h {s['ret24']:+.2f}% đúng hướng {s['dung24']:.0f}%")


def show(title, rows):
    a, b = [r for r in rows if r["t"] < SPLIT], [r for r in rows if r["t"] >= SPLIT]
    print(f"  {title}")
    print(f"     cả kỳ      {fmt(stats(rows))}")
    print(f"     trong mẫu  {fmt(stats(a))}")
    print(f"     ngoài mẫu  {fmt(stats(b))}")


TCN = ["XH", "S/R", "OI", "FR", "BOS/PK", "RR"]


def rule(r, q):
    if r["diem"] < q["diem"]:
        return False
    for i in q["can"]:
        if not r["tc"][i]:
            return False
    if q["tp_muc"] and not r["tp_muc"]:
        return False
    if q["sl_max"] and r["sl_pct"] > q["sl_max"]:
        return False
    if q["vol"] and r["vol"] < q["vol"]:
        return False
    if q["btc"] and r["btc4"] is not None:
        if r["side"] == "SHORT" and r["btc4"] > 1:
            return False
        if r["side"] == "LONG" and r["btc4"] < -1:
            return False
    if q["rsi"]:
        if r["side"] == "LONG" and (r["rsi1h"] or 50) > 70:
            return False
        if r["side"] == "SHORT" and (r["rsi1h"] or 50) < 30:
            return False
    if q["nong"] and r["hot"] == "NGUY HIỂM - KHÔNG SHORT" and r["side"] == "SHORT":
        return False
    return True


def grid():
    for diem, can, tp_muc, sl_max, vol, btc, rsi in itertools.product(
            (3, 4, 5), ((), (0,), (5,), (0, 5), (1,), (0, 1)), (False, True), (0, 3, 6), (0, 5e6, 20e6),
            (False, True), (False, True)):
        yield {"diem": diem, "can": can, "tp_muc": tp_muc, "sl_max": sl_max, "vol": vol, "btc": btc, "rsi": rsi, "nong": True}


def qtxt(q):
    s = [f"≥{q['diem']} điểm"]
    if q["can"]:
        s.append("bắt buộc " + "+".join(TCN[i] for i in q["can"]))
    if q["tp_muc"]:
        s.append("TP là mức thật")
    if q["sl_max"]:
        s.append(f"SL ≤ {q['sl_max']}%")
    if q["vol"]:
        s.append(f"volume ≥ {q['vol'] / 1e6:.0f}M")
    if q["btc"]:
        s.append("không ngược BTC 4h (±1%)")
    if q["rsi"]:
        s.append("RSI 1h không quá mua/bán")
    return ", ".join(s)


def main(path):
    rows = dedupe(load(path))
    print(f"Tín hiệu (sau chống trùng 8h): {len(rows)} – chia mẫu tại 2026-08-01")
    for side in ("LONG", "SHORT"):
        R = [r for r in rows if r["side"] == side]
        print("\n" + "=" * 120 + f"\n{side}")
        for d in range(2, 7):
            show(f"đúng {d}/6 điểm", [r for r in R if r["diem"] == d])
        show("từ 4/6 điểm (quy tắc hiện tại)", [r for r in R if r["diem"] >= 4])
        show("từ 4/6, chỉ thoát ở TP1 (r_tp1)", [dict(r, r_ql=r["r_tp1"]) for r in R if r["diem"] >= 4])
        print("  -- từng tiêu chí (trong các tín hiệu từ 3 điểm): có / không")
        R3 = [r for r in R if r["diem"] >= 3]
        for i in range(6):
            show(f"{TCN[i]} = ĐẠT", [r for r in R3 if r["tc"][i]])
            show(f"{TCN[i]} = KHÔNG", [r for r in R3 if not r["tc"][i]])
    return rows


def search(rows, min_n=40):
    for side in ("LONG", "SHORT"):
        R = [r for r in rows if r["side"] == side]
        tr = [r for r in R if r["t"] < SPLIT]
        te = [r for r in R if r["t"] >= SPLIT]
        res = []
        for q in grid():
            a = stats([r for r in tr if rule(r, q)])
            if not a or a["n"] < min_n:
                continue
            res.append((a["avg"], q, a))
        res.sort(key=lambda x: -x[0])
        print("\n" + "=" * 120 + f"\n{side}: 12 quy tắc tốt nhất TRONG MẪU (≥{min_n} lệnh) và kết quả NGOÀI MẪU")
        for _, q, a in res[:12]:
            b = stats([r for r in te if rule(r, q)])
            print(f"  {qtxt(q)}\n     trong mẫu  {fmt(a)}\n     ngoài mẫu  {fmt(b)}")


if __name__ == "__main__":
    rws = main(sys.argv[1])
    if len(sys.argv) > 2 and sys.argv[2] == "tim":
        search(rws)
