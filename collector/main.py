# -*- coding: utf-8 -*-
"""
Lệnh chạy module thu thập dữ liệu (chỉ đọc dữ liệu công khai – không cần API key, không đặt lệnh).

  python collect.py nhanh                 quét nhanh 1 lần (tất cả cặp: danh sách coin, ticker 24h, premiumIndex)
  python collect.py chi-tiet              quét nhanh + chi tiết cho top 30 + danh sách theo dõi + BTC/ETH, xuất snapshot
  python collect.py loop                  chạy liên tục: nhanh mỗi 5 phút, chi tiết mỗi 15 phút, nghe thanh lý nền
  python collect.py --symbol SOLUSDT      lấy đầy đủ ngay cho một coin và in snapshot (không kèm nến)
  python collect.py --symbol SOLUSDT --in-nen   in cả nến
Tùy chọn: --config <file>   --thanh-ly-giay N (với chi-tiet/--symbol: nghe thanh lý N giây trước khi xuất snapshot)
"""
import argparse
import json
import logging
import os
import sys
import time


BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

from collector import snapshot as SN  # noqa: E402
from collector.db import DB  # noqa: E402
from collector.fetch import Collector  # noqa: E402
from collector.liq import LiqListener  # noqa: E402

log = logging.getLogger("collector")
DEFAULT_CFG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.yaml")


def load_config(path=None):
    """Cấu hình đã gộp: mặc định mới + config.yaml của người dùng (file cũ thiếu mục mới không gây lỗi / thiếu dữ liệu)."""
    import cau_hinh_gop
    cfg, note = cau_hinh_gop.load(os.path.dirname(DEFAULT_CFG), giu_lai=("chon_coin.theo_doi", "chon_coin.top", "chu_ky", "thu_muc"),
                                  user_path=path)
    if note:
        log.warning("collector: %s", note)
    return cfg


def out_dir(cfg):
    d = cfg["thu_muc"]
    d = d if os.path.isabs(d) else os.path.join(BASE, d)
    os.makedirs(d, exist_ok=True)
    return d


def setup_logging(d, verbose=False):
    fmt = logging.Formatter("%(asctime)s %(levelname)-7s %(message)s", "%Y-%m-%d %H:%M:%S")
    fh = logging.FileHandler(os.path.join(d, "thu_thap.log"), encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler(sys.stderr)          # log ra stderr: stdout chỉ dành cho snapshot JSON
    sh.setFormatter(fmt)
    for name in ("collector", "scanner"):            # "scanner": log của binance_client (giới hạn tần suất, 429/418/451)
        lg = logging.getLogger(name)
        lg.setLevel(logging.DEBUG if verbose else logging.INFO)
        lg.handlers = [fh, sh]
        lg.propagate = False
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def run_detail(col, cfg, d, syms=None):
    syms = syms or col.pick()
    log.info("Quét chi tiết %d coin: %s", len(syms), ", ".join(syms))
    col.detail(syms)
    paths = SN.write(cfg, d, col.db, syms)
    log.info("Đã xuất %d snapshot vào %s", len(paths), os.path.join(d, "snapshots"))
    return syms


def loop(cfg, d):
    """Chạy liên tục ở cửa sổ lệnh (cùng dịch vụ mà app dùng khi chạy nền)."""
    from collector.service import Service
    sv = Service(cfg, d)
    try:
        sv.run()
    except KeyboardInterrupt:
        log.info("Dừng theo yêu cầu")
        sv.stop()
        sv.liq.stop()
    finally:
        sv.db.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Thu thập dữ liệu thị trường Binance USDⓈ-M Futures (chỉ dữ liệu công khai)")
    ap.add_argument("che_do", nargs="?", choices=["nhanh", "chi-tiet", "loop"], default=None)
    ap.add_argument("--symbol", help="lấy đầy đủ ngay cho một coin, vd SOLUSDT")
    ap.add_argument("--config", default=None)
    ap.add_argument("--thanh-ly-giay", type=int, default=0, help="nghe luồng thanh lý N giây trước khi xuất snapshot")
    ap.add_argument("--in-nen", action="store_true", help="khi --symbol: in cả nến trong snapshot")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    if not a.che_do and not a.symbol:
        ap.print_help()
        return 2
    cfg = load_config(a.config)
    d = out_dir(cfg)
    setup_logging(d, a.verbose)
    db = DB(os.path.join(d, cfg["db"]))
    col = Collector(cfg, db)
    liq = None
    if a.thanh_ly_giay and a.che_do != "loop":
        liq = LiqListener(cfg["ws_thanh_ly"], db, flush_s=10)
        liq.start()
    t0 = time.time()
    try:
        if a.symbol:
            col.one_symbol(a.symbol)
            col.context()
            if liq:
                _wait_liq(liq, a.thanh_ly_giay - (time.time() - t0))
            sym = a.symbol.upper()
            ref = [s for s in ("BTCUSDT", "ETHUSDT") if s != sym and not db.latest("ticker", s, "24h")]
            for s in ref:                     # bối cảnh cần BTC/ETH: lấy nếu DB chưa có
                col.one_symbol(s)
            SN.write(cfg, d, db, [sym])
            snap = SN.build(db, cfg, sym, ctx=SN.context_block(db, cfg), with_candles=a.in_nen)
            print(json.dumps(snap, ensure_ascii=False, indent=2, default=str))
        elif a.che_do == "nhanh":
            col.quick()
            os.makedirs(os.path.join(d, "snapshots"), exist_ok=True)
            SN._dump(SN.overview(db, cfg), os.path.join(d, "snapshots", "_tong_quan.json"))
        elif a.che_do == "chi-tiet":
            col.context()
            col.quick()
            if liq:
                _wait_liq(liq, a.thanh_ly_giay - (time.time() - t0))
            run_detail(col, cfg, d)
        else:
            db.close()
            loop(cfg, d)
            return 0
    finally:
        if liq:
            liq.stop()
        db.close()
    log.info("Hoàn tất sau %.1f giây – %d request tới Binance", time.time() - t0, col.cli.request_count)
    return 0


def _wait_liq(liq, secs):
    if secs > 0:
        log.info("Nghe luồng thanh lý thêm %.0f giây…", secs)
        time.sleep(secs)
    liq.flush()


if __name__ == "__main__":
    sys.exit(main())
