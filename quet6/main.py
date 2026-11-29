# -*- coding: utf-8 -*-
"""
Công cụ quét tín hiệu LONG/SHORT 6 tiêu chí trên Binance USDⓈ-M Futures.
Chỉ dùng API công khai – KHÔNG cần API key, KHÔNG đặt lệnh.

  python main.py              quét 1 lần
  python main.py --loop 15    quét lặp lại mỗi 15 phút (Ctrl+C để dừng)
  python main.py --config duong_dan.yaml
"""
import argparse
import logging
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.dirname(HERE) not in sys.path:
    sys.path.insert(0, os.path.dirname(HERE))

import yaml  # noqa: E402

from quet6 import report, scoring  # noqa: E402
from quet6.data import BinanceLoi, DuLieu, parse_klines  # noqa: E402

log = logging.getLogger("quet6")
TFS = ("15m", "1h", "4h", "1d")


def load_config(path=None):
    path = path or os.path.join(HERE, "config.yaml")
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    for sec in ("api", "loc", "chi_bao", "cham_diem", "coin_tang_nong", "von", "ket_qua"):
        if sec not in (cfg or {}):
            raise ValueError(f"config.yaml thiếu mục '{sec}'")
    return cfg


def universe(dl, cfg):
    """Cặp USDT perpetual đang TRADING, đủ volume; lấy top tăng + top giảm 24h + coin luôn xét."""
    L = cfg["loc"]
    info = dl.exchange_info()
    ok = {}
    for s in info["symbols"]:
        if s.get("contractType") != "PERPETUAL" or s.get("quoteAsset") != "USDT" or s.get("status") != "TRADING":
            continue
        if L.get("chi_coin_crypto", True) and s.get("underlyingType", "COIN") != "COIN":
            continue
        ok[s["symbol"]] = s
    tick = {t["symbol"]: t for t in dl.ticker_24h() if t["symbol"] in ok}
    liquid = [t for t in tick.values() if float(t["quoteVolume"]) >= L["khoi_luong_24h_toi_thieu"]]
    liquid.sort(key=lambda t: float(t["priceChangePercent"]))
    if L.get("quet_toan_bo"):
        pick = [t["symbol"] for t in liquid[::-1]]
    else:
        pick = [t["symbol"] for t in liquid[::-1][:L["top_tang"]]] + [t["symbol"] for t in liquid[:L["top_giam"]]]
    for s in L.get("luon_xet") or []:
        if s in tick:
            pick.append(s)
    seen, out = set(), []
    for s in pick:
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out, tick, len(ok), len(liquid)


def fetch_symbol(dl, sym, cfg):
    n = int(cfg["chi_bao"]["so_nen"])
    k = {}
    for tf in TFS:
        # lấy n+1 nến: nến cuối đang chạy bị bỏ, còn đúng n nến đã đóng
        k[tf] = parse_klines(dl.klines(sym, tf, n + 1))[-n:]
    oi = dl.oi_hist(sym, 25)   # 25 điểm 1h = trọn 24 giờ thay đổi (điểm đầu là mốc so sánh)
    extra = {}
    try:
        ls = dl.long_short(sym, 24)
        extra["ls_ratio"] = float(ls[-1]["longShortRatio"]) if ls else None
    except (BinanceLoi, KeyError, ValueError):
        extra["ls_ratio"] = None
    try:
        tk = dl.taker(sym, 24)
        extra["taker_ratio"] = float(tk[-1]["buySellRatio"]) if tk else None
        extra["taker_ratio_24h"] = (sum(float(x["buyVol"]) for x in tk) / max(sum(float(x["sellVol"]) for x in tk), 1e-12)) if tk else None
    except (BinanceLoi, KeyError, ValueError):
        extra["taker_ratio"] = extra["taker_ratio_24h"] = None
    return k, oi, extra


def scan(cfg, dl=None, console=None, quiet=False):
    t0 = time.time()
    dl = dl or DuLieu(cfg)
    syms, tick, n_all, n_liq = universe(dl, cfg)
    prem = {p["symbol"]: p for p in dl.premium_index()}
    fint = {f["symbol"]: int(f.get("fundingIntervalHours") or 8) for f in dl.funding_info()}
    analyses, errors = {}, []

    def work(sym):
        try:
            k, oi, extra = fetch_symbol(dl, sym, cfg)
            rate = prem.get(sym, {}).get("lastFundingRate")
            return sym, scoring.analyze(sym, k, oi, rate, fint.get(sym, 8), tick[sym], cfg, extra), None
        except Exception as e:  # một coin lỗi không làm hỏng cả lượt quét
            return sym, None, f"{sym}: {e}"
    with ThreadPoolExecutor(max_workers=int(cfg["api"].get("so_luong_song_song", 4))) as ex:
        for sym, a, err in ex.map(work, syms):
            if a:
                analyses[sym] = a
            elif err:
                errors.append(err)
    btc = analyses.get("BTCUSDT")
    btc4 = btc["pct4h"] if btc else None
    rows = scoring.rows(list(analyses.values()), cfg, btc4)
    hot = []
    for a in sorted(analyses.values(), key=lambda a: -a["pct24"]):
        x = scoring.hot_short(a, cfg, btc4)
        if x:
            hot.append((a, x))
    scan_time = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
    stats = (f"{n_all} cặp USDT perpetual đang giao dịch · {n_liq} cặp volume ≥ {cfg['loc']['khoi_luong_24h_toi_thieu'] / 1e6:g}M USDT"
             f" · phân tích {len(analyses)}/{len(syms)} coin · {dl.so_request} request · {time.time() - t0:.0f} giây · nguồn {dl.base}")
    out_dir = cfg["ket_qua"]["thu_muc"]
    if not os.path.isabs(out_dir):
        out_dir = os.path.join(HERE, out_dir)
    csv_p, html_p = report.save(rows, scoring.btc_context(btc), hot, scan_time, cfg, out_dir, stats)
    if not quiet:
        report.terminal(rows, scoring.btc_context(btc), hot, scan_time, cfg, stats, console)
        c = console
        msg = f"Đã lưu: {csv_p}\n       {html_p}"
        (c.print(msg) if c else print(msg))
        for e in errors[:10]:
            log.warning("Bỏ qua %s", e)
    return {"rows": rows, "btc": btc, "hot": hot, "csv": csv_p, "html": html_p, "errors": errors, "time": scan_time}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Quét tín hiệu LONG/SHORT 6 tiêu chí – Binance USDⓈ-M Futures (API công khai, không đặt lệnh)")
    ap.add_argument("--loop", type=float, metavar="PHUT", help="quét lặp lại mỗi PHUT phút")
    ap.add_argument("--config", help="đường dẫn config.yaml (mặc định: cạnh main.py)")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    try:
        from rich.console import Console
        console = Console()
    except ImportError:
        console = None
    if os.name == "nt":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    cfg = load_config(a.config)
    dl = DuLieu(cfg)
    while True:
        try:
            scan(cfg, dl, console)
        except KeyboardInterrupt:
            break
        except (BinanceLoi, OSError) as e:
            log.error("Lượt quét lỗi: %s", e)
        except Exception:
            if not a.loop:
                raise
            log.exception("Lượt quét lỗi bất thường – sẽ thử lại ở lượt sau")
        if not a.loop:
            break
        log.info("Lượt quét tiếp theo sau %g phút (Ctrl+C để dừng)", a.loop)
        try:
            time.sleep(a.loop * 60)
        except KeyboardInterrupt:
            break
        try:
            cfg = load_config(a.config)   # đọc lại config: sửa ngưỡng không cần tắt chương trình
        except Exception as e:
            log.error("config.yaml lỗi (%s) – dùng cấu hình cũ", e)


if __name__ == "__main__":
    main()
