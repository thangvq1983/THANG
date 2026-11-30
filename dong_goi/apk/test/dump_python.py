# -*- coding: utf-8 -*-
"""Tải dữ liệu thật cho vài coin, chấm điểm bằng quet6 (Python) và ghi cả dữ liệu thô + kết quả ra JSON
để kiểm tra bản Java cho KẾT QUẢ GIỐNG HỆT. Dùng: python dump_python.py ra.json"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
from quet6 import scoring  # noqa: E402
from quet6.data import DuLieu, parse_klines  # noqa: E402
from quet6.main import load_config, universe  # noqa: E402

cfg = load_config()
cfg["cham_diem"]["diem_toi_thieu"] = int(os.environ.get("DIEM_TOI_THIEU", "2"))   # nhiều dòng để so sánh
dl = DuLieu(cfg)
syms, tick, _, _ = universe(dl, cfg)
prem = {p["symbol"]: p for p in dl.premium_index()}
fint = {f["symbol"]: int(f.get("fundingIntervalHours") or 8) for f in dl.funding_info()}
now = int(time.time() * 1000)
cases = []
for sym in syms[:int(sys.argv[2]) if len(sys.argv) > 2 else 25]:
    raw = {tf: dl.klines(sym, tf, 201) for tf in ("15m", "1h", "4h", "1d")}
    k = {tf: parse_klines(raw[tf], now)[-200:] for tf in raw}
    oi = dl.oi_hist(sym, 25)
    rate = prem.get(sym, {}).get("lastFundingRate")
    a = scoring.analyze(sym, k, oi, rate, fint.get(sym, 8), tick[sym], cfg)
    hot = scoring.hot_short(a, cfg, 2.5) if a else None
    exp = None
    if a:
        exp = {"pct4h": a["pct4h"], "funding": a["funding"], "oi4": a["oi4"], "oi24": a["oi24"], "rsi1h": a["rsi1h"],
               "rsi4h": a["rsi4h"], "hoTro": a["ho_tro"], "khangCu": a["khang_cu"], "xuHuong1d": a["xu_huong_1d"],
               "xuHuong4h": a["xu_huong_4h"], "hot": hot["nhan"] if hot else None, "side": {}}
        for sd, s in a["side"].items():
            pl = s["ke_hoach"]
            exp["side"][sd] = {"diem": s["diem"], "tieuChi": [s["tieu_chi"][i] for i in range(1, 7)],
                               "plan": None if not pl else {"sl": pl["sl"], "tp1": pl["tp1"], "tp2": pl["tp2"], "rr": pl["rr"],
                                                            "klCoin": pl["kl_coin"], "rrMuc": pl["rr_muc"],
                                                            "canGan": pl["can_gan"], "slGoc": pl["sl_goc"]}}
    cases.append({"sym": sym, "now": now, "klines": raw, "oi": oi, "rate": rate, "fi": fint.get(sym, 8),
                  "ticker": tick[sym], "expected": exp})
analyses = [scoring.analyze(c["sym"], {tf: parse_klines(c["klines"][tf], now)[-200:] for tf in c["klines"]}, c["oi"], c["rate"],
                            c["fi"], c["ticker"], cfg) for c in cases]
rws = scoring.rows([x for x in analyses if x], cfg, 2.5)
rows_exp = [{"coin": r["a"]["coin"], "huong": r["huong"], "trangThai": r["trang_thai"], "nBoQua": len(r["bo_qua"]),
             "nCanhBao": len(r["canh_bao"]), "donBay": (r["ve"] or {}).get("don_bay"), "kyQuy": (r["ve"] or {}).get("ky_quy")}
            for r in rws]
json.dump({"cases": cases, "rows": rows_exp}, open(sys.argv[1], "w"))
print(len(cases), "coin")
