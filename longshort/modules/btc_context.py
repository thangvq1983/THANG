# -*- coding: utf-8 -*-
"""Module 1 – Bối cảnh BTC: xu hướng BTC theo cấu trúc đỉnh-đáy và vị trí giá so với EMA50/200 trên D1 và H4;
cờ "rủi ro tin" khi còn dưới 2 giờ tới một tin vĩ mô lớn (lịch nhập tay trong config)."""
from datetime import datetime, timezone

from longshort import features as F
from longshort.modules import result


def news_flag(now_ms, events, hours):
    """Tin lớn sắp tới trong `hours` giờ. events: ["YYYY-MM-DD HH:MM tên tin"] (giờ UTC)."""
    for ev in events or []:
        try:
            parts = str(ev).split(" ", 2)
            t = datetime.strptime(parts[0] + " " + parts[1], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        except (ValueError, IndexError):
            continue
        dt_h = (t.timestamp() * 1000 - now_ms) / 3_600_000
        if 0 <= dt_h <= hours:
            return f"{parts[2] if len(parts) > 2 else 'tin lớn'} lúc {parts[1]} UTC (còn {dt_h:.1f} giờ)"
    return None


def score(btc, cfg, now_ms=None):
    P = cfg["btc"]
    if not btc or len(btc.get("k1d") or []) < 60 or len(btc.get("k4h") or []) < 60:
        return result(0, ["thiếu dữ liệu BTC"], du=False)
    s, why, det = 0, [], {}
    for name, cs in (("D1", btc["k1d"]), ("H4", btc["k4h"])):
        tf = F.trend_frame(cs)
        det[name] = {"tren_ema": tf["tren"], "duoi_ema": tf["duoi"], "cau_truc": tf["cau_truc"]}
        if tf["tren"]:
            s += P["diem_tren_ema"]
            why.append(f"BTC {name} trên EMA50/200 (+{P['diem_tren_ema']})")
        elif tf["duoi"]:
            s -= P["diem_tren_ema"]
            why.append(f"BTC {name} dưới EMA50/200 (−{P['diem_tren_ema']})")
        if tf["cau_truc"] == "tang":
            s += P["diem_cau_truc"]
            why.append(f"BTC {name} đỉnh-đáy cao dần (+{P['diem_cau_truc']})")
        elif tf["cau_truc"] == "giam":
            s -= P["diem_cau_truc"]
            why.append(f"BTC {name} đỉnh-đáy thấp dần (−{P['diem_cau_truc']})")
    if not why:
        why.append("BTC lưng chừng – không rõ xu hướng (0)")
    flag = news_flag(now_ms, P.get("tin_vi_mo"), P.get("tin_truoc_gio", 2)) if now_ms else None
    det["rui_ro_tin"] = flag
    if flag:
        why.append("⚠ rủi ro tin: " + flag)
    return result(s, why, det)
