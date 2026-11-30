# -*- coding: utf-8 -*-
"""
BACKTEST THEO SỰ KIỆN cho bộ quyết định Long/Short (theo tài liệu kiến trúc, mục "Backtest và kiểm định").

  - Phát lại dữ liệu lịch sử theo đúng thứ tự thời gian; tại mỗi giờ t chỉ thấy dữ liệu đã có (nến đã đóng trước t).
  - Mỗi giờ: chấm 5 module + bộ quyết định. Vượt ngưỡng + không bị phủ quyết -> THIẾT LẬP (Chờ, hết hạn sau 6 nến H1).
    Mỗi nến H1 tiếp theo: chấm lại theo hướng thiết lập; đủ điều kiện kích hoạt và không bị phủ quyết -> TÍN HIỆU.
  - Tín hiệu vào lệnh ở giá mở nến 15m kế tiếp; thoát ở stop hoặc mục tiêu (cùng nến chạm cả hai: tính stop),
    tối đa 72 giờ. Trừ phí 2 chiều + trượt giá (coin volume < 50M: gấp đôi) + funding thật trong thời gian giữ lệnh.
  - Dữ liệu không có trong lịch sử: luồng thanh lý, sổ lệnh (hai phần này chỉ dùng khi chạy trực tiếp).
Dùng: python -m longshort.backtest --thu-muc <cache> --tu 2026-05-01 --den 2026-10-29 --ra ls_bt.jsonl
"""
import argparse
import bisect
import json
import multiprocessing as mp
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "backtest"))

import yaml  # noqa: E402

import chay  # noqa: E402  (bộ nạp dữ liệu lịch sử dùng chung)
from longshort import decision as Dz  # noqa: E402
from longshort.modules import btc_context  # noqa: E402

H = 3_600_000
CFG = None
BTC_MOD = {}
NGUONG = None   # ngưỡng thử (thấp hơn ngưỡng cấu hình) để có đủ mẫu hiệu chỉnh; tổng điểm được ghi lại để lọc sau


def load_cfg(path=None):
    with open(path or os.path.join(ROOT, "longshort", "config.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def _k(k):
    return {"t": k[0], "o": k[1], "h": k[2], "l": k[3], "c": k[4], "v": k[5], "T": k[6], "qv": k[7], "tbq": k[10]}


def closed(s, iv, t, n, spot=False):
    if spot:
        kt, kl = chay.D[s].get("st", []), chay.D[s].get("sk", [])
    else:
        kt, kl = chay.D[s]["kt"][iv], chay.D[s]["k"][iv]
    i = bisect.bisect_left(kt, t)
    return [_k(k) for k in kl[max(0, i - n - 1):i] if k[6] < t][-n:]


def snapshot(s, t):
    """Dữ liệu công cụ sẽ thấy lúc t (chỉ dữ liệu đã có)."""
    C = CFG["du_lieu"]
    sn = {"sym": s, "now": t}
    for iv, n in C["nen"].items():
        sn["k" + iv] = closed(s, iv, t, n)
    if len(sn["k1h"]) < 200 or len(sn["k4h"]) < 120 or len(sn["k1d"]) < 30 or len(sn["k15m"]) < 300:
        return None
    sn["s1h"] = closed(s, "1h", t, C["nen_spot_1h"], spot=True)
    i = bisect.bisect_right(chay.D[s]["mt"], t)
    m = chay.D[s]["m"][max(0, i - C["oi_1h_diem"]):i]
    sn["oi"] = [(x[0], x[1]) for x in m if x[1]]
    sn["ls_acc"] = [(x[0], x[3]) for x in m[-24:] if x[3]]
    sn["ls_top"] = [(x[0], x[4]) for x in m[-24:] if x[4]]
    fi = bisect.bisect_right(chay.D[s]["ft"], t)
    fr = chay.D[s]["f"][max(0, fi - C["funding_ky"]):fi]
    sn["funding"] = [(x[0], x[2] * 100 * 8 / (x[1] or 8)) for x in fr]
    sn["funding_now"] = sn["funding"][-1][1] if sn["funding"] else None
    k24 = sn["k1h"][-24:]
    sn["ticker"] = {"price": k24[-1]["c"], "pct24": (k24[-1]["c"] / k24[0]["o"] - 1) * 100,
                    "vol24": sum(c["qv"] for c in k24)}
    sn["tre"] = None
    return sn


def btc_snap(t):
    if "BTCUSDT" not in chay.D:
        return None
    return {"sym": "BTCUSDT", "k1d": closed("BTCUSDT", "1d", t, 250), "k4h": closed("BTCUSDT", "4h", t, 600)}


def eligible(s, t):
    C = CFG["du_lieu"]
    d1 = chay.D[s]["k"]["1d"]
    if not d1 or t - d1[0][0] < C["niem_yet_toi_thieu_ngay"] * 86_400_000:
        return False
    tk = chay.ticker(s, t)
    return bool(tk) and tk["quoteVolume"] >= C["khoi_luong_24h_toi_thieu"]


def simulate(s, t, pl, max_h=72):
    """Vào lệnh ở giá mở nến 15m đầu tiên từ t; thoát ở stop / mục tiêu / hết giờ. R đã trừ chi phí."""
    R = CFG["rui_ro"]
    kt = chay.D[s]["kt"]["15m"]
    i = bisect.bisect_left(kt, t)
    fut = [k for k in chay.D[s]["k"]["15m"][i:i + max_h * 4] if k[0] < t + max_h * H]
    if len(fut) < 8:
        return None
    sg = 1 if pl["huong"] == "LONG" else -1
    e = fut[0][1]
    stop, tgt = pl["stop"], pl["muc_tieu"]
    if (stop - e) * sg >= 0 or (tgt - e) * sg <= 0:     # giá đã vượt stop/mục tiêu trước khi vào
        return {"bo_qua": True}
    risk = abs(e - stop)
    res, exit_p, exit_t = "het_gio", fut[-1][4], fut[-1][6]
    for k in fut:
        if (sg > 0 and k[3] <= stop) or (sg < 0 and k[2] >= stop):
            res, exit_p, exit_t = "stop", stop, k[6]
            break
        if (sg > 0 and k[2] >= tgt) or (sg < 0 and k[3] <= tgt):
            res, exit_p, exit_t = "muc_tieu", tgt, k[6]
            break
    gross = sg * (exit_p - e) / risk
    slip = R["truot_gia_pct"] * (2 if pl.get("vol24", 1e12) < 50e6 else 1)
    cost_pct = 2 * (R["phi_moi_chieu_pct"] + slip)
    fi = chay.D[s]["ft"]
    a, b = bisect.bisect_right(fi, t), bisect.bisect_right(fi, exit_t)
    fund_pct = sum(x[2] * 100 for x in chay.D[s]["f"][a:b]) * sg      # long trả funding dương
    net = gross - (cost_pct + fund_pct) / 100 * e / risk
    return {"ket_qua": res, "R": net, "R_tho": gross, "gio_giu": (exit_t - t) / H, "vao": e}


def run_coin(s, ts):
    out = []
    setup = None
    last_sig = {}            # hướng -> thời điểm tín hiệu gần nhất (không tạo lại thiết lập ngay, giống chạy trực tiếp)
    for t in ts:
        if not eligible(s, t):
            setup = None
            continue
        sn = snapshot(s, t)
        if not sn:
            continue
        bmod = BTC_MOD.get(t)
        bs = btc_snap(t) if s != "BTCUSDT" else sn
        if setup:
            if t > setup["het_han"]:
                out.append({"loai": "het_han", "t": t, "s": s, "huong": setup["huong"], "kieu": setup["kieu"]})
                setup = None
            else:
                r2 = Dz.analyze(sn, bs, CFG, t, btc_mod=bmod, force_dir=setup["huong"])
                hard = [v for v in r2["phu_quyet"] if not v.startswith("chưa đồng thuận")]
                if hard and any(x.startswith(("BTC", "ngược", "ba khung", "biến động", "thanh khoản")) for x in hard):
                    out.append({"loai": "huy", "t": t, "s": s, "huong": setup["huong"], "ly_do": hard[0]})
                    setup = None
                    continue
                fired = not hard and Dz.trigger(setup["huong"], sn, setup)
                setup["nen_da_xet"] = sn["k1h"][-1]["t"]
                if fired:
                    _, miss, _, g = Dz.grade(r2, True, None, CFG)    # hạng thô (trước hiệu chuẩn)
                    pl = dict(r2["ke_hoach"], vol24=sn["ticker"]["vol24"])
                    o = simulate(s, t, pl)
                    row = {"loai": "tin_hieu", "t": t, "s": s, "huong": setup["huong"], "hang": g, "thieu": miss,
                           "che_do": r2["che_do"], "kieu": setup["kieu"], "tong": setup["tong"], "tong_kh": r2["tong"],
                           "diem": {m: r2["modules"][m]["diem"] for m in Dz.MODS}, "phan_bien": len(r2["phan_bien"]),
                           "rr": pl["rr"], "rui_ro_pct": pl["rui_ro_pct"], "nong": r2["nong"],
                           "cho_gio": (t - setup["t"]) / H}
                    if o:
                        row.update(o)
                    out.append(row)
                    last_sig[setup["huong"]] = t
                    setup = None
                continue
        r = Dz.analyze(sn, bs, CFG, t, btc_mod=bmod, nguong=NGUONG)
        cool = CFG["quyet_dinh"]["het_han_nen_h1"] * H
        if r["huong"] and r["ket_luan"] != "ĐỨNG NGOÀI" and t - last_sig.get(r["huong"], -10 ** 15) >= cool:
            setup = Dz.new_setup(r, sn, CFG)
            out.append({"loai": "thiet_lap", "t": t, "s": s, "huong": r["huong"], "kieu": r["kieu"], "tong": r["tong"],
                        "che_do": r["che_do"]})
        elif r["huong"]:
            out.append({"loai": "phu_quyet", "t": t, "s": s, "huong": r["huong"], "ly_do": r["phu_quyet"][:2]})
    return out


def _worker(args):
    s, ts = args
    try:
        return run_coin(s, ts)
    except Exception as e:  # một coin lỗi không làm hỏng cả lượt
        return [{"loai": "loi", "s": s, "loi": repr(e)}]


def load_spot(cache):
    for s in chay.D:
        f = os.path.join(cache, "spot", s)
        if os.path.isdir(f):
            kl = chay.load_klines(f)
            for k in kl:      # dữ liệu spot từ 2025 dùng micro giây
                if k[0] > 10 ** 14:
                    k[0] //= 1000
                    k[6] //= 1000
            chay.D[s]["sk"] = kl
            chay.D[s]["st"] = [k[0] for k in kl]


def main():
    global CFG
    ap = argparse.ArgumentParser()
    ap.add_argument("--thu-muc", required=True)
    ap.add_argument("--tu", required=True)
    ap.add_argument("--den", required=True)
    ap.add_argument("--ra", required=True)
    ap.add_argument("--config")
    ap.add_argument("--so-tien-trinh", type=int, default=os.cpu_count())
    ap.add_argument("--nguong-thu", type=float, default=None, help="ngưỡng |tổng điểm| để ghi thiết lập (mặc định: theo config)")
    a = ap.parse_args()
    global NGUONG
    NGUONG = a.nguong_thu
    CFG = load_cfg(a.config)
    t0 = time.time()
    syms = chay.load_all(a.thu_muc)
    load_spot(a.thu_muc)
    print(f"Nạp {len(syms)} coin ({sum(1 for s in chay.D if chay.D[s].get('sk'))} có spot) trong {time.time() - t0:.0f} giây",
          flush=True)
    ts = list(range(chay.ms(a.tu), chay.ms(a.den), H))
    for t in ts:                                   # module BTC tính một lần mỗi giờ, dùng chung
        BTC_MOD[t] = btc_context.score(btc_snap(t), CFG, t)
    print(f"Bối cảnh BTC: {len(ts)} giờ ({time.time() - t0:.0f} giây)", flush=True)
    n = 0
    with open(a.ra, "w") as f, mp.Pool(a.so_tien_trinh) as pool:
        for i, rows in enumerate(pool.imap_unordered(_worker, [(s, ts) for s in syms])):
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                n += r.get("loai") == "tin_hieu"
            print(f"{i + 1}/{len(syms)} coin · {n} tín hiệu · {time.time() - t0:.0f} giây", flush=True)
    print(f"Xong: {n} tín hiệu, {time.time() - t0:.0f} giây")


if __name__ == "__main__":
    main()
