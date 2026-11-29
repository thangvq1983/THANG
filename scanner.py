# -*- coding: utf-8 -*-
"""
Công cụ quét Binance Futures (USDⓈ-M). Chỉ đọc dữ liệu công khai, KHÔNG cần API key, KHÔNG đặt lệnh.
Hai danh sách:
  - short: coin đang tăng mạnh nhưng có dấu hiệu SUY YẾU (cân nhắc short)
  - pump : coin chưa tăng nhiều nhưng có dấu hiệu SẮP TĂNG MẠNH (cân nhắc long)

Cách dùng:
  python scanner.py                       quét 1 lần cả 2 danh sách
  python scanner.py --mode short          chỉ quét danh sách suy yếu (hoặc --mode pump)
  python scanner.py --watch               quét lặp lại (mặc định 15 phút/lần), báo khi có coin mới vượt ngưỡng
  python scanner.py review                kiểm chứng các tín hiệu cũ đã lưu trong SQLite
  python scanner.py review --mode pump --min-score 50 --days 7
"""
import argparse
import json
import logging
import os
import sys
import time
import webbrowser
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

import yaml
from rich.markup import escape as esc

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

import extra_sources as xs  # noqa: E402
import report  # noqa: E402
import report_html  # noqa: E402
import mtf_analysis as mtf  # noqa: E402
import orderflow  # noqa: E402
import scoring  # noqa: E402
import signals  # noqa: E402
import trade_plan  # noqa: E402
from binance_client import BinanceError, BinanceFutures, GeoBlockedError  # noqa: E402
from storage import Store  # noqa: E402

log = logging.getLogger("scanner")
console = report.console
ALL_MODES = ["short", "pump"]
LIQ = None  # luồng nghe thanh lý (khởi động trong main)


def setup_console():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def setup_logging(log_dir):
    log.setLevel(logging.INFO)
    fh = logging.FileHandler(os.path.join(log_dir, "scanner.log"), encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(fh)

    class RichHandler(logging.Handler):
        def emit(self, record):
            color = {"WARNING": "yellow", "ERROR": "red"}.get(record.levelname, "dim")
            console.print(record.getMessage(), style=color, markup=False)  # văn bản log không phải mã định dạng

    log.addHandler(RichHandler())


def _merge(base, over):
    for k, v in (over or {}).items():
        if v is None and isinstance(base.get(k), dict):
            continue  # mục để trống (mọi dòng con bị chú thích) -> giữ giá trị mặc định
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v)
        else:
            base[k] = v
    return base


USER_CONFIG_TEMPLATE = """# ==========================================================================
#  THIẾT LẬP CỦA BẠN – Binance Futures Scanner
#  Mọi giá trị mặc định nằm trong config_default.yaml (KHÔNG sửa file đó: nó bị thay khi nâng cấp).
#  Muốn đổi thiết lập nào: chép đúng dòng đó (kèm các mục cha, giữ nguyên thụt lề 2 dấu cách)
#  từ config_default.yaml sang đây rồi sửa giá trị. Dòng nào không có ở đây sẽ dùng mặc định.
#  Lưu file (UTF-8) – lượt quét sau sẽ dùng thiết lập mới.
# ==========================================================================

# Ví dụ (bỏ dấu # ở đầu dòng để dùng):
# candidates:
#   min_change_pct: 10          # danh sách suy yếu: tăng 24h từ 10% thay vì 15%
# watch:
#   interval_min: 30            # tự động quét mỗi 30 phút
#   alert_score: 70             # chỉ báo khi điểm >= 70
# report:
#   verdict_score: 60           # phần GỢI Ý: điểm >= 60
# app:
#   auto_scan: false            # không tự bật chế độ tự động quét khi mở phần mềm
# bao_tin_hieu:
#   huong: [short]              # chỉ báo tín hiệu SHORT
#   nguong_diem: 70             # báo khi điểm tổng hợp >= 70 (xem README mục 8)
"""


def load_config(path):
    """Đọc config_default.yaml (mặc định của phiên bản) rồi ghi đè bằng config.yaml của người dùng,
    nhờ vậy khi nâng cấp, mặc định mới có hiệu lực mà không mất thiết lập riêng của bạn."""
    default_path = os.path.join(BASE_DIR, "config_default.yaml")
    cfg = {}
    if os.path.exists(default_path):
        with open(default_path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}
    if os.path.exists(path) and os.path.abspath(path) != os.path.abspath(default_path):
        try:
            user = yaml.safe_load(xs.read_text_any(path))
        except yaml.YAMLError as e:
            raise SystemExit(f"File cấu hình {path} bị lỗi cú pháp (thường do thụt lề sai hoặc thiếu dấu ':'):\n{e}")
        if user is not None and not isinstance(user, dict):
            raise SystemExit(f"File cấu hình {path} không đúng định dạng: phải gồm các dòng dạng 'tên: giá trị'.")
        if user and user == cfg:
            # bản 1.0.0 chép nguyên file mặc định sang config.yaml; nếu chưa sửa gì thì đổi sang dạng gọn
            # để các giá trị mặc định của phiên bản mới có hiệu lực
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(USER_CONFIG_TEMPLATE)
                user = {}
            except OSError:
                pass
        _merge(cfg, user or {})
    elif not os.path.exists(path) and os.path.exists(default_path):
        try:  # lần chạy đầu: tạo config.yaml gọn (chỉ chú thích + ví dụ) để bạn tự chỉnh
            with open(path, "w", encoding="utf-8") as f:
                f.write(USER_CONFIG_TEMPLATE)
        except OSError:
            pass
    if not cfg:
        raise SystemExit(f"Không tìm thấy file cấu hình {path}")
    for sec in ("api", "candidates", "scoring", "pump", "report", "watch", "database", "review"):
        if not isinstance(cfg.get(sec), dict):
            raise SystemExit(f"File cấu hình thiếu hoặc sai mục '{sec}:' – hãy xóa config.yaml để dùng lại mặc định.")
    return cfg


def resolve(p):
    return p if os.path.isabs(p) else os.path.join(BASE_DIR, p)


def make_client(cfg):
    a = cfg["api"]
    return BinanceFutures(base_url=a["base_url"], timeout=a["timeout_s"], max_retries=a["max_retries"],
                          weight_safety=a["weight_safety"], fallback_url=a.get("du_phong_url"))


# ------------------------------------------------------------------ BƯỚC 1: ứng viên
def get_universe(client, cfg):
    """Toàn bộ cặp USDT perpetual đang giao dịch + ticker 24h của chúng."""
    info = client.exchange_info()
    c = cfg["candidates"]
    excl = set(s.upper() for s in (c.get("exclude_symbols") or []))
    meta = {}
    for s in info["symbols"]:
        if s.get("contractType") != "PERPETUAL" or s.get("quoteAsset") != "USDT" or s.get("status") != "TRADING":
            continue
        if c.get("only_crypto", True) and s.get("underlyingType") not in (None, "COIN"):
            continue
        if s["symbol"] in excl:
            continue
        base = s.get("baseAsset") or s["symbol"][:-4]
        meta[s["symbol"]] = {"onboard_ms": s.get("onboardDate"), "base": base, "norm_base": xs.norm_base(base)}
    tickers = [t for t in client.ticker_24h() if t["symbol"] in meta]
    return tickers, meta


def short_candidates(tickers, cfg):
    c = cfg["candidates"]
    picked = [t for t in tickers if float(t["priceChangePercent"]) >= c["min_change_pct"]
              and float(t["quoteVolume"]) >= c["min_quote_volume_usdt"]]
    picked.sort(key=lambda t: -float(t["priceChangePercent"]))
    return picked[: c["top_n"]]


def pump_candidates(client, tickers, meta, cfg):
    """
    Lọc 2 tầng cho danh sách "sắp tăng":
      tầng 1: mọi coin đủ khối lượng, chưa tăng quá nhiều -> chỉ tải nến 1h (weight 1/coin), chấm điểm sơ bộ
      tầng 2: giữ `stage2_n` coin điểm sơ bộ cao nhất để tải đủ dữ liệu.
    """
    c = cfg["pump"]["candidates"]
    pool = [t for t in tickers if c["min_change_pct"] <= float(t["priceChangePercent"]) < c["max_change_pct"]
            and float(t["quoteVolume"]) >= c["min_quote_volume_usdt"]]
    pool.sort(key=lambda t: -float(t["quoteVolume"]))
    pool = pool[: c["stage1_max"]]
    console.print(f"Danh sách sắp tăng – tầng 1: chấm sơ bộ {len(pool)} coin "
                  f"(giá 24h từ {c['min_change_pct']}% đến < {c['max_change_pct']}%, KL ≥ "
                  f"{c['min_quote_volume_usdt'] / 1e6:.0f}M USDT)...")

    def pre(t):
        raw = {"ticker": t, "k1h": client.klines(t["symbol"], "1h", 99), "onboard_ms": meta[t["symbol"]]["onboard_ms"]}
        m = scoring.compute_metrics(t["symbol"], raw)
        return t, scoring.score_pump(m, cfg)[0]

    scored = []
    with ThreadPoolExecutor(max_workers=cfg["api"]["max_workers"]) as ex:
        for fu in as_completed([ex.submit(pre, t) for t in pool]):
            try:
                scored.append(fu.result())
            except GeoBlockedError:
                raise
            except Exception as e:
                log.error("Tầng 1 bỏ qua một coin do lỗi: %s", e)
    scored = [x for x in scored if x[1] >= c["min_prescore"]]
    scored.sort(key=lambda x: -x[1])
    return [t for t, _ in scored[: c["stage2_n"]]]


# ------------------------------------------------------------------ BƯỚC 2: dữ liệu chi tiết
def fetch_symbol(client, sym, ticker, premium, interval_h, onboard_ms, shared=None, info=None, n_kl=100, extra_tfs=(),
                 of_cfg=None):
    raw = fetch_core(client, sym, ticker, premium, interval_h, onboard_ms, n_kl, extra_tfs)
    if of_cfg:  # sổ lệnh sâu + giao dịch khớp gần nhất cho phần "Sổ lệnh & dòng tiền lớn"
        try:
            raw["depth"] = client.depth(sym, int(of_cfg["do_sau"]))
        except BinanceError as e:
            log.warning("Không lấy được sổ lệnh %s: %s", sym, e)
        try:
            raw["agg_trades"] = client.agg_trades(sym, int(of_cfg["so_giao_dich"]))
        except BinanceError as e:
            log.warning("Không lấy được giao dịch gần nhất %s: %s", sym, e)
    if shared is None:
        return raw
    raw.update(base=info["base"], norm_base=info["norm_base"])
    X = shared["cfg"]["extras"]
    if "depth" not in raw and X.get("orderbook", True):
        try:
            raw["depth"] = client.depth(sym, 100)
        except BinanceError as e:
            log.warning("Không lấy được sổ lệnh %s: %s", sym, e)
    st = shared.get("spot_tickers") or {}
    for cand in (info["norm_base"] + "USDT", info["base"] + "USDT"):
        if cand in st:
            raw["spot_symbol"] = cand
            try:
                raw["spot_k1h"] = shared["spot_client"].spot_klines(cand, "1h", 30)
            except Exception as e:
                log.warning("Không lấy được nến spot %s: %s", cand, e)
            break
    return raw


def fetch_core(client, sym, ticker, premium, interval_h, onboard_ms, n_kl=100, extra_tfs=()):
    raw = {
        "ticker": ticker,
        "premium": premium,
        "funding_interval_h": interval_h,
        "onboard_ms": onboard_ms,
        "funding_hist": client.funding_rate(sym, limit=3),
        "oi_now": client.open_interest(sym),
        "oi_hist": client.oi_hist(sym, "1h", 30),
        "global_ls": client.global_long_short(sym, "1h", 30),
        "top_ls": client.top_long_short_position(sym, "1h", 30),
        "taker": client.taker_ratio(sym, "1h", 30),
        "k1h": client.klines(sym, "1h", n_kl),
        "k4h": client.klines(sym, "4h", n_kl),
    }
    for tf in extra_tfs:  # khung bổ sung cho phân tích đa khung (vd 15m, 1d) – lỗi thì bỏ qua khung đó, không bỏ coin
        try:
            raw[f"k{tf}"] = client.klines(sym, tf, n_kl)
        except BinanceError as e:
            log.warning("Không lấy được nến %s của %s (%s) – phân tích bằng các khung còn lại.", tf, sym, e)
    return raw


def orderflow_cfg(cfg):
    """Cấu hình soi sổ lệnh & dòng tiền lớn (phan_tich.so_lenh_dong_tien) hoặc None nếu tắt."""
    P = analysis_cfg(cfg)
    OF = (P or {}).get("so_lenh_dong_tien") or {}
    return OF if P and OF.get("bat", True) else None


def analysis_cfg(cfg):
    P = cfg.get("phan_tich") or {}
    return P if P.get("bat", True) and P.get("khung") else None


def apply_analysis(m, raw, mode, P):
    """Phân tích đa khung + Wyckoff -> điểm tổng hợp và kết luận (thay điểm cũ, điểm cũ lưu ở score_goc)."""
    now = time.time() * 1000
    kbt = {}
    for tf in set(P["khung"]) | set(P["wyckoff_khung"]):
        kl = raw.get(f"k{tf}")
        if kl:
            kbt[tf] = [k for k in scoring.parse_klines(kl) if k["T"] < now]
    of = None
    OF = P.get("so_lenh_dong_tien") or {}
    if OF.get("bat", True) and (raw.get("depth") or raw.get("agg_trades")):
        k15 = kbt.get("15m") or [k for k in scoring.parse_klines(raw.get("k15m") or []) if k["T"] < now]
        k1 = kbt.get("1h") or [k for k in scoring.parse_klines(raw.get("k1h") or []) if k["T"] < now]
        try:
            of = orderflow.analyze(raw.get("depth"), raw.get("agg_trades"), k15, k1, raw.get("top_ls"), OF,
                                   P.get("nguong_huong", 15), P.get("nguong_huong_manh", 40))
        except Exception as e:  # thiếu/lỗi dữ liệu sổ lệnh không làm hỏng phần phân tích còn lại
            log.warning("Không phân tích được sổ lệnh/dòng tiền %s: %s", m.get("symbol"), e)
    res = mtf.analyze(mode, kbt, m["score"], m["danger"], P, of)
    m["score_goc"] = m["score"]
    m["score"] = res["score"]
    m["ket_luan"] = res["label"]
    m["ket_luan_ly_do"] = res["reasons"]
    m["mtf_dong_thuan"] = round(res["parts"]["confluence"], 1)
    m["huong"] = res["parts"]["direction_label"]
    m["huong_diem"] = res["parts"]["direction"]
    m["nen_diem"] = round(res["parts"]["candle_bias"], 1)
    m["mo_hinh_nen"] = "; ".join(mtf.pattern_summary(res["per_tf"])) or None
    m["_mtf"] = [{"tf": r["tf"], "score": round(r["score"], 3), "trend": r["trend"],
                  "metrics": {k: float(f"{v:.4g}") for k, v in r["metrics"].items() if v is not None},  # giữ dấu của số rất nhỏ
                  "signals": [[d, round(s_, 2), t] for d, s_, t in sorted(r["signals"], key=lambda x: -x[1])],
                  "candle": round(r.get("candle_score", 0.0), 3),
                  "patterns": [[p["dir"], p["vi"], p["en"], p["ago"], p["strength"], p["context"]]
                               for p in r.get("patterns", [])]}
                 for r in res["per_tf"]]
    m["_parts"] = res["parts"].get("breakdown")
    m["dong_tien_diem"] = None if of is None else round(of["bias"], 1)
    m["dong_tien"] = None if of is None else of["label"]
    m["_of"] = None if of is None else _of_view(of)
    wy = res["wyckoff"]
    m["wyckoff"] = wy["text"] if wy else None
    m["_wyckoff"] = None if not wy else {
        "kind": wy["kind"], "phase": wy["phase"], "conf": wy["conf"], "tf": wy["tf"], "text": wy["text"],
        "support": wy["support"], "resistance": wy["resistance"],
        "events": [[n, p, t, int(P["wy_vung"]) - 1 - i] for n, i, p, t in wy["events"]]}  # i: vị trí trong vùng -> số nến trước
    return m


def _of_view(of):
    """Dữ liệu sổ lệnh/dòng tiền gọn cho giao diện."""
    ob, bt, cv, tt = of["ob"], of["big"], of["cvd"], of["top"]
    r = lambda x, d=4: None if x is None else round(x, d)  # noqa: E731
    return {
        "bias": r(of["bias"], 1), "label": of["label"], "reasons": of["reasons"],
        "ob_score": r(of["ob_score"], 3), "flow_score": r(of["flow_score"], 3),
        "ob": None if not ob else {
            "spread_bps": r(ob["spread_bps"], 2), "cover_pct": r(ob["cover_pct"], 2),
            "bands": [[b["pct"], round(b["bid"]), round(b["ask"]), round(b["imb"], 3), b["du"]] for b in ob["bands"]],
            "bid_walls": [[w["price"], round(w["usd"]), round(w["dist"], 2)] for w in ob["bid_walls"]],
            "ask_walls": [[w["price"], round(w["usd"]), round(w["dist"], 2)] for w in ob["ask_walls"]]},
        "big": None if not bt else {k: (round(v, 4) if isinstance(v, float) else v) for k, v in bt.items()},
        "cvd": None if not cv else {k: (None if not cv[k] else {"ratio": round(cv[k]["ratio"], 4),
                                                                 "price_chg": round(cv[k]["price_chg"], 2)})
                                     for k in ("h4", "h24")},
        "top": None if not tt else {"from": round(tt["from"], 3), "to": round(tt["to"], 3), "hours": tt["hours"],
                                    "chg": round(tt["chg"], 4)},
    }


def score_list(client, cfg, cands, mode, meta, premium, finfo, shared=None):
    rows = []
    scorer = scoring.SCORERS[mode]
    with ThreadPoolExecutor(max_workers=cfg["api"]["max_workers"]) as ex:
        P = analysis_cfg(cfg)
        n_kl = int(P["so_nen"]) if P else 100
        extra = tuple(tf for tf in (set(P["khung"]) | set(P["wyckoff_khung"])) if tf not in ("1h", "4h")) if P else ()
        futs = {ex.submit(fetch_symbol, client, t["symbol"], t, premium.get(t["symbol"], {}),
                          finfo.get(t["symbol"], 8), meta[t["symbol"]]["onboard_ms"], shared,
                          meta[t["symbol"]], n_kl, extra, orderflow_cfg(cfg)): t["symbol"] for t in cands}
        for fu in as_completed(futs):
            sym = futs[fu]
            try:
                raw = fu.result()
                m = scoring.compute_metrics(sym, raw)
                if shared is not None:
                    scoring.compute_extra_metrics(m, raw, shared)
                score, plus, minus, flags, danger = scorer(m, cfg)
            except GeoBlockedError:
                raise
            except Exception as e:  # một coin lỗi không làm hỏng cả lượt quét
                log.error("Bỏ qua %s do lỗi: %s", sym, e)
                continue
            m.update(score=score, flags=flags, danger=danger, _plus=plus, _minus=minus,
                     explanation=scoring.explain(plus, minus), mode=mode)
            if P:
                try:
                    apply_analysis(m, raw, mode, P)
                except Exception as e:  # phân tích bổ sung lỗi không làm mất kết quả quét
                    log.warning("Không phân tích đa khung được %s: %s", sym, e)
            try:
                m["plan"] = trade_plan.make_plan(m, cfg, "short" if mode == "short" else "long")
            except Exception as e:
                log.warning("Không lập được kế hoạch cho %s: %s", sym, e)
                m["plan"] = None
            m["plan_text"] = trade_plan.plan_text(m["plan"])
            rows.append(m)
    rows.sort(key=lambda r: -r["score"])
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return rows


def scan_once(client, cfg, store, modes):
    t0 = time.time()
    req0 = client.request_count
    console.print(f"[bold cyan]Đang quét Binance Futures lúc {datetime.now():%d/%m/%Y %H:%M:%S}...[/bold cyan]")
    tickers, meta = get_universe(client, cfg)
    ts_ms = int(time.time() * 1000)  # thời điểm lấy giá (giá lưu vào lịch sử là giá lúc này)
    console.print(f"Có {len(meta)} cặp USDT perpetual đang giao dịch.")
    cands = {}
    if "short" in modes:
        cands["short"] = short_candidates(tickers, cfg)
        c = cfg["candidates"]
        console.print(f"Danh sách suy yếu: {len(cands['short'])} coin đạt điều kiện (tăng ≥ {c['min_change_pct']}%, "
                      f"KL ≥ {c['min_quote_volume_usdt'] / 1e6:.0f}M USDT, tối đa {c['top_n']}).")
    if "pump" in modes:
        cands["pump"] = pump_candidates(client, tickers, meta, cfg)
        console.print(f"Danh sách sắp tăng – tầng 2: phân tích chi tiết {len(cands['pump'])} coin có điểm sơ bộ cao nhất.")
    shared = gather_shared(client, cfg, store, tickers, meta) if cfg.get("extras", {}).get("enabled", True) else None
    results = {}
    premium = finfo = None
    for mode in modes:
        if cands[mode] and premium is None:
            premium = {p["symbol"]: p for p in client.premium_index_all()}
            try:
                finfo = {f["symbol"]: int(f.get("fundingIntervalHours") or 8) for f in client.funding_info()}
            except BinanceError as e:
                log.warning("Không lấy được fundingInfo (%s), coi mọi coin có chu kỳ funding 8h.", e)
                finfo = {}
        rows = score_list(client, cfg, cands[mode], mode, meta, premium, finfo, shared) if cands[mode] else []
        signals.mark({mode: rows}, cfg, (shared or {}).get("ctx"))   # lưu cả cờ "đã xác nhận" để kiểm chứng sau
        store.save_scan(ts_ms, rows, mode)
        results[mode] = rows
    log.info("Quét xong trong %.0f giây (%d request tới Binance Futures).", time.time() - t0, client.request_count - req0)
    return results, ts_ms, (shared or {}).get("ctx") or {}


def gather_shared(client, cfg, store, tickers, meta):
    """Dữ liệu bổ sung dùng chung cho cả lượt quét (mỗi nguồn gọi 1 lần)."""
    X = cfg["extras"]
    console.print("Đang lấy dữ liệu bổ sung: BTC, sàn khác, spot, thông báo, Upbit, lịch mở khóa...")
    shared = {"cfg": cfg, "liq": LIQ}
    with ThreadPoolExecutor(max_workers=4) as ex:
        f_ctx = ex.submit(xs.market_context, client, tickers, cfg)
        f_other = ex.submit(xs.other_exchanges, cfg) if (X.get("okx") or X.get("bybit")) else None
        bases = {v["norm_base"] for v in meta.values()} | {v["base"] for v in meta.values()}
        f_ann = ex.submit(xs.binance_announcements, cfg, bases)

        def spot():
            if not X.get("spot", True):
                return None, {}
            sc = BinanceFutures(base_url=X["spot_base_url"], timeout=cfg["api"]["timeout_s"],
                                max_retries=cfg["api"]["max_retries"], weight_safety=cfg["api"]["weight_safety"])
            sc.weight_limit = 6000
            try:
                return sc, {t["symbol"]: t for t in sc.spot_ticker_24h() if t["symbol"].endswith("USDT")}
            except Exception as e:
                log.warning("Không lấy được dữ liệu spot: %s", e)
                return sc, {}
        f_spot = ex.submit(spot)
        shared["ctx"] = f_ctx.result()
        shared["other_ex"] = f_other.result() if f_other else {}
        shared["ann"] = f_ann.result()
        shared["spot_client"], shared["spot_tickers"] = f_spot.result()
    shared["upbit"] = xs.upbit_info(cfg, store)  # dùng SQLite nên chạy ở luồng chính
    try:
        shared["unlocks"] = xs.load_unlocks(resolve(X["unlock_file"]), X["params"]["unlock_days"])
    except Exception as e:
        log.warning("Không đọc được lịch mở khóa: %s", e)
        shared["unlocks"] = {}
    n_ann = sum(len(v) for v in shared["ann"].values())
    log.info("Bổ sung: %d coin có funding sàn khác, %d cặp spot, %d thông báo liên quan, %d coin trên Upbit KRW, "
             "%d coin sắp mở khóa%s", len(shared["other_ex"]), len(shared["spot_tickers"]), n_ann, len(shared["upbit"]),
             len(shared["unlocks"]),
             f", luồng thanh lý: {LIQ.count} lệnh đã ghi nhận" if LIQ else "")
    return shared


def label_ok(r, mode):
    """Nhãn kết luận phải là MẠNH / CÂN NHẮC đúng chiều của danh sách (không có nhãn = phân tích đa khung đang tắt)."""
    kl = r.get("ket_luan")
    if kl is None:
        return True
    side = "SHORT" if mode == "short" else "LONG"
    return kl in (f"{side} MẠNH", f"CÂN NHẮC {side}")


def build_verdict(results, cfg):
    th, n = cfg["report"]["verdict_score"], cfg["report"]["verdict_top"]
    need_rr = cfg.get("plan", {}).get("verdict_require_good_rr", True)
    return {mode: [r for r in rows if r["score"] >= th and not r["danger"] and label_ok(r, mode)
                   and (not need_rr or (r.get("plan") and r["plan"]["good_rr"]))][:n]
            for mode, rows in results.items()}


def output(results, ts_ms, cfg, open_browser, watch_mode=False, ctx=None):
    out_dir = report.ensure_dir(resolve(cfg["report"]["output_dir"]))
    ts = datetime.fromtimestamp(ts_ms / 1000)
    verdict = build_verdict(results, cfg)
    confirmed = signals.mark(results, cfg, ctx)   # gắn cờ "đã xác nhận" cho từng coin (dùng cho trang + thông báo)
    report.print_context_and_verdict(ctx or {}, verdict, cfg)
    for r, side in confirmed:
        title, lines = signals.message(r, side)
        console.print(f"[bold white on green] ✔ {esc(title)} [/bold white on green] " + esc(" · ".join(lines)))
    stem = os.path.join(out_dir, f"quet_{ts:%Y%m%d_%H%M%S}")
    notes = {"short": f"tăng 24h ≥ {cfg['candidates']['min_change_pct']}%",
             "pump": f"lọc 2 tầng từ coin có giá 24h < {cfg['pump']['candidates']['max_change_pct']}%"}
    saved = []
    for mode, rows in results.items():
        report.print_table(rows, cfg, f"{report.MODE_INFO[mode]['title']} – {ts:%d/%m/%Y %H:%M}", mode)
        path = f"{stem}_{report.MODE_INFO[mode]['file']}.csv"
        report.write_csv(rows, path)
        saved.append(path)
    sections = list(results.items())
    tstr = f"{ts:%d/%m/%Y %H:%M:%S}"
    report_html.write_html(sections, cfg, stem + ".html", tstr, notes, ctx=ctx, verdict=verdict)
    latest = os.path.join(out_dir, "moi_nhat.html")
    report_html.write_html(sections, cfg, latest, tstr, notes,
                           refresh_s=cfg["report"]["html_refresh_s"] if watch_mode else None, ctx=ctx, verdict=verdict)
    console.print(f"Đã lưu: {stem}.html, " + ", ".join(saved))
    if open_browser:
        open_file_in_browser(latest if watch_mode else stem + ".html")
    return latest


def open_file_in_browser(path):
    import pathlib
    webbrowser.open(pathlib.Path(os.path.abspath(path)).as_uri())


def new_alerts(results, prev_above, cfg):
    """Coin vừa vượt ngưỡng cảnh báo (không có cờ đỏ) so với lượt trước. Cập nhật prev_above tại chỗ."""
    thresholds = {"short": cfg["watch"]["alert_score"], "pump": cfg["pump"]["alert_score"]}
    need_rr = cfg.get("plan", {}).get("verdict_require_good_rr", True)
    out = {}
    for mode, rows in results.items():
        th = thresholds[mode]
        # cùng tiêu chí với phần GỢI Ý: đủ điểm, không cờ đỏ, (và R:R đạt nếu cấu hình yêu cầu)
        above = {r["symbol"] for r in rows if r["score"] >= th and not r["danger"] and label_ok(r, mode)
                 and (not need_rr or (r.get("plan") and r["plan"]["good_rr"]))}
        prev = prev_above.get(mode)
        new = [r for r in rows if r["symbol"] in above and (prev is None or r["symbol"] not in prev)]
        if new:
            out[mode] = (th, new)
        prev_above[mode] = above
    return out


def alert(mode, new_rows, threshold, cfg):
    label = {"short": "SUY YẾU (cân nhắc short)", "pump": "SẮP TĂNG (cân nhắc long)"}[mode]
    console.print(f"\n[bold white on green] CẢNH BÁO MỚI – {label} [/bold white on green] "
                  f"Coin vừa vượt ngưỡng {threshold} điểm:")
    for r in new_rows:
        console.print(f"  [bold green]{esc(r['symbol'])}[/bold green] {r['score']:.0f} điểm, giá {r['price']:.6g}, "
                      f"giá 24h {r['change_24h']:+.1f}% – {esc(r['explanation'])}")
    if cfg["watch"].get("beep", True):
        try:
            import winsound
            for _ in range(3):
                winsound.Beep(1200 if mode == "short" else 1800, 250)
        except Exception:
            print("\a", end="", flush=True)


def telegram_client():
    """Telegram từ file .env (nếu đã điền) – dùng để gửi tín hiệu đã xác nhận."""
    from notifier import Telegram, load_env
    load_env(os.path.join(BASE_DIR, ".env"))
    return Telegram(os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID"))


def run_watch(client, cfg, store, modes, open_browser):
    interval = cfg["watch"]["interval_min"] * 60
    prev_above = {}
    first = True
    out_dir = report.ensure_dir(resolve(cfg["report"]["output_dir"]))
    dedup = signals.Deduper(os.path.join(out_dir, "da_bao.json"), (cfg.get("bao_tin_hieu") or {}).get("nhac_lai_sau_gio", 4))
    console.print(f"[bold]Chế độ theo dõi: quét mỗi {cfg['watch']['interval_min']} phút. Nhấn Ctrl+C để dừng.[/bold]")
    while True:
        start = time.time()
        try:
            results, ts_ms, ctx = scan_once(client, cfg, store, modes)
            output(results, ts_ms, cfg, open_browser and first, watch_mode=True, ctx=ctx)
            first = False
            for mode, (th, new) in new_alerts(results, prev_above, cfg).items():
                alert(mode, new, th, cfg)
            confirmed = [(r, signals.SIDE_OF[m]) for m, rows in results.items() for r in rows if r.get("xac_nhan")]
            signals.notify(dedup.fresh(confirmed), cfg, telegram_client())
        except GeoBlockedError:
            raise
        except KeyboardInterrupt:
            raise
        except BinanceError as e:
            log.error("Lượt quét lỗi: %s. Sẽ thử lại ở lượt sau.", e)
        except Exception:  # lỗi bất ngờ (vd file CSDL đang bị khóa) không được làm dừng chế độ theo dõi
            log.exception("Lượt quét gặp lỗi bất ngờ, sẽ thử lại ở lượt sau")
        wait = max(5, interval - (time.time() - start))
        nxt = datetime.fromtimestamp(time.time() + wait)
        console.print(f"[dim]Lượt quét tiếp theo lúc {nxt:%H:%M:%S}...[/dim]\n")
        time.sleep(wait)


# ------------------------------------------------------------------ BƯỚC 5: REVIEW
H = 3600 * 1000


def compute_outcome(kl, ts, entry, now):
    kl = [k for k in kl if ts <= int(k[0]) < ts + 24 * H]  # chỉ nến bắt đầu sau lúc quét
    o = {"complete": now >= ts + 24 * H + 5 * 60 * 1000}
    for h in (4, 12, 24):
        target = ts + h * H
        done = [k for k in kl if int(k[0]) + 5 * 60 * 1000 <= target]
        o[f"ret_{h}h"] = (float(done[-1][4]) / entry - 1) * 100 if now >= target and done else None
    if kl:
        highs = [float(k[2]) for k in kl]
        lows = [float(k[3]) for k in kl]
        i_low = lows.index(min(lows))
        i_high = highs.index(max(highs))
        o["max_up_24h"] = (max(highs) / entry - 1) * 100
        o["max_down_24h"] = (min(lows) / entry - 1) * 100
        o["max_up_before_low"] = (max(highs[: i_low + 1]) / entry - 1) * 100
        o["max_down_before_high"] = (min(lows[: i_high + 1]) / entry - 1) * 100
    else:
        o["max_up_24h"] = o["max_down_24h"] = o["max_up_before_low"] = o["max_down_before_high"] = None
    return o


def dedupe(rows, hours):
    last = {}
    out = []
    for r in rows:
        prev = last.get(r["symbol"])
        if prev is None or r["ts_ms"] - prev >= hours * H:
            out.append(r)
            last[r["symbol"]] = r["ts_ms"]
    return out


def plan_stats(lst):
    """Thống kê kế hoạch vào lệnh: tỷ lệ khớp, tỷ lệ chạm TP1, tỷ lệ SL, R trung bình mỗi lệnh đã khớp."""
    with_plan = [r for r in lst if r.get("plan_result")]
    filled = [r for r in with_plan if r.get("plan_filled")]
    if not with_plan:
        return {"plan_n": 0, "fill_rate": "-", "tp_rate": "-", "sl_rate": "-", "avg_r": None}
    tp = sum(1 for r in filled if str(r["plan_result"]).startswith("TP"))
    sl = sum(1 for r in filled if r["plan_result"] == "SL")
    rs = [r["plan_r"] for r in filled if r.get("plan_r") is not None]
    pc = lambda a, b: f"{a / b * 100:.0f}%" if b else "-"  # noqa: E731
    return {"plan_n": len(with_plan), "fill_rate": f"{pc(len(filled), len(with_plan))} ({len(with_plan)})",
            "tp_rate": pc(tp, len(filled)), "sl_rate": pc(sl, len(filled)),
            "avg_r": sum(rs) / len(rs) if rs else None}


def run_review(client, cfg, store, mode, min_score, days):
    now = int(time.time() * 1000)
    rows = [dict(r) for r in store.results_since(now - days * 24 * H, mode)]
    title = report.MODE_INFO[mode]["title"]
    if not rows:
        console.print(f"[yellow]{title}: chưa có dữ liệu lịch sử. Hãy chạy quét (tốt nhất là --watch) vài ngày "
                      f"rồi review.[/yellow]")
        return
    rows = [r for r in rows if now - r["ts_ms"] >= 4 * H]  # cần ít nhất 4h để có kết quả
    if not rows:
        console.print(f"[yellow]{title}: các lượt quét đều mới hơn 4 giờ – chưa đủ thời gian để kiểm chứng.[/yellow]")
        return
    dh = cfg["review"]["dedupe_hours"]
    buckets_cfg = cfg["review"]["score_buckets"]

    def bucket_of(s):
        for lo, hi in zip(buckets_cfg[:-1], buckets_cfg[1:]):
            if lo <= s < hi:
                return (lo, hi)
        return (buckets_cfg[-2], buckets_cfg[-1])

    # mỗi coin chỉ tính 1 lần trong mỗi cửa sổ dedupe_hours (lượt quét đầu tiên trong cửa sổ), rồi mới chia nhóm điểm
    by_bucket = {}
    for r in dedupe(rows, dh):
        by_bucket.setdefault(bucket_of(r["score"]), []).append(r)
    by_label = {}  # nhóm theo nhãn kết luận (đa khung + Wyckoff + nến + dòng tiền) đã lưu lúc quét

    def label_of(r):
        try:
            return json.loads(r.get("details") or "{}").get("ket_luan")
        except (ValueError, TypeError):
            return None

    for r in dedupe(rows, dh):
        lb = label_of(r)
        if lb:
            by_label.setdefault(lb, []).append(r)
    for r in dedupe([r for r in rows if '"xac_nhan": true' in (r.get("details") or "")], dh):
        by_label.setdefault("✔ ĐÃ XÁC NHẬN (đã báo)", []).append(r)
    picked = {r["id"]: r for lst in list(by_bucket.values()) + list(by_label.values()) for r in lst}
    signals = dedupe([r for r in rows if r["score"] >= min_score], dh)
    for r in signals:
        picked[r["id"]] = r

    todo = [r for r in picked.values() if not r.get("complete")]
    console.print(f"{title}: đang lấy giá lịch sử cho {len(todo)} tín hiệu (nến 5 phút)...")

    def work(r):
        kl = client.klines(r["symbol"], "5m", 289, start_time=r["ts_ms"] - 5 * 60 * 1000)
        o = compute_outcome(kl, r["ts_ms"], r["price"], now)
        if r.get("plan_entry") is not None:
            plan = {"side": r["plan_side"], "entry": r["plan_entry"], "sl": r["plan_sl"],
                    "tp1": r["plan_tp1"], "tp2": r["plan_tp2"], "in_zone": bool(r.get("plan_now"))}
            win = [k for k in kl if int(k[0]) < r["ts_ms"] + 24 * H]
            filled, res, rr = trade_plan.simulate(plan, win, r["ts_ms"])
            o.update(plan_filled=int(filled), plan_result=res, plan_r=rr)
        return r, o

    with ThreadPoolExecutor(max_workers=cfg["api"]["max_workers"]) as ex:
        for fu in as_completed([ex.submit(work, r) for r in todo]):
            try:
                r, o = fu.result()
            except GeoBlockedError:
                raise
            except Exception as e:
                log.error("Không lấy được giá lịch sử: %s", e)
                continue
            r.update(o)
            store.save_outcome(r["id"], o)

    short = mode == "short"

    def avg(xs):
        xs = [x for x in xs if x is not None]
        return sum(xs) / len(xs) if xs else None

    def win(xs):
        xs = [x for x in xs if x is not None]
        if not xs:
            return "-"
        good = sum(1 for x in xs if (x < 0 if short else x > 0))
        return f"{good / len(xs) * 100:.0f}% ({len(xs)})"

    def stats(label, lst):
        return {"label": label, "n": len(lst),
                "avg_4h": avg([r.get("ret_4h") for r in lst]), "avg_12h": avg([r.get("ret_12h") for r in lst]),
                "avg_24h": avg([r.get("ret_24h") for r in lst]),
                "win_4h": win([r.get("ret_4h") for r in lst]), "win_12h": win([r.get("ret_12h") for r in lst]),
                "win_24h": win([r.get("ret_24h") for r in lst]),
                "avg_adv": avg([r.get("max_up_24h" if short else "max_down_24h") for r in lst]),
                "avg_fav": avg([r.get("max_down_24h" if short else "max_up_24h") for r in lst]),
                **plan_stats(lst)}

    buckets = [stats(f"{b[0]}–{min(b[1], 100)}", [picked[r["id"]] for r in by_bucket[b]]) for b in sorted(by_bucket)]
    side = "SHORT" if short else "LONG"
    order = ["✔ ĐÃ XÁC NHẬN (đã báo)", f"{side} MẠNH", f"CÂN NHẮC {side}", "CHỜ XÁC NHẬN", f"KHÔNG {side}"]
    labels = [stats(lb, [picked[r["id"]] for r in by_label[lb]])
              for lb in sorted(by_label, key=lambda x: order.index(x) if x in order else 99)]
    signals = [picked[r["id"]] for r in signals]
    for s in signals:
        for k in ("ret_4h", "ret_12h", "ret_24h", "max_up_24h", "max_down_24h", "max_up_before_low",
                  "max_down_before_high", "complete", "plan_filled", "plan_result", "plan_r"):
            s.setdefault(k, None)
    report.print_review(signals, buckets, cfg, min_score, mode)
    out_dir = report.ensure_dir(resolve(cfg["report"]["output_dir"]))
    path = os.path.join(out_dir, f"review_{report.MODE_INFO[mode]['file']}_{datetime.now():%Y%m%d_%H%M}.csv")
    report.write_review_csv(signals, path, mode)
    console.print(f"Đã lưu chi tiết review: {path}\n")
    return report_html.review_section(mode, signals, buckets, min_score, labels)


def review_all(client, cfg, store, modes, min_score=None, days=None):
    """Chạy review cho các chế độ, ghi trang HTML ket_qua/kiem_chung.html. Trả về đường dẫn."""
    days = days if days is not None else cfg["review"]["days"]
    parts = []
    for mode in modes:
        ms = min_score if min_score is not None else \
            (cfg["review"]["min_score"] if mode == "short" else cfg["pump"]["review_min_score"])
        part = run_review(client, cfg, store, mode, ms, days)
        if part:
            parts.append(part)
    out_dir = report.ensure_dir(resolve(cfg["report"]["output_dir"]))
    path = os.path.join(out_dir, "kiem_chung.html")
    report_html.write_review_html(parts, path, f"{datetime.now():%d/%m/%Y %H:%M}", days)
    return path


# ------------------------------------------------------------------ MAIN
def main():
    setup_console()
    ap = argparse.ArgumentParser(description="Quét Binance Futures: coin suy yếu (short) và coin sắp tăng mạnh (long)")
    ap.add_argument("command", nargs="?", default="scan", choices=["scan", "review"],
                    help="scan (mặc định) hoặc review")
    ap.add_argument("--mode", choices=["short", "pump", "all"],
                    help="short = coin suy yếu, pump = coin sắp tăng, all = cả hai (mặc định theo config)")
    ap.add_argument("--watch", action="store_true", help="quét lặp lại theo chu kỳ trong config")
    ap.add_argument("--config", default=os.path.join(BASE_DIR, "config.yaml"))
    ap.add_argument("--no-browser", action="store_true", help="không tự mở trình duyệt")
    ap.add_argument("--min-score", type=float, help="(review) ngưỡng điểm tín hiệu")
    ap.add_argument("--days", type=float, help="(review) xét bao nhiêu ngày gần nhất")
    args = ap.parse_args()

    cfg = load_config(args.config)
    out_dir = report.ensure_dir(resolve(cfg["report"]["output_dir"]))
    setup_logging(out_dir)
    store = Store(resolve(cfg["database"]["path"]))
    client = make_client(cfg)
    open_browser = cfg["report"]["open_browser"] and not args.no_browser
    if args.mode in (None,):
        modes = [m for m in ALL_MODES if m in (cfg.get("modes") or ALL_MODES)]
    else:
        modes = ALL_MODES if args.mode == "all" else [args.mode]
    global LIQ
    X = cfg.get("extras") or {}
    if args.command == "scan" and X.get("enabled", True) and X.get("liquidations", True):
        LIQ = xs.LiquidationListener(X["liquidation_ws_url"])
        LIQ.start()
    try:
        if args.command == "review":
            path = review_all(client, cfg, store, modes, args.min_score, args.days)
            console.print(f"Trang kiểm chứng: {path}")
            if open_browser:
                open_file_in_browser(path)
        elif args.watch:
            run_watch(client, cfg, store, modes, open_browser)
        else:
            results, ts_ms, ctx = scan_once(client, cfg, store, modes)
            output(results, ts_ms, cfg, open_browser, ctx=ctx)
    except GeoBlockedError as e:
        console.print(str(e), style="bold red", markup=False)
        sys.exit(2)
    except BinanceError as e:
        console.print(f"Lỗi Binance: {e}", style="bold red", markup=False)
        sys.exit(1)
    except KeyboardInterrupt:
        console.print("\n[yellow]Đã dừng theo yêu cầu.[/yellow]")


if __name__ == "__main__":
    main()
