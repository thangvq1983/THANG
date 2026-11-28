# -*- coding: utf-8 -*-
"""Test bảng tín hiệu / khởi động cùng Windows (phần chạy được trên mọi hệ điều hành)."""
import os
import sys
import time
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import app  # noqa: E402
import desktop  # noqa: E402


class Desktop(unittest.TestCase):
    def test_widget_item(self):
        r = {"symbol": "ABCUSDT", "score": 71.6, "ket_luan": "SHORT MẠNH", "huong": "Nghiêng SHORT", "price": 1.0,
             "plan": {"entry_lo": 1, "entry_hi": 1.1, "entry": 1.05, "sl": 1.2, "sl_pct": 9, "tp1": 0.9, "tp2": 0.8,
                      "rr1": 1.5, "rr2": 2.5, "in_zone": True}}
        it = app.widget_item(r, "SHORT", 123.0, True)
        self.assertEqual((it["symbol"], it["side"], it["score"], it["new"], it["first_ts"]), ("ABCUSDT", "SHORT", 72, True, 123.0))
        self.assertNotIn("in_zone", it["plan"])

    def test_no_duplicate_widget(self):
        cfg = {"report": {"output_dir": "ket_qua"}, "app": {"ghim_tren_cung": False}}
        with mock.patch.object(desktop, "open_widget") as ow:
            app.S.widget_seen, app.S.widget_opened = time.time(), 0       # cửa sổ đang mở (vừa hỏi dữ liệu)
            self.assertFalse(app.ensure_widget(cfg))
            app.S.widget_seen = 0
            self.assertTrue(app.ensure_widget(cfg))                       # đã đóng -> mở lại
            self.assertFalse(app.ensure_widget(cfg))                      # vừa mở xong: không mở chồng
            self.assertTrue(app.ensure_widget(cfg, force=True))
        self.assertEqual(ow.call_count, 2)

    def test_startup_only_windows(self):
        if not desktop.IS_WIN:
            self.assertFalse(desktop.set_startup(True, "app.py")[0])
            self.assertFalse(desktop.startup_enabled())

    def test_widget_fallback_without_browser(self):
        with mock.patch.object(desktop, "find_app_browser", return_value=None), \
                mock.patch.object(desktop.webbrowser, "open") as wo:
            self.assertFalse(desktop.open_widget("http://127.0.0.1:8686/bang-tin-hieu", "/tmp/x"))
        wo.assert_called_once()

    def test_widget_page_title_matches_pin(self):
        self.assertIn(f"<title>{desktop.WIDGET_TITLE}</title>", app.WIDGET_HTML)


if __name__ == "__main__":
    unittest.main()
