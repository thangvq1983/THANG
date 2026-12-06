# -*- coding: utf-8 -*-
"""
Gửi thông báo: Windows 10/11 (toast), âm thanh, Telegram, Google Calendar (Apps Script).
Lỗi ở một kênh không làm hỏng kênh khác. Không bao giờ ghi log token / URL bí mật.
"""
import base64
import json
import logging
import os
import subprocess
import sys
import threading
import time
from xml.sax.saxutils import escape as xml_escape

log = logging.getLogger("coin_nong")
PS_APP_ID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"
GCAL_PREFIX = "https://script.google.com/macros/s/"


# ---------------------------------------------------------------- chống báo trùng
class Deduper:
    """Mỗi khoá chỉ báo lại sau `gio` giờ. Lưu ra file để tắt/mở phần mềm không báo lại ngay."""

    def __init__(self, path, gio=24):
        self.path, self.gio = path, float(gio)
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            d = {}
        # chỉ giữ khoá chuỗi → thời điểm (file hỏng / sai kiểu không được làm dừng việc báo)
        self.seen = {k: float(v) for k, v in d.items() if isinstance(k, str) and isinstance(v, (int, float))} \
            if isinstance(d, dict) else {}

    def moi(self, khoa, now=None):
        now = time.time() if now is None else now
        last = self.seen.get(khoa)
        return last is None or now - last >= self.gio * 3600

    def ghi(self, khoa_list, now=None):
        now = time.time() if now is None else now
        for k in khoa_list:
            self.seen[k] = now
        self.seen = {k: v for k, v in self.seen.items() if now - v < 7 * 86400}
        try:
            tmp = f"{self.path}.{os.getpid()}.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.seen, f)
            os.replace(tmp, self.path)
        except OSError as e:
            log.warning("Không lưu được danh sách đã báo: %s", e)


# ---------------------------------------------------------------- kênh
def _x(s):
    """Thoát XML + bỏ xuống dòng: chữ (vd tiêu đề tin Binance) không thể thoát khỏi khối @'…'@ của PowerShell."""
    return xml_escape(" ".join(str(s).split()), {'"': "&quot;", "'": "&apos;"})


def toast_script(tieu_de, dong, url):
    u = _x(url)
    body = "".join(f"<text>{_x(x)}</text>" for x in dong[:2])
    xml = (f'<toast activationType="protocol" launch="{u}"><visual><binding template="ToastGeneric">'
           f"<text>{_x(tieu_de)}</text>{body}</binding></visual>"
           f'<actions><action content="Xem chi tiết" activationType="protocol" arguments="{u}"/>'
           f'<action content="Bỏ qua" activationType="system" arguments="dismiss"/></actions></toast>')
    return ("[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null\n"
            "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null\n"
            "$x = New-Object Windows.Data.Xml.Dom.XmlDocument\n"
            f"$x.LoadXml(@'\n{xml}\n'@)\n"
            "$t = New-Object Windows.UI.Notifications.ToastNotification $x\n"
            f"[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{PS_APP_ID}').Show($t)\n")


def windows_toast(tieu_de, dong, url):
    if not sys.platform.startswith("win"):
        return False
    enc = base64.b64encode(toast_script(tieu_de, dong, url).encode("utf-16-le")).decode()
    subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                      "-WindowStyle", "Hidden", "-EncodedCommand", enc],
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def am_thanh():
    try:
        import winsound
        winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS | winsound.SND_ASYNC)
    except Exception:
        pass


def telegram(token, chat_id, text):
    if not (token and chat_id):
        return False, "Chưa điền Telegram"
    import requests
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                          json={"chat_id": chat_id, "text": text[:4000], "disable_web_page_preview": True}, timeout=10)
        if r.status_code != 200:
            return False, f"Telegram trả lỗi HTTP {r.status_code} – kiểm tra token / chat ID"
        return True, "Đã gửi Telegram"
    except Exception as e:
        return False, f"Không gửi được Telegram: {type(e).__name__}"


def gcal(url, token, tieu_de, mo_ta, now=None):
    if not (url and url.startswith(GCAL_PREFIX) and token):      # chỉ gửi mã tới đúng địa chỉ Apps Script của Google
        return False, "Chưa điền Google Calendar"
    import requests
    now = now or time.time()
    u = tieu_de.upper()                                           # hướng theo nội dung thông báo, không mặc định SHORT
    side = "LONG" if "LONG" in u else "SHORT" if "SHORT" in u else "INFO"
    payload = {"token": token, "title": tieu_de, "description": mo_ta, "side": side,
               "start_ms": int((now + 120) * 1000), "minutes": 30, "remind_min": 1}
    try:
        r = requests.post(url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                          headers={"Content-Type": "application/json"}, timeout=20)
        d = r.json()
        return bool(d.get("ok")), d.get("error") or "Đã tạo sự kiện trên Google Calendar"
    except Exception as e:
        return False, f"Không gửi được Google Calendar: {type(e).__name__}"


def gui(tieu_de, dong, url, tb, env):
    """tb: cấu hình thong_bao; env: dict bí mật. Trả danh sách kết quả từng kênh."""
    kq = []
    log.warning("THÔNG BÁO: %s | %s", tieu_de, " | ".join(dong))
    if tb.get("windows"):
        try:
            kq.append(("windows", windows_toast(tieu_de, dong, url), ""))
        except Exception as e:
            kq.append(("windows", False, type(e).__name__))
    if tb.get("telegram") and env.get("TELEGRAM_BOT_TOKEN"):
        ok, m = telegram(env.get("TELEGRAM_BOT_TOKEN"), env.get("TELEGRAM_CHAT_ID"),
                         tieu_de + "\n" + "\n".join(dong) + "\n(Phần mềm không đặt lệnh – tự kiểm tra trước khi vào)")
        kq.append(("telegram", ok, m))
    if tb.get("google_calendar") and env.get("GCAL_URL"):
        def work():
            ok, m = gcal(env.get("GCAL_URL", ""), env.get("GCAL_TOKEN", ""), tieu_de, "\n".join(dong + ["", url]))
            if not ok:
                log.warning("Google Calendar: %s", m)
        threading.Thread(target=work, daemon=True).start()
        kq.append(("google_calendar", True, "đang gửi"))
    if tb.get("am_thanh"):
        am_thanh()
    return kq
