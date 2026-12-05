# -*- coding: utf-8 -*-
"""
Tín hiệu ĐÃ XÁC NHẬN và thông báo trên máy tính / điện thoại.

Một coin được coi là "đã xác nhận" (đủ điều kiện để BẠN tự vào lệnh trên Binance) khi đạt TẤT CẢ:
  - điểm tổng hợp >= nguong_diem, không có cờ đỏ / cờ cảnh báo;
  - kết luận phân tích thuộc danh sách cho phép (SHORT MẠNH / CÂN NHẮC SHORT, LONG MẠNH / CÂN NHẮC LONG);
  - giá đang nằm trong VÙNG VÀO LỆNH của kế hoạch và R:R đạt;
  - (tuỳ chọn) nến 1h đã đóng phá đáy gần nhất (SHORT) / vượt đỉnh gần nhất (LONG);
  - (tuỳ chọn) không ngược chiều BTC khi BTC biến động mạnh.
Phần mềm KHÔNG đặt lệnh: chỉ báo để bạn tự quyết định.

Kênh báo: thông báo Windows (hiện cả khi trình duyệt đóng, bấm vào để mở đúng coin), âm thanh, thông báo trên trang,
Telegram (nếu điền), thông báo Android (Termux:API, nếu có).
"""
import base64
import json
import logging
import os
import shutil
import subprocess
import sys
import threading
import time
from xml.sax.saxutils import escape as xml_escape

import indicators as ind

log = logging.getLogger("scanner")
SIDE_OF = {"short": "SHORT", "pump": "LONG"}
INFO_FLAG_PREFIXES = ("Upbit lưu ý", "OI bằng")   # cờ chỉ mang tính thông tin, không chặn


# ---------------------------------------------------------------- điều kiện xác nhận
def blocking_flags(row):
    return [f for f in row.get("flags", []) if not f.startswith(INFO_FLAG_PREFIXES)]


def closed_below_recent_low(kl, lookback=30):
    """Nến 1h ĐÃ ĐÓNG gần nhất có giá đóng cửa dưới đáy gần nhất (pivot low trước nó) không."""
    if len(kl) < 6:
        return False, None
    lows = [k["l"] for k in kl[:-1][-lookback:]]
    piv = ind.pivot_lows(lows, 2, 2)
    if not piv:
        return False, None
    low = lows[piv[-1]]
    return kl[-1]["c"] < low, low


def closed_above_recent_high(kl, lookback=30):
    """Nến 1h ĐÃ ĐÓNG gần nhất có giá đóng cửa trên đỉnh gần nhất (pivot high trước nó) không."""
    if len(kl) < 6:
        return False, None
    highs = [k["h"] for k in kl[:-1][-lookback:]]
    piv = ind.pivot_highs(highs, 2, 2)
    if not piv:
        return False, None
    high = highs[piv[-1]]
    return kl[-1]["c"] > high, high


def check(row, side, B, ctx=None):
    """(đã_xác_nhận?, lý do chưa đạt). B = cấu hình mục bao_tin_hieu."""
    ctx = ctx or {}
    if row.get("score", 0) < B["nguong_diem"]:
        return False, f"điểm {row.get('score', 0):.1f} < {B['nguong_diem']}"
    if row.get("danger"):
        return False, "có cờ đỏ"
    need = B.get("yeu_cau_ket_luan") if side == "SHORT" else B.get("yeu_cau_ket_luan_long")
    if need:
        if not row.get("ket_luan"):
            return False, "chưa có kết luận phân tích"
        if row["ket_luan"] not in need:
            return False, f"kết luận \"{row['ket_luan']}\""
    bf = blocking_flags(row)
    if bf:
        return False, "cờ cảnh báo: " + "; ".join(bf)
    if B.get("yeu_cau_cung_huong", True):
        # mọi lớp phân tích phải cùng chiều với lệnh – không báo LONG khi kỹ thuật / dòng tiền đang nghiêng giảm
        sg = 1 if side == "LONG" else -1
        th = float(B.get("nguong_huong", 15))
        hd = row.get("huong_diem")
        if hd is None or hd * sg < th:
            return False, (f"hướng kỹ thuật chưa cùng chiều {side} ({row.get('huong') or '–'}"
                           + (f" {hd:+.0f}" if hd is not None else "") + ")")
        dt = row.get("mtf_dong_thuan")
        if dt is not None and dt * sg < 0:
            return False, f"đồng thuận đa khung ngược chiều ({dt:+.0f})"
        tf4 = next((t for t in row.get("_mtf") or [] if t.get("tf") == "4h"), None)
        if tf4 and tf4.get("score", 0) * sg <= -0.3:
            return False, f"khung 4 giờ đang ngược chiều ({tf4['score']:+.2f})"
        fl = row.get("dong_tien_diem")
        if fl is not None and fl * sg <= -th:
            return False, f"dòng tiền ngược chiều ({row.get('dong_tien') or ''} {fl:+.0f})"
    pl = row.get("plan")
    if B.get("can_rr_tot", True) and not (pl and pl.get("good_rr")):
        return False, "R:R chưa đạt"
    if B.get("chi_trong_vung", True) and not (pl and pl.get("in_zone")):
        return False, "giá chưa vào vùng vào lệnh"
    if B.get("loc_btc", True) and ctx.get("btc_strong"):
        if side == "SHORT" and ctx.get("btc_regime") == "up":
            return False, "BTC đang tăng mạnh"
        if side == "LONG" and ctx.get("btc_regime") == "down":
            return False, "BTC đang giảm mạnh"
    if B.get("cho_xac_nhan_nen_1h", True):
        if side == "SHORT":
            ok, lvl = closed_below_recent_low(row.get("_k1c") or [])
            what = "nến 1h chưa đóng dưới đáy gần nhất"
        else:
            ok, lvl = closed_above_recent_high(row.get("_k1c") or [])
            what = "nến 1h chưa đóng trên đỉnh gần nhất"
        if not ok:
            return False, what + (f" ({lvl:.6g})" if lvl else "")
    return True, ""


def mark(results, cfg, ctx=None):
    """Gắn r['xac_nhan'] (True/False) và r['xac_nhan_chua'] (lý do chưa đạt) cho mọi dòng. Trả về list tín hiệu."""
    B = cfg.get("bao_tin_hieu") or {}
    sides = {str(x).lower() for x in (B.get("huong") or ["short", "long"])}
    out = []
    for mode, rows in results.items():
        side = SIDE_OF.get(mode)
        for r in rows:
            if not B.get("bat", True) or side is None or side.lower() not in sides:
                r["xac_nhan"], r["xac_nhan_chua"] = False, None
                continue
            ok, why = check(r, side, B, ctx)
            r["xac_nhan"], r["xac_nhan_chua"] = ok, (None if ok else why)
            if ok:
                out.append((r, side))
    out.sort(key=lambda x: -x[0]["score"])
    return out


# ---------------------------------------------------------------- nội dung thông báo
def message(r, side):
    if r.get("tieu_de"):                         # thông báo tự soạn (vd tin hủy niêm yết)
        return r["tieu_de"], list(r.get("dong") or [])
    pl = r.get("plan") or {}
    title = f"{'🔻' if side == 'SHORT' else '🔺'} {side} {r['symbol']} – ĐÃ XÁC NHẬN ({r['score']:.0f} điểm)"
    lines = [f"Kết luận: {r.get('ket_luan') or '–'}" + (f" · {r['huong']}" if r.get("huong") else "")]
    if pl:
        lines.append(f"Vào: {pl['entry_lo']:.6g} – {pl['entry_hi']:.6g} · SL {pl['sl']:.6g} ({pl.get('sl_pct', 0):.1f}%)")
        lines.append(f"TP1 {pl['tp1']:.6g} · TP2 {pl['tp2']:.6g} · R:R {pl.get('rr1', 0):.1f}/{pl.get('rr2', 0):.1f}")
    return title, lines


def deep_link(r, side, port=8686):
    if r.get("duong_dan"):                       # trang riêng (vd /vang cho tín hiệu vàng)
        return f"http://127.0.0.1:{port}{r['duong_dan']}"
    return f"http://127.0.0.1:{port}/?coin={r['symbol']}&side={side}"


# ---------------------------------------------------------------- chống báo trùng
class Deduper:
    """Mỗi (coin, chiều) chỉ báo lại sau `hours` giờ. Lưu ra file để tắt/mở phần mềm không báo lại ngay."""

    def __init__(self, path, hours=4):
        self.path, self.hours = path, float(hours)
        try:
            with open(path, encoding="utf-8") as f:
                self.seen = json.load(f)
        except (OSError, ValueError):
            self.seen = {}

    def fresh(self, items, now=None, commit=True):
        """Các tín hiệu chưa báo trong N giờ qua. commit=False: chỉ lọc, chưa ghi nhận là đã báo –
        gọi commit() sau khi đã gửi xong, để một lỗi khi gửi không làm mất tín hiệu suốt N giờ."""
        now = time.time() if now is None else now
        out = []
        for r, s in items:
            last = self.seen.get(f"{r['symbol']}|{s}")
            if last is None or now - last >= self.hours * 3600:
                out.append((r, s))
        if commit:
            self.commit(out, now)
        return out

    def commit(self, items, now=None):
        now = time.time() if now is None else now
        for r, s in items:
            self.seen[f"{r['symbol']}|{s}"] = now
        self.seen = {k: v for k, v in self.seen.items() if now - v < 7 * 86400}
        try:
            tmp = f"{self.path}.{os.getpid()}.{threading.get_ident()}.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.seen, f)
            os.replace(tmp, self.path)
        except OSError as e:
            log.warning("Không lưu được danh sách đã báo: %s", e)


# ---------------------------------------------------------------- kênh thông báo
PS_APP_ID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"


def windows_toast_script(title, lines, url):
    """Script PowerShell hiện thông báo Windows 10/11 (không cần cài thêm gì). Bấm vào để mở trang của coin."""
    u = xml_escape(url, {'"': "&quot;"})
    body = "".join(f"<text>{xml_escape(x)}</text>" for x in lines[:2])
    xml = (f'<toast scenario="reminder" activationType="protocol" launch="{u}"><visual><binding template="ToastGeneric">'
           f"<text>{xml_escape(title)}</text>{body}</binding></visual>"
           f'<actions><action content="Mở xem chi tiết" activationType="protocol" arguments="{u}"/>'
           f'<action content="Bỏ qua" activationType="system" arguments="dismiss"/></actions>'
           f'<audio src="ms-winsoundevent:Notification.Looping.Alarm2" loop="false"/></toast>')
    return ("[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null\n"
            "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null\n"
            "$x = New-Object Windows.Data.Xml.Dom.XmlDocument\n"
            f"$x.LoadXml(@'\n{xml}\n'@)\n"
            "$t = New-Object Windows.UI.Notifications.ToastNotification $x\n"
            f"[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{PS_APP_ID}').Show($t)\n")


def windows_toast(title, lines, url):
    script = windows_toast_script(title, lines, url)
    enc = base64.b64encode(script.encode("utf-16-le")).decode()
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                      "-WindowStyle", "Hidden", "-EncodedCommand", enc],
                     creationflags=flags, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def play_sound():
    try:
        import winsound
        winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS | winsound.SND_ASYNC)
    except Exception:
        pass


GCAL_PREFIX = "https://script.google.com/macros/s/"


def gcal_config():
    """(url, token) của Google Calendar (Apps Script) từ biến môi trường / .env, hoặc (None, None)."""
    url, tok = os.environ.get("GCAL_URL", "").strip(), os.environ.get("GCAL_TOKEN", "").strip()
    if not url.startswith(GCAL_PREFIX) or not tok:   # chỉ gửi mã tới đúng địa chỉ Apps Script của Google
        return None, None
    return url, tok


def gcal_payload(r, side, token, port=8686, now=None):
    title, lines = message(r, side)
    now = now or time.time()
    desc = "\n".join(lines + ["", f"Xem chi tiết (khi phần mềm đang chạy trên máy tính): {deep_link(r, side, port)}",
                               f"Binance: https://www.binance.com/vi/futures/{r['symbol'].split('#')[0]}",
                               "", "Phần mềm KHÔNG đặt lệnh. Kiểm tra lại giá trên Binance trước khi vào lệnh."])
    # bắt đầu sau 2 phút + nhắc trước 1 phút -> Google Calendar hiện thông báo ngay sau khi tạo
    return {"token": token, "title": title, "description": desc, "side": side,
            "start_ms": int((now + 120) * 1000), "minutes": 30, "remind_min": 1}


def gcal_send(payload, url, timeout=20):
    """Gửi 1 sự kiện tới Apps Script. Trả về (ok, thông báo)."""
    import requests
    try:
        r = requests.post(url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                          headers={"Content-Type": "application/json"}, timeout=timeout, allow_redirects=True)
        try:
            d = r.json()
        except ValueError:
            return False, f"Apps Script trả về không phải JSON (HTTP {r.status_code}) – kiểm tra lại đã Deploy dạng Web app, quyền 'Anyone'"
        return bool(d.get("ok")), d.get("error") or "Đã tạo sự kiện trên Google Calendar"
    except Exception as e:
        return False, f"Không gửi được tới Google Calendar: {type(e).__name__}"


def gcal_async(items, port=8686):
    url, tok = gcal_config()
    if not url:
        return False

    def work():
        for r, side in items:
            ok, msg = gcal_send(gcal_payload(r, side, tok, port), url)
            if not ok:
                log.warning("Google Calendar: %s", msg)
    threading.Thread(target=work, daemon=True, name="gcal").start()
    return True


def notify(items, cfg, telegram=None, port=8686):
    """Gửi thông báo cho các tín hiệu mới [(row, side)]. Lỗi ở một kênh không làm hỏng kênh khác."""
    if not items:
        return
    B = cfg.get("bao_tin_hieu") or {}
    for r, side in items:
        title, lines = message(r, side)
        url = deep_link(r, side, port)
        log.warning("TÍN HIỆU ĐÃ XÁC NHẬN: %s | %s", title, " | ".join(lines))
        if B.get("thong_bao_he_thong", True):
            try:
                if sys.platform.startswith("win"):
                    windows_toast(title, lines, url)
                elif shutil.which("termux-notification"):        # Android: cần ứng dụng Termux:API
                    subprocess.Popen(["termux-notification", "--title", title, "--content", "\n".join(lines),
                                      "--priority", "high", "--sound", "--vibrate", "300,200,300",
                                      "--action", f"termux-open-url {url}"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                elif shutil.which("notify-send"):
                    subprocess.Popen(["notify-send", "-u", "critical", title, "\n".join(lines)],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception as e:
                log.warning("Không hiện được thông báo hệ thống: %s", e)
        if telegram is not None and B.get("telegram", True) and telegram.enabled:
            try:
                telegram.send(title + "\n" + "\n".join(lines) + "\n(Phần mềm không đặt lệnh – tự kiểm tra trước khi vào)")
            except Exception as e:
                log.warning("Không gửi được Telegram: %s", e)
    if B.get("google_calendar", True):
        gcal_async(items, port)
    if B.get("am_thanh", True):
        play_sound()
