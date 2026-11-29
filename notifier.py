# -*- coding: utf-8 -*-
"""Đọc file .env và gửi thông báo Telegram. Không bao giờ in/ghi log giá trị bí mật."""
import logging
import os

import requests

log = logging.getLogger("scanner")
SECRET_KEYS = ("BINANCE_API_KEY", "BINANCE_API_SECRET", "TELEGRAM_BOT_TOKEN")


def _decode(raw):
    """Notepad có thể lưu .env dạng UTF-8, UTF-8 có BOM, "Unicode" (UTF-16) hoặc ANSI – đọc được cả 4."""
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def read_env(path):
    """Đọc file .env dạng KEY=VALUE (bỏ dòng trống và dòng #) -> dict. Không đụng tới biến môi trường."""
    vals = {}
    if not os.path.exists(path):
        return vals
    with open(path, "rb") as f:
        text = _decode(f.read())
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#") or "=" not in ln:
            continue
        k, v = ln.split("=", 1)
        k, v = k.strip(), v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        vals[k] = v
    return vals


def load_env(path, override=False, keys=None):
    """Nạp .env vào biến môi trường.
    override=False: không ghi đè biến đã có (dòng lệnh).
    override=True: giá trị trong .env thắng (ứng dụng đọc lại sau khi bạn sửa file); với `keys`, khoá bị xoá
    khỏi .env cũng bị xoá khỏi biến môi trường."""
    vals = read_env(path)
    for k, v in vals.items():
        if override:
            if v:
                os.environ[k] = v
            else:
                os.environ.pop(k, None)
        else:
            os.environ.setdefault(k, v)
    if override and keys:
        for k in keys:
            if k not in vals:
                os.environ.pop(k, None)
    return vals


def mask(value):
    """Chỉ để báo 'đã có / chưa có' – không bao giờ hiện giá trị thật."""
    return "đã điền" if value else "CHƯA ĐIỀN"


class Telegram:
    def __init__(self, token, chat_id, prefix=""):
        self._token = token or ""
        self.chat_id = chat_id or ""
        self.prefix = prefix
        self.enabled = bool(self._token and self.chat_id)

    def __repr__(self):
        return f"Telegram(enabled={self.enabled})"

    def send(self, text):
        if not self.enabled:
            return False
        try:
            r = requests.post(f"https://api.telegram.org/bot{self._token}/sendMessage",
                              json={"chat_id": self.chat_id, "text": f"{self.prefix}{text}"[:4000],
                                    "disable_web_page_preview": True}, timeout=10)
            if r.status_code != 200:
                log.warning("Gửi Telegram thất bại: HTTP %s", r.status_code)  # không ghi URL (chứa token)
                return False
            return True
        except requests.RequestException as e:
            log.warning("Gửi Telegram thất bại: %s", type(e).__name__)
            return False
