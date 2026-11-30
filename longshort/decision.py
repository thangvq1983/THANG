# -*- coding: utf-8 -*-
"""
Bộ quyết định + các lớp tăng độ chắc chắn (theo tài liệu kiến trúc).

  Bước 1  cộng điểm 5 module theo trọng số (coin thường / coin đang tăng nóng)
  Bước 2  đồng thuận: >= 3 module cùng dấu tổng; không module nào ngược dấu vượt quá 50
  Bước 3  phủ quyết (chỉ cần một điều kiện là Đứng ngoài): rủi ro tin, dữ liệu trễ/thiếu, thanh khoản thấp,
          BTC < -50 chặn Long altcoin / > +50 chặn Short altcoin (trừ coin nóng đã kích hoạt), R:R sau phí < 2,
          chạm giới hạn lỗ ngày / số vị thế
  Bước 4  so ngưỡng: >= +60 Long, <= -60 Short, ở giữa Đứng ngoài
  Bước 5  phương án lệnh (risk.plan)
  Lớp 1   chế độ thị trường (H4): xu hướng (ADX > 25 + đỉnh đáy cùng chiều) / đi ngang (ADX < 20, giá trong biên) /
          biến động cực đoan (ATR trên phân vị 95 của 90 ngày -> Đứng ngoài, trừ coin nóng đã đủ dấu hiệu)
  Lớp 2   đa khung: D1 cho hướng (không ngược D1, trừ khi D1 ở pha C/D của vùng đảo chiều), H4 cấu trúc, H1 kích hoạt
  Lớp 3   tổng điểm vượt ngưỡng chỉ tạo THIẾT LẬP (Chờ); tín hiệu phát khi có NẾN KÍCH HOẠT H1; hết hạn sau 6 nến H1
  Lớp 4   xếp hạng A / B / C
  Lớp 5   hiệu chuẩn xác suất: tra kho tín hiệu quá khứ cùng loại (calibrate.py)
  Lớp 6   phản biện tự động: từ 2 phản biện trở lên thì hạ một hạng
"""
from longshort import features as F
from longshort import risk
from longshort.modules import btc_context, derivatives, orderflow, pump_short, wyckoff

MODS = ("btc", "wyckoff", "phai_sinh", "order_flow", "coin_nong")
TEN = {"btc": "Bối cảnh BTC", "wyckoff": "Wyckoff", "phai_sinh": "Phái sinh", "order_flow": "Order flow",
       "coin_nong": "Coin tăng nóng"}


def sign(x):
    return (x > 0) - (x < 0)


def regime(snap, wy, cfg):
    """Chế độ thị trường trên H4."""
    P = cfg["che_do"]
    k4 = snap["k4h"]
    ax = F.adx(k4, cfg["dac_trung"]["adx"])
    st = F.structure(k4, 3, 3)
    a = F.atr(k4, 14)
    hist = [x for x in a[-541:-1] if x is not None]
    ap = F.percentile_rank(hist, a[-1]) if len(hist) >= 100 and a[-1] else None
    wd = wy.get("chi_tiet") or {}
    price = k4[-1]["c"]
    in_range = wd.get("bien_duoi") is not None and wd["bien_duoi"] <= price <= wd["bien_tren"]
    det = {"adx": ax, "atr_phan_vi": ap, "cau_truc": st["xu_huong"], "trong_bien": in_range}
    if ap is not None and ap > P["atr_cuc_doan_phan_vi"]:
        return "cuc_doan", det
    if ax is not None and ax > P["adx_xu_huong"] and st["xu_huong"] in ("tang", "giam"):
        return ("xu_huong_tang" if st["xu_huong"] == "tang" else "xu_huong_giam"), det
    if ax is not None and ax < P["adx_di_ngang"] and in_range:
        return "di_ngang", det
    return "khong_ro", det


REGIME_VN = {"xu_huong_tang": "Xu hướng tăng", "xu_huong_giam": "Xu hướng giảm", "di_ngang": "Đi ngang",
             "cuc_doan": "Biến động cực đoan", "khong_ro": "Chưa rõ"}


def tf_dir(cs):
    tf = F.trend_frame(cs)
    if tf["tren"] and tf["cau_truc"] != "giam":
        return 1
    if tf["duoi"] and tf["cau_truc"] != "tang":
        return -1
    return 0


def d1_reversal(snap, cfg, direction):
    """D1 đang ở pha C hoặc D của vùng đảo chiều theo hướng lệnh (ngoại lệ cho luật không ngược D1)."""
    k1d = snap["k1d"]
    atr_d1 = F.last(F.atr(k1d, 14))
    P = cfg["wyckoff"]
    st = wyckoff.detect(k1d if direction > 0 else wyckoff.mirror(k1d), atr_d1, P, lookback=200)
    return bool(st and st["pha"] in ("C", "D"))


def analyze(snap, btc_snap, cfg, now_ms=None, journal_ctx=None, btc_mod=None, force_dir=None, nguong=None):
    """Chấm điểm 5 module + bộ quyết định cho một coin tại thời điểm hiện tại (chỉ dữ liệu đã đóng).
    btc_mod: kết quả module BTC đã tính sẵn cho giờ này (dùng chung cho mọi coin).
    force_dir: chấm theo hướng của một thiết lập đang chờ (khi kiểm tra nến kích hoạt)."""
    Q = cfg["quyet_dinh"]
    wy = wyckoff.score(snap, cfg)
    wd = wy.get("chi_tiet") or {}
    hs, ls = F.key_levels(snap["k4h"], 3, 4)
    keys = [x for x in (wd.get("bien_duoi"), wd.get("bien_tren")) if x] + hs + ls
    mods = {"btc": btc_mod or btc_context.score(btc_snap, cfg, now_ms), "wyckoff": wy,
            "phai_sinh": derivatives.score(snap, cfg), "order_flow": orderflow.score(snap, cfg, keys),
            "coin_nong": pump_short.score(snap, cfg)}
    hot_det = mods["coin_nong"]["chi_tiet"]
    hot = bool(hot_det.get("trong_danh_sach"))
    W = Q["trong_so_nong"] if hot else Q["trong_so_thuong"]
    total = sum(W[m] * mods[m]["diem"] for m in MODS)
    reg, reg_det = regime(snap, wy, cfg)
    d = sign(total) if abs(total) >= min(Q["nguong_long"], -Q["nguong_short"]) else 0
    lo_th, sh_th = (nguong, -nguong) if nguong else (Q["nguong_long"], Q["nguong_short"])
    direction = 1 if total >= lo_th else -1 if total <= sh_th else 0
    if force_dir:
        direction = force_dir
    vetoes, notes = [], []
    # Bước 2: đồng thuận
    ref = direction or sign(total)
    same = [m for m in MODS if sign(mods[m]["diem"]) == ref and mods[m]["diem"] != 0]
    opp = [m for m in MODS if sign(mods[m]["diem"]) == -ref and abs(mods[m]["diem"]) > Q["nguoc_dau_toi_da"]]
    consensus = len(same) >= Q["dong_thuan_toi_thieu"] and not opp
    # Bước 3: phủ quyết
    if mods["btc"]["chi_tiet"].get("rui_ro_tin"):
        vetoes.append("còn dưới 2 giờ tới tin vĩ mô lớn")
    if Q.get("phu_quyet_thieu_du_lieu", True):
        miss = [TEN[m] for m in MODS if not mods[m]["du_lieu_du"]]
        if miss:
            vetoes.append("thiếu dữ liệu: " + ", ".join(miss))
    if snap.get("tre"):
        vetoes.append("dữ liệu bị trễ: " + snap["tre"])
    tk = snap.get("ticker") or {}
    if tk.get("vol24") is not None and tk["vol24"] < cfg["du_lieu"]["khoi_luong_24h_toi_thieu"]:
        vetoes.append(f"thanh khoản thấp ({tk['vol24'] / 1e6:.1f}M USDT/24h)")
    is_btc = snap.get("sym") == "BTCUSDT"
    bs = mods["btc"]["diem"]
    if not is_btc and direction > 0 and bs < -Q["btc_chan"]:
        vetoes.append(f"BTC {bs:+d} < −{Q['btc_chan']}: chặn Long altcoin")
    if not is_btc and direction < 0 and bs > Q["btc_chan"] and not hot_det.get("kich_hoat"):
        vetoes.append(f"BTC {bs:+d} > +{Q['btc_chan']}: chặn Short altcoin")
    if reg == "cuc_doan" and not hot_det.get("kich_hoat"):
        vetoes.append("biến động cực đoan (ATR H4 trên phân vị 95 của 90 ngày)")
    lim = risk.limits_veto(journal_ctx, cfg)
    if lim:
        vetoes.append(lim)
    # Lớp 2: đa khung
    d1, h4, h1 = tf_dir(snap["k1d"]), tf_dir(snap["k4h"]), tf_dir(snap["k1h"])
    mtf_ok = True
    if direction:
        if d1 == -direction and not d1_reversal(snap, cfg, direction):
            vetoes.append("ngược xu hướng D1")
            mtf_ok = False
        if h4 == -direction and h1 == -direction:
            vetoes.append("ba khung mâu thuẫn (H4 và H1 đều ngược hướng)")
            mtf_ok = False
    # Bước 5: phương án lệnh
    liq = []
    if snap.get("oi") and len(snap["oi"]) >= 10:
        lv = F.liquidation_map(snap["k1h"], snap["oi"], {int(k): v for k, v in cfg["ban_do_thanh_ly"]["don_bay"].items()},
                               cfg["rui_ro"]["ty_le_ky_quy_duy_tri"], cfg["ban_do_thanh_ly"]["so_gio"])
        liq = F.liq_clusters(lv, snap["k1h"][-1]["c"])
    pl = risk.plan(direction, snap, wy, liq, cfg, hot) if direction else None
    if direction:
        if not pl:
            vetoes.append("không xác định được điểm sai / mục tiêu")
        elif pl["rr"] < Q["rr_toi_thieu"]:
            vetoes.append(f"R:R sau phí + funding {pl['rr']:.2f} < {Q['rr_toi_thieu']:g}")
    if direction and not force_dir and not consensus:
        vetoes.append(f"chưa đồng thuận ({len(same)} module cùng dấu"
                      + (f", {', '.join(TEN[m] for m in opp)} ngược mạnh" if opp else "") + ")")
    ket_luan = ("LONG" if direction > 0 else "SHORT") if direction and not vetoes else "ĐỨNG NGOÀI"
    # đúng chế độ thị trường
    regime_ok = False
    if direction:
        if reg in ("xu_huong_tang", "xu_huong_giam"):
            regime_ok = (reg == "xu_huong_tang") == (direction > 0)
        elif reg == "di_ngang":
            atr4 = F.last(F.atr(snap["k4h"], 14)) or 0
            p = snap["k4h"][-1]["c"]
            edge = wd.get("bien_duoi") if direction > 0 else wd.get("bien_tren")
            regime_ok = edge is not None and abs(p - edge) <= atr4
        elif reg == "cuc_doan":
            regime_ok = bool(hot_det.get("kich_hoat")) and direction < 0
    counters = counter_args(direction, snap, btc_snap, mods, liq, pl, cfg) if direction else []
    four_same = direction and all(sign(mods[m]["diem"]) == direction for m in ("btc", "wyckoff", "phai_sinh", "order_flow"))
    setup_type = setup_kind(wd, hot_det, direction)
    return {"sym": snap.get("sym"), "t": now_ms, "gia": snap["k1h"][-1]["c"], "tong": round(total, 1), "huong": direction,
            "ket_luan": ket_luan, "phu_quyet": vetoes, "modules": mods, "trong_so": W, "nong": hot,
            "che_do": reg, "che_do_ct": reg_det, "da_khung": {"D1": d1, "H4": h4, "H1": h1, "ok": mtf_ok},
            "dong_thuan": consensus, "bon_cung_dau": bool(four_same), "dung_che_do": regime_ok,
            "phan_bien": counters, "ke_hoach": pl, "cum_thanh_ly": liq, "kieu": setup_type, "ghi_chu": notes,
            "ticker": tk, "_d": d}


def setup_kind(wd, hot_det, direction):
    if direction < 0 and hot_det.get("kich_hoat"):
        return "coin_nong"
    names = [e["ten"] for e in wd.get("su_kien") or []]
    for k in ("LPS", "LPSY", "Spring", "UTAD", "SOS", "SOW", "Đáy cao dần", "Đỉnh thấp dần"):
        if names and names[-1] == k:
            return k
    if wd.get("pha") == "B":
        return "pha_B"
    return "khac"


def counter_args(direction, snap, btc_snap, mods, liq, pl, cfg):
    """Phản biện tự động: bằng chứng chống lại chính tín hiệu."""
    out = []
    k1h = snap["k1h"]
    price = k1h[-1]["c"]
    atr1 = F.last(F.atr(k1h, 14)) or 0
    for p, usd, s in F.big_clusters(liq):
        behind = (s == "long" and direction > 0 and price - atr1 <= p < price) or \
                 (s == "short" and direction < 0 and price < p <= price + atr1)
        if behind:
            out.append(f"Cụm thanh lý {s} lớn (~{usd / 1e6:.1f}M USDT) ở {p:.6g}, sau lưng lệnh trong 1 ATR – giá dễ bị hút về đó")
            break
    dep = snap.get("depth")
    if dep and pl:
        side = dep.get("asks" if direction > 0 else "bids") or []
        sizes = [float(q) * float(px) for px, q in side]
        if sizes:
            med = F.quantile(sizes, 50) or 0
            for (px, q), usd in zip(side, sizes):
                px = float(px)
                between = (price < px < pl["muc_tieu"]) if direction > 0 else (pl["muc_tieu"] < px < price)
                if between and med and usd >= 8 * med and usd >= 100_000:
                    out.append(f"Tường lệnh lớn {usd / 1e3:.0f}K USDT ở {px:.6g} chắn giữa điểm vào và mục tiêu")
                    break
    fp = mods["phai_sinh"]["chi_tiet"].get("funding_phan_vi")
    if fp is not None and ((direction > 0 and fp > 95) or (direction < 0 and fp < 5)):
        out.append(f"Funding ở phân vị {fp:.0f} – phe {'long' if direction > 0 else 'short'} đang trả phí cực cao")
    of = mods["order_flow"]["chi_tiet"]
    fut, spot = of.get("cvd_futures_8h"), of.get("cvd_spot_8h")
    if fut is not None and spot is not None and sign(fut) == direction and sign(spot) == -direction:
        out.append("CVD futures xác nhận nhưng CVD spot đi ngược – lực chủ yếu từ phái sinh")
    if btc_snap and snap.get("sym") != "BTCUSDT" and len(btc_snap.get("k4h") or []) > 30:
        b4 = btc_snap["k4h"]
        a4 = F.last(F.atr(b4, 14)) or 0
        bp = b4[-1]["c"]
        bh, bl = F.key_levels(b4, 3, 3)
        near = [x for x in bh + bl if abs(bp - x) <= 0.5 * a4]
        if near:
            out.append(f"BTC đang sát vùng then chốt {near[0]:.0f} – sắp có biến động lớn")
    return out


# ---------------------------------------------------------------- thiết lập & nến kích hoạt
def trigger(direction, snap, setup):
    """Nến H1 vừa đóng có phải nến kích hoạt? (phải đủ cả ba điều kiện theo tài liệu)"""
    k1h = snap["k1h"]
    c = k1h[-1]
    lvl = setup.get("bien")
    sweep = setup.get("nen_quet")
    s1h = snap.get("s1h") or []
    spot_d = F.delta(s1h[-1]) if s1h and s1h[-1]["t"] == c["t"] else F.delta(c)
    oi = sorted(snap.get("oi") or [])
    oi_up = len(oi) >= 2 and oi[-1][1] > oi[-2][1]
    lq = snap.get("liq") or {}
    if c["T"] <= setup.get("t", 0) or c["t"] == setup.get("nen_da_xet"):
        return False          # chỉ nến H1 đóng SAU khi tạo thiết lập, và mỗi nến chỉ xét một lần
    if direction > 0:
        back = (lvl is not None and c["c"] > lvl and min(x["l"] for x in k1h[-6:]) < lvl) or \
               (sweep is not None and c["c"] > sweep)
        pr = F.percentile_rank(lq["long"][:-1], lq["long"][-1]) if lq.get("long") and len(lq["long"]) > 24 else None
        new_long_liq = pr is not None and pr > 95
        return bool(back and spot_d > 0 and not new_long_liq)
    back = (lvl is not None and c["c"] < lvl and max(x["h"] for x in k1h[-6:]) > lvl) or \
           (sweep is not None and c["c"] < sweep)
    oi_with_price = oi_up and c["c"] > c["o"]
    return bool(back and spot_d < 0 and not oi_with_price)


def new_setup(res, snap, cfg):
    """Tạo thiết lập (trạng thái Chờ) từ kết quả analyze đã vượt ngưỡng."""
    k1h = snap["k1h"]
    wd = res["modules"]["wyckoff"]["chi_tiet"]
    d = res["huong"]
    win = k1h[-6:]
    if d > 0:
        sw = min(win, key=lambda x: x["l"])
        lvl = wd.get("bien_duoi")
        sweep = sw["h"]
    else:
        sw = max(win, key=lambda x: x["h"])
        lvl = wd.get("bien_tren")
        sweep = sw["l"]
    return {"sym": res["sym"], "huong": d, "t": res["t"], "het_han": res["t"] + cfg["quyet_dinh"]["het_han_nen_h1"] * 3_600_000,
            "bien": lvl, "nen_quet": sweep, "tong": res["tong"], "kieu": res["kieu"], "che_do": res["che_do"],
            "diem_module": {m: res["modules"][m]["diem"] for m in MODS}, "trang_thai": "CHỜ"}


def grade(res, triggered, calib=None, cfg=None):
    """Xếp hạng A/B/C + hiệu chuẩn. Trả về (hạng, các điều kiện thiếu, thống kê nhóm)."""
    miss = []
    if not res["dong_thuan"] or res["ket_luan"] == "ĐỨNG NGOÀI":
        miss.append("tổng điểm / đồng thuận")
    if not res["bon_cung_dau"]:
        miss.append("bốn module chưa cùng dấu")
    if not res["dung_che_do"]:
        miss.append("chưa đúng chế độ thị trường")
    if not res["da_khung"]["ok"] or res["da_khung"]["H1"] == -res["huong"]:
        miss.append("ba khung chưa đồng thuận")
    if not triggered:
        miss.append("chưa có nến kích hoạt")
    g = "A" if not miss else "B" if len(miss) == 1 else "C"
    if len(res["phan_bien"]) >= (cfg or {}).get("xep_hang", {}).get("phan_bien_ha_hang", 2):
        g = {"A": "B", "B": "C", "C": "C"}[g]
    raw = g          # hạng thô (trước hiệu chuẩn) – dùng để tra nhóm trong kho tín hiệu quá khứ
    # hiệu chuẩn: hạng A chỉ khi nhóm cùng loại có >= 50 tín hiệu quá khứ và cận dưới khoảng tin cậy vẫn dương sau phí
    stats = calib.lookup(res["huong"], raw, res["che_do"], res["kieu"]) if calib is not None else None
    need = (cfg or {}).get("xep_hang", {}).get("mau_toi_thieu_hang_a", 50)
    if g == "A" and not (stats and stats["n"] >= need and stats.get("lo") is not None and stats["lo"] > 0):
        g = "B"
        miss.append("nhóm chưa đủ bằng chứng quá khứ cho hạng A")
    return g, miss, stats, raw
