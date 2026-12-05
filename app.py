# -*- coding: utf-8 -*-
"""
Binance Futures Scanner – ứng dụng bảng điều khiển.
Chạy một máy chủ nội bộ (chỉ máy này truy cập được: http://127.0.0.1:8686) và mở trình duyệt.
Các nút trên trang: Quét ngay · Tự động quét · Kiểm chứng · Cấu hình · Thư mục kết quả · Thoát.
Chạy bằng pythonw.exe thì không hiện cửa sổ đen.
"""
import collections
import json
import logging
import os
import socket
import subprocess
import urllib.request
import sys
import threading
import time
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(BASE_DIR, "ket_qua"), exist_ok=True)
if sys.stdout is None or sys.stderr is None:  # pythonw.exe: không có cửa sổ console
    _sink = open(os.path.join(BASE_DIR, "ket_qua", "app_console.log"), "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or _sink
    sys.stderr = sys.stderr or _sink

sys.path.insert(0, BASE_DIR)
import extra_sources as xs  # noqa: E402
import report  # noqa: E402
import report_html  # noqa: E402
import scanner as sc  # noqa: E402
import signals  # noqa: E402
import tonghop  # noqa: E402
import desktop  # noqa: E402
from binance_client import BinanceError, GeoBlockedError  # noqa: E402
from notifier import Telegram, load_env, read_env  # noqa: E402
from storage import Store  # noqa: E402

log = logging.getLogger("scanner")
CONFIG = os.path.join(BASE_DIR, "config.yaml")
ENV_FILE = os.path.join(BASE_DIR, ".env")
# Android (Termux): không có Notepad / trình quản lý file -> sửa cấu hình và khoá API ngay trên trang
IS_ANDROID = "com.termux" in os.environ.get("PREFIX", "") or bool(os.environ.get("TERMUX_VERSION"))
ENV_KEYS = ["TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "GCAL_URL", "GCAL_TOKEN"]   # .env: Telegram + Google Calendar


class State:
    def __init__(self):
        self.lock = threading.Lock()
        self.busy = None
        self.message = "Sẵn sàng"
        self.auto = False
        self.interval_min = 15
        self.next_at = 0.0
        self.last_ts = None
        self.review_ready = None
        self.alerts = collections.deque(maxlen=50)
        self.prev_above = {}
        self.alert_id = 0
        self.confirmed = []          # tín hiệu đã xác nhận của lượt quét gần nhất (cho bảng tín hiệu)
        self.widget_seen = 0.0       # lần cuối bảng tín hiệu hỏi dữ liệu (biết cửa sổ còn mở hay không)
        self.widget_opened = 0.0
        self.failed = False
        self.last_ok = 0.0           # lúc lượt quét gần nhất thành công
        self.port = 8686
        self.q6_busy = False         # công cụ quét 6 tiêu chí (quet6/) chạy ở luồng riêng
        self.q6_msg = "Chưa quét"
        self.q6_last = 0.0
        self.ls_busy = False         # bộ quyết định Long/Short (longshort/) chạy ở luồng riêng
        self.ls_msg = "Chưa quét"
        self.ls_last = 0.0

    def snapshot(self):
        with self.lock:
            msg = self.message
            if self.auto and not self.busy and self.next_at:
                msg += f" · lượt tự động tiếp theo lúc {datetime.fromtimestamp(self.next_at):%H:%M}"
            return {"busy": self.busy, "message": msg, "auto": self.auto, "interval_min": self.interval_min,
                    "last_ts": self.last_ts, "review_ready": self.review_ready, "alerts": list(self.alerts),
                    "mobile": IS_ANDROID, "windows": desktop.IS_WIN, "startup": desktop.startup_enabled(),
                    "widget_open": time.time() - self.widget_seen < 25,
                    "q6_busy": self.q6_busy, "q6_msg": self.q6_msg, "ls_busy": self.ls_busy, "ls_msg": self.ls_msg,
                    "next_at": self.next_at if self.auto else None, "failed": self.failed}


S = State()


class StatusHandler(logging.Handler):
    """Đưa dòng log của việc đang chạy (quét / kiểm chứng) lên thanh trạng thái.
    Log của luồng chạy nền khác (vd luồng thanh lý) không ghi đè thông báo."""

    def emit(self, record):
        if record.levelno >= logging.INFO and threading.current_thread().name.startswith("job-"):
            S.message = record.getMessage()[:300]


class ConfigError(Exception):
    pass


def reload_env():
    """Đọc lại .env (bạn có thể đã sửa bằng Notepad khi phần mềm đang chạy)."""
    try:
        load_env(ENV_FILE, override=True, keys=ENV_KEYS)
    except OSError as e:
        log.warning("Không đọc được .env: %s", e)


def _num(v, lo=None, hi=None, integer=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or (integer and not isinstance(v, int)):
        return False
    return (lo is None or v >= lo) and (hi is None or v <= hi)


def check_values(cfg):
    """Kiểm tra các giá trị số quan trọng (sai kiểu / ngoài khoảng sẽ làm phần mềm quét liên tục hoặc không mở được).
    Trả về danh sách lỗi (rỗng = ổn)."""
    errs = []
    A = cfg.get("app") or {}
    W = cfg.get("watch") or {}
    B = cfg.get("bao_tin_hieu") or {}
    if not _num(W.get("interval_min"), 1, 1440):
        errs.append("watch.interval_min phải là số phút từ 1 đến 1440")
    if "port" in A and not _num(A.get("port"), 1024, 65535, integer=True):
        errs.append("app.port phải là số nguyên từ 1024 đến 65535")
    if "quet6_moi_phut" in A and not _num(A.get("quet6_moi_phut"), 0, 1440):
        errs.append("app.quet6_moi_phut phải là số từ 0 (tắt) đến 1440")
    if "longshort_moi_phut" in A and not _num(A.get("longshort_moi_phut"), 0, 1440):
        errs.append("app.longshort_moi_phut phải là số từ 0 (tắt) đến 1440")
    if "hien_tin_hieu_giay" in A and not _num(A.get("hien_tin_hieu_giay"), 5, 3600):
        errs.append("app.hien_tin_hieu_giay phải là số giây từ 5 đến 3600")
    if not isinstance((cfg.get("report") or {}).get("output_dir"), str) or not cfg["report"]["output_dir"].strip():
        errs.append("report.output_dir phải là tên thư mục")
    for k, lo, hi in (("nguong_diem", 0, 100), ("nhac_lai_sau_gio", 0, 168), ("nguong_huong", 0, 100)):
        if k in B and not _num(B.get(k), lo, hi):
            errs.append(f"bao_tin_hieu.{k} phải là số từ {lo} đến {hi}")
    return errs


def cfg_now():
    try:
        cfg = sc.load_config(CONFIG)
    except SystemExit as e:  # load_config báo lỗi cấu hình bằng SystemExit
        raise ConfigError(str(e))
    errs = check_values(cfg)
    if errs:
        raise ConfigError("config.yaml có giá trị sai: " + "; ".join(errs))
    return cfg


def modes_of(cfg):
    return [m for m in sc.ALL_MODES if m in (cfg.get("modes") or sc.ALL_MODES)]


CLIENT = {"c": None, "key": None}


def client_for(cfg):
    key = json.dumps(cfg["api"], sort_keys=True, default=str)  # đổi bất kỳ thiết lập api nào -> tạo client mới
    if CLIENT["c"] is None or CLIENT["key"] != key:
        CLIENT["c"], CLIENT["key"] = sc.make_client(cfg), key
    return CLIENT["c"]


def job(kind, auto=False):
    """Chạy một việc (scan / review) ở luồng nền. Mỗi việc dùng kết nối SQLite riêng của luồng đó.
    Quét bằng tay: chạy cùng lúc cả 3 bộ (bộ quét chính, 6 tiêu chí, Long/Short) -> một kết luận cuối cùng."""
    if kind == "scan" and not auto:
        q6_job()
        ls_job()
    with S.lock:
        if S.busy:
            return False
        if auto and (not S.auto or time.time() < S.next_at):  # kiểm tra lại trong khóa: tránh quét trùng
            return False
        S.busy = kind
        S.message = "Đang quét…" if kind == "scan" else "Đang kiểm chứng…"
    threading.Thread(target=_run_job, args=(kind,), daemon=True, name=f"job-{kind}").start()
    return True


_DEDUP = {}


def dedup_for(cfg):
    out = sc.resolve(cfg["report"]["output_dir"])
    hours = (cfg.get("bao_tin_hieu") or {}).get("nhac_lai_sau_gio", 4)
    key = (out, hours)
    if key not in _DEDUP:
        _DEDUP.clear()
        _DEDUP[key] = signals.Deduper(os.path.join(out, "da_bao.json"), hours)
    return _DEDUP[key]


def _run_job(kind):
    try:
        cfg = cfg_now()
        S.interval_min = cfg["watch"]["interval_min"]
        store = Store(sc.resolve(cfg["database"]["path"]))
        client = client_for(cfg)
        if kind == "scan":
            results, ts_ms, ctx = sc.scan_once(client, cfg, store, modes_of(cfg))
            sc.output(results, ts_ms, cfg, open_browser=False, ctx=ctx)
            sc.new_alerts(results, S.prev_above, cfg)      # cập nhật trạng thái theo dõi của bộ quét chính
            # phiếu của bộ quét chính -> gộp vào KẾT LUẬN CUỐI CÙNG (cảnh báo / bảng tín hiệu theo kết luận cuối cùng)
            th_set("chinh", tonghop.vote_main(results))
            th_rebuild(cfg)
            S.last_ts = datetime.fromtimestamp(ts_ms / 1000).strftime("%d/%m/%Y %H:%M:%S")
            n = sum(len(v) for v in results.values())
            S.message = f"Quét xong lúc {datetime.now():%H:%M:%S} ({n} coin)"
            S.failed = False
            S.last_ok = time.time()
        else:
            sc.review_all(client, cfg, store, modes_of(cfg))
            S.review_ready = int(time.time())
            S.message = f"Kiểm chứng xong lúc {datetime.now():%H:%M:%S}"
        store.conn.close()
    except ConfigError as e:
        S.failed = True
        log.error(str(e))
        S.message = "LỖI cấu hình: " + str(e).splitlines()[0]
    except GeoBlockedError as e:
        S.failed = True
        log.error(str(e))
        S.message = "LỖI: " + str(e)
    except BinanceError as e:
        S.failed = True
        S.message = f"Lỗi Binance: {e}"
        log.error("Lỗi Binance: %s", e)
    except Exception as e:
        S.failed = True
        S.message = f"Lỗi: {e}"
        log.exception("Lỗi không mong muốn")
    finally:
        with S.lock:
            S.busy = None
            if kind == "scan" and S.auto:
                # lượt lỗi (vd vừa khởi động máy, mạng chưa sẵn sàng): thử lại sau 1 phút thay vì chờ cả chu kỳ
                S.next_at = time.time() + (60 if S.failed else S.interval_min * 60)
        if kind == "scan" and S.auto and not S.failed:
            try:
                q6_maybe_auto(cfg_now())
            except Exception:
                log.exception("Không chạy được quét 6 tiêu chí tự động")
            try:
                ls_maybe_auto(cfg_now())
            except Exception:
                log.exception("Không chạy được quét Long/Short tự động")


# ---------------------------------------------------------------- quét 6 tiêu chí (quet6/)
Q6_DIR = os.path.join(BASE_DIR, "quet6")


def q6_out_dir(q6cfg):
    d = q6cfg["ket_qua"]["thu_muc"]
    return d if os.path.isabs(d) else os.path.join(Q6_DIR, d)


def q6_job():
    """Chạy công cụ quét 6 tiêu chí ở luồng nền (không chặn lượt quét chính)."""
    with S.lock:
        if S.q6_busy:
            return False
        S.q6_busy = True
        S.q6_msg = "Đang quét 6 tiêu chí…"
    threading.Thread(target=_run_q6, daemon=True, name="quet6-nen").start()
    return True


def _run_q6():
    try:
        from quet6 import main as q6
        res = q6.scan(q6.load_config(), quiet=True)
        th_set("q6", tonghop.vote_q6(res["rows"]))
        th_rebuild()
        S.q6_msg = (f"Quét xong lúc {datetime.now():%H:%M:%S} · {len(res['rows'])} coin từ 4/6 điểm"
                    + (f" · {len(res['errors'])} coin lỗi" if res["errors"] else ""))
    except Exception as e:
        S.q6_msg = f"Lỗi: {e}"
        log.exception("Quét 6 tiêu chí lỗi")
    finally:
        with S.lock:
            S.q6_busy = False
            S.q6_last = time.time()


def q6_maybe_auto(cfg):
    """Sau mỗi lượt quét tự động: chạy thêm quét 6 tiêu chí nếu đã quá app.quet6_moi_phut phút (0 = tắt)."""
    every = float((cfg.get("app") or {}).get("quet6_moi_phut", 15) or 0)
    if every > 0 and time.time() - S.q6_last >= every * 60 - 30:
        q6_job()


# ---------------------------------------------------------------- bộ quyết định Long/Short (longshort/)
LS = {"engine": None}
LS_DB = os.path.join(BASE_DIR, "lich_su_longshort.db")


def ls_engine():
    if LS["engine"] is None:
        from longshort.engine import Engine
        from quet6 import main as q6
        LS["engine"] = Engine(q6.load_config(), LS_DB, listener=sc.LIQ, notify=None)   # cảnh báo theo kết luận cuối cùng
    return LS["engine"]


def ls_notify(new_signals, lcfg):
    """Cảnh báo tín hiệu Long/Short: thông báo máy tính / điện thoại, Telegram, thông báo trên trang."""
    from longshort.engine import message
    port = S.port
    reload_env()
    tg = Telegram(os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID"))
    for sig in new_signals:
        lines = message(sig)
        title, body = lines[0], lines[1:]
        url = f"http://127.0.0.1:{port}/long-short"
        try:
            if desktop.IS_WIN:
                signals.windows_toast(title, body[:4], url)
            elif signals.shutil.which("termux-notification"):
                signals.subprocess.Popen(["termux-notification", "--title", title, "--content", "\n".join(body),
                                          "--priority", "high", "--sound", "--action", f"termux-open-url {url}"],
                                         stdout=signals.subprocess.DEVNULL, stderr=signals.subprocess.DEVNULL)
        except Exception as e:
            log.warning("Không hiện được thông báo: %s", e)
        if (lcfg.get("dau_ra") or {}).get("telegram", True) and tg.enabled:
            try:
                tg.send("\n".join(lines))
            except Exception as e:
                log.warning("Không gửi được Telegram: %s", e)
        S.alert_id += 1
        S.alerts.append({"id": S.alert_id, "ts": int(time.time() * 1000), "kind": "xac_nhan", "title": title,
                         "body": " · ".join(body[:3]), "symbol": sig["res"]["sym"]})
    signals.play_sound()


def ls_job():
    with S.lock:
        if S.ls_busy:
            return False
        S.ls_busy = True
        S.ls_msg = "Đang quét Long/Short…"
    threading.Thread(target=_run_ls, daemon=True, name="longshort-nen").start()
    return True


def _run_ls():
    def prog(m):
        S.ls_msg = m
    try:
        out = ls_engine().scan(prog)
        th_rebuild()
        n = len(out.get("moi") or [])
        S.ls_msg = f"Quét xong lúc {datetime.now():%H:%M:%S} · {len(out['rows'])} coin · {n} tín hiệu mới"
    except Exception as e:
        S.ls_msg = f"Lỗi: {e}"
        log.exception("Quét Long/Short lỗi")
    finally:
        with S.lock:
            S.ls_busy = False
            S.ls_last = time.time()


def ls_maybe_auto(cfg):
    every = float((cfg.get("app") or {}).get("longshort_moi_phut", 15) or 0)
    if every > 0 and time.time() - S.ls_last >= every * 60 - 30:
        ls_job()


# ---------------------------------------------------------------- VÀNG + COIN LỚN (vang/: XAUUSDT, BTC, ETH, BNB, SOL – mỗi 5 phút)
VG = {"engines": {}, "busy": False, "msg": "Chưa chạy", "err": {}, "kick": threading.Event(), "cfg": None,
      "lock": threading.Lock(), "on": False, "expert": {}, "expert_out": None}
NOTIFY_LOCK = threading.Lock()          # một luồng gửi thông báo tại một thời điểm: chống báo trùng + hỏng file chống trùng


def vg_cfg():
    if VG["cfg"] is None:
        from vang.engine import load_config as _vl
        VG["cfg"] = _vl()
    return VG["cfg"]


def vg_assets():
    try:
        return list((vg_cfg().get("tai_san") or {"XAUUSDT": {}}).keys())
    except Exception:
        return ["XAUUSDT"]


def vg_run(only=None):
    """Một lượt phân tích cho mọi tài sản (hoặc một). Tín hiệu mới -> thông báo trên trang + Windows/Telegram/Calendar."""
    if not VG["lock"].acquire(blocking=False):        # đang có lượt chạy: không chạy chồng (cùng Engine / cùng DB)
        return False
    VG["busy"] = True
    try:
        from vang import engine as VE
        client = None
        for sym in ([only] if only else vg_assets()):
            VG["msg"] = f"Đang phân tích {sym}…"
            try:
                eng = VG["engines"].get(sym)
                if eng is None:
                    eng = VE.Engine(vg_cfg(), symbol=sym, client=client)
                    VG["engines"][sym] = eng
                client = eng.cli                              # dùng chung một client (chung bộ đếm giới hạn tần suất)
                out = eng.run()
                VG["err"].pop(sym, None)
                try:
                    VG["expert"][sym] = VE.expert_for(eng, out)          # nhận định chuyên gia thường trực
                except Exception as e:
                    log.exception("Chuyên gia %s lỗi", sym)
                    VG["expert"][sym] = {"sym": sym, "ten": out.get("ten") or sym, "trang_thai": "LỖI", "ke_hoach": None,
                                         "ket_luan": f"Không phân tích được: {type(e).__name__}", "canh_bao": [], "ghi_chu": []}
            except Exception as e:
                VG["err"][sym] = f"{type(e).__name__}: {e}"
                log.exception("Phân tích %s lỗi", sym)
                continue
            new = out.get("tin_hieu_moi") or []
            if new and (eng.cfg.get("thong_bao") or {}).get("bat", True):
                try:
                    try:
                        cfg = cfg_now()
                    except Exception:
                        cfg = {}                              # config.yaml đang lỗi: vẫn báo bằng cài đặt mặc định
                    items = [(VE.notify_row(sg, sym, out.get("ten") or sym), "LONG" if sg["huong"] > 0 else "SHORT") for sg in new]
                    with NOTIFY_LOCK:
                        now = time.time()
                        for r, side in items:
                            title, lines = signals.message(r, side)
                            S.alert_id += 1
                            S.alerts.append({"id": S.alert_id, "ts": int(now * 1000), "kind": "tai_san",
                                             "title": f"{(out.get('ten') or sym).upper()} – " + title,
                                             "body": " · ".join(lines), "symbol": sym, "side": side})
                        reload_env()
                        tg = Telegram(os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID"))
                        signals.notify(items, cfg, tg, port=int((cfg.get("app") or {}).get("port", 8686)))
                except Exception:
                    log.exception("Lỗi khi gửi thông báo tín hiệu %s", sym)
        VG["msg"] = f"Cập nhật {datetime.now():%H:%M:%S}" + (f" · lỗi: {', '.join(VG['err'])}" if VG["err"] else "")
        cg_update()
        return True
    finally:
        VG["busy"] = False
        VG["lock"].release()


def cg_update():
    """Gộp nhận định chuyên gia của mọi tài sản -> một lệnh ưu tiên; báo khi một tài sản chuyển sang CÓ THỂ VÀO."""
    from vang import chuyen_gia as CG
    rows = [VG["expert"][s] for s in vg_assets() if s in VG["expert"]]
    chon = CG.pick(rows)
    VG["expert_out"] = {"time": int(time.time() * 1000), "rows": rows, "chon": chon, "tom_tat": CG.summary(rows, chon)}
    ready = [r for r in rows if r.get("trang_thai") == "CÓ THỂ VÀO" and r.get("ke_hoach")]
    if not ready:
        return
    try:
        cfg = cfg_now()
    except Exception:
        cfg = {}
    with NOTIFY_LOCK:
        dd = signals.Deduper(os.path.join(BASE_DIR, "ket_qua_vang", "chuyen_gia_da_bao.json"), hours=8)
        items = []
        for r in ready:
            p = r["ke_hoach"]
            items.append(({"symbol": r["sym"], "score": 0, "huong": None, "duong_dan": f"/vang?s={r['sym']}",
                           "ket_luan": f"CHUYÊN GIA – {r['ket_luan']} (độ tin cậy {r.get('do_tin_cay')})",
                           "plan": {"entry_lo": p["vao"], "entry_hi": p["vao"], "entry": p["vao"], "sl": p["sl"],
                                    "sl_pct": p["rui_ro_pct_gia"], "tp1": p["tp"], "tp2": p["tp"], "rr1": p["rr"], "rr2": p["rr"]},
                           "price": p["vao"]}, p["huong"]))
        fresh = dd.fresh(items, time.time(), commit=False)
        if not fresh:
            return
        now = time.time()
        for r, side in fresh:
            title, lines = signals.message(r, side)
            S.alert_id += 1
            S.alerts.append({"id": S.alert_id, "ts": int(now * 1000), "kind": "chuyen_gia", "title": "CHUYÊN GIA – " + title,
                             "body": " · ".join(lines), "symbol": r["symbol"], "side": side})
        try:
            reload_env()
            tg = Telegram(os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID"))
            signals.notify(fresh, cfg, tg, port=int((cfg.get("app") or {}).get("port", 8686)))
        except Exception:
            log.exception("Lỗi khi gửi thông báo chuyên gia")
        dd.commit(fresh, now)


# ---------------------------------------------------------------- COIN TĂNG NÓNG (coin_nong/: thống kê 4.325 lần tăng nóng – mỗi 5 phút)
CN = {"out": None, "busy": False, "msg": "Chưa chạy", "kick": threading.Event(), "tt": None}


def cn_von():
    try:
        import yaml
        with open(os.path.join(BASE_DIR, "quet6", "config.yaml"), encoding="utf-8") as f:
            v = (yaml.safe_load(f) or {}).get("von") or {}
        return float(v.get("von_usdt", 1000)), float(v.get("rui_ro_moi_lenh_pct", 1.0))
    except Exception:
        return 1000.0, 1.0


def cn_run():
    """Một lượt: nến 1h mọi coin (chỉ tải nến mới khi sang giờ), giá + funding -> 3 danh sách sắp/đang/đã nóng."""
    if CN["busy"]:
        return False
    CN["busy"] = True
    try:
        from coin_nong.thi_truong import ThiTruong
        if CN["tt"] is None:
            von, rr = cn_von()
            CN["tt"] = ThiTruong(sc.make_client(cfg_now()), von, rr)
        tt = CN["tt"]
        tt.von, tt.rr = cn_von()
        o = tt.update()
        CN["out"] = {"time": o["time"], "coin": o["dang_nong"], "loi": [], "so_cap": o["so_coin"], "tong_ket": o["tong_ket"],
                     "von": tt.von, "rui_ro_pct": tt.rr}
        CN["msg"] = tt.msg
        return True
    except Exception as e:
        CN["msg"] = f"Lỗi: {type(e).__name__}: {e}"
        log.exception("Quét coin nóng lỗi")
        return False
    finally:
        CN["busy"] = False


def cn_status_msg():
    tt = CN["tt"]
    return (tt.msg if tt and CN["busy"] else CN["msg"])


def cn_loop(every_min):
    time.sleep(3)
    while True:
        try:
            cn_run()
        except Exception:
            log.exception("Luồng coin nóng lỗi")
        CN["kick"].wait(max(1.0, every_min) * 60)
        CN["kick"].clear()


def cn_start(app_cfg):
    if not app_cfg.get("coin_nong", True):
        CN["msg"] = "Đã tắt trong config.yaml (app.coin_nong: false)"
        return
    threading.Thread(target=cn_loop, args=(float(app_cfg.get("coin_nong_phut", 1)),), daemon=True, name="coin-nong").start()


# ---------------------------------------------------------------- TIN NIÊM YẾT / HỦY NIÊM YẾT (coin_nong/tin_tuc.py – mỗi phút)
TIN = {"tt": None, "out": {"su_kien": [], "msg": "Chưa chạy"}, "perps": set(), "perps_t": 0, "cli": None}


def tin_run(now=None):
    from coin_nong.tin_tuc import TinTuc
    if TIN["tt"] is None:
        TIN["tt"] = TinTuc()
    T = TIN["tt"]
    T.lay()
    now = now or time.time()
    tt = CN["tt"]
    if tt and tt.onboard:
        perps = set(tt.onboard)
        gia = {s: float(x["lastPrice"]) for s, x in (tt.tick or {}).items() if x.get("lastPrice")}
    else:                                          # màn hình coin nóng chưa tải xong: tự lấy danh sách hợp đồng + giá
        if TIN["cli"] is None:
            TIN["cli"] = sc.make_client(cfg_now())
        cli = TIN["cli"]
        if not TIN["perps"] or now - TIN["perps_t"] > 3600:
            info = cli.exchange_info()
            TIN["perps"] = {x["symbol"] for x in info["symbols"] if x.get("contractType") == "PERPETUAL"
                            and x.get("quoteAsset") == "USDT" and x.get("status") == "TRADING"}
            TIN["perps_t"] = now
        perps = TIN["perps"]
        gia = {x["symbol"]: float(x["lastPrice"]) for x in cli.ticker_24h() if x.get("lastPrice")}
    von, rr = cn_von()
    ev = T.su_kien(perps, gia, von, rr, int(now * 1000))
    TIN["out"] = {"su_kien": ev, "msg": T.msg, "kiem_chung": T.tom_tat(), "time": int(now * 1000)}
    tin_notify(ev, now)


def tin_notify(ev, now):
    """Báo 2 lần cho mỗi tin hủy niêm yết spot: khi phát hiện (CHỜ) và khi tới cửa sổ vào lệnh (CÓ THỂ SHORT)."""
    items = []
    for r in ev:
        if r["loai"] != "HUY_SPOT" or r["trang_thai"] not in ("CHỜ", "CÓ THỂ SHORT"):
            continue
        p = r.get("ke_hoach") or {}
        base = r["sym"].replace("USDT", "")
        if r["trang_thai"] == "CHỜ":
            tieu = f"📰 TIN HỦY NIÊM YẾT {base} – chờ {datetime.fromtimestamp(r['vao_tu_ms'] / 1000):%H:%M} rồi mới xét SHORT"
        else:
            tieu = f"🔻 SHORT {base} – trong cửa sổ sau tin hủy niêm yết (tới {datetime.fromtimestamp(r['vao_den_ms'] / 1000):%H:%M})"
        dong = [r["tieu_de"], r["huong_dan"]]
        if p:
            dong.append(f"Giá ~{p['vao']:.6g} · cắt lỗ {p['sl']:.6g} (+{p['sl_pct']}%) · giữ {p['giu_gio']} giờ · giá trị lệnh ~{p['gia_tri_lenh']:.0f} USDT")
        dong.append("Mẫu kiểm chứng nhỏ (24 tin) – rủi ro nhỏ, luôn đặt cắt lỗ")
        items.append(({"symbol": f"{r['sym']}#{r['t']}#{r['trang_thai']}", "tieu_de": tieu, "dong": dong,
                       "duong_dan": f"/?s={r['sym']}"}, "SHORT"))
    if not items:
        return
    try:
        cfg = cfg_now()
    except Exception:
        cfg = {}
    with NOTIFY_LOCK:
        dd = signals.Deduper(os.path.join(BASE_DIR, "ket_qua", "tin_da_bao.json"), hours=72)
        fresh = dd.fresh(items, now, commit=False)
        if not fresh:
            return
        for r, side in fresh:
            S.alert_id += 1
            S.alerts.append({"id": S.alert_id, "ts": int(now * 1000), "kind": "tin", "title": r["tieu_de"],
                             "body": " · ".join(r["dong"]), "symbol": r["symbol"].split("#")[0], "side": side})
        try:
            reload_env()
            tg = Telegram(os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID"))
            signals.notify(fresh, cfg, tg, port=int((cfg.get("app") or {}).get("port", 8686)))
        except Exception:
            log.exception("Lỗi khi gửi thông báo tin hủy niêm yết")
        dd.commit(fresh, now)


def tin_loop():
    time.sleep(5)
    while True:
        try:
            tin_run()
        except Exception as e:
            TIN["out"] = dict(TIN["out"], msg=f"Lỗi tin Binance: {type(e).__name__}: {e}")
            log.exception("Luồng tin niêm yết lỗi")
        time.sleep(60)


def tin_start(app_cfg):
    if not app_cfg.get("tin_niem_yet", True):
        TIN["out"] = {"su_kien": [], "msg": "Đã tắt trong config.yaml (app.tin_niem_yet: false)"}
        return
    threading.Thread(target=tin_loop, daemon=True, name="tin-niem-yet").start()


def vg_loop(every_min):
    time.sleep(20)                                     # để các bộ quét khác khởi động trước
    while True:
        try:
            vg_run()
        except Exception:                              # không bao giờ để luồng nền chết
            log.exception("Lượt phân tích vàng / coin lớn lỗi")
        VG["kick"].wait(max(1.0, every_min) * 60)
        VG["kick"].clear()


def vg_start(app_cfg):
    if not app_cfg.get("vang", True):
        VG["msg"] = "Đã tắt trong config.yaml (app.vang: false)"
        return
    try:
        every = float(vg_cfg().get("chu_ky_phut", 5))
    except Exception:
        every = 5.0
    VG["on"] = True
    threading.Thread(target=vg_loop, args=(every,), daemon=True, name="vang").start()


def vg_result(sym):
    sym = (sym or "XAUUSDT").upper()
    if sym not in vg_assets():
        return json.dumps({"error": f"{sym} chưa có trong mục tai_san của vang/config.yaml"}, ensure_ascii=False)
    eng = VG["engines"].get(sym)
    out = eng.last if eng and eng.last else None
    if out is None:
        f = os.path.join(BASE_DIR, "ket_qua_vang", f"moi_nhat_{sym}.json")      # kết quả lần mở trước
        if os.path.exists(f):
            try:
                with open(f, encoding="utf-8") as fh:
                    out = json.load(fh)
            except ValueError:
                out = None
    if out is not None:
        # luôn kèm lỗi lượt gần nhất + tuổi kết quả để giao diện cảnh báo khi kết quả đã cũ (không hiện cũ như mới)
        out = dict(out, loi_moi_nhat=VG["err"].get(sym), tuoi_giay=round(time.time() - out.get("time", 0) / 1000),
                   chu_ky_giay=float(vg_cfg().get("chu_ky_phut", 5)) * 60, dang_chay=VG["on"])
        return json.dumps(out, ensure_ascii=False, default=str)
    err = VG["err"].get(sym)
    return json.dumps({"error": f"Lỗi: {err}" if err else "Đang phân tích lần đầu (tải lịch sử nến) – chờ khoảng 1 phút"},
                      ensure_ascii=False)


def vg_list():
    out = []
    cfg = vg_cfg()
    for sym in vg_assets():
        eng = VG["engines"].get(sym)
        last = eng.last if eng else None
        out.append({"sym": sym, "ten": (cfg.get("tai_san") or {}).get(sym, {}).get("ten", sym),
                    "gia": last and last.get("gia"), "ket_luan": last and last.get("ket_luan"),
                    "do_tin_cay": last and last.get("do_tin_cay"), "nguon": last and last.get("nguon_ket_luan")})
    return out


# ---------------------------------------------------------------- DỮ LIỆU THỊ TRƯỜNG (collector/ chạy nền)
TD = {"svc": None, "err": None}


def td_extra():
    """Coin đang có kết luận trên trang chính -> luôn có dữ liệu chi tiết (tối đa 20 coin, mạnh nhất trước)."""
    try:
        out = json.loads(th_result() or "{}")
    except ValueError:
        return []
    rows = [r for r in out.get("rows") or [] if r.get("muc") != "ĐỨNG NGOÀI"]
    return [r["sym"] for r in rows[:20]]


def td_start(app_cfg):
    """Khởi động dịch vụ thu thập dữ liệu (tắt bằng app.thu_thap_du_lieu: false trong config.yaml)."""
    if not app_cfg.get("thu_thap_du_lieu", True):
        TD["err"] = "Đã tắt trong config.yaml (app.thu_thap_du_lieu: false)"
        return
    try:
        from collector.main import load_config as td_load, out_dir as td_dir
        from collector.service import Service
        ccfg = td_load()
        d = td_dir(ccfg)
        lg = logging.getLogger("collector")
        lg.setLevel(logging.INFO)
        lg.propagate = False
        fh = logging.FileHandler(os.path.join(d, "thu_thap.log"), encoding="utf-8")
        fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(message)s"))
        lg.handlers = [fh]
        TD["svc"] = Service(ccfg, d, extra_fn=td_extra)
        TD["svc"].start()
    except Exception as e:
        TD["err"] = f"Không khởi động được: {type(e).__name__}: {e}"
        log.exception("Không khởi động được dịch vụ thu thập dữ liệu")


def td_status():
    sv = TD["svc"]
    if not sv:
        return {"on": False, "message": TD["err"] or "Chưa chạy"}
    st = sv.status()
    st["on"] = True
    try:
        st["thi_truong"] = sv.market()
    except Exception as e:
        st["thi_truong"] = None
        st["loi_doc"] = str(e)
    return st


def td_coin(sym):
    sv = TD["svc"]
    if not sv:
        return {"error": TD["err"] or "Dịch vụ thu thập dữ liệu chưa chạy"}
    if not sym.isalnum():
        return {"error": "Tên coin không hợp lệ"}
    try:
        snap = sv.snapshot(sym)
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}
    if snap["gia"]["hien_tai"] is None:
        return {"error": f"Chưa có dữ liệu cho {sym}"}
    snap["co_chi_tiet"] = sym in sv.detail_syms
    return snap


# ---------------------------------------------------------------- KẾT LUẬN CUỐI CÙNG (gộp 3 bộ)
TH = {"lock": threading.Lock(), "phieu": None}
TH_MAX_AGE_H = 3


def th_dir():
    try:
        return report.ensure_dir(sc.resolve(cfg_now()["report"]["output_dir"]))
    except Exception:
        return report.ensure_dir(os.path.join(BASE_DIR, "ket_qua"))


def th_votes():
    """Phiếu đã lưu của bộ quét chính và 6 tiêu chí (giữ qua lần tắt/mở phần mềm)."""
    if TH["phieu"] is None:
        try:
            with open(os.path.join(th_dir(), "tong_hop_phieu.json"), encoding="utf-8") as f:
                TH["phieu"] = json.load(f)
        except (OSError, ValueError):
            TH["phieu"] = {}
    return TH["phieu"]


def th_set(kind, votes):
    with TH["lock"]:
        v = th_votes()
        v[kind] = {"t": int(time.time() * 1000), "phieu": votes}
        try:
            tmp = os.path.join(th_dir(), "tong_hop_phieu.json.tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(v, f, ensure_ascii=False, default=str)
            os.replace(tmp, os.path.join(th_dir(), "tong_hop_phieu.json"))
        except OSError as e:
            log.warning("Không lưu được phiếu tổng hợp: %s", e)


def th_result():
    f = os.path.join(th_dir(), "tong_hop.json")
    if not os.path.exists(f):
        return "{}"
    with open(f, encoding="utf-8") as fh:
        return fh.read()


def th_rebuild(cfg=None):
    """Gộp phiếu mới nhất của 3 bộ -> kết luận cuối cùng; cảnh báo coin mới đạt MẠNH / KHÁ (mỗi coin/chiều 1 lần / N giờ)."""
    try:
        cfg = cfg or cfg_now()
        with TH["lock"]:
            v = th_votes()
            try:
                ls_out = json.loads(ls_result() or "{}")
            except ValueError:
                ls_out = {}
            meta = {"chinh": (v.get("chinh") or {}).get("t"), "q6": (v.get("q6") or {}).get("t"), "ls": ls_out.get("time")}
            fresh_ms = time.time() * 1000 - TH_MAX_AGE_H * 3_600_000      # phiếu cũ hơn 3 giờ (vd. từ hôm qua) không gộp
            ok = {k: bool(t) and t >= fresh_ms for k, t in meta.items()}
            vm = (v.get("chinh") or {}).get("phieu") or {} if ok["chinh"] else {}
            vq = (v.get("q6") or {}).get("phieu") or {} if ok["q6"] else {}
            out = tonghop.unify_votes(vm, vq, tonghop.vote_ls(ls_out) if ok["ls"] else {}, meta=meta)
            out["btc"] = ls_out.get("btc")
            out["ls_trang_thai"] = ls_out.get("trang_thai")
            tmp = os.path.join(th_dir(), "tong_hop.json.tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False, default=str)
            os.replace(tmp, os.path.join(th_dir(), "tong_hop.json"))
        strong = [(tonghop.notify_row(r), "LONG" if r["huong"] > 0 else "SHORT")
                  for r in out["rows"] if r["muc"] in ("MẠNH", "KHÁ") and r["huong"]]
        sv = TD["svc"]
        if sv and any(r["symbol"] not in sv.detail_syms for r, _ in strong) and sv.busy != "chi_tiet":
            sv.request_detail()          # để ngăn chi tiết có ngay dữ liệu OI / funding / thanh lý của coin vừa đạt kết luận
        with NOTIFY_LOCK:                 # 3 bộ quét có thể gộp cùng lúc: một luồng xét-gửi-ghi tại một thời điểm
            dd = dedup_for(cfg)
            now = time.time()
            fresh = dd.fresh(strong, now, commit=False)
            fresh_keys = {(r["symbol"], sd) for r, sd in fresh}
            S.confirmed = tonghop.widget_items(out, dd.seen, fresh_keys)     # thời điểm báo đầu tiên: giây (như trước)
            for it in S.confirmed:
                if it["first_ts"] is None:
                    it["first_ts"] = now
            if fresh:
                for r, side in fresh:
                    title, lines = signals.message(r, side)
                    S.alert_id += 1
                    S.alerts.append({"id": S.alert_id, "ts": int(now * 1000), "kind": "xac_nhan", "title": title,
                                     "body": " · ".join(lines), "symbol": r["symbol"], "side": side})
                if (cfg.get("app") or {}).get("bang_tin_hieu", True):
                    try:
                        ensure_widget(cfg, show=True)
                    except Exception:
                        log.exception("Không mở được bảng tín hiệu")
                try:
                    reload_env()
                    tg = Telegram(os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID"))
                    signals.notify(fresh, cfg, tg, port=int((cfg.get("app") or {}).get("port", 8686)))
                except Exception:
                    log.exception("Lỗi khi gửi thông báo")
                dd.commit(fresh, now)
        return out
    except Exception:
        log.exception("Không gộp được kết luận cuối cùng")
        return None


def ls_result():
    from longshort.engine import load_cfg, out_dir
    f = os.path.join(out_dir(load_cfg()), "moi_nhat.json")
    if not os.path.exists(f):
        return "{}"
    with open(f, encoding="utf-8") as fh:
        return fh.read()


Q6_BAR = """<div id="q6bar" style="position:sticky;top:0;z-index:9;display:flex;gap:8px;flex-wrap:wrap;align-items:center;
background:#0b1015;border-bottom:1px solid #26313c;padding:8px 16px;margin:-16px -16px 12px;font:14px system-ui,sans-serif">
<a href="/" style="color:#7fb3ff;text-decoration:none">← Trang chính</a>
<button id="q6go" style="background:#2563eb;color:#fff;border:0;border-radius:6px;padding:6px 12px;cursor:pointer">Quét lại 6 tiêu chí</button>
<span id="q6msg" style="color:#8a96a3"></span></div>
<script>
(function(){const m=document.getElementById('q6msg'),b=document.getElementById('q6go');let was=null;
async function st(){try{const r=await (await fetch('/api/quet6/status')).json();m.textContent=r.message;b.disabled=r.busy;
 if(was===true&&!r.busy)location.reload();was=r.busy;}catch(e){}}
b.onclick=async()=>{await fetch('/api/quet6',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});st();};
st();setInterval(st,3000);})();
</script>"""


def q6_page():
    try:
        from quet6 import main as q6
        latest = os.path.join(q6_out_dir(q6.load_config()), "moi_nhat.html")
    except Exception as e:
        import html
        return ("<meta charset=utf-8><body style='background:#0f1419;color:#eee;font-family:sans-serif;padding:16px'>"
                + Q6_BAR + f"<h2>Không đọc được quet6/config.yaml</h2><pre>{html.escape(str(e))}</pre>")
    if os.path.exists(latest):
        with open(latest, encoding="utf-8") as f:
            page = f.read()
        return page.replace("<body>", "<body>" + Q6_BAR, 1)
    return ("<!doctype html><meta charset=utf-8><title>Quét 6 tiêu chí</title><body style='background:#0f1419;color:#eee;"
            "font-family:system-ui,sans-serif;padding:16px'>" + Q6_BAR +
            "<h2>Quét 6 tiêu chí – chưa có kết quả</h2><p>Bấm <b>Quét lại 6 tiêu chí</b> (mất khoảng 30–60 giây). "
            "Ngưỡng chỉnh trong <code>quet6/config.yaml</code>.</p><p style='color:#ffb3b3'>Đây là công cụ tham khảo, "
            "không phải khuyến nghị đầu tư.</p>")


def widget_item(r, side, first_ts, new):
    pl = r.get("plan") or {}
    keep = ("entry_lo", "entry_hi", "entry", "sl", "sl_pct", "tp1", "tp2", "rr1", "rr2")
    return {"symbol": r["symbol"], "side": side, "score": round(r["score"]), "ket_luan": r.get("ket_luan"),
            "huong": r.get("huong"), "price": r.get("price"), "first_ts": first_ts, "new": new,
            "plan": {k: pl.get(k) for k in keep} if pl else None}


def widget_url():
    return f"http://127.0.0.1:{S.port}/bang-tin-hieu"


DOCK = None   # Windows: bảng tín hiệu tự ẩn ở mép trái


def dock_for(cfg):
    """Bộ điều khiển tự ẩn ở mép trái (chỉ Windows, khi app.tu_an_ben_trai bật)."""
    global DOCK
    A = cfg.get("app") or {}
    if not desktop.IS_WIN or not A.get("tu_an_ben_trai", True):
        return None
    if DOCK is None:
        DOCK = desktop.LeftDock(show_s=A.get("hien_tin_hieu_giay", 90))
        DOCK.start()
    return DOCK


def ensure_widget(cfg, force=False, show=False):
    """Mở bảng tín hiệu nếu nó đang đóng (không mở trùng khi cửa sổ vẫn còn). show=True: trượt ra cho người dùng thấy."""
    dock = dock_for(cfg)
    if show and dock:
        dock.alert()
    now = time.time()
    if not force and (now - S.widget_seen < 25 or now - S.widget_opened < 30):
        return False
    S.widget_opened = now
    out = sc.resolve(cfg["report"]["output_dir"])
    desktop.open_widget(widget_url(), os.path.join(out, ".bang_tin_hieu"), left_hidden=dock is not None)
    if dock is None and (cfg.get("app") or {}).get("ghim_tren_cung", True):
        desktop.pin_on_top_async()
    return True


def auto_loop():
    while True:
        time.sleep(1)
        if S.auto and not S.busy and time.time() >= S.next_at:
            job("scan", auto=True)


def open_path(p, editor=False):
    try:
        if sys.platform.startswith("win"):
            if editor:  # file .yaml thường không có chương trình mặc định trên Windows -> mở bằng Notepad
                subprocess.Popen(["notepad.exe", p])
                return
            try:
                os.startfile(p)  # noqa
            except OSError:
                if os.path.isfile(p):
                    subprocess.Popen(["notepad.exe", p])
                else:
                    raise
        elif sys.platform == "darwin":
            subprocess.Popen(["open", p])
        else:
            subprocess.Popen(["xdg-open", p])
    except Exception as e:
        log.warning("Không mở được %s: %s", p, e)


def placeholder_html(cfg):
    path = os.path.join(report.ensure_dir(sc.resolve(cfg["report"]["output_dir"])), "_cho.html")
    report_html.write_html([(m, []) for m in modes_of(cfg)], cfg, path, "chưa quét lần nào", {}, ctx={}, verdict={})
    return path


# ---------------------------------------------------------------- sửa cấu hình / khoá API trên trang (dùng được cả PC)
EDIT_CSS = """code{overflow-wrap:anywhere}
:root{--bg:#f4f5f7;--card:#fff;--fg:#17191c;--muted:#6a7079;--line:#e3e6ea;--acc:#2563eb;--up:#16a34a;--down:#dc2626}
@media (prefers-color-scheme:dark){:root{--bg:#111316;--card:#1a1d21;--fg:#e9ebee;--muted:#959ba5;--line:#2c3036;--acc:#7fb0ff;--up:#3ccf86;--down:#ff6b61}}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:820px;margin:0 auto;padding:16px}h1{font-size:20px;margin:6px 0 12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px;margin-bottom:12px}
label{display:block;font-weight:600;margin:10px 0 4px}input[type=text],input[type=password],textarea{width:100%;box-sizing:border-box;
border:1px solid var(--line);background:var(--bg);color:var(--fg);border-radius:8px;padding:9px 10px;font:inherit}
textarea{font:13px/1.45 ui-monospace,Consolas,monospace;min-height:60vh}.muted{color:var(--muted);font-size:13px}
.btn{display:inline-block;border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:8px;padding:9px 16px;
font:inherit;font-weight:600;text-decoration:none;cursor:pointer}.pri{background:var(--acc);border-color:var(--acc);color:#fff}
.ok{color:var(--up)}.bad{color:var(--down)}.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:12px}"""


def env_values():
    """Giá trị trong .env (chỉ dùng nội bộ để ghi lại file – KHÔNG bao giờ gửi về trình duyệt)."""
    return read_env(ENV_FILE)


def save_env(changes):
    """Ghi .env: changes = {KEY: giá_trị_mới | "" (xoá)}; khoá không có trong changes giữ nguyên."""
    vals = env_values()
    for k, v in changes.items():
        if k in ENV_KEYS:
            v = "".join(str(v).split())   # khoá API không có dấu cách / xuống dòng: bỏ ký tự thừa khi dán
            vals[k] = v
            if v:
                os.environ[k] = v
            else:
                os.environ.pop(k, None)
    tpl = os.path.join(BASE_DIR, ".env.example")
    lines = open(tpl, encoding="utf-8").read().splitlines() if os.path.exists(tpl) else [f"{k}=" for k in ENV_KEYS]
    out, seen = [], set()
    for ln in lines:
        k = ln.split("=", 1)[0].strip() if "=" in ln and not ln.lstrip().startswith("#") else None
        if k:
            out.append(f"{k}={vals.get(k, '')}")
            seen.add(k)
        else:
            out.append(ln)
    out += [f"{k}={v}" for k, v in vals.items() if k not in seen]
    tmp = ENV_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    os.replace(tmp, ENV_FILE)
    try:
        os.chmod(ENV_FILE, 0o600)
    except OSError:
        pass


def config_page():
    import html
    txt = xs.read_text_any(CONFIG) if os.path.exists(CONFIG) else ""
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Cấu hình</title><style>{EDIT_CSS}</style></head><body><main><h1>Cấu hình (config.yaml)</h1>
<div class="card"><div class="muted">Chỉ ghi các mục muốn đổi; mục không ghi dùng giá trị mặc định trong <code>config_default.yaml</code>.
Ví dụ chỉ báo tín hiệu SHORT: thêm 2 dòng <code>bao_tin_hieu:</code> và <code>  huong: [short]</code> (thụt 2 dấu cách). Phần mềm kiểm tra cú pháp trước khi lưu.</div>
<textarea id="t" spellcheck="false">{html.escape(txt)}</textarea>
<div class="row"><button class="btn pri" id="s">Lưu</button><a class="btn" href="/">Quay lại</a><span id="m"></span></div></div></main>
<script>document.getElementById('s').onclick=async()=>{{const m=document.getElementById('m');m.textContent='Đang lưu…';
const r=await fetch('/api/config/save',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{text:document.getElementById('t').value}})}}).then(r=>r.json()).catch(()=>null);
m.className=r&&r.ok?'ok':'bad';m.textContent=r?r.msg:'Lỗi kết nối';}};</script></body></html>"""


TG_KEYS = ["TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"]
GCAL_SCRIPT = os.path.join(BASE_DIR, "google", "lich_tin_hieu.gs")


def gcal_script_text():
    """Script Apps Script đã điền sẵn mã bí mật (tạo mã mới nếu chưa có)."""
    import secrets
    tok = env_values().get("GCAL_TOKEN")
    if not tok:
        tok = secrets.token_urlsafe(24)
        save_env({"GCAL_TOKEN": tok})
    with open(GCAL_SCRIPT, encoding="utf-8") as f:
        return f.read().replace("__MA_BI_MAT__", tok)


def env_page():
    vals = env_values()
    names = {"TELEGRAM_BOT_TOKEN": "Telegram bot token", "TELEGRAM_CHAT_ID": "Telegram chat ID"}
    rows = "".join(
        f'<label for="{k}">{names[k]} <span class="{"ok" if vals.get(k) else "muted"}">'
        f'{"✓ đã điền" if vals.get(k) else "chưa điền"}</span></label>'
        f'<input type="password" class="tg" id="{k}" autocomplete="off" autocapitalize="off" spellcheck="false" '
        f'placeholder="{"để trống = giữ nguyên" if vals.get(k) else "dán vào đây"}">'
        + (f'<label class="muted" style="font-weight:400"><input type="checkbox" data-clear="{k}"> xoá</label>' if vals.get(k) else "")
        for k in TG_KEYS)
    gcal_ok = bool(vals.get("GCAL_URL") and vals.get("GCAL_TOKEN"))
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Thông báo</title><style>{EDIT_CSS}
ol li{{margin:6px 0}}textarea.sc{{min-height:180px;font-size:12px}}</style></head><body><main><h1>Thông báo tín hiệu</h1>
<div class="card muted">Khi có tín hiệu đã xác nhận, phần mềm luôn báo trên máy tính (thông báo Windows, âm thanh, bảng tín hiệu ở mép trái).
Bạn có thể nhận thêm qua <b>Google Calendar</b> (thành sự kiện trên lịch, nhắc trên điện thoại và máy tính) và/hoặc <b>Telegram</b>.
<div class="row"><button class="btn pri" id="t">Thử thông báo tất cả các kênh</button><a class="btn" href="/">Quay lại</a><span id="m"></span></div></div>

<div class="card"><h2 style="margin:0 0 6px;font-size:17px">📅 Google Calendar <span class="{"ok" if gcal_ok else "muted"}" style="font-size:14px">{"✓ đã kết nối" if gcal_ok else "chưa kết nối"}</span></h2>
<div class="muted">Mỗi tín hiệu thành một sự kiện 30 phút trên lịch chính của bạn (SHORT màu đỏ, LONG màu xanh), có nhắc ngay,
nội dung gồm vùng vào, SL, TP1/TP2, R:R. Làm một lần (khoảng 3 phút), không cần tạo dự án Google Cloud:</div>
<ol>
<li>Bấm <button class="btn" id="g1">Lấy script</button> rồi <button class="btn" id="gc">Chép script</button>
<textarea class="sc" id="gs" readonly placeholder="Bấm 'Lấy script'…" style="display:none"></textarea></li>
<li>Mở <a href="https://script.google.com/home/projects/create" target="_blank" rel="noopener">script.google.com → Dự án mới</a>
(đăng nhập đúng tài khoản Google có lịch muốn dùng). Xoá hết nội dung có sẵn, <b>dán script</b>, bấm 💾 Lưu.</li>
<li>Bấm <b>Deploy → New deployment</b> → bánh răng ⚙ chọn <b>Web app</b> → <i>Execute as</i>: <b>Me</b>, <i>Who has access</i>: <b>Anyone</b>
→ <b>Deploy</b>. Lần đầu Google hỏi quyền: <b>Authorize access</b> → chọn tài khoản → <b>Advanced → Go to … (unsafe)</b> → <b>Allow</b>
(đây là script của chính bạn, chỉ dùng để tạo sự kiện lịch).</li>
<li>Chép <b>Web app URL</b> (dạng <code>https://script.google.com/macros/s/…/exec</code>) dán vào đây:
<input type="text" id="gu" autocomplete="off" spellcheck="false" placeholder="{"để trống = giữ nguyên URL đã lưu" if vals.get("GCAL_URL") else "https://script.google.com/macros/s/…/exec"}"></li>
<li><button class="btn pri" id="g2">Lưu &amp; thử tạo sự kiện</button> <span id="gm"></span>
→ mở Google Calendar sẽ thấy sự kiện "[THỬ] Binance Scanner…" (xoá được).</li>
</ol>
{'<label class="muted" style="font-weight:400"><input type="checkbox" id="gx"> ngắt kết nối Google Calendar (xoá URL và mã)</label>' if gcal_ok else ''}
<div class="muted">Mã bí mật trong script do phần mềm tạo, chỉ lưu trong <code>.env</code> trên máy này; script chỉ tạo sự kiện khi đúng mã.</div></div>

<div class="card"><h2 style="margin:0 0 6px;font-size:17px">✈ Telegram (không bắt buộc)</h2>
<div class="muted">1) Nhắn <b>@BotFather</b> → /newbot → nhận <b>token</b>. 2) Nhắn một tin bất kỳ cho bot vừa tạo.
3) Nhắn <b>@userinfobot</b> để lấy <b>chat ID</b> (số Id). Token chỉ lưu trong <code>.env</code> trên máy này, không hiện lại trên trang.</div>
{rows}<div class="row"><button class="btn pri" id="s">Lưu Telegram</button><span id="sm"></span></div></div></main>
<script>const $=i=>document.getElementById(i);
const post=(u,b)=>fetch(u,{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(b||{{}})}}).then(r=>r.json()).catch(()=>null);
const say=(el,r,okText)=>{{el.className=r&&r.ok?'ok':'bad';el.textContent=r?(r.ok&&okText?okText:r.msg):'Lỗi kết nối';}};
$('s').onclick=async()=>{{const ch={{}};
document.querySelectorAll('input.tg').forEach(i=>{{if(i.value.trim()) ch[i.id]=i.value;}});
document.querySelectorAll('input[data-clear]').forEach(c=>{{if(c.checked) ch[c.dataset.clear]='';}});
if(!Object.keys(ch).length){{$('sm').className='bad';$('sm').textContent='Chưa nhập gì.';return;}}
const r=await post('/api/env/save',{{changes:ch}}); if(r&&r.ok) location.reload(); else say($('sm'),r);}};
$('t').onclick=async()=>{{$('m').className='muted';$('m').textContent='Đang gửi…'; say($('m'),await post('/api/test_notify'));}};
$('g1').onclick=async()=>{{const r=await post('/api/gcal/script'); if(r&&r.ok){{$('gs').style.display='block';$('gs').value=r.script;}} else say($('gm'),r);}};
$('gc').onclick=async()=>{{if(!$('gs').value){{await $('g1').onclick();}} $('gs').select();
 try{{await navigator.clipboard.writeText($('gs').value);}}catch(e){{document.execCommand('copy');}} $('gm').className='ok';$('gm').textContent='Đã chép script.';}};
$('g2').onclick=async()=>{{$('gm').className='muted';$('gm').textContent='Đang lưu và thử…';
 const gx=$('gx'); const r=await post('/api/gcal/save',{{url:$('gu').value.trim(),disconnect:!!(gx&&gx.checked)}});
 say($('gm'),r); if(r&&r.ok&&r.reload) setTimeout(()=>location.reload(),2500);}};
</script></body></html>"""


MANIFEST = {"name": "Binance Futures Scanner", "short_name": "BN Scanner", "start_url": "/", "display": "standalone",
            "background_color": "#111316", "theme_color": "#16a34a",
            "icons": [{"src": "/icon.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]}


WIDGET_HTML = """<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tín hiệu – Binance Scanner</title><link rel="icon" href="/icon.png"><style>
:root{--bg:#0f1215;--card:#181c21;--fg:#e9ebee;--muted:#8d949e;--line:#2a3038;--up:#3ccf86;--down:#ff6b61;--acc:#7fb0ff;--warn:#f5b84b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:13px/1.4 "Segoe UI",system-ui,sans-serif;user-select:none;
border-right:10px solid #3a4048;min-height:100vh}html{scrollbar-width:none}::-webkit-scrollbar{display:none}body.has{border-right-color:var(--up)}body.ring{animation:rg .6s 12}@keyframes rg{50%{border-right-color:var(--warn)}}
header{position:sticky;top:0;background:var(--bg);padding:8px 10px;border-bottom:1px solid var(--line);z-index:2}
.t{display:flex;align-items:center;gap:8px}.t b{font-size:14px}.dot{width:9px;height:9px;border-radius:50%;background:var(--up)}
.dot.run{background:var(--warn);animation:p 1s infinite}.dot.off{background:var(--down)}@keyframes p{50%{opacity:.3}}
.sub{color:var(--muted);font-size:11.5px;margin-top:2px}.grow{flex:1}
button{background:var(--card);color:var(--fg);border:1px solid var(--line);border-radius:6px;padding:3px 8px;font:inherit;cursor:pointer}
#warn{background:#3a1d1b;color:#ffb3b3;font-size:12px;padding:6px 10px;border-bottom:1px solid var(--line)}
body.stale .it{opacity:.45;filter:grayscale(.7)}
main{padding:8px}.it{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--up);border-radius:9px;padding:8px 10px;margin-bottom:8px;cursor:pointer}
.it.s{border-left-color:var(--down)}.it:hover{border-color:var(--acc)}.it.new{animation:fl 1s 6}@keyframes fl{50%{background:#26344a}}
.h{display:flex;align-items:center;gap:6px}.sd{font-weight:800;font-size:11px;padding:1px 6px;border-radius:5px;background:#173326;color:var(--up)}
.it.s .sd{background:#3a1d1b;color:var(--down)}.sym{font-weight:800;font-size:15px}.sc{margin-left:auto;font-weight:800}
.kl{color:var(--acc);font-size:11.5px}.g{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;margin-top:6px;font-variant-numeric:tabular-nums}
.g div{background:#11151a;border-radius:6px;padding:3px 5px}.g .k{color:var(--muted);font-size:10px;text-transform:uppercase}.up{color:var(--up)}.down{color:var(--down)}
.empty{color:var(--muted);text-align:center;padding:28px 10px}.ft{color:var(--muted);font-size:11px;padding:4px 10px 10px}
</style></head><body>
<header><div class="t"><span class="dot" id="dot"></span><b>Tín hiệu đã xác nhận</b><span class="grow"></span><span id="n" class="sub"></span>
<button id="main" title="Mở trang đầy đủ">Trang chính</button></div><div class="sub" id="st">Đang kết nối…</div></header>
<div id="warn" style="display:none"></div><main id="list"></main><div class="ft">Phần mềm KHÔNG đặt lệnh. Bấm một coin để xem chi tiết; tự kiểm tra giá trên Binance trước khi vào lệnh.</div>
<script>
const $=s=>document.querySelector(s);const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function fp(v){if(v==null)return'–';const a=Math.abs(v),d=a>=1000?2:a>=1?4:a>=0.01?5:7;return Number(v.toFixed(d)).toLocaleString('en-US',{maximumFractionDigits:d});}
const tm=t=>t?new Date(t*1000).toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit'}):'';
const post=(u,b)=>fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})}).catch(()=>null);
let known=null, blink=null;
function beep(){try{const a=new AudioContext();[0,350,700].forEach(d=>{const o=a.createOscillator(),g=a.createGain();o.connect(g);g.connect(a.destination);
 o.frequency.value=d===350?1320:988;g.gain.value=.12;o.start(a.currentTime+d/1000);o.stop(a.currentTime+d/1000+.25);});}catch(e){}}
function flash(n){clearInterval(blink);let i=0;blink=setInterval(()=>{document.title=(i++%2?'🔔 ':'')+(i%2?n+' TÍN HIỆU MỚI':'Tín hiệu – Binance Scanner');
 if(i>40){clearInterval(blink);document.title='Tín hiệu – Binance Scanner';}},700);}
async function poll(){
 const d=await fetch('/api/signals').then(r=>r.json()).catch(()=>null);
 if(!d){$('#dot').className='dot off';$('#st').textContent='Mất kết nối với phần mềm (đã tắt?)';return;}
 $('#dot').className='dot'+(d.busy?' run':'');
 $('#st').textContent=(d.busy?'Đang quét… ':'')+(d.last_ts?'Quét lúc '+d.last_ts.slice(-8,-3):'Chưa quét lần nào')
   +(d.auto&&d.next_at?' · lượt sau '+tm(d.next_at):' · tự động quét đang TẮT');
 const warn=$('#warn'); warn.style.display=(d.failed||d.stale)?'':'none';
 warn.textContent=d.failed?'⚠ Lượt quét gần nhất bị lỗi: '+(d.message||'')+' – danh sách dưới đây là tín hiệu CŨ, đừng vào lệnh theo.'
   :'⚠ Đã lâu không quét được – danh sách dưới đây là tín hiệu CŨ.';
 document.body.classList.toggle('stale',!!(d.failed||d.stale));
 const items=d.items||[];$('#n').textContent=items.length?items.length+' coin':'';
 document.body.classList.toggle('has',items.length>0);   // dải màu ở mép (thấy được cả khi bảng đang ẩn)
 const keys=new Set(items.map(x=>x.symbol+'|'+x.side));
 const fresh=known?items.filter(x=>!known.has(x.symbol+'|'+x.side)):items.filter(x=>x.new);  // mở lần đầu: báo các tín hiệu vừa mới của lượt quét này
 known=keys;
 $('#list').innerHTML=items.length?items.map(x=>{const p=x.plan||{},s=x.side==='SHORT';
  return `<div class="it ${s?'s':''} ${fresh.includes(x)?'new':''}" data-c="${esc(x.symbol)}" data-s="${x.side}">
   <div class="h"><span class="sd">${x.side}</span><span class="sym">${esc(x.symbol.replace(/USDT$/,''))}</span><span class="kl">${esc(x.ket_luan||'')}</span>
   <span class="sc">${x.score}</span></div>
   <div class="g"><div><div class="k">Vào</div>${fp(p.entry_lo)}–${fp(p.entry_hi)}</div><div><div class="k">Cắt lỗ</div><span class="down">${fp(p.sl)}</span></div>
   <div><div class="k">TP1 / TP2</div><span class="up">${fp(p.tp1)}</span> / <span class="up">${fp(p.tp2)}</span></div>
   <div><div class="k">R:R · báo</div>${p.rr1!=null?p.rr1.toFixed(1):'–'} · ${tm(x.first_ts)}</div></div></div>`;}).join('')
  :'<div class="empty">Chưa có coin nào đủ điều kiện.<br>Phần mềm đang theo dõi và sẽ báo ngay khi có tín hiệu.</div>';
 document.querySelectorAll('.it').forEach(e=>e.onclick=()=>post('/api/open_main',{coin:e.dataset.c,side:e.dataset.s}));
 if(fresh.length){beep();flash(fresh.length);document.body.classList.remove('ring');void document.body.offsetWidth;document.body.classList.add('ring');}
}
$('#main').onclick=()=>post('/api/open_main',{});
poll();setInterval(poll,10000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    server_version = "BinanceScanner"

    def log_message(self, *a):
        pass

    def _ok_origin(self):
        port = self.server.server_address[1]
        allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if (self.headers.get("Host") or "") not in allowed:
            return False
        origin = self.headers.get("Origin")
        return origin is None or origin.split("://", 1)[-1].rstrip("/") in allowed

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _file(self, path):
        with open(path, "rb") as f:
            self._send(200, f.read(), "text/html; charset=utf-8")

    def do_GET(self):
        if not self._ok_origin():
            return self._send(403, '{"error":"forbidden"}')
        p = self.path.split("?")[0]
        if p == "/manifest.webmanifest":
            return self._send(200, json.dumps(MANIFEST, ensure_ascii=False), "application/manifest+json")
        if p == "/icon.png":
            ip = os.path.join(BASE_DIR, "icon.png")
            if os.path.exists(ip):
                with open(ip, "rb") as f:
                    return self._send(200, f.read(), "image/png")
            return self._send(404, '{"error":"not found"}')
        if p == "/cau-hinh":
            return self._send(200, config_page(), "text/html; charset=utf-8")
        if p == "/khoa-api":
            return self._send(200, env_page(), "text/html; charset=utf-8")
        if p == "/bang-tin-hieu":
            return self._send(200, WIDGET_HTML, "text/html; charset=utf-8")
        if p == "/api/signals":
            S.widget_seen = time.time()
            with S.lock:
                stale = bool(S.confirmed) and (S.failed or time.time() - S.last_ok > 2.5 * S.interval_min * 60)
                data = {"items": S.confirmed, "last_ts": S.last_ts, "busy": S.busy, "message": S.message,
                        "failed": S.failed, "stale": stale,
                        "auto": S.auto, "next_at": S.next_at if S.auto else None}
            return self._send(200, json.dumps(data, ensure_ascii=False, default=str))
        if p == "/long-short":
            from longshort.ui import PAGE
            return self._send(200, PAGE, "text/html; charset=utf-8")
        if p == "/api/tonghop":
            return self._send(200, th_result())
        if p == "/vang":
            from vang.ui import PAGE as VG_PAGE
            return self._send(200, VG_PAGE, "text/html; charset=utf-8")
        if p in ("/api/vang", "/api/taisan"):
            import urllib.parse
            q = urllib.parse.parse_qs(self.path.split("?", 1)[1] if "?" in self.path else "")
            if p == "/api/taisan":
                return self._send(200, json.dumps(vg_list(), ensure_ascii=False, default=str))
            return self._send(200, vg_result((q.get("s") or ["XAUUSDT"])[0]))
        if p == "/api/vang/status":
            return self._send(200, json.dumps({"busy": VG["busy"], "message": VG["msg"]}, ensure_ascii=False))
        if p == "/api/chuyengia":
            return self._send(200, json.dumps(VG["expert_out"] or {"rows": [], "tom_tat": "Đang phân tích lần đầu…"},
                                              ensure_ascii=False, default=str))
        if p == "/coin-nong":
            from coin_nong.ui import PAGE as CN_PAGE
            return self._send(200, CN_PAGE, "text/html; charset=utf-8")
        if p == "/static/lwc.js":
            with open(os.path.join(BASE_DIR, "giao_dien", "lwc.js"), "rb") as f:
                return self._send(200, f.read(), "application/javascript; charset=utf-8")
        if p in ("/api/san", "/api/san/coin", "/api/nen", "/api/oi"):
            import urllib.parse
            q = urllib.parse.parse_qs(self.path.split("?", 1)[1] if "?" in self.path else "")
            sym = "".join(ch for ch in (q.get("s") or [""])[0].upper() if ch.isalnum())[:30]
            tt = CN["tt"]
            if p == "/api/san":
                o = (tt.out if tt else None) or {"sap_nong": [], "dang_nong": [], "da_nong": [], "tat_ca": [], "chua_co": True}
                return self._send(200, json.dumps(dict(o, busy=CN["busy"], message=cn_status_msg(), tin=TIN["out"]),
                                                  ensure_ascii=False, default=str))
            if not tt or not sym:
                return self._send(200, '{"error":"chưa có dữ liệu – đang tải lần đầu"}')
            try:
                if p == "/api/oi":
                    return self._send(200, json.dumps(tt.lmb.bieu_do(sym, (q.get("tf") or ["1h"])[0], (q.get("limit") or ["500"])[0])))
                if p == "/api/nen":
                    return self._send(200, json.dumps(tt.nen(sym, (q.get("tf") or ["1h"])[0], (q.get("limit") or ["500"])[0])))
                return self._send(200, json.dumps(tt.chi_tiet(sym), ensure_ascii=False, default=str))
            except Exception as e:
                return self._send(200, json.dumps({"error": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
        if p == "/api/coinnong":
            if "lam_moi=1" in self.path and not CN["busy"]:
                CN["kick"].set()
            return self._send(200, json.dumps(dict(CN["out"] or {"coin": [], "chua_co": True}, busy=CN["busy"], message=cn_status_msg()),
                                              ensure_ascii=False, default=str))
        if p == "/api/thitruong":
            return self._send(200, json.dumps(td_status(), ensure_ascii=False, default=str))
        if p == "/api/thitruong/coin":
            import urllib.parse
            q = urllib.parse.parse_qs(self.path.split("?", 1)[1] if "?" in self.path else "")
            return self._send(200, json.dumps(td_coin((q.get("s") or [""])[0].upper()), ensure_ascii=False, default=str))
        if p == "/api/longshort":
            return self._send(200, ls_result())
        if p == "/api/longshort/status":
            return self._send(200, json.dumps({"busy": S.ls_busy, "message": S.ls_msg}, ensure_ascii=False))
        if p == "/api/longshort/chart":
            import urllib.parse
            q = urllib.parse.parse_qs(self.path.split("?", 1)[1] if "?" in self.path else "")
            sym = (q.get("s") or [""])[0].upper()
            eng = LS["engine"]
            if not eng or sym not in eng.light:
                return self._send(200, '{"error":"chưa có dữ liệu – hãy quét trước"}')
            return self._send(200, json.dumps(eng.light[sym]))
        if p == "/6-tieu-chi":
            return self._send(200, q6_page(), "text/html; charset=utf-8")
        if p == "/api/quet6/status":
            return self._send(200, json.dumps({"busy": S.q6_busy, "message": S.q6_msg}, ensure_ascii=False))
        if p == "/api/status":
            return self._send(200, json.dumps(S.snapshot(), ensure_ascii=False))
        try:
            cfg = cfg_now()
        except ConfigError as e:
            import html
            return self._send(200, "<meta charset=utf-8><div style='font-family:sans-serif;max-width:760px;margin:40px auto'>"
                                   "<h2>Không đọc được file cấu hình</h2><pre style='white-space:pre-wrap'>"
                                   f"{html.escape(str(e))}</pre><p>Sửa lại file <code>{html.escape(CONFIG)}</code> "
                                   "(hoặc xóa file đó để dùng cấu hình mặc định) rồi tải lại trang.</p></div>",
                              "text/html; charset=utf-8")
        out = sc.resolve(cfg["report"]["output_dir"])
        if p == "/":
            from giao_dien.san import PAGE as SAN_PAGE
            return self._send(200, SAN_PAGE, "text/html; charset=utf-8")
        if p == "/tong-hop":
            from tonghop_ui import PAGE as TH_PAGE
            return self._send(200, TH_PAGE, "text/html; charset=utf-8")
        if p == "/bo-quet":
            latest = os.path.join(out, "moi_nhat.html")
            return self._file(latest if os.path.exists(latest) else placeholder_html(cfg))
        if p == "/review":
            rv = os.path.join(out, "kiem_chung.html")
            if os.path.exists(rv):
                return self._file(rv)
            return self._send(200, "<meta charset=utf-8><p style='font-family:sans-serif'>Chưa có trang kiểm chứng. "
                                   "Bấm nút <b>Kiểm chứng</b> trên trang chính. <a href='/'>Quay lại</a></p>",
                              "text/html; charset=utf-8")
        self._send(404, '{"error":"not found"}')

    def do_POST(self):
        if not self._ok_origin():
            return self._send(403, '{"error":"forbidden"}')
        try:
            n = max(0, min(int(self.headers.get("Content-Length") or 0), 5_000_000))
        except ValueError:
            n = 0
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            body = {}
        if not isinstance(body, dict):
            body = {}
        p = self.path
        if p == "/api/scan":
            return self._send(200, json.dumps({"started": job("scan")}))
        if p == "/api/review":
            return self._send(200, json.dumps({"started": job("review")}))
        if p == "/api/quet6":
            return self._send(200, json.dumps({"started": q6_job()}))
        if p.split("?")[0] == "/api/vang/run":
            if not VG["on"]:
                return self._send(200, json.dumps({"started": False, "msg": "Phân tích vàng / coin lớn đang tắt (app.vang: false)"},
                                                  ensure_ascii=False))
            VG["kick"].set()
            return self._send(200, '{"started":true}')
        if p == "/api/longshort/scan":
            return self._send(200, json.dumps({"started": ls_job()}))
        if p == "/api/longshort/journal":
            from longshort.store import Store as LSStore
            try:
                st = LSStore(LS_DB)
                r = body.get("r")
                st.journal(int(body["id"]), bool(body.get("taken")), None, float(r) if r not in (None, "") else None,
                           str(body.get("notes") or "")[:500])
                st.conn.close()
                return self._send(200, '{"ok":true}')
            except (KeyError, ValueError, TypeError) as e:
                return self._send(200, json.dumps({"ok": False, "msg": str(e)}))
        if p == "/api/auto":
            with S.lock:
                S.auto = bool(body.get("on"))
                S.next_at = time.time() if S.auto else 0
            return self._send(200, json.dumps({"auto": S.auto}))
        if p == "/api/open" and body.get("what") == "env":
            env = os.path.join(BASE_DIR, ".env")  # file khoá API: tạo từ mẫu nếu chưa có, mở bằng Notepad
            if not os.path.exists(env) and os.path.exists(os.path.join(BASE_DIR, ".env.example")):
                import shutil
                shutil.copyfile(os.path.join(BASE_DIR, ".env.example"), env)
            open_path(env, editor=True)
            return self._send(200, '{"ok":true}')
        if p == "/api/open":
            try:
                cfg = cfg_now()
            except ConfigError:
                cfg = {"report": {"output_dir": "ket_qua"}, "extras": {"unlock_file": "lich_mo_khoa.csv"}}
            what = body.get("what")
            target = {"config": CONFIG, "folder": sc.resolve(cfg["report"]["output_dir"]),
                      "unlocks": sc.resolve(cfg["extras"]["unlock_file"]),
                      "readme": os.path.join(BASE_DIR, "README.md")}.get(what)
            if target:
                open_path(target, editor=(what == "config"))
            return self._send(200, '{"ok":true}')
        if p == "/api/config/save":
            text = str(body.get("text", ""))
            tmp = CONFIG + ".kiemtra"
            try:
                with open(tmp, "w", encoding="utf-8") as f:
                    f.write(text)
                try:
                    new_cfg = sc.load_config(tmp)            # kiểm tra cú pháp + kiểu dữ liệu trước khi thay file thật
                    errs = check_values(new_cfg)
                except SystemExit as e:
                    errs = [str(e).replace(tmp, "config.yaml")]
                if errs:
                    return self._send(200, json.dumps({"ok": False, "msg": "Chưa lưu – cấu hình lỗi: " + "; ".join(errs)},
                                                      ensure_ascii=False))
                report.ensure_dir(sc.resolve(new_cfg["report"]["output_dir"]))
                os.replace(tmp, CONFIG)
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
            return self._send(200, json.dumps({"ok": True, "msg": "Đã lưu. Lượt quét sau sẽ dùng cấu hình mới."},
                                              ensure_ascii=False))
        if p == "/api/env/save":
            ch = body.get("changes") or {}
            if not isinstance(ch, dict) or any(k not in ENV_KEYS for k in ch):
                return self._send(200, json.dumps({"ok": False, "msg": "Dữ liệu không hợp lệ"}, ensure_ascii=False))
            save_env(ch)
            return self._send(200, json.dumps({"ok": True}, ensure_ascii=False))
        if p == "/api/gcal/script":
            try:
                return self._send(200, json.dumps({"ok": True, "script": gcal_script_text()}, ensure_ascii=False))
            except OSError as e:
                return self._send(200, json.dumps({"ok": False, "msg": f"Không đọc được script: {e}"}, ensure_ascii=False))
        if p == "/api/gcal/save":
            if body.get("disconnect"):
                save_env({"GCAL_URL": "", "GCAL_TOKEN": ""})
                return self._send(200, json.dumps({"ok": True, "msg": "Đã ngắt kết nối Google Calendar.", "reload": True},
                                                  ensure_ascii=False))
            url = str(body.get("url") or "").strip()
            if url:
                if not url.startswith(signals.GCAL_PREFIX) or not url.endswith("/exec"):
                    return self._send(200, json.dumps({"ok": False, "msg": "URL phải có dạng https://script.google.com/macros/s/…/exec"},
                                                      ensure_ascii=False))
                save_env({"GCAL_URL": url})
            reload_env()
            g_url, tok = signals.gcal_config()
            if not g_url:
                return self._send(200, json.dumps({"ok": False, "msg": "Chưa có URL Web app hoặc chưa lấy script (mã bí mật)."},
                                                  ensure_ascii=False))
            sample = {"symbol": "BTCUSDT", "score": 99, "ket_luan": "THỬ THÔNG BÁO", "huong": None,
                      "plan": {"entry_lo": 1, "entry_hi": 1.01, "sl": 1.05, "sl_pct": 4, "tp1": 0.96, "tp2": 0.92,
                               "rr1": 1, "rr2": 2}}
            pl = signals.gcal_payload(sample, "SHORT", tok, self.server.server_address[1])
            pl.update(title="[THỬ] Binance Scanner – đã kết nối Google Calendar", side="",
                      description="Sự kiện thử – KHÔNG phải tín hiệu thật. Có thể xoá sự kiện này.")
            ok, msg = signals.gcal_send(pl, g_url)
            return self._send(200, json.dumps({"ok": ok, "msg": ("Đã kết nối! " + msg) if ok else msg, "reload": ok},
                                              ensure_ascii=False))
        if p == "/api/widget/open":
            try:
                ensure_widget(cfg_now(), force=S.widget_seen < time.time() - 25, show=True)
            except ConfigError as e:
                return self._send(200, json.dumps({"ok": False, "msg": str(e)}, ensure_ascii=False))
            return self._send(200, '{"ok":true}')
        if p == "/api/open_main":
            sym = str(body.get("coin") or "").upper()
            side = "LONG" if body.get("side") == "LONG" else "SHORT"
            q = f"?coin={sym}&side={side}" if sym.isalnum() else ""
            webbrowser.open(f"http://127.0.0.1:{self.server.server_address[1]}/{q}")
            return self._send(200, '{"ok":true}')
        if p == "/api/startup":
            ok, msg = desktop.set_startup(bool(body.get("on")), os.path.join(BASE_DIR, "app.py"),
                                          os.path.join(os.path.dirname(BASE_DIR), "BinanceScanner.ico"))
            return self._send(200, json.dumps({"ok": ok, "msg": msg, "startup": desktop.startup_enabled()}, ensure_ascii=False))
        if p == "/api/test_notify":
            # thử mọi kênh báo bằng một tín hiệu mẫu (không phải tín hiệu thật)
            try:
                cfg = cfg_now()
            except ConfigError as e:
                return self._send(200, json.dumps({"ok": False, "msg": str(e)}, ensure_ascii=False))
            reload_env()
            tg = Telegram(os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID"))
            sample = {"symbol": "BTCUSDT", "score": 99, "ket_luan": "THỬ THÔNG BÁO", "huong": None,
                      "plan": {"entry_lo": 1, "entry_hi": 1.01, "sl": 1.05, "sl_pct": 4, "tp1": 0.96, "tp2": 0.92,
                               "rr1": 1, "rr2": 2}}
            sent_tg = tg.send("✅ Binance Scanner: thử thông báo – kênh Telegram hoạt động.") if tg.enabled else None
            signals.notify([(sample, "SHORT")], dict(cfg, bao_tin_hieu=dict(cfg.get("bao_tin_hieu") or {}, google_calendar=False)),
                           None, port=self.server.server_address[1])
            g_url, tok = signals.gcal_config()
            sent_g = None
            if g_url:
                pl = signals.gcal_payload(sample, "SHORT", tok, self.server.server_address[1])
                pl.update(title="[THỬ] Binance Scanner – thử thông báo", side="",
                          description="Sự kiện thử – KHÔNG phải tín hiệu thật. Có thể xoá sự kiện này.")
                sent_g = signals.gcal_send(pl, g_url)
            msg = "Đã gửi thông báo thử trên máy tính" + (
                "" if sent_tg is None else ("; Telegram: OK" if sent_tg else "; Telegram THẤT BẠI – kiểm tra token / chat ID")) + (
                "" if sent_g is None else ("; Google Calendar: OK" if sent_g[0] else f"; Google Calendar THẤT BẠI – {sent_g[1]}"))
            return self._send(200, json.dumps({"ok": sent_tg is not False and (sent_g is None or sent_g[0]), "msg": msg},
                                              ensure_ascii=False))
        if p == "/api/quit":
            self._send(200, '{"ok":true}')
            threading.Thread(target=lambda: (time.sleep(0.5), os._exit(0)), daemon=True).start()
            return
        self._send(404, '{"error":"not found"}')


class Server(ThreadingHTTPServer):
    # Windows: SO_REUSEADDR cho phép 2 tiến trình cùng mở 1 cổng -> tắt (dùng SO_EXCLUSIVEADDRUSE).
    # Linux/Android: SO_REUSEADDR KHÔNG cho 2 tiến trình cùng nghe, chỉ cho mở lại ngay sau khi tắt (cổng còn TIME_WAIT)
    allow_reuse_address = not sys.platform.startswith("win")
    daemon_threads = True

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):  # chỉ có trên Windows
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def already_running(url):
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # không đi qua proxy hệ thống
        with opener.open(url + "api/status", timeout=1.5) as r:
            return "busy" in json.loads(r.read() or b"{}")
    except Exception:
        return False


def main():
    reload_env()   # Telegram / Google Calendar có sẵn ngay từ đầu (vd nút "thử" trước lượt quét đầu tiên)
    try:
        cfg = cfg_now()  # tạo config.yaml ở lần chạy đầu
    except ConfigError as e:
        print(e)
        cfg = sc.load_config(os.path.join(BASE_DIR, "config_default.yaml"))  # vẫn mở được trang để báo lỗi
    out_dir = report.ensure_dir(sc.resolve(cfg["report"]["output_dir"]))
    port = int((cfg.get("app") or {}).get("port", 8686))
    S.port = port
    url = f"http://127.0.0.1:{port}/"
    boot = "--khoi-dong" in sys.argv   # chạy từ lối tắt khởi động cùng Windows: chạy nền, chỉ hiện bảng tín hiệu
    if already_running(url):
        if not boot:
            webbrowser.open(url)  # phần mềm đang chạy sẵn: chỉ mở lại trang, không chạy bản thứ hai
        return
    try:
        httpd = Server(("127.0.0.1", port), Handler)
    except OSError:
        webbrowser.open(url)
        return
    sc.setup_logging(out_dir)
    log.addHandler(StatusHandler())
    X = cfg.get("extras") or {}
    if X.get("enabled", True) and X.get("liquidations", True):
        sc.LIQ = xs.LiquidationListener(X["liquidation_ws_url"], keep_hours=26)   # 26h: chuỗi thanh lý theo giờ cho Long/Short
        sc.LIQ.start()
    app_cfg = cfg.get("app") or {}
    vg_start(app_cfg)          # bộ phân tích vàng XAUUSDT (trang /vang)
    cn_start(app_cfg)          # coin tăng nóng (trang /coin-nong)
    tin_start(app_cfg)         # tin niêm yết / hủy niêm yết Binance
    td_start(app_cfg)          # dữ liệu thị trường (OI, funding, long/short, CVD, sổ lệnh, thanh lý) chạy nền
    S.interval_min = cfg["watch"]["interval_min"]
    S.auto = bool(app_cfg.get("auto_scan", True)) or boot
    # khởi động cùng máy: chờ mạng sẵn sàng một chút trước lượt quét đầu
    S.next_at = time.time() + (30 if boot else 5 if app_cfg.get("scan_on_start", True) else S.interval_min * 60)
    if not S.auto and app_cfg.get("scan_on_start", True):
        job("scan")
    threading.Thread(target=auto_loop, daemon=True).start()
    if boot:
        if app_cfg.get("bang_tin_hieu", True):
            threading.Timer(3, lambda: ensure_widget(cfg, force=True)).start()
    elif app_cfg.get("open_browser", True):
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    print(f"Binance Scanner đang chạy tại {url} – đóng cửa sổ này hoặc bấm Thoát trên trang để dừng.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
