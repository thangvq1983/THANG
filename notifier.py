# -*- coding: utf-8 -*-
"""Đọc file .env và gửi thông báo Telegram. Không bao giờ in/ghi log giá trị bí mật."""
import logging
import os

import requests

log = logging.getLogger("scanner")
SECRET_KEYS = ("BINANCE_API_KEY", "BINANCE_API_SECRET", "TELEGRAM_BOT_TOKEN")


def load_env(path):
    """Đọc file .env dạng KEY=VALUE (bỏ dòng trống và dòng #). Không ghi đè biến môi trường đã có."""
    vals = {}
    if not os.path.exists(path):
        return vals
    with open(path, encoding="utf-8-sig") as f:
        for ln in f:
            ln = ln.strip()
            if not ln or ln.startswith("#") or "=" not in ln:
                continue
            k, v = ln.split("=", 1)
            k, v = k.strip(), v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            vals[k] = v
    for k, v in vals.items():
        os.environ.setdefault(k, v)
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
