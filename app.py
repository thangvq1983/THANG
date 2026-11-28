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
import bot as botmod  # noqa: E402
import extra_sources as xs  # noqa: E402
import report  # noqa: E402
import report_html  # noqa: E402
import scanner as sc  # noqa: E402
from binance_client import BinanceError, GeoBlockedError  # noqa: E402
from bot_store import BotStore  # noqa: E402
from notifier import load_env  # noqa: E402
from storage import Store  # noqa: E402

log = logging.getLogger("scanner")
CONFIG = os.path.join(BASE_DIR, "config.yaml")
ENV_FILE = os.path.join(BASE_DIR, ".env")
# Android (Termux): không có Notepad / trình quản lý file -> sửa cấu hình và khoá API ngay trên trang
IS_ANDROID = "com.termux" in os.environ.get("PREFIX", "") or bool(os.environ.get("TERMUX_VERSION"))
ENV_KEYS = ["BINANCE_TESTNET_API_KEY", "BINANCE_TESTNET_API_SECRET", "BINANCE_API_KEY", "BINANCE_API_SECRET",
            "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"]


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

    def snapshot(self):
        with self.lock:
            msg = self.message
            if self.auto and not self.busy and self.next_at:
                msg += f" · lượt tự động tiếp theo lúc {datetime.fromtimestamp(self.next_at):%H:%M}"
            return {"busy": self.busy, "message": msg, "auto": self.auto, "interval_min": self.interval_min,
                    "last_ts": self.last_ts, "review_ready": self.review_ready, "alerts": list(self.alerts),
                    "mobile": IS_ANDROID}


S = State()


class StatusHandler(logging.Handler):
    """Đưa dòng log của việc đang chạy (quét / kiểm chứng) lên thanh trạng thái.
    Log của luồng chạy nền khác (vd luồng thanh lý) không ghi đè thông báo."""

    def emit(self, record):
        if record.levelno >= logging.INFO and threading.current_thread().name.startswith("job-"):
            S.message = record.getMessage()[:300]


class ConfigError(Exception):
    pass


def cfg_now():
    try:
        return sc.load_config(CONFIG)
    except SystemExit as e:  # load_config báo lỗi cấu hình bằng SystemExit
        raise ConfigError(str(e))


def modes_of(cfg):
    return [m for m in sc.ALL_MODES if m in (cfg.get("modes") or sc.ALL_MODES)]


CLIENT = {"c": None, "key": None}


def client_for(cfg):
    key = json.dumps(cfg["api"], sort_keys=True, default=str)  # đổi bất kỳ thiết lập api nào -> tạo client mới
    if CLIENT["c"] is None or CLIENT["key"] != key:
        CLIENT["c"], CLIENT["key"] = sc.make_client(cfg), key
    return CLIENT["c"]


def job(kind, auto=False):
    """Chạy một việc (scan / review) ở luồng nền. Mỗi việc dùng kết nối SQLite riêng của luồng đó."""
    with S.lock:
        if S.busy:
            return False
        if auto and (not S.auto or time.time() < S.next_at):  # kiểm tra lại trong khóa: tránh quét trùng
            return False
        S.busy = kind
        S.message = "Đang quét…" if kind == "scan" else "Đang kiểm chứng…"
    threading.Thread(target=_run_job, args=(kind,), daemon=True, name=f"job-{kind}").start()
    return True


def _run_job(kind):
    try:
        cfg = cfg_now()
        S.interval_min = cfg["watch"]["interval_min"]
        store = Store(sc.resolve(cfg["database"]["path"]))
        client = client_for(cfg)
        if kind == "scan":
            results, ts_ms, ctx = sc.scan_once(client, cfg, store, modes_of(cfg))
            sc.output(results, ts_ms, cfg, open_browser=False, ctx=ctx)
            first = not S.prev_above
            new = sc.new_alerts(results, S.prev_above, cfg)
            if first:
                new = {}  # lượt quét đầu sau khi mở phần mềm: chỉ ghi nhận, không báo dồn dập (đã có phần GỢI Ý)
            for mode, (th, rows) in new.items():
                side = "SHORT" if mode == "short" else "LONG"
                for r in rows:
                    S.alert_id += 1
                    pl = r.get("plan")
                    body = f"{r['score']:.0f} điểm · giá {r['price']:.6g}"
                    if pl:
                        body += f" · vào {pl['entry']:.6g}, SL {pl['sl']:.6g}, TP1 {pl['tp1']:.6g}"
                    S.alerts.append({"id": S.alert_id, "ts": int(time.time() * 1000),
                                     "title": f"Đáng cân nhắc {side}: {r['symbol']}", "body": body})
            if new and cfg["watch"].get("beep", True):
                try:
                    import winsound
                    winsound.MessageBeep()
                except Exception:
                    pass
            S.last_ts = datetime.fromtimestamp(ts_ms / 1000).strftime("%d/%m/%Y %H:%M:%S")
            n = sum(len(v) for v in results.values())
            S.message = f"Quét xong lúc {datetime.now():%H:%M:%S} ({n} coin)"
        else:
            sc.review_all(client, cfg, store, modes_of(cfg))
            S.review_ready = int(time.time())
            S.message = f"Kiểm chứng xong lúc {datetime.now():%H:%M:%S}"
        store.conn.close()
    except ConfigError as e:
        log.error(str(e))
        S.message = "LỖI cấu hình: " + str(e).splitlines()[0]
    except GeoBlockedError as e:
        log.error(str(e))
        S.message = "LỖI: " + str(e)
    except BinanceError as e:
        S.message = f"Lỗi Binance: {e}"
        log.error("Lỗi Binance: %s", e)
    except Exception as e:
        S.message = f"Lỗi: {e}"
        log.exception("Lỗi không mong muốn")
    finally:
        with S.lock:
            S.busy = None
            if kind == "scan" and S.auto:
                S.next_at = time.time() + S.interval_min * 60


# ====================================================================== bot đặt lệnh
APP_BOT_MODES = ("dry_run", "testnet", "live")
# Tiền thật từ ứng dụng: config.yaml phải ghi mode: live VÀ gõ đúng câu xác nhận này (thay cho --xac-nhan-tien-that),
# sau đó bot còn phải vượt qua bước kiểm tra tài khoản (khoá không có quyền rút tiền, One-way, ...).
LIVE_PHRASE = "TOI DONG Y DANH TIEN THAT"


class BotRunner:
    def __init__(self):
        self.lock = threading.Lock()
        self.thread = None
        self.stop = threading.Event()
        self.mode = None
        self.error = None
        self.started = None
        self.busy_close = False
        self.manage_only = False
        self._log_ready = False

    def running(self):
        return self.thread is not None and self.thread.is_alive()

    def start(self, mode, phrase="", manage_only=False):
        with self.lock:
            if self.running():
                return False, "Bot đang chạy."
            if mode not in APP_BOT_MODES:
                return False, f"Chế độ không hợp lệ: {mode}"
            if mode == "live":
                if (cfg_now().get("bot") or {}).get("mode") != "live":
                    return False, ("Từ chối chạy tiền thật: config.yaml chưa ghi bot: mode: live. "
                                   "Bấm Cấu hình, thêm 2 dòng 'bot:' và '  mode: live', lưu lại rồi thử lại.")
                if " ".join(str(phrase).upper().split()) != LIVE_PHRASE and not live_unlocked():
                    return False, f"Từ chối chạy tiền thật: hãy gõ đúng câu xác nhận \"{LIVE_PHRASE}\"."
                LIVE_UNLOCK["until"] = time.time() + LIVE_UNLOCK_S
            if not self._log_ready:
                cfg = cfg_now()
                fh = logging.FileHandler(os.path.join(sc.resolve(cfg["report"]["output_dir"]), "bot.log"), encoding="utf-8")
                fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
                log.addHandler(fh)
                self._log_ready = True
            self.stop = threading.Event()
            self.error, self.mode, self.started = None, mode, time.time()
            self.manage_only = bool(manage_only)
            self.thread = threading.Thread(target=self._run, args=(mode,), daemon=True, name="bot-runner")
            self.thread.start()
            return True, ""

    def _run(self, mode):
        try:
            cfg = cfg_now()
            if self.manage_only:
                cfg["bot"]["tu_vao_lenh"] = False   # chỉ quản lý lệnh đang mở (lệnh tay trên ứng dụng / lệnh cũ)
            store = BotStore(sc.resolve(cfg["database"]["path"]))
            b = botmod.build(cfg, mode, store)
            b.run(stop_event=self.stop)
        except botmod.Refused as e:
            self.error = str(e)
            log.error("Bot từ chối chạy: %s", e)
        except Exception as e:
            self.error = f"{type(e).__name__}: {e}"
            log.exception("Bot dừng do lỗi")

    def stop_bot(self):
        self.stop.set()

    def close_all(self, mode):
        """Đóng các lệnh CỦA BOT (không đụng lệnh tay) ở luồng nền; tự tạo file STOP để bot không vào lại ngay."""
        if mode not in APP_BOT_MODES:
            return False, f"Chế độ không hợp lệ: {mode}"
        if self.busy_close:
            return False, "Đang đóng, vui lòng chờ."
        if mode == "live" and ((cfg_now().get("bot") or {}).get("mode") != "live" or not live_unlocked()):
            return False, "Tiền thật đang khoá: cần config.yaml ghi bot: mode: live và đã mở khoá bằng câu xác nhận."
        open(botmod.STOP_FILE, "w").close()

        def work():
            self.busy_close = True
            try:
                cfg = cfg_now()
                store = BotStore(sc.resolve(cfg["database"]["path"]))
                b = botmod.build(cfg, mode, store)
                if not b.trader:
                    b.setup()
                b.close_all("bot")
            except Exception as e:
                self.error = f"Đóng tất cả thất bại: {e}"
                log.exception("Đóng tất cả thất bại")
            finally:
                self.busy_close = False
        threading.Thread(target=work, daemon=True, name="bot-close").start()
        return True, ""


BOT = BotRunner()

# ---------------------------------------------------------------- giao dịch trực tiếp trên ứng dụng
# Tiền thật: config.yaml ghi bot: mode: live VÀ đã mở khoá bằng câu xác nhận (hết hạn sau LIVE_UNLOCK_S giây,
# hoặc khi tắt ứng dụng). Mỗi lệnh còn phải bấm xác nhận sau khi xem trước.
LIVE_UNLOCK = {"until": 0.0}
LIVE_UNLOCK_S = 8 * 3600
ENGINES = {}
ENG_LOCK = threading.Lock()
SYM_RE = __import__("re").compile(r"^[A-Z0-9]{2,30}USDT$")


def live_unlocked():
    return LIVE_UNLOCK["until"] > time.time()


def engine(mode):
    """Bộ máy giao dịch cho lệnh tay (dùng chung khoá TRADE_LOCK với bot đang chạy -> không thao tác chồng chéo)."""
    if mode not in APP_BOT_MODES:
        raise botmod.Refused(f"Chế độ không hợp lệ: {mode}")
    cfg = cfg_now()
    if mode == "live":
        if (cfg.get("bot") or {}).get("mode") != "live":
            raise botmod.Refused("Tiền thật bị khoá: config.yaml chưa ghi bot: mode: live.")
        if not live_unlocked():
            raise botmod.Refused(f"Tiền thật đang khoá: gõ câu xác nhận \"{LIVE_PHRASE}\" và bấm Mở khoá.")
    with ENG_LOCK:
        e = ENGINES.get(mode)
        if e is None or e.cfg_mtime != _cfg_mtime():
            load_env(os.path.join(BASE_DIR, ".env"))
            e = botmod.build(cfg, mode, BotStore(sc.resolve(cfg["database"]["path"]), shared=True))
            e.setup(quiet=True)          # live/testnet: kiểm tra tài khoản – không đạt thì từ chối
            e.cfg_mtime = _cfg_mtime()
            ENGINES[mode] = e
        return e


def _cfg_mtime():
    try:
        return os.path.getmtime(CONFIG)
    except OSError:
        return 0


def trade_api(p, body):
    """Xử lý /api/trade/*. Trả về dict JSON."""
    mode = str(body.get("mode") or "dry_run")
    if p == "/api/trade/unlock":
        cfg = cfg_now()
        if (cfg.get("bot") or {}).get("mode") != "live":
            return {"ok": False, "msg": "config.yaml chưa ghi bot: mode: live – bấm Cấu hình để sửa."}
        if " ".join(str(body.get("phrase", "")).upper().split()) != LIVE_PHRASE:
            return {"ok": False, "msg": f"Câu xác nhận chưa đúng: {LIVE_PHRASE}"}
        LIVE_UNLOCK["until"] = time.time() + LIVE_UNLOCK_S
        return {"ok": True, "msg": "Đã mở khoá giao dịch tiền thật trong 8 giờ."}
    if p == "/api/trade/lock":
        LIVE_UNLOCK["until"] = 0.0
        return {"ok": True, "msg": "Đã khoá giao dịch tiền thật."}
    sym = str(body.get("symbol") or "").upper()
    if p in ("/api/trade/preview", "/api/trade/open", "/api/trade/close_external") and not SYM_RE.match(sym):
        return {"ok": False, "msg": "Mã coin không hợp lệ"}
    with botmod.TRADE_LOCK:   # tuần tự hoá mọi thao tác giao dịch (kể cả với bot đang chạy nền)
        return _trade_call(engine(mode), p, sym, body)


def _trade_call(e, p, sym, body):
    if p == "/api/trade/account":
        out = e.account_view()
        out.update(ok=True, live_unlocked=live_unlocked())
        return out
    if p == "/api/trade/preview":
        return e.preview(sym, str(body.get("side", "")), body.get("risk_pct"))
    if p == "/api/trade/open":
        if body.get("confirm") is not True:
            return {"ok": False, "msg": "Thiếu xác nhận"}
        return e.manual_enter(sym, str(body.get("side", "")), body.get("risk_pct"))
    if p == "/api/trade/close":
        return e.close_trade(int(body.get("trade_id")))
    if p == "/api/trade/breakeven":
        return e.breakeven(int(body.get("trade_id")))
    if p == "/api/trade/close_external":
        if str(body.get("confirm", "")).strip().upper() != "DONG":
            return {"ok": False, "msg": "Hãy gõ DONG để xác nhận đóng vị thế ngoài phần mềm."}
        return e.close_external(sym)
    return {"ok": False, "msg": "không hỗ trợ"}


def bot_status():
    cfg = cfg_now()
    bcfg = cfg.get("bot") or {}
    load_env(os.path.join(BASE_DIR, ".env"))
    show = BOT.mode if BOT.running() else (bcfg.get("mode") if bcfg.get("mode") in botmod.MODES else "dry_run")
    store = BotStore(sc.resolve(cfg["database"]["path"]))
    try:
        trades = [{k: t.get(k) for k in ("id", "symbol", "side", "qty", "entry_price", "sl", "tp1", "tp", "tp1_done",
                                         "opened_ms", "risk_usdt", "source")} for t in store.open_trades(show)]
        events = [dict(r) for r in store.conn.execute(
            "SELECT ts_ms, mode, level, kind, symbol, message FROM bot_events ORDER BY id DESC LIMIT 15")]
        stats = {m: botmod.report_stats(store, m) for m in botmod.MODES}
        halted = store.get_state(f"halt_{show}")
    finally:
        store.conn.close()
    return {
        "running": BOT.running(), "mode": BOT.mode if BOT.running() else None, "show_mode": show,
        "config_mode": bcfg.get("mode", "dry_run"), "error": BOT.error, "closing": BOT.busy_close,
        "started": BOT.started, "stop_file": os.path.exists(botmod.STOP_FILE),
        "halted_until": halted if halted and halted > time.time() else None,
        "testnet_keys": bool(os.environ.get("BINANCE_TESTNET_API_KEY") and os.environ.get("BINANCE_TESTNET_API_SECRET")),
        "live_keys": bool(os.environ.get("BINANCE_API_KEY") and os.environ.get("BINANCE_API_SECRET")),
        "live_phrase": LIVE_PHRASE, "live_unlocked": live_unlocked(), "manage_only": BOT.manage_only,
        "sides": botmod.sides_of(bcfg),
        "telegram": bool(os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID")),
        "risk": {k: bcfg.get(k) for k in ("nguong_diem", "rui_ro_moi_lenh_pct", "don_bay", "so_vi_the_toi_da",
                                          "lo_toi_da_ngay_pct", "stop_loss_kieu", "take_profit_r", "tp1_r",
                                          "chot_loi_mot_phan_pct", "rui_ro_lenh_tay_toi_da_pct", "trailing",
                                          "doi_sl_hoa_von", "gio_giu_lenh_toi_da")},
        "trades": trades, "events": events, "stats": {m: v for m, v in stats.items() if v.get("so_lenh")},
    }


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
    path = os.path.join(sc.resolve(cfg["report"]["output_dir"]), "_cho.html")
    report_html.write_html([(m, []) for m in modes_of(cfg)], cfg, path, "chưa quét lần nào", {}, ctx={}, verdict={})
    return path


# ---------------------------------------------------------------- sửa cấu hình / khoá API trên trang (dùng được cả PC)
EDIT_CSS = """:root{--bg:#f4f5f7;--card:#fff;--fg:#17191c;--muted:#6a7079;--line:#e3e6ea;--acc:#2563eb;--up:#16a34a;--down:#dc2626}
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
    vals = {}
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, encoding="utf-8-sig") as f:
            for ln in f:
                ln = ln.strip()
                if ln and not ln.startswith("#") and "=" in ln:
                    k, v = ln.split("=", 1)
                    vals[k.strip()] = v.strip().strip("\"'")
    return vals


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
    with ENG_LOCK:
        ENGINES.clear()        # khoá mới -> tạo lại bộ máy giao dịch


def config_page():
    import html
    txt = open(CONFIG, encoding="utf-8").read() if os.path.exists(CONFIG) else ""
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Cấu hình</title><style>{EDIT_CSS}</style></head><body><main><h1>Cấu hình (config.yaml)</h1>
<div class="card"><div class="muted">Chỉ ghi các mục muốn đổi; mục không ghi dùng giá trị mặc định trong <code>config_default.yaml</code>.
Ví dụ bật tiền thật: thêm 2 dòng <code>bot:</code> và <code>  mode: live</code> (thụt 2 dấu cách). Phần mềm kiểm tra cú pháp trước khi lưu.</div>
<textarea id="t" spellcheck="false">{html.escape(txt)}</textarea>
<div class="row"><button class="btn pri" id="s">Lưu</button><a class="btn" href="/">Quay lại</a><span id="m"></span></div></div></main>
<script>document.getElementById('s').onclick=async()=>{{const m=document.getElementById('m');m.textContent='Đang lưu…';
const r=await fetch('/api/config/save',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{text:document.getElementById('t').value}})}}).then(r=>r.json()).catch(()=>null);
m.className=r&&r.ok?'ok':'bad';m.textContent=r?r.msg:'Lỗi kết nối';}};</script></body></html>"""


def env_page():
    vals = env_values()
    names = {"BINANCE_TESTNET_API_KEY": "API Key testnet (tiền ảo)", "BINANCE_TESTNET_API_SECRET": "Secret Key testnet",
             "BINANCE_API_KEY": "API Key THẬT", "BINANCE_API_SECRET": "Secret Key THẬT",
             "TELEGRAM_BOT_TOKEN": "Telegram bot token (không bắt buộc)", "TELEGRAM_CHAT_ID": "Telegram chat ID (không bắt buộc)"}
    rows = "".join(
        f'<label for="{k}">{names[k]} <span class="{"ok" if vals.get(k) else "muted"}">'
        f'{"✓ đã điền" if vals.get(k) else "chưa điền"}</span></label>'
        f'<input type="password" id="{k}" autocomplete="off" autocapitalize="off" spellcheck="false" '
        f'placeholder="{"để trống = giữ nguyên khoá đã điền" if vals.get(k) else "dán vào đây"}">'
        + (f'<label class="muted" style="font-weight:400"><input type="checkbox" data-clear="{k}"> xoá khoá này</label>' if vals.get(k) else "")
        for k in ENV_KEYS)
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Khoá API</title><style>{EDIT_CSS}</style></head><body><main><h1>Khoá API Binance</h1>
<div class="card muted">Khoá chỉ được lưu trong file <code>.env</code> trên máy này và <b>không bao giờ hiện lại</b> trên trang.
Khi tạo khoá trên Binance: chỉ bật <b>Enable Futures</b> (và Reading), <b>KHÔNG</b> bật <b>Enable Withdrawals</b>.
Trên điện thoại, IP mạng di động thay đổi liên tục: nếu khoá giới hạn IP, hãy dùng Wi-Fi có IP cố định.</div>
<div class="card">{rows}<div class="row"><button class="btn pri" id="s">Lưu khoá</button><a class="btn" href="/">Quay lại</a><span id="m"></span></div></div>
<div class="card muted">Sau khi lưu: về trang chính → khung Bot → chọn chế độ → <b>Kiểm tra tài khoản</b>.</div></main>
<script>document.getElementById('s').onclick=async()=>{{const ch={{}};
document.querySelectorAll('input[type=password]').forEach(i=>{{if(i.value.trim()) ch[i.id]=i.value;}});
document.querySelectorAll('input[data-clear]').forEach(c=>{{if(c.checked) ch[c.dataset.clear]='';}});
const m=document.getElementById('m');if(!Object.keys(ch).length){{m.className='bad';m.textContent='Chưa nhập gì.';return;}}
const r=await fetch('/api/env/save',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{changes:ch}})}}).then(r=>r.json()).catch(()=>null);
if(r&&r.ok){{location.reload();}}else{{m.className='bad';m.textContent=r?r.msg:'Lỗi kết nối';}}}};</script></body></html>"""


MANIFEST = {"name": "Binance Futures Scanner", "short_name": "BN Scanner", "start_url": "/", "display": "standalone",
            "background_color": "#111316", "theme_color": "#16a34a",
            "icons": [{"src": "/icon.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]}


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
        if p == "/api/status":
            return self._send(200, json.dumps(S.snapshot(), ensure_ascii=False))
        if p == "/api/bot":
            try:
                return self._send(200, json.dumps(bot_status(), ensure_ascii=False, default=str))
            except ConfigError as e:
                return self._send(200, json.dumps({"error": str(e)}, ensure_ascii=False))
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
        n = int(self.headers.get("Content-Length") or 0)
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
                    sc.load_config(tmp)            # kiểm tra cú pháp + kiểu dữ liệu trước khi thay file thật
                except SystemExit as e:
                    msg = str(e).replace(tmp, "config.yaml")
                    return self._send(200, json.dumps({"ok": False, "msg": f"Chưa lưu – cấu hình lỗi: {msg}"}, ensure_ascii=False))
                os.replace(tmp, CONFIG)
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
            return self._send(200, json.dumps({"ok": True, "msg": "Đã lưu. Lượt quét / bot sau sẽ dùng cấu hình mới."},
                                              ensure_ascii=False))
        if p == "/api/env/save":
            ch = body.get("changes") or {}
            if not isinstance(ch, dict) or any(k not in ENV_KEYS for k in ch):
                return self._send(200, json.dumps({"ok": False, "msg": "Dữ liệu không hợp lệ"}, ensure_ascii=False))
            save_env(ch)
            return self._send(200, json.dumps({"ok": True}, ensure_ascii=False))
        if p.startswith("/api/trade/"):
            try:
                res = trade_api(p, body)
            except botmod.Refused as e:
                res = {"ok": False, "msg": str(e)}
            except (ValueError, TypeError) as e:
                res = {"ok": False, "msg": f"Dữ liệu không hợp lệ: {e}"}
            except Exception as e:  # lỗi sàn / mạng: báo lại cho người dùng, không làm sập ứng dụng
                log.exception("Lỗi giao dịch trên ứng dụng")
                res = {"ok": False, "msg": f"{type(e).__name__}: {e}"}
            return self._send(200, json.dumps(res, ensure_ascii=False, default=str))
        if p == "/api/bot/start":
            ok, msg = BOT.start(str(body.get("mode", "dry_run")), str(body.get("phrase", "")), bool(body.get("manage_only")))
            return self._send(200, json.dumps({"ok": ok, "msg": msg}, ensure_ascii=False))
        if p == "/api/bot/check":
            mode = str(body.get("mode", "dry_run"))
            if mode not in APP_BOT_MODES:
                mode = "dry_run"
            try:
                cfg = cfg_now()
                b = botmod.build(cfg, mode, BotStore(sc.resolve(cfg["database"]["path"])))
                res = {"ok": True, "mode": mode, "checks": b.preflight()}
            except botmod.Refused as e:
                res = {"ok": True, "mode": mode, "checks": [{"ok": False, "ten": "Khoá API", "chi_tiet": str(e)}]}
            except Exception as e:
                res = {"ok": False, "msg": f"{type(e).__name__}: {e}"}
            return self._send(200, json.dumps(res, ensure_ascii=False))
        if p == "/api/bot/test_telegram":
            from notifier import Telegram
            load_env(os.path.join(BASE_DIR, ".env"))
            tg = Telegram(os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID"))
            if not tg.enabled:
                return self._send(200, json.dumps({"ok": False, "msg": "Chưa điền TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID trong .env"},
                                                  ensure_ascii=False))
            ok = tg.send("✅ Binance Scanner: thử thông báo Telegram thành công.")
            return self._send(200, json.dumps({"ok": ok, "msg": "Đã gửi tin thử – kiểm tra Telegram." if ok else
                                               "Gửi thất bại – kiểm tra token/chat ID và đã nhắn /start cho bot chưa."},
                                              ensure_ascii=False))
        if p == "/api/bot/stop":
            BOT.stop_bot()
            return self._send(200, '{"ok":true}')
        if p == "/api/bot/stopfile":
            if body.get("on"):
                open(botmod.STOP_FILE, "w").close()
            elif os.path.exists(botmod.STOP_FILE):
                os.remove(botmod.STOP_FILE)
            return self._send(200, json.dumps({"stop_file": os.path.exists(botmod.STOP_FILE)}))
        if p == "/api/bot/close_all":
            if str(body.get("confirm", "")).strip().upper() != "DONG":
                return self._send(200, json.dumps({"ok": False, "msg": "Hãy gõ DONG để xác nhận."}, ensure_ascii=False))
            ok, msg = BOT.close_all(str(body.get("mode", "")))
            return self._send(200, json.dumps({"ok": ok, "msg": msg}, ensure_ascii=False))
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
    try:
        cfg = cfg_now()  # tạo config.yaml ở lần chạy đầu
    except ConfigError as e:
        print(e)
        cfg = sc.load_config(os.path.join(BASE_DIR, "config_default.yaml"))  # vẫn mở được trang để báo lỗi
    out_dir = report.ensure_dir(sc.resolve(cfg["report"]["output_dir"]))
    port = int((cfg.get("app") or {}).get("port", 8686))
    url = f"http://127.0.0.1:{port}/"
    if already_running(url):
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
        sc.LIQ = xs.LiquidationListener(X["liquidation_ws_url"])
        sc.LIQ.start()
    app_cfg = cfg.get("app") or {}
    S.interval_min = cfg["watch"]["interval_min"]
    S.auto = bool(app_cfg.get("auto_scan", True))
    S.next_at = time.time() + (5 if app_cfg.get("scan_on_start", True) else S.interval_min * 60)
    if not S.auto and app_cfg.get("scan_on_start", True):
        job("scan")
    threading.Thread(target=auto_loop, daemon=True).start()
    if app_cfg.get("open_browser", True):
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    print(f"Binance Scanner đang chạy tại {url} – đóng cửa sổ này hoặc bấm Thoát trên trang để dừng.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
