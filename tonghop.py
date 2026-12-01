# -*- coding: utf-8 -*-
"""
KẾT LUẬN CUỐI CÙNG – gộp 3 bộ phân tích thành một kết luận duy nhất cho mỗi coin.

Mỗi bộ là một "phiếu" độc lập, theo đúng luật ra quyết định của chính nó:
  1. Bộ quét chính (scanner + đa khung + Wyckoff + nến + sổ lệnh/dòng tiền):
       LONG khi coin nằm trong danh sách SẮP TĂNG với nhãn MẠNH/CÂN NHẮC LONG, không cờ đỏ, hướng kỹ thuật không ngược;
       SHORT tương tự với danh sách SUY YẾU. Độ mạnh = điểm tổng hợp / 100 (đã xác nhận: cộng thêm).
  2. Bộ 6 tiêu chí: LONG/SHORT khi một chiều đạt >= 4/6, trạng thái CÓ THỂ VÀO và hơn hẳn chiều kia. Độ mạnh = điểm / 6.
  3. Bộ quyết định Long/Short (5 module theo tài liệu kiến trúc): LONG/SHORT khi vượt ngưỡng và không bị phủ quyết.
       Độ mạnh = |tổng điểm| / 50 (tối đa 1); có thiết lập đang chờ / tín hiệu đã kích hoạt: cộng thêm.
Kết luận:
  MẠNH     3/3 phiếu cùng hướng, không phiếu ngược
  KHÁ      2/3 phiếu cùng hướng, không phiếu ngược
  THEO DÕI 1 phiếu, không phiếu ngược (hoặc bị rủi ro chung giới hạn)
  MÂU THUẪN có phiếu cả hai hướng  -> đứng ngoài
  ĐỨNG NGOÀI không phiếu nào
Rủi ro chung (giới hạn tối đa ở THEO DÕI): BTC chặn hướng altcoin, rủi ro tin vĩ mô, biến động cực đoan, cờ đỏ của bộ quét.
Điểm tổng hợp (-100..+100) = trung bình có dấu của độ mạnh các phiếu (chỉ để xếp hạng, không phải xác suất).
Phương án lệnh: ưu tiên bộ Long/Short (điểm sai + mục tiêu theo cấu trúc), sau đó 6 tiêu chí, sau đó bộ quét chính –
chỉ lấy phương án của bộ có phiếu cùng hướng kết luận.
"""
import time

TEN = {"chinh": "Bộ quét chính", "q6": "6 tiêu chí", "ls": "Long/Short"}
MUC = ["ĐỨNG NGOÀI", "MÂU THUẪN", "THEO DÕI", "KHÁ", "MẠNH"]
RUI_RO_CHUNG = ("BTC", "còn dưới 2 giờ", "biến động cực đoan")


def _f(x, d=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def vote_main(rows_by_mode):
    """Phiếu bộ quét chính cho từng coin. rows_by_mode: {'short': [row], 'pump': [row]}."""
    out = {}
    for mode, rows in (rows_by_mode or {}).items():
        sg = 1 if mode == "pump" else -1
        for r in rows or []:
            sym = r.get("symbol")
            label = str(r.get("ket_luan") or "")
            hd = _f(r.get("huong_diem"), 0.0)
            ok = (("MẠNH" in label) or ("CÂN NHẮC" in label)) and not r.get("danger") and hd * sg > -15
            v = {"phieu": sg if ok else 0, "nghieng": (1 if hd > 0 else -1) if abs(hd) >= 15 else 0, "do_manh": min(1.0, (_f(r.get("score"), 0) / 100) + (0.15 if r.get("xac_nhan") else 0)),
                 "nhan": label or "–", "diem": _f(r.get("score")), "huong_ky_thuat": hd, "co_do": bool(r.get("danger")),
                 "xac_nhan": bool(r.get("xac_nhan")), "ke_hoach": r.get("plan"), "danh_sach": "SẮP TĂNG" if sg > 0 else "SUY YẾU",
                 "ly_do": [x.strip() for x in str(r.get("explanation") or "").split(";") if x.strip()][:4],
                 "gia": _f(r.get("price")), "pct24": _f(r.get("change_24h"))}
            old = out.get(sym)
            if old and old["phieu"] and v["phieu"] and old["phieu"] != v["phieu"]:
                keep = v if v["do_manh"] > old["do_manh"] else old
                out[sym] = dict(keep, phieu=0)   # có trong cả hai danh sách với nhãn tốt: tự mâu thuẫn -> không bỏ phiếu
            elif old is None or (v["phieu"] and (not old["phieu"] or v["do_manh"] > old["do_manh"])):
                out[sym] = v
    return out


def vote_q6(rows):
    """Phiếu bộ 6 tiêu chí. rows: các dòng của quet6.scoring.rows (đã có trang_thai, ve)."""
    out = {}
    for r in rows or []:
        a = r["a"]
        sym = a["coin"]
        side = r["huong"]
        sides = a.get("side") or {}
        other = (sides.get("SHORT" if side == "LONG" else "LONG") or {}).get("diem", 0)
        ok = r.get("trang_thai") == "CÓ THỂ VÀO" and r["diem"] >= 4 and r["diem"] > other
        v = {"phieu": (1 if side == "LONG" else -1) if ok else 0,
             "nghieng": ((1 if side == "LONG" else -1) if r["diem"] >= 4 and r["diem"] > other else 0), "do_manh": r["diem"] / 6, "diem": r["diem"],
             "huong": side, "trang_thai": r.get("trang_thai"), "tieu_chi": [bool(r["s"]["tieu_chi"][i]) for i in range(1, 7)],
             "ke_hoach": r["s"].get("ke_hoach"), "ve": r.get("ve"), "canh_bao": r.get("canh_bao", []) + r.get("bo_qua", []),
             "gia": a.get("gia"), "pct24": a.get("pct24"), "funding": a.get("funding"), "oi24": a.get("oi24")}
        old = out.get(sym)
        if old is None or v["diem"] > old["diem"]:
            out[sym] = v
    return out


def vote_ls(ls_out):
    """Phiếu bộ quyết định Long/Short (từ moi_nhat.json của longshort)."""
    out = {}
    if not ls_out:
        return out
    active = {s["symbol"]: s for s in ls_out.get("setups") or [] if s.get("status") == "CHỜ"}
    recent = {}
    for s in ls_out.get("signals") or []:
        if ls_out.get("time", 0) - (s.get("ts") or 0) < 6 * 3_600_000:
            recent.setdefault(s["symbol"], s)
    for r in ls_out.get("rows") or []:
        sym = r["sym"]
        phieu = 1 if r["ket_luan"] == "LONG" else -1 if r["ket_luan"] == "SHORT" else 0
        st = "TÍN HIỆU" if sym in recent else "CHỜ KÍCH HOẠT" if sym in active else None
        bonus = 0.25 if st == "TÍN HIỆU" else 0.1 if st else 0.0
        out[sym] = {"phieu": phieu, "nghieng": (1 if r["tong"] > 0 else -1) if abs(r["tong"]) >= 12.5 else 0, "do_manh": min(1.0, abs(r["tong"]) / 50 + bonus) if phieu else abs(r["tong"]) / 50,
                    "tong": r["tong"], "ket_luan": r["ket_luan"], "phu_quyet": r.get("phu_quyet") or [],
                    "modules": {m: v["diem"] for m, v in (r.get("modules") or {}).items()},
                    "ly_do": {m: v["ly_do"] for m, v in (r.get("modules") or {}).items()},
                    "che_do": r.get("che_do"), "kieu": r.get("kieu"), "trang_thai": st,
                    "hang": (recent.get(sym) or {}).get("grade"), "ke_hoach": r.get("ke_hoach"),
                    "phan_bien": r.get("phan_bien") or [], "gia": r.get("gia"),
                    "pct24": (r.get("ticker") or {}).get("pct24"), "nong": r.get("nong"),
                    "btc_chan": any(str(x).startswith("BTC") for x in r.get("phu_quyet") or [])}
    return out


def common_risk(sym, d, ls_v, main_v):
    """Rủi ro chung giới hạn kết luận ở THEO DÕI."""
    out = []
    if ls_v:
        for x in ls_v.get("phu_quyet") or []:
            if str(x).startswith(RUI_RO_CHUNG):
                if str(x).startswith("BTC") and ("Long" in x) != (d > 0):
                    continue          # BTC chặn chiều kia, không liên quan
                out.append(x)
    if main_v and main_v.get("co_do") and main_v.get("danh_sach") == ("SẮP TĂNG" if d > 0 else "SUY YẾU"):
        out.append("bộ quét chính có cờ đỏ cho chiều này")
    return out


def plan_for(d, ls_v, q6_v, main_v):
    """Phương án lệnh của bộ có phiếu cùng hướng (ưu tiên Long/Short -> 6 tiêu chí -> bộ quét chính)."""
    if ls_v and ls_v["phieu"] == d and ls_v.get("ke_hoach"):
        p = ls_v["ke_hoach"]
        return {"nguon": TEN["ls"], "vao": p["vao"], "vung": list(p.get("vung_vao") or [p["vao"], p["vao"]]),
                "sl": p["stop"], "tp1": p["muc_tieu"], "tp2": None, "rr": p["rr"], "kl_coin": p["kl_coin"],
                "kl_usdt": p["kl_usdt"], "don_bay": p["don_bay"], "ky_quy": p["ky_quy"], "rui_ro_usdt": p["rui_ro_usdt"],
                "sl_pct": p["rui_ro_pct"], "diem_sai": p.get("diem_sai"),
                "quan_ly": "Chốt toàn bộ ở mục tiêu (biên vùng / cụm thanh lý); mất hiệu lực khi giá vượt điểm sai."}
    if q6_v and q6_v["phieu"] == d and q6_v.get("ke_hoach"):
        p, ve = q6_v["ke_hoach"], q6_v.get("ve") or {}
        return {"nguon": TEN["q6"], "vao": p["vao"], "vung": list(p["vung_vao"]), "sl": p["sl"], "tp1": p["tp1"],
                "tp2": p["tp2"], "rr": p["rr2"], "kl_coin": p["kl_coin"], "kl_usdt": p["kl_usdt"],
                "don_bay": ve.get("don_bay"), "ky_quy": ve.get("ky_quy"), "rui_ro_usdt": p["rui_ro_usdt"],
                "sl_pct": p["rui_ro_pct"], "diem_sai": None,
                "quan_ly": "Chạm TP1 (1R): chốt 50% và dời SL về giá vào; phần còn lại chốt ở TP2 (2R)."}
    if main_v and main_v["phieu"] == d and main_v.get("ke_hoach"):
        p = main_v["ke_hoach"]
        return {"nguon": TEN["chinh"], "vao": p.get("entry"), "vung": [p.get("entry_lo"), p.get("entry_hi")],
                "sl": p.get("sl"), "tp1": p.get("tp1"), "tp2": p.get("tp2"), "rr": p.get("rr1"), "kl_coin": None,
                "kl_usdt": None, "don_bay": None, "ky_quy": None, "rui_ro_usdt": None, "sl_pct": p.get("sl_pct"),
                "diem_sai": None, "quan_ly": "Chạm TP1: chốt 50% và dời SL về giá vào; phần còn lại ở TP2."}
    return None


def unify(main_rows=None, q6_rows=None, ls_out=None, now_ms=None):
    """Gộp 3 bộ thành kết luận cuối cùng cho mọi coin có ít nhất một bộ phân tích."""
    return unify_votes(vote_main(main_rows), vote_q6(q6_rows), vote_ls(ls_out), now_ms)


def unify_votes(vm, vq, vl, now_ms=None, meta=None):
    """Như unify() nhưng nhận sẵn phiếu của từng bộ (để lưu phiếu ra file và gộp lại sau khi mở lại phần mềm)."""
    vm, vq, vl = vm or {}, vq or {}, vl or {}
    syms = set(vm) | set(vq) | set(vl)
    rows = []
    for sym in syms:
        votes = {"chinh": vm.get(sym), "q6": vq.get(sym), "ls": vl.get(sym)}
        have = {k: v for k, v in votes.items() if v is not None}
        longs = [k for k, v in have.items() if v["phieu"] > 0]
        shorts = [k for k, v in have.items() if v["phieu"] < 0]
        if longs and shorts:
            d, muc = 0, "MÂU THUẪN"
        elif longs or shorts:
            d = 1 if longs else -1
            n = len(longs or shorts)
            muc = "MẠNH" if n == 3 else "KHÁ" if n == 2 else "THEO DÕI"
        else:
            d, muc = 0, "ĐỨNG NGOÀI"
        risks = common_risk(sym, d, votes["ls"], votes["chinh"]) if d else []
        if d:                                  # bộ không bỏ phiếu nhưng đang NGHIÊNG NGƯỢC chiều -> không cho MẠNH / KHÁ
            for k, v in have.items():
                if not v["phieu"] and v.get("nghieng") == -d:
                    risks.append(f"{TEN[k]} đang nghiêng ngược chiều")
        if risks and muc in ("MẠNH", "KHÁ"):
            muc = "THEO DÕI"
        signed = [v["phieu"] * v["do_manh"] if v["phieu"] else 0.0 for v in have.values()]
        score = round(sum(signed) / 3 * 100, 1)          # chia 3: bộ không phân tích coin này coi như không bỏ phiếu
        price = next((v.get("gia") for v in (votes["ls"], votes["q6"], votes["chinh"]) if v and v.get("gia")), None)
        p24 = next((v.get("pct24") for v in (votes["ls"], votes["q6"], votes["chinh"]) if v and v.get("pct24") is not None), None)
        reasons = []
        if votes["ls"] and votes["ls"]["phieu"] == d and d:
            lr = votes["ls"]["ly_do"]
            for m in ("wyckoff", "phai_sinh", "order_flow", "coin_nong", "btc"):
                if (votes["ls"]["modules"].get(m) or 0) * d > 0 and lr.get(m):
                    reasons.append(lr[m][0])
        if votes["chinh"] and votes["chinh"]["phieu"] == d and d:
            reasons += votes["chinh"]["ly_do"][:2]
        if votes["q6"] and votes["q6"]["phieu"] == d and d:
            names = ["Xu hướng 1d/4h", "Sát hỗ trợ/kháng cự", "OI xác nhận", "Funding", "Phá cấu trúc/phân kỳ 1h", "R:R ≥ 2"]
            got = [names[i] for i, ok in enumerate(votes["q6"]["tieu_chi"]) if ok]
            reasons.append(f"6 tiêu chí: {votes['q6']['diem']}/6 ({', '.join(got)})")
        rows.append({"sym": sym, "huong": d, "ket_luan": ("LONG" if d > 0 else "SHORT") if d else "ĐỨNG NGOÀI",
                     "muc": muc, "bac": MUC.index(muc), "diem": score, "so_phieu": len(longs or shorts) if d else 0,
                     "so_bo": len(have), "phieu": votes, "rui_ro": risks, "ly_do": reasons[:5],
                     "ke_hoach": plan_for(d, votes["ls"], votes["q6"], votes["chinh"]) if d else None,
                     "gia": price, "pct24": p24})
    order = {"MẠNH": 0, "KHÁ": 1, "THEO DÕI": 2, "MÂU THUẪN": 3, "ĐỨNG NGOÀI": 4}
    rows.sort(key=lambda r: (order[r["muc"]], -abs(r["diem"])))
    counts = {m: sum(1 for r in rows if r["muc"] == m) for m in MUC}
    return {"time": now_ms or int(time.time() * 1000), "rows": rows, "dem": counts,
            "co": {"chinh": bool(vm), "q6": bool(vq) or bool((meta or {}).get("q6")), "ls": bool(vl)}, "meta": meta or {}}


def widget_items(out, first_seen=None, fresh=()):
    """Dòng cho bảng tín hiệu (cùng dạng với app.widget_item): các coin kết luận MẠNH / KHÁ."""
    items = []
    for r in out["rows"]:
        if r["muc"] not in ("MẠNH", "KHÁ") or not r["huong"]:
            continue
        p = r.get("ke_hoach") or {}
        side = "LONG" if r["huong"] > 0 else "SHORT"
        vung = [x for x in (p.get("vung") or [p.get("vao")]) if x is not None] or [None]
        lo_, hi_ = (min(vung), max(vung)) if vung[0] is not None else (None, None)
        items.append({"symbol": r["sym"], "side": side, "score": round(abs(r["diem"])),
                      "ket_luan": f"{r['muc']} · {r['so_phieu']}/3 bộ", "huong": None, "price": r.get("gia"),
                      "first_ts": (first_seen or {}).get(f"{r['sym']}|{side}"), "new": (r["sym"], side) in set(fresh),
                      "plan": {"entry_lo": lo_, "entry_hi": hi_, "entry": p.get("vao"), "sl": p.get("sl"),
                               "sl_pct": p.get("sl_pct"), "tp1": p.get("tp1"), "tp2": p.get("tp2") or p.get("tp1"),
                               "rr1": p.get("rr"), "rr2": p.get("rr")} if p else None})
    return items


def notify_row(r):
    """Dòng giả lập theo định dạng signals.message / signals.notify để dùng chung các kênh báo."""
    w = widget_items({"rows": [r]})[0]
    return {"symbol": r["sym"], "score": abs(r["diem"]), "ket_luan": f"KẾT LUẬN {w['side']} {r['muc']} ({r['so_phieu']}/3 bộ đồng ý)",
            "huong": None, "plan": w["plan"], "price": r.get("gia")}
