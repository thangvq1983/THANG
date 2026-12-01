# -*- coding: utf-8 -*-
"""
Phân tích vàng – hàm thuần (không gọi mạng), dùng CHUNG cho chạy trực tiếp và kiểm chứng (backtest) để kết quả khớp nhau.

Nến: dict {"t": giờ mở ms UTC, "o","h","l","c","qv"} – chỉ nến 1h ĐÃ ĐÓNG, tăng dần.
Khung H4 / D1 dựng lại từ nến 1h (mốc UTC); tại mỗi nến 1h chỉ dùng nến khung lớn đã đóng (không nhìn tương lai).
"""
import calendar
import datetime as dt
import html
import math
import re
import time

H = 3_600_000
D = 24 * H
SETUPS = ("xu_huong_hoi", "pha_dinh_day_20n", "pha_bien_phien_a", "huong_nghieng")


# ---------------------------------------------------------------- chỉ báo
def ema(vals, n):
    k = 2 / (n + 1)
    out, e = [], None
    for x in vals:
        e = x if e is None else e + k * (x - e)
        out.append(e)
    return out


def atr(c, n=14):
    """ATR kiểu Wilder (EMA 2n-1 của true range)."""
    if not c:
        return []
    tr = [c[0]["h"] - c[0]["l"]] + [max(b["h"] - b["l"], abs(b["h"] - a["c"]), abs(b["l"] - a["c"])) for a, b in zip(c, c[1:])]
    return ema(tr, 2 * n - 1)


def resample(c, hours):
    out, cur = [], None
    for x in c:
        b = x["t"] // (hours * H) * hours * H
        if cur is None or cur["t"] != b:
            if cur:
                out.append(cur)
            cur = dict(x, t=b)
        else:
            cur["h"] = max(cur["h"], x["h"])
            cur["l"] = min(cur["l"], x["l"])
            cur["c"] = x["c"]
            cur["qv"] = cur.get("qv", 0) + x.get("qv", 0)
    if cur:
        out.append(cur)
    return out


def closed_index(c, big, hours):
    """Với mỗi nến 1h: chỉ số nến khung lớn ĐÃ ĐÓNG mới nhất tính tới lúc nến 1h đó đóng (-1 nếu chưa có)."""
    j, out, step = -1, [], hours * H
    for x in c:
        end = x["t"] + H
        while j + 1 < len(big) and big[j + 1]["t"] + step <= end:
            j += 1
        out.append(j)
    return out


def build(c):
    """Dựng sẵn mọi chuỗi cần cho 3 thiết lập."""
    cl = [x["c"] for x in c]
    h4, d1 = resample(c, 4), resample(c, 24)
    B = {"c": c, "h4": h4, "d1": d1, "i4": closed_index(c, h4, 4), "id": closed_index(c, d1, 24),
         "e4f": ema([x["c"] for x in h4], 20), "e4s": ema([x["c"] for x in h4], 50),
         "edf": ema([x["c"] for x in d1], 50), "eds": ema([x["c"] for x in d1], 200),
         "e1": ema(cl, 20), "atr": atr(c, 14)}
    B["hi20"] = [max(x["h"] for x in d1[max(0, j - 19):j + 1]) for j in range(len(d1))]
    B["lo20"] = [min(x["l"] for x in d1[max(0, j - 19):j + 1]) for j in range(len(d1))]
    rng = {}
    for x in c:
        if time.gmtime(x["t"] / 1000).tm_hour < 7:
            k = x["t"] // D
            r = rng.setdefault(k, [x["h"], x["l"]])
            r[0], r[1] = max(r[0], x["h"]), min(r[1], x["l"])
    B["asia"] = rng
    return B


def trend(B, i):
    """Xu hướng D1 (EMA50 vs EMA200) và H4 (EMA20 vs EMA50) tại nến i: +1 / -1 / 0 (chưa đủ dữ liệu = 0)."""
    j4, jd = B["i4"][i], B["id"][i]
    d1 = 0 if jd < 200 else (1 if B["edf"][jd] > B["eds"][jd] else -1)
    h4 = 0 if j4 < 50 else (1 if B["e4f"][j4] > B["e4s"][j4] else -1)
    return d1, h4


# ---------------------------------------------------------------- 3 thiết lập
def sig_xu_huong_hoi(B, i):
    """D1 và H4 cùng xu hướng; nến 1h chạm EMA20(1h) rồi đóng lại theo xu hướng (nến tăng/giảm)."""
    d1, h4 = trend(B, i)
    x, e = B["c"][i], B["e1"][i]
    if d1 == h4 == 1 and x["l"] <= e < x["c"] and x["c"] > x["o"]:
        return 1
    if d1 == h4 == -1 and x["h"] >= e > x["c"] and x["c"] < x["o"]:
        return -1
    return 0


def sig_pha_dinh_day_20n(B, i):
    """Giá đóng nến 1h vượt đỉnh (thủng đáy) cao nhất (thấp nhất) của 20 nến ngày đã đóng – lần vượt đầu tiên."""
    jd = B["id"][i]
    if jd < 21 or i < 1:
        return 0
    x, p = B["c"][i], B["c"][i - 1]
    hi, lo = B["hi20"][jd], B["lo20"][jd]
    if x["c"] > hi >= p["c"]:
        return 1
    if x["c"] < lo <= p["c"]:
        return -1
    return 0


def sig_pha_bien_phien_a(B, i, used=None):
    """07–16h UTC: lần đầu trong ngày giá đóng nến 1h ngoài biên phiên Á (00–07h UTC), cùng hướng xu hướng H4."""
    x = B["c"][i]
    hr = time.gmtime(x["t"] / 1000).tm_hour
    k = x["t"] // D
    if not 7 <= hr < 16 or k not in B["asia"]:
        return 0
    if used is not None and k in used:
        return 0
    if used is None and any(B["c"][j]["t"] // D == k and _asia_hit(B, j) for j in range(max(0, i - 9), i)):
        return 0                                             # đã có lần phá biên trước đó trong ngày
    d = _asia_hit(B, i)
    if d and used is not None:
        used.add(k)
    return d


def _asia_hit(B, i):
    x = B["c"][i]
    hr = time.gmtime(x["t"] / 1000).tm_hour
    k = x["t"] // D
    if not 7 <= hr < 16 or k not in B["asia"]:
        return 0
    hi, lo = B["asia"][k]
    _, h4 = trend(B, i)
    if x["c"] > hi and h4 == 1:
        return 1
    if x["c"] < lo and h4 == -1:
        return -1
    return 0


def bias_score(B, i):
    """Điểm hướng nghiêng −5..+5 từ dữ liệu ĐÃ ĐÓNG: xu hướng D1 (±2), xu hướng H4 (±1), động lực 20 ngày (±1), 60 ngày (±1).
    Vĩ mô / vị thế KHÔNG tính vào (kiểm chứng cho thấy không dự báo được)."""
    d1, h4 = trend(B, i)
    jd = B["id"][i]
    d = B["d1"]
    m20 = 0 if jd < 20 else (1 if d[jd]["c"] > d[jd - 20]["c"] else -1)
    m60 = 0 if jd < 60 else (1 if d[jd]["c"] > d[jd - 60]["c"] else -1)
    parts = {"xu_huong_d1": 2 * d1, "xu_huong_h4": h4, "dong_luc_20n": m20, "dong_luc_60n": m60}
    return sum(parts.values()), parts


def sig_huong_nghieng(B, i, min_abs=2):
    """Mỗi ngày làm việc một lần, lúc 13h UTC (20h giờ VN – đầu phiên Mỹ): vào theo hướng nghiêng nếu |điểm| >= 2."""
    x = B["c"][i]
    if (x["t"] // H) % 24 != 12:                      # nến 12:00–13:00 UTC vừa đóng
        return 0
    sc, _ = bias_score(B, i)
    return (1 if sc > 0 else -1) if abs(sc) >= min_abs else 0


SIG = {"huong_nghieng": sig_huong_nghieng, "xu_huong_hoi": sig_xu_huong_hoi, "pha_dinh_day_20n": sig_pha_dinh_day_20n, "pha_bien_phien_a": sig_pha_bien_phien_a}


# ---------------------------------------------------------------- lịch: giờ Mỹ, FOMC, NFP, luật thời gian
def us_dst(d):
    """Giờ mùa hè Mỹ: từ CN thứ 2 tháng 3 tới CN đầu tiên tháng 11."""
    def nth_sunday(y, m, n):
        first = dt.date(y, m, 1)
        return first + dt.timedelta(days=(6 - first.weekday()) % 7 + 7 * (n - 1))
    return nth_sunday(d.year, 3, 2) <= d < nth_sunday(d.year, 11, 1)


def ny_to_utc_ms(d, hh, mm):
    off = 4 if us_dst(d) else 5
    return int(dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=dt.timezone.utc).timestamp() * 1000) + off * H


_MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
_MONTHS.update({m.lower(): i for i, m in enumerate(calendar.month_abbr) if m})


def parse_fomc(page_html):
    """Trang lịch FOMC của Fed -> list (ms UTC lúc công bố quyết định 14:00 giờ New York, nhãn). Ngày cuối của kỳ họp."""
    out = []
    for yr in re.finditer(r"<h4>.*?(\d{4}) FOMC Meetings.*?</h4>(.*?)(?=<h4>|\Z)", page_html, re.S):
        y = int(yr.group(1))
        for mon, days in re.findall(r"fomc-meeting__month[^>]*>\s*<strong>([^<]+)</strong>.*?fomc-meeting__date[^>]*>([^<]+)<",
                                    yr.group(2), re.S):
            mon, days = html.unescape(mon).strip(), html.unescape(days).strip()
            if "notation" in days.lower() or "unscheduled" in days.lower():
                continue
            m_last = mon.split("/")[-1].strip().lower()
            dnum = re.findall(r"\d+", days)
            if m_last not in _MONTHS or not dnum:
                continue
            try:
                d = dt.date(y, _MONTHS[m_last], int(dnum[-1]))
            except ValueError:
                continue
            out.append((ny_to_utc_ms(d, 14, 0), "FOMC – quyết định lãi suất" + (" + dự báo kinh tế" if "*" in days else "")))
    return sorted(set(out))


def nfp_estimates(now_ms, months=3):
    """Ước tính lịch NFP: thứ 6 đầu tiên của tháng, 8:30 giờ New York. Chỉ là ƯỚC TÍNH (BLS đôi khi dời ngày)."""
    d0 = dt.datetime.fromtimestamp(now_ms / 1000, dt.timezone.utc).date().replace(day=1)
    out = []
    for k in range(-1, months):
        y, m = d0.year + (d0.month - 1 + k) // 12, (d0.month - 1 + k) % 12 + 1
        first = dt.date(y, m, 1)
        fri = first + dt.timedelta(days=(4 - first.weekday()) % 7)
        out.append((ny_to_utc_ms(fri, 8, 30), "Bảng lương NFP (ước tính – kiểm tra lại)"))
    return out


def parse_manual_events(items):
    out = []
    for s in items or []:
        m = re.match(r"\s*(\d{4}-\d{2}-\d{2})[ T](\d{1,2}):(\d{2})\s*(.*)", str(s))
        if m:
            t = dt.datetime.strptime(f"{m.group(1)} {int(m.group(2)):02d}:{m.group(3)}", "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
            out.append((int(t.timestamp() * 1000), m.group(4).strip() or "Tin lớn"))
    return out


def blocked(t_ms, events, rules):
    """Lý do KHÔNG được mở lệnh mới tại thời điểm t (list rỗng = được phép)."""
    w = time.gmtime(t_ms / 1000)
    why = []
    if rules.get("khong_vao_cuoi_tuan", True) and w.tm_wday >= 5:
        why.append("cuối tuần – thị trường vàng thế giới đóng cửa, giá Binance gần như đứng yên rồi nhảy khi mở cửa")
    fri = rules.get("khong_vao_sau_thu6_gio_utc", 17)          # None = không áp dụng (coin giao dịch 24/7 thật)
    if fri is not None and w.tm_wday == 4 and w.tm_hour >= fri:
        why.append("chiều tối thứ 6 – sắp đóng cửa cuối tuần")
    mon = rules.get("khong_vao_dau_tuan_gio_utc", 1)
    if mon is not None and w.tm_wday == 0 and w.tm_hour < mon:
        why.append("vừa mở cửa đầu tuần – giá còn nhảy")
    hrs = rules.get("tranh_tin_gio", 3)
    for et, name in events:
        if -hrs * H <= t_ms - et <= hrs * H:
            why.append(f"trong ±{hrs} giờ quanh tin: {name}")
            break
    return why


def must_close(t_ms, rules):
    """t_ms: thời điểm đang xét (với nến: thời điểm ĐÓNG nến). True = phải đóng lệnh trước cuối tuần."""
    hr = rules.get("dong_truoc_cuoi_tuan_gio_utc", 20)
    if hr is None:                                              # coin: không đóng lệnh vì cuối tuần
        return False
    w = time.gmtime(t_ms / 1000)
    return w.tm_wday == 4 and w.tm_hour >= hr or w.tm_wday >= 5


def gold_closed(t_ms):
    """Thị trường vàng thế giới (COMEX/OTC) nghỉ từ 17:00 thứ 6 tới 18:00 Chủ nhật giờ New York (có tính giờ mùa hè Mỹ)."""
    d = dt.datetime.fromtimestamp(t_ms / 1000, dt.timezone.utc).date()
    wd = d.weekday()
    fri = d - dt.timedelta(days=(wd - 4) % 7)
    sun = fri + dt.timedelta(days=2)
    return ny_to_utc_ms(fri, 17, 0) <= t_ms < ny_to_utc_ms(sun, 18, 0)


def session(t_ms, weekend=True):
    w = time.gmtime(t_ms / 1000)
    if not weekend and w.tm_wday >= 5:
        return "cuoi_tuan", "Cuối tuần – coin vẫn giao dịch nhưng thanh khoản mỏng hơn"
    if weekend and gold_closed(t_ms):
        return "cuoi_tuan", "Cuối tuần – thị trường vàng thế giới đóng cửa"
    h = w.tm_hour
    if 12 <= h < 21:
        return "my", "Phiên Mỹ (sôi động nhất 13–16h UTC = 20–23h giờ VN)"
    if 7 <= h < 12:
        return "au", "Phiên Âu (London)"
    return "a", "Phiên Á"


def next_weekend_close(t_ms, rules):
    if rules.get("dong_truoc_cuoi_tuan_gio_utc", 20) is None:
        return None
    d = dt.datetime.fromtimestamp(t_ms / 1000, dt.timezone.utc)
    fri = d.date() + dt.timedelta(days=(4 - d.weekday()) % 7)
    close = dt.datetime(fri.year, fri.month, fri.day, rules.get("dong_truoc_cuoi_tuan_gio_utc", 20), tzinfo=dt.timezone.utc)
    if close <= d:
        close += dt.timedelta(days=7)
    return int(close.timestamp() * 1000)


# ---------------------------------------------------------------- phiếu lệnh
def plan(direction, entry, atr_v, setup_cfg, risk_cfg, step=0.001, mmr=None):
    """Phiếu lệnh: SL = sl_atr × ATR(1h), TP = rr × R; khối lượng theo % rủi ro; đòn bẩy thấp nhất đủ ký quỹ."""
    if not direction or not entry or not atr_v:
        return None
    r = risk_cfg
    risk = setup_cfg["sl_atr"] * atr_v
    sl = entry - direction * risk
    tp = entry + direction * setup_cfg["rr"] * risk
    cost_pct = 2 * (r["phi_moi_chieu_pct"] + r["truot_gia_pct"]) / 100
    risk_usd = r["von_usdt"] * r["rui_ro_pct"] / 100
    qty = risk_usd / (risk + entry * cost_pct)
    qty = math.floor(qty / step) * step
    if qty <= 0:
        return None
    cap = r["von_usdt"] * r["ky_quy_toi_da_pct_von"] / 100
    lev_max = r["don_bay_toi_da"]
    giam_kl = False
    if qty * entry / lev_max > cap:                    # SL quá hẹp: kể cả đòn bẩy tối đa vẫn vượt ký quỹ cho phép
        qty = math.floor(cap * lev_max / entry / step) * step   # -> giảm khối lượng (rủi ro thực < mục tiêu), báo rõ
        giam_kl = True
        if qty <= 0:
            return None
    notional = qty * entry
    lev = max(1, min(lev_max, math.ceil(notional / cap - 1e-9)))
    mmr = mmr if mmr is not None else r["ty_le_ky_quy_duy_tri"]
    # Giá thanh lý ký quỹ riêng (isolated), một vị thế, theo công thức Binance (bỏ qua bậc ký quỹ / phí):
    #   LONG  = EP·(1 − 1/L) / (1 − MMR) ;  SHORT = EP·(1 + 1/L) / (1 + MMR)
    liq = entry * (1 - 1 / lev) / (1 - mmr) if direction > 0 else entry * (1 + 1 / lev) / (1 + mmr)
    liq_safe = (liq < sl) if direction > 0 else (liq > sl)
    return {"huong": "LONG" if direction > 0 else "SHORT", "vao": entry, "sl": sl, "tp": tp, "rr": setup_cfg["rr"],
            "rui_ro_pct_gia": risk / entry * 100, "kl_xau": round(qty, 3), "gia_tri_usdt": notional, "don_bay": lev,
            "ky_quy_usdt": notional / lev, "rui_ro_usdt": qty * risk + notional * cost_pct,
            "loi_muc_tieu_usdt": qty * setup_cfg["rr"] * risk - notional * cost_pct,
            "phi_khu_hoi_usdt": notional * cost_pct, "gia_thanh_ly_uoc_tinh": liq, "thanh_ly_an_toan": liq_safe,
            "giam_khoi_luong": giam_kl}


# ---------------------------------------------------------------- vĩ mô
def pct(a, b):
    return None if a is None or not b else (a / b - 1) * 100


def series_change(vals, days):
    """vals: list (ngày, giá trị) tăng dần. Thay đổi so với `days` phiên trước (không tính ô trống)."""
    if len(vals) <= days:
        return None
    return vals[-1][1] - vals[-1 - days][1]


def rolling_corr(x, y):
    n = len(x)
    if n < 20:
        return None
    mx, my = sum(x) / n, sum(y) / n
    sx = math.sqrt(sum((a - mx) ** 2 for a in x))
    sy = math.sqrt(sum((b - my) ** 2 for b in y))
    return None if not sx or not sy else sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy)


def macro_regime(gold_daily, ry, usd, n=60):
    """Tương quan 60 phiên gần nhất: lợi nhuận vàng ngày vs Δ lãi suất thực, vs % thay đổi USD (cùng ngày – chỉ mô tả, không dự báo)."""
    g = {d: v for d, v in gold_daily}
    days = [d for d, _ in ry if d in g and d in dict(usd)]
    ud = dict(usd)
    rd = dict(ry)
    days = days[-(n + 1):]
    if len(days) < 21:
        return {"corr_lai_suat_thuc": None, "corr_usd": None, "so_phien": len(days)}
    gr = [math.log(g[b] / g[a]) for a, b in zip(days, days[1:])]
    rr = [rd[b] - rd[a] for a, b in zip(days, days[1:])]
    uu = [math.log(ud[b] / ud[a]) for a, b in zip(days, days[1:])]
    return {"corr_lai_suat_thuc": rolling_corr(gr, rr), "corr_usd": rolling_corr(gr, uu), "so_phien": len(gr)}
