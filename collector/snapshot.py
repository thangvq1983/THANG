# -*- coding: utf-8 -*-
"""
Xuất snapshot JSON cho module phân tích:
  <thu_muc>/snapshots/<SYMBOL>.json   mọi chỉ số + 200 nến gần nhất mỗi khung + bối cảnh thị trường (BTC, ETH, F&G, BTC.D)
  <thu_muc>/snapshots/_tong_quan.json  dữ liệu quét nhanh của TẤT CẢ cặp (giá, % 24h, volume, mark, funding)
Thời gian lưu UTC mili giây; các trường *_vn là giờ Việt Nam (Asia/Ho_Chi_Minh = UTC+7, không có giờ mùa hè).
Dữ liệu cũ quá stale_he_so chu kỳ của chính nó được đánh dấu trong "stale" và "canh_bao" – không dùng âm thầm.
"""
import json
import os
from datetime import datetime, timedelta, timezone

from . import metrics as M
from .db import now_ms
from .liq import ALIVE

VN = timezone(timedelta(hours=7), "Asia/Ho_Chi_Minh")
H = 3_600_000


def vn(ms):
    if not ms:
        return None
    return datetime.fromtimestamp(ms / 1000, VN).strftime("%Y-%m-%d %H:%M:%S GMT+7")


def _r(x, n=6):
    return None if x is None else round(x, n)


def _alive_minutes(db, now, hours):
    r = db.one("SELECT COUNT(*) n FROM market WHERE symbol=? AND interval='1m' AND ts>=?", (ALIVE, now - hours * H))
    return r["n"] if r else 0


def market_context(db, cfg, now=None):
    now = now or now_ms()
    out = {}
    for k in ("FEAR_GREED", "BTC_DOMINANCE", "ETH_DOMINANCE", "TOTAL_MCAP_USD", "TOTAL_VOLUME_USD", "MCAP_CHANGE_24H_PCT"):
        r = db.one("SELECT * FROM market WHERE symbol=? ORDER BY ts DESC LIMIT 1", (k,))
        if r:
            cyc = 24 * 60 if k == "FEAR_GREED" else cfg["chu_ky"]["boi_canh_phut"]
            out[k.lower()] = {"gia_tri": r["value"], "ts": r["ts"], "fetched_at": r["fetched_at"],
                              "stale": M.is_stale(r["fetched_at"] if k != "FEAR_GREED" else r["ts"], now, cyc,
                                                  cfg["chu_ky"]["stale_he_so"])}
        else:
            out[k.lower()] = None
    return out


def build(db, cfg, sym, now=None, with_candles=True, ctx=None):
    """Snapshot đầy đủ của một coin từ DB."""
    now = now or now_ms()
    cc, ck = cfg["chu_ky"], cfg["chu_ky"]["stale_he_so"]
    n_c = cfg["chi_so"]["so_nen_snapshot"]
    info = db.one("SELECT * FROM symbols WHERE symbol=?", (sym,)) or {}
    tk = db.latest("ticker", sym, "24h")
    pr = db.latest("premium", sym, "now")
    kl = {iv: db.series("klines", sym, iv, limit=max(n_c, 800 if iv in ("15m", "1h") else n_c))
          for iv in cfg["chi_tiet"]["klines_khung"]}
    oi_now = db.latest("oi", sym, "now")
    oi5 = db.series("oi_hist", sym, "5m", since=now - 26 * H)
    oi1h = db.series("oi_hist", sym, "1h", since=now - 26 * H)
    fund = db.series("funding", sym, "hist", since=now - 8 * 24 * H)
    dep = db.latest("depth", sym)
    liq5 = db.series("liq", sym, "5m", since=now - 24 * H)

    k15, k1h, k1d = kl.get("15m") or [], kl.get("1h") or [], kl.get("1d") or []
    price = (tk or {}).get("last")
    if price is None and k15:
        price = k15[-1]["c"]
    stale, warn = {}, []

    def chk(group, fetched_at, cycle_min):
        s = M.is_stale(fetched_at, now, cycle_min, ck)
        stale[group] = s
        if s:
            warn.append(f"{group}: dữ liệu cũ (lấy lúc {vn(fetched_at) or 'chưa có'})")
        return s

    chk("ticker", (tk or {}).get("fetched_at"), cc["nhanh_phut"])
    chk("premium", (pr or {}).get("fetched_at"), cc["nhanh_phut"])
    for iv, rows in kl.items():
        chk(f"nen_{iv}", rows[-1]["fetched_at"] if rows else None, cc["chi_tiet_phut"])
    chk("oi", (oi_now or {}).get("fetched_at"), cc["chi_tiet_phut"])
    chk("oi_hist", (oi5[-1] if oi5 else {}).get("fetched_at"), cc["chi_tiet_phut"])
    chk("so_lenh", (dep or {}).get("fetched_at"), cc["chi_tiet_phut"])
    ih = info.get("funding_interval_h") or 8
    fund_stale = not fund or now - fund[-1]["ts"] > ck * ih * H          # funding: theo kỳ funding của chính coin
    stale["funding_lich_su"] = fund_stale
    if fund_stale:
        warn.append("funding_lich_su: thiếu hoặc cũ")

    ch = M.price_changes(price, now, k15, k1h, None if stale["ticker"] else (tk or {}).get("pct"))
    rng = M.range_distance(price, now, k1h, k1d)
    oi_val = (oi_now or {}).get("oi")
    oich = M.oi_changes(oi_val, now, oi5, oi1h)
    mark = (pr or {}).get("mark")
    fs = M.funding_stats((pr or {}).get("funding"), fund, now, ih)
    vs = M.volume_spike((tk or {}).get("quote_volume"), k1d, now)
    alive1, alive24 = _alive_minutes(db, now, 1), _alive_minutes(db, now, 24)
    l1 = M.liquidation_totals(liq5, now, 1, alive1)
    l24 = M.liquidation_totals(liq5, now, 24, alive24)
    if (l24["do_phu_pct"] or 0) < 95:
        warn.append(f"thanh_ly: luồng thanh lý mới chạy {l24['do_phu_pct'] or 0:.0f}% của 24h – tổng 24h chưa đủ")
    ratios = {}
    for kind in ("top_tai_khoan", "top_vi_the", "toan_thi_truong"):
        r = db.one("SELECT * FROM ratio WHERE symbol=? AND kind=? ORDER BY ts DESC LIMIT 1", (sym, kind))
        ratios[kind] = None if not r else {"long_pct": r["long_pct"], "short_pct": r["short_pct"], "ty_le": r["ratio"],
                                           "khung": r["interval"], "ts": r["ts"]}
    tkr = db.one("SELECT * FROM taker WHERE symbol=? ORDER BY ts DESC LIMIT 1", (sym,))
    pump = M.pump_flag(ch.get("24h"), ch.get("7d"), oich.get("24h"), fs["quy_ve_8h"], cfg["chi_so"]["pump"])

    out = {
        "symbol": sym, "tao_luc": now, "tao_luc_vn": vn(now),
        "thong_tin": {"tick_size": info.get("tick_size"), "step_size": info.get("step_size"),
                      "ngay_niem_yet": info.get("onboard_date"), "ngay_niem_yet_vn": vn(info.get("onboard_date")),
                      "trang_thai": info.get("status"), "ky_funding_gio": ih},
        "gia": {"hien_tai": price, "mark": mark, "index": (pr or {}).get("index_price"),
                "basis_pct": _r(M.pct(mark, (pr or {}).get("index_price")), 4),
                "thay_doi_pct": {k: _r(v, 3) for k, v in ch.items()},
                "dinh_day": {k: None if v is None else {kk: _r(vv, 8) for kk, vv in v.items()} for k, v in rng.items()}},
        "volume": {"usdt_24h": (tk or {}).get("quote_volume"), "tb_7d_usdt": _r(vs["tb_7d_usdt"], 0),
                   "he_so_dot_bien": _r(vs["he_so"], 3)},
        "oi": {"hop_dong": oi_val, "gia_tri_usdt": _r(oi_val * mark, 0) if oi_val and mark else None,
               "thay_doi_pct": {k: _r(v, 3) for k, v in oich.items()},
               "oi_tren_volume_24h": _r(M.oi_to_volume(oi_val, mark, (tk or {}).get("quote_volume")), 4)},
        "funding": {k: (_r(v, 8) if isinstance(v, float) else v) for k, v in fs.items()} | {
            "ky_tiep_theo": (pr or {}).get("next_funding"), "ky_tiep_theo_vn": vn((pr or {}).get("next_funding"))},
        "cvd": {"1h": M.cvd(k15, now, 1), "4h": M.cvd(k15, now, 4)},
        "ty_le_long_short": ratios,
        "taker_gan_nhat": None if not tkr else {"mua": tkr["buy_vol"], "ban": tkr["sell_vol"], "ty_le": tkr["ratio"],
                                                "khung": tkr["interval"], "ts": tkr["ts"]},
        "so_lenh": None if not dep else {k: dep[k] for k in ("mid", "spread_pct", "bid_1", "ask_1", "bid_2", "ask_2",
                                                              "phu_bid_pct", "phu_ask_pct", "ts")} | {
            "lech_1": _r((dep["bid_1"] - dep["ask_1"]) / (dep["bid_1"] + dep["ask_1"]), 4) if dep["bid_1"] + dep["ask_1"] else None,
            "lech_2": _r((dep["bid_2"] - dep["ask_2"]) / (dep["bid_2"] + dep["ask_2"]), 4) if dep["bid_2"] + dep["ask_2"] else None,
            "du_1pct": dep["phu_bid_pct"] >= 1 and dep["phu_ask_pct"] >= 1,
            "du_2pct": dep["phu_bid_pct"] >= 2 and dep["phu_ask_pct"] >= 2},
        "thanh_ly": {"1h": l1, "24h": l24,
                     "ghi_chu": "Binance chỉ đẩy lệnh thanh lý lớn nhất mỗi coin mỗi giây -> ước tính thấp. long = vị thế LONG bị thanh lý"},
        "co_pump": pump,
        "stale": stale, "canh_bao": warn,
        "cap_nhat_vn": {"ticker": vn((tk or {}).get("fetched_at")), "premium": vn((pr or {}).get("fetched_at")),
                        "chi_tiet": vn(max([r[-1]["fetched_at"] for r in kl.values() if r] or [0]))},
    }
    if dep and not (dep["phu_bid_pct"] >= 1 and dep["phu_ask_pct"] >= 1):
        warn.append(f"so_lenh: {cfg['chi_tiet']['depth_limit']} mức giá chỉ phủ ±{min(dep['phu_bid_pct'], dep['phu_ask_pct']):.2f}% "
                    "– tổng ±1%/±2% CHƯA ĐỦ (tăng chi_tiet.depth_limit nếu cần)")
    elif dep and not (dep["phu_bid_pct"] >= 2 and dep["phu_ask_pct"] >= 2):
        warn.append(f"so_lenh: chỉ phủ ±{min(dep['phu_bid_pct'], dep['phu_ask_pct']):.2f}% – tổng ±2% chưa đủ")
    if with_candles:
        out["nen"] = {iv: {"cot": ["ts", "o", "h", "l", "c", "v", "qv", "taker_buy_qv", "da_dong"],
                           "du_lieu": [[c["ts"], c["o"], c["h"], c["l"], c["c"], c["v"], c["qv"], c["taker_buy_qv"],
                                        c["close_time"] < now] for c in rows[-n_c:]]}
                      for iv, rows in kl.items()}
    if ctx is not None:
        out["thi_truong"] = ctx
    return out


def context_block(db, cfg, now=None):
    now = now or now_ms()
    ctx = market_context(db, cfg, now)
    for ref in ("BTCUSDT", "ETHUSDT"):
        s = build(db, cfg, ref, now, with_candles=False)
        ctx[ref] = {"gia": s["gia"]["hien_tai"], "thay_doi_pct": s["gia"]["thay_doi_pct"], "oi_thay_doi_pct": s["oi"]["thay_doi_pct"],
                    "funding": s["funding"]["hien_tai"], "ty_le_long_short": s["ty_le_long_short"],
                    "cvd_1h": s["cvd"]["1h"], "thanh_ly_1h": s["thanh_ly"]["1h"], "stale": any(s["stale"].values())}
    return ctx


def overview(db, cfg, now=None):
    now = now or now_ms()
    rows = db.q("""SELECT s.symbol, s.funding_interval_h ih, t.last, t.pct, t.quote_volume, t.fetched_at tf,
                          p.mark, p.funding, p.next_funding, p.fetched_at pf
                   FROM symbols s
                   LEFT JOIN ticker t ON t.symbol=s.symbol AND t.interval='24h'
                        AND t.ts=(SELECT MAX(ts) FROM ticker WHERE symbol=s.symbol AND interval='24h')
                   LEFT JOIN premium p ON p.symbol=s.symbol AND p.interval='now'
                        AND p.ts=(SELECT MAX(ts) FROM premium WHERE symbol=s.symbol AND interval='now')
                   WHERE s.status='TRADING' ORDER BY t.quote_volume DESC""")
    cyc, k = cfg["chu_ky"]["nhanh_phut"], cfg["chu_ky"]["stale_he_so"]
    for r in rows:
        ih = r.pop("ih") or 8
        r["funding_quy_nam_pct"] = _r(r["funding"] * 24 / ih * 365 * 100, 3) if r["funding"] is not None else None
        r["stale"] = M.is_stale(r.pop("tf"), now, cyc, k) or M.is_stale(r.pop("pf"), now, cyc, k)
    return {"tao_luc": now, "tao_luc_vn": vn(now), "so_coin": len(rows), "coin": rows}


def write(cfg, base_dir, db, syms, now=None):
    now = now or now_ms()
    d = os.path.join(base_dir, "snapshots")
    os.makedirs(d, exist_ok=True)
    ctx = context_block(db, cfg, now)
    paths = []
    for s in syms:
        snap = build(db, cfg, s, now, ctx=ctx)
        p = os.path.join(d, f"{s}.json")
        _dump(snap, p)
        paths.append(p)
    _dump(overview(db, cfg, now), os.path.join(d, "_tong_quan.json"))
    _dump(ctx | {"tao_luc": now, "tao_luc_vn": vn(now)}, os.path.join(d, "_thi_truong.json"))
    return paths


def _dump(obj, path):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, default=str)
    os.replace(tmp, path)
