# -*- coding: utf-8 -*-
"""
Nhận diện MÔ HÌNH NẾN (hàm thuần, dùng nến đã đóng {o,h,l,c,v}).

Mỗi mô hình trả về: tên tiếng Việt, tên tiếng Anh, hướng (+1 tăng / -1 giảm / 0 lưỡng lự), độ mạnh 0..1,
số nến trước (0 = nến vừa đóng). Độ mạnh = độ tin cậy gốc của mô hình
  x bối cảnh (mô hình đảo chiều phải đi sau xu hướng ngược lại, nếu không chỉ còn 40%)
  x khối lượng (nến cuối mô hình >= 1.5 lần trung bình: +20%)
  x độ "mới" (0 nến trước: 100%, 1: 80%, 2: 60%).
Bối cảnh xu hướng = thay đổi giá 10 nến trước mô hình so với ATR (>= +1.5 ATR: tăng, <= -1.5 ATR: giảm).
"""
import math

# độ tin cậy gốc (tham khảo thống kê phổ biến về mô hình nến; càng nhiều nến/xác nhận càng cao)
BASE = {
    "abandoned_baby": 0.9, "kicker": 0.85, "morning_star": 0.85, "evening_star": 0.85,
    "morning_doji_star": 0.85, "evening_doji_star": 0.85, "three_white_soldiers": 0.8, "three_black_crows": 0.8,
    "three_inside_up": 0.75, "three_inside_down": 0.75, "three_outside_up": 0.75, "three_outside_down": 0.75,
    "engulfing": 0.7, "rising_three": 0.7, "falling_three": 0.7, "piercing": 0.65, "dark_cloud": 0.65,
    "hammer": 0.6, "shooting_star": 0.6, "tweezer": 0.5, "harami_cross": 0.5, "dragonfly_doji": 0.5,
    "gravestone_doji": 0.5, "hanging_man": 0.45, "inverted_hammer": 0.45, "harami": 0.45, "belt_hold": 0.45,
    "marubozu": 0.4, "long_legged_doji": 0.25, "doji": 0.2, "spinning_top": 0.15,
}


def _p(k):
    o, h, l, c = k["o"], k["h"], k["l"], k["c"]
    rng = max(h - l, 1e-12)
    body = abs(c - o)
    return {"o": o, "h": h, "l": l, "c": c, "v": k.get("v", 0), "rng": rng, "body": body,
            "up": h - max(o, c), "lo": min(o, c) - l, "green": c > o, "red": c < o,
            "mid": (o + c) / 2, "top": max(o, c), "bot": min(o, c)}


def _atr(kl, n=14):
    if len(kl) < 2:
        return max(kl[0]["h"] - kl[0]["l"], 1e-12) if kl else 1e-12
    trs = [max(kl[i]["h"] - kl[i]["l"], abs(kl[i]["h"] - kl[i - 1]["c"]), abs(kl[i]["l"] - kl[i - 1]["c"]))
           for i in range(max(1, len(kl) - n), len(kl))]
    return max(sum(trs) / len(trs), 1e-12)


def trend_before(kl, start, n=10):
    """Xu hướng trước vị trí start: +1 tăng, -1 giảm, 0 không rõ."""
    if start - n - 1 < 0:
        return 0
    a = _atr(kl[:start])
    ch = kl[start - 1]["c"] - kl[start - 1 - n]["c"]
    return 1 if ch >= 1.5 * a else -1 if ch <= -1.5 * a else 0


def detect_at(kl, i):
    """Các mô hình kết thúc tại nến i. Trả về list (key, tên_vi, tên_en, hướng, cần_bối_cảnh, số_nến)."""
    out = []
    if i < 0 or i >= len(kl):
        return out
    c = _p(kl[i])
    win = kl[max(0, i - 10):i]
    avg_body = (sum(abs(k["c"] - k["o"]) for k in win) / len(win)) if win else c["body"]
    avg_body = max(avg_body, 1e-12)
    big = lambda x: x["body"] >= 0.6 * avg_body and x["body"] >= 0.5 * x["rng"]  # noqa: E731
    doji = lambda x: x["body"] <= 0.1 * x["rng"]  # noqa: E731
    small = lambda x: x["body"] <= 0.35 * x["rng"]  # noqa: E731

    # ---------------- nến đơn
    if doji(c):
        if c["up"] <= 0.1 * c["rng"] and c["lo"] >= 0.6 * c["rng"]:
            out.append(("dragonfly_doji", "Doji chuồn chuồn", "Dragonfly Doji", +1, -1, 1))
        elif c["lo"] <= 0.1 * c["rng"] and c["up"] >= 0.6 * c["rng"]:
            out.append(("gravestone_doji", "Doji bia mộ", "Gravestone Doji", -1, +1, 1))
        elif c["up"] >= 0.3 * c["rng"] and c["lo"] >= 0.3 * c["rng"]:
            out.append(("long_legged_doji", "Doji chân dài (lưỡng lự)", "Long-legged Doji", 0, 0, 1))
        else:
            out.append(("doji", "Doji (lưỡng lự)", "Doji", 0, 0, 1))
    else:
        hammer_shape = c["lo"] >= 2 * c["body"] and c["up"] <= max(0.3 * c["body"], 0.1 * c["rng"])
        inv_shape = c["up"] >= 2 * c["body"] and c["lo"] <= max(0.3 * c["body"], 0.1 * c["rng"])
        if hammer_shape:
            out.append(("hammer", "Búa", "Hammer", +1, -1, 1))
            out.append(("hanging_man", "Người treo cổ", "Hanging Man", -1, +1, 1))
        if inv_shape:
            out.append(("inverted_hammer", "Búa ngược", "Inverted Hammer", +1, -1, 1))
            out.append(("shooting_star", "Sao băng", "Shooting Star", -1, +1, 1))
        if c["body"] >= 0.9 * c["rng"] and c["body"] >= 1.3 * avg_body:
            out.append(("marubozu", "Marubozu " + ("xanh" if c["green"] else "đỏ"),
                        "Bullish Marubozu" if c["green"] else "Bearish Marubozu", +1 if c["green"] else -1, 0, 1))
        elif c["body"] >= 1.3 * avg_body and ((c["green"] and c["lo"] <= 0.05 * c["rng"]) or
                                               (c["red"] and c["up"] <= 0.05 * c["rng"])):
            out.append(("belt_hold", "Nến Belt Hold " + ("tăng" if c["green"] else "giảm"),
                        "Bullish Belt Hold" if c["green"] else "Bearish Belt Hold",
                        +1 if c["green"] else -1, -1 if c["green"] else +1, 1))
        if not hammer_shape and not inv_shape and small(c) and c["up"] >= c["body"] and c["lo"] >= c["body"]:
            out.append(("spinning_top", "Con quay (lưỡng lự)", "Spinning Top", 0, 0, 1))
    if i < 1:
        return out
    # ---------------- hai nến
    a = _p(kl[i - 1])
    if a["red"] and c["green"] and c["o"] <= a["c"] and c["c"] >= a["o"] and c["body"] > a["body"]:
        out.append(("engulfing", "Nhấn chìm tăng", "Bullish Engulfing", +1, -1, 2))
    if a["green"] and c["red"] and c["o"] >= a["c"] and c["c"] <= a["o"] and c["body"] > a["body"]:
        out.append(("engulfing", "Nhấn chìm giảm", "Bearish Engulfing", -1, +1, 2))
    inside = c["top"] <= a["top"] and c["bot"] >= a["bot"] and c["body"] <= 0.5 * a["body"]
    if big(a) and inside:
        if doji(c):
            out.append(("harami_cross", "Harami Cross " + ("tăng" if a["red"] else "giảm"),
                        "Bullish Harami Cross" if a["red"] else "Bearish Harami Cross",
                        +1 if a["red"] else -1, -1 if a["red"] else +1, 2))
        else:
            out.append(("harami", "Harami " + ("tăng" if a["red"] else "giảm"),
                        "Bullish Harami" if a["red"] else "Bearish Harami",
                        +1 if a["red"] else -1, -1 if a["red"] else +1, 2))
    if big(a) and a["red"] and c["green"] and c["o"] <= a["c"] and a["mid"] < c["c"] < a["o"]:
        out.append(("piercing", "Đường xuyên (Piercing)", "Piercing Line", +1, -1, 2))
    if big(a) and a["green"] and c["red"] and c["o"] >= a["c"] and a["o"] < c["c"] < a["mid"]:
        out.append(("dark_cloud", "Mây đen che phủ", "Dark Cloud Cover", -1, +1, 2))
    tol = 0.001 * c["c"]
    if abs(a["l"] - c["l"]) <= tol and a["red"] and c["green"]:
        out.append(("tweezer", "Đáy nhíp", "Tweezer Bottom", +1, -1, 2))
    if abs(a["h"] - c["h"]) <= tol and a["green"] and c["red"]:
        out.append(("tweezer", "Đỉnh nhíp", "Tweezer Top", -1, +1, 2))
    if a["red"] and c["green"] and c["o"] > a["o"] and big(a) and big(c):
        out.append(("kicker", "Kicker tăng", "Bullish Kicker", +1, 0, 2))
    if a["green"] and c["red"] and c["o"] < a["o"] and big(a) and big(c):
        out.append(("kicker", "Kicker giảm", "Bearish Kicker", -1, 0, 2))
    if i < 2:
        return out
    # ---------------- ba nến
    z = _p(kl[i - 2])
    mid_small = a["body"] <= 0.35 * z["body"]
    if big(z) and z["red"] and mid_small and a["mid"] <= z["c"] and c["green"] and c["c"] >= z["mid"]:
        if doji(a) and a["h"] < z["l"] and a["h"] < c["l"]:
            out.append(("abandoned_baby", "Em bé bị bỏ rơi tăng", "Bullish Abandoned Baby", +1, -1, 3))
        elif doji(a):
            out.append(("morning_doji_star", "Sao mai Doji", "Morning Doji Star", +1, -1, 3))
        else:
            out.append(("morning_star", "Sao mai", "Morning Star", +1, -1, 3))
    if big(z) and z["green"] and mid_small and a["mid"] >= z["c"] and c["red"] and c["c"] <= z["mid"]:
        if doji(a) and a["l"] > z["h"] and a["l"] > c["h"]:
            out.append(("abandoned_baby", "Em bé bị bỏ rơi giảm", "Bearish Abandoned Baby", -1, +1, 3))
        elif doji(a):
            out.append(("evening_doji_star", "Sao hôm Doji", "Evening Doji Star", -1, +1, 3))
        else:
            out.append(("evening_star", "Sao hôm", "Evening Star", -1, +1, 3))
    three = [z, a, c]
    if all(x["green"] and x["body"] >= 0.6 * avg_body and x["up"] <= 0.3 * x["body"] for x in three) and \
            z["c"] < a["c"] < c["c"] and z["bot"] <= a["o"] <= z["top"] and a["bot"] <= c["o"] <= a["top"]:
        out.append(("three_white_soldiers", "Ba chàng lính trắng", "Three White Soldiers", +1, -1, 3))
    if all(x["red"] and x["body"] >= 0.6 * avg_body and x["lo"] <= 0.3 * x["body"] for x in three) and \
            z["c"] > a["c"] > c["c"] and z["bot"] <= a["o"] <= z["top"] and a["bot"] <= c["o"] <= a["top"]:
        out.append(("three_black_crows", "Ba con quạ đen", "Three Black Crows", -1, +1, 3))
    z_in = a["top"] <= z["top"] and a["bot"] >= z["bot"] and a["body"] <= 0.5 * z["body"]
    if big(z) and z["red"] and z_in and c["green"] and c["c"] > z["o"]:
        out.append(("three_inside_up", "Three Inside Up (xác nhận Harami tăng)", "Three Inside Up", +1, -1, 3))
    if big(z) and z["green"] and z_in and c["red"] and c["c"] < z["o"]:
        out.append(("three_inside_down", "Three Inside Down (xác nhận Harami giảm)", "Three Inside Down", -1, +1, 3))
    if z["red"] and a["green"] and a["o"] <= z["c"] and a["c"] >= z["o"] and a["body"] > z["body"] and c["green"] and c["c"] > a["c"]:
        out.append(("three_outside_up", "Three Outside Up (xác nhận nhấn chìm tăng)", "Three Outside Up", +1, -1, 3))
    if z["green"] and a["red"] and a["o"] >= z["c"] and a["c"] <= z["o"] and a["body"] > z["body"] and c["red"] and c["c"] < a["c"]:
        out.append(("three_outside_down", "Three Outside Down (xác nhận nhấn chìm giảm)", "Three Outside Down", -1, +1, 3))
    if i < 4:
        return out
    # ---------------- năm nến (tiếp diễn)
    f = _p(kl[i - 4])
    mids = [_p(kl[j]) for j in range(i - 3, i)]
    if big(f) and f["green"] and c["green"] and big(c) and c["c"] > f["c"] and \
            all(m["h"] <= f["h"] and m["l"] >= f["l"] and m["body"] <= 0.6 * f["body"] for m in mids) and mids[-1]["c"] < mids[0]["o"]:
        out.append(("rising_three", "Ba phương pháp tăng", "Rising Three Methods", +1, 0, 5))
    if big(f) and f["red"] and c["red"] and big(c) and c["c"] < f["c"] and \
            all(m["h"] <= f["h"] and m["l"] >= f["l"] and m["body"] <= 0.6 * f["body"] for m in mids) and mids[-1]["c"] > mids[0]["o"]:
        out.append(("falling_three", "Ba phương pháp giảm", "Falling Three Methods", -1, 0, 5))
    return out


AGE = {0: 1.0, 1: 0.8, 2: 0.6}


def detect(kl, recent=3):
    """Các mô hình kết thúc trong `recent` nến đã đóng gần nhất, đã tính bối cảnh/khối lượng/độ mới.
    Trả về list dict {key, vi, en, dir, strength, ago, context}. Bỏ mô hình mâu thuẫn bối cảnh
    (vd Búa xuất hiện sau nhịp tăng không phải Búa mà là Người treo cổ)."""
    res = []
    n = len(kl)
    base = kl[-21 - recent:-recent] if n > recent else []   # trung bình 20 nến TRƯỚC các nến đang xét
    vol_avg = sum(k.get("v", 0) for k in base) / max(1, len(base))
    for ago in range(min(recent, n)):
        i = n - 1 - ago
        for key, vi, en, d, need, span in detect_at(kl, i):
            start = i - span + 1
            tr = trend_before(kl, start)
            # cùng hình dạng nhưng tên khác nhau theo bối cảnh: chỉ giữ tên đúng bối cảnh
            if key in ("hammer", "inverted_hammer") and tr == 1:
                continue
            if key in ("hanging_man", "shooting_star") and tr == -1:
                continue
            if key in ("hanging_man", "shooting_star", "hammer", "inverted_hammer") and tr == 0:
                if key in ("hanging_man", "inverted_hammer"):
                    continue  # không rõ xu hướng: chỉ giữ Búa / Sao băng (đáng tin hơn), với độ mạnh giảm
            ctx_ok = need == 0 or tr == need
            s = BASE[key] * (1.0 if ctx_ok else 0.4) * AGE.get(ago, 0.5)
            if vol_avg > 0 and kl[i].get("v", 0) >= 1.5 * vol_avg:
                s *= 1.2
            res.append({"key": key, "vi": vi, "en": en, "dir": d, "strength": round(min(1.0, s), 3), "ago": ago,
                        "context": ctx_ok})
    # một nến có thể khớp nhiều mô hình (vd Engulfing và Kicker): giữ đủ, nhưng điểm khung có giới hạn
    return sorted(res, key=lambda r: -r["strength"])


def score(patterns, norm=1.5):
    """Điểm mô hình nến của một khung trong [-1, 1]."""
    raw = sum(p["dir"] * p["strength"] for p in patterns)
    return math.tanh(raw / norm)
