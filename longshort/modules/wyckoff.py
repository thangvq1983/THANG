# -*- coding: utf-8 -*-
"""
Module 2 – Cấu trúc Wyckoff (H4, dùng ATR D1 cho nhịp chạy trước vùng) – máy trạng thái theo tài liệu.

Vùng TÍCH LŨY (phân phối dùng cùng luật với chiều đảo lại: BC thay SC, UTAD thay Spring, SOW thay SOS, LPSY thay LPS):
  - Nhịp chạy trước: giá giảm ít nhất chay_truoc_atr_d1 × ATR(D1).
  - SC  (Giảm -> Pha A): nến rộng >= 2 ATR, RVOL >= 2, đóng ở nửa trên của nến.
  - AR  (trong Pha A): giá hồi >= 1.5 ATR trong tối đa 10 nến sau SC. Biên dưới = đáy SC, biên trên = đỉnh AR.
  - Dừng: ATR(14) H4 giảm dưới 70% mức đỉnh trong nhịp chạy.
  - ST  (A -> B): về trong 1 ATR quanh đáy SC, khối lượng < 70% SC, không đóng dưới đáy SC quá 0.5 ATR.
  - Vùng hợp lệ: >= 30 nến H4 đóng trong biên, tối đa 3 nến đóng ngoài biên.
  - Spring (B -> C): thủng biên dưới không quá 1.5 ATR rồi đóng lại trong biên trong tối đa 3 nến.
    Hoặc "Đáy cao dần": ba đáy liên tiếp cao dần trong nửa dưới vùng, khối lượng giảm dần.
  - SOS (C -> D): đóng trên điểm giữa vùng, RVOL >= 1.5, đóng trong 25% trên cùng của nến.
  - LPS (trong D): chỉnh không quá 50% nhịp SOS, khối lượng thấp hơn nhịp SOS.
  - Thoát vùng (D -> E): hai nến liên tiếp đóng trên biên trên.
  - Thất bại: đóng dưới đáy Spring -> quay về trạng thái Giảm.
Điểm: Spring +70, LPS +80, SOS +50, Pha B 0, UTAD -70, LPSY -80, SOW -50; giảm dần về 0 nếu sau 12 nến H4 giá chưa đi tiếp.
"""
from longshort import features as F
from longshort.modules import result

EV_ACC = {"sc": "SC", "ar": "AR", "st": "ST", "spring": "Spring", "hl": "Đáy cao dần", "sos": "SOS", "lps": "LPS",
          "exit": "Thoát vùng", "fail": "Thất bại"}
EV_DIS = {"sc": "BC", "ar": "AR", "st": "ST", "spring": "UTAD", "hl": "Đỉnh thấp dần", "sos": "SOW", "lps": "LPSY",
          "exit": "Thoát vùng", "fail": "Thất bại"}


def mirror(cs):
    """Lật ngược giá (phân phối = tích lũy của chuỗi lật)."""
    return [dict(c, o=-c["o"], h=-c["l"], l=-c["h"], c=-c["c"]) for c in cs]


def _rv(cs, i, n=20):
    if i < n:
        return None
    avg = sum(c["qv"] for c in cs[i - n:i]) / n
    return cs[i]["qv"] / avg if avg else None


def detect(cs, atr_d1, P, lookback=300):
    """Tìm cấu trúc tích lũy GẦN NHẤT trong `lookback` nến (cs đã có thể là chuỗi lật). Trả về dict hoặc None."""
    n = len(cs)
    if n < 80:
        return None
    a = F.atr(cs, 14)
    start = max(25, n - lookback)
    best = None
    for i in range(n - 12, start - 1, -1):          # SC mới nhất trước
        c, ai = cs[i], a[i - 1]
        if ai is None or ai <= 0:
            continue
        rng = c["h"] - c["l"]
        rv = _rv(cs, i)
        if rng < P["sc_do_rong_atr"] * ai or rv is None or rv < P["sc_rvol"] or c["c"] < (c["h"] + c["l"]) / 2:
            continue
        lo_run = max(0, i - 90)
        run_high = max(x["h"] for x in cs[lo_run:i + 1])
        if atr_d1 and run_high - c["l"] < P["chay_truoc_atr_d1"] * atr_d1:
            continue
        st = _walk(cs, a, i, lo_run, P)
        if st:
            best = st
            break
    return best


def _walk(cs, a, sc, run_start, P):
    """Chạy máy trạng thái từ nến SC tới hiện tại."""
    n = len(cs)
    asc = a[sc - 1]
    sc_low, sc_vol = cs[sc]["l"], cs[sc]["qv"]
    end_ar = min(n - 1, sc + P["ar_so_nen"])
    ar_i = max(range(sc + 1, end_ar + 1), key=lambda j: cs[j]["h"], default=None)
    if ar_i is None or cs[ar_i]["h"] - sc_low < P["ar_atr"] * asc:
        return None
    lo, hi = sc_low, cs[ar_i]["h"]
    mid = (lo + hi) / 2
    run_atr_max = max((x for x in a[run_start:sc + 1] if x is not None), default=None)
    ev = [("sc", sc, cs[sc]["l"]), ("ar", ar_i, hi)]
    phase, stopped = "A", False
    inside, outside = 0, 0
    spring = None          # (chỉ số nến thủng, đáy spring)
    pending = None         # spring đang chờ đóng lại trong biên: (chỉ số nến thủng, đáy thấp nhất)
    sos = None             # (chỉ số, đỉnh nhịp SOS, đáy nhịp, khối lượng TB nhịp)
    lows_c = []            # đáy swing trong pha B (cho "đáy cao dần")
    above = 0
    for j in range(ar_i + 1, n):
        c, aj = cs[j], (a[j - 1] or asc)
        if run_atr_max and aj < P["atr_co_lai"] * run_atr_max:
            stopped = True
        if lo <= c["c"] <= hi:
            inside += 1
        else:
            outside += 1
        valid = stopped and inside >= P["so_nen_toi_thieu"] and outside <= P["ngoai_bien_toi_da"] + 3
        # thất bại: đóng dưới đáy Spring
        if spring and c["c"] < spring[1]:
            ev.append(("fail", j, c["c"]))
            return {"pha": "Thất bại", "events": ev, "lo": lo, "hi": hi, "valid": False, "invalid_at": spring[1]}
        if phase == "A":
            if (abs(c["l"] - lo) <= P["st_atr"] * aj and c["qv"] < P["st_vol"] * sc_vol
                    and c["c"] >= lo - P["st_thung_toi_da_atr"] * aj):
                ev.append(("st", j, c["l"]))
                phase = "B"
            continue
        if phase == "B":
            if pending is None and c["l"] < lo and lo - c["l"] <= P["spring_atr"] * aj:
                pending = (j, c["l"])
            if pending is not None:
                low = min(pending[1], c["l"])
                pending = (pending[0], low)
                if lo - low > P["spring_atr"] * aj:
                    pending = None             # thủng quá sâu: không phải spring
                elif c["c"] >= lo and valid:
                    spring = (j, low)
                    ev.append(("spring", j, low))
                    phase, pending = "C", None
                    continue
                elif j - pending[0] >= P["spring_so_nen"]:
                    pending = None
            # đáy cao dần trong nửa dưới vùng, khối lượng giảm dần
            if 2 <= j < n - 2 and cs[j - 1]["l"] > c["l"] < cs[j + 1]["l"] and c["l"] < mid:
                lows_c.append((j, c["l"], c["qv"]))
                if len(lows_c) >= 3:
                    x, y, z = lows_c[-3:]
                    if x[1] < y[1] < z[1] and x[2] > y[2] > z[2] and valid:
                        ev.append(("hl", z[0], z[1]))
                        spring = (z[0], x[1])
                        phase = "C"
                        continue
            continue
        if phase == "C":
            rv = _rv(cs, j)
            rng = c["h"] - c["l"]
            if c["c"] > mid and rv is not None and rv >= P["sos_rvol"] and rng > 0 and (c["h"] - c["c"]) <= 0.25 * rng:
                leg_low = min(x["l"] for x in cs[spring[0]:j + 1])
                leg_vol = sum(x["qv"] for x in cs[spring[0]:j + 1]) / (j + 1 - spring[0])
                sos = (j, c["h"], leg_low, max(leg_vol, c["qv"]))
                ev.append(("sos", j, c["c"]))
                phase = "D"
            continue
        if phase in ("D", "E"):
            if c["h"] > sos[1]:
                sos = (sos[0], c["h"], sos[2], sos[3])
            # LPS: nến tạo đáy swing, chỉnh không quá 50% nhịp SOS, khối lượng thấp hơn nhịp SOS
            if j + 1 < n and cs[j - 1]["l"] > c["l"] < cs[j + 1]["l"]:
                leg = sos[1] - sos[2]
                if leg > 0 and sos[1] - c["l"] <= P["lps_hoi_toi_da"] * leg and c["qv"] < sos[3]:
                    ev.append(("lps", j, c["l"]))
            above = above + 1 if c["c"] > hi else 0
            if phase == "D" and above >= 2:
                ev.append(("exit", j, c["c"]))
                phase = "E"
    return {"pha": phase, "events": ev, "lo": lo, "hi": hi, "valid": stopped and inside >= P["so_nen_toi_thieu"],
            "invalid_at": spring[1] if spring else lo}


def _score_of(st, cs, P, sign):
    """Điểm của sự kiện gần nhất + giảm dần nếu giá chưa đi tiếp sau 12 nến."""
    D = P["diem"]
    key = {"spring": "spring", "hl": "spring", "lps": "lps", "sos": "sos"}
    last = None
    for name, j, p in st["events"]:
        if name in key:
            last = (name, j, p)
    if st["pha"] in ("A", "B", "Thất bại") or last is None:   # vùng đã thất bại (đóng dưới đáy Spring): không cho điểm
        return 0, None
    name, j, _ = last
    base = D[key[name]] if sign > 0 else D[{"spring": "utad", "lps": "lpsy", "sos": "sow"}[key[name]]]
    since = len(cs) - 1 - j
    ev_close = cs[j]["c"]
    moved = cs[-1]["c"] > ev_close            # (chuỗi đã lật với phân phối: "đi tiếp" = đi xuống thật)
    if since > P["giam_sau_nen"] and not moved:
        base *= max(0.0, 1 - (since - P["giam_sau_nen"]) / P["giam_sau_nen"])
    return base, last


def score(snap, cfg):
    P = cfg["wyckoff"]
    k4, k1d = snap.get("k4h") or [], snap.get("k1d") or []
    if len(k4) < 120 or len(k1d) < 20:
        return result(0, ["thiếu dữ liệu nến H4/D1 cho Wyckoff"], du=False)
    atr_d1 = F.last(F.atr(k1d, 14))
    acc = detect(k4, atr_d1, P)
    dis = detect(mirror(k4), atr_d1, P)
    cand = []
    for st, sign, names in ((acc, 1, EV_ACC), (dis, -1, EV_DIS)):
        if not st:
            continue
        cs = k4 if sign > 0 else mirror(k4)
        sc, last = _score_of(st, cs, P, sign)
        recent = max(j for _, j, _ in st["events"])
        cand.append((recent, sign, st, sc, last, names))
    if not cand:
        return result(0, ["không có vùng tích lũy / phân phối rõ trên H4"], {"pha": None})
    recent, sign, st, sc, last, names = max(cand, key=lambda x: x[0])
    conv = (lambda p: p) if sign > 0 else (lambda p: -p)
    lo, hi = sorted((conv(st["lo"]), conv(st["hi"])))
    kind = "tích lũy" if sign > 0 else "phân phối"
    evs = [{"ten": names[nm], "i": j, "t": k4[j]["t"], "gia": conv(p)} for nm, j, p in st["events"]]
    why = [f"Vùng {kind} H4 {lo:.6g}–{hi:.6g}, pha {st['pha']}"]
    if last:
        nm, j, _ = last
        why.append(f"Sự kiện gần nhất: {names[nm]} cách {len(k4) - 1 - j} nến H4 ({sc:+.0f})")
    elif st["pha"] == "B":
        why.append("Đang ở Pha B – chưa có tín hiệu (0)")
    det = {"loai": kind, "pha": st["pha"], "bien_duoi": lo, "bien_tren": hi, "su_kien": evs,
           "diem_sai": conv(st["invalid_at"]), "hop_le": st["valid"]}
    return result(sc, why, det)
