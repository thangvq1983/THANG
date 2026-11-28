# -*- coding: utf-8 -*-
"""Test gửi tín hiệu sang Google Calendar qua Apps Script (giả lập máy chủ Apps Script: POST -> 302 -> GET trả JSON)."""
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import app  # noqa: E402
import signals as sg  # noqa: E402

ROW = {"symbol": "ABCUSDT", "score": 72, "ket_luan": "SHORT MẠNH", "huong": "Nghiêng SHORT",
       "plan": {"entry_lo": 1.0, "entry_hi": 1.02, "sl": 1.08, "sl_pct": 6.0, "tp1": 0.95, "tp2": 0.9, "rr1": 1.2, "rr2": 2.1}}


class FakeAppsScript:
    """Giống Apps Script thật: POST /exec trả 302 tới một URL khác, GET URL đó trả kết quả của doPost."""

    def __init__(self, token="MA"):
        self.token, self.events, self.last = token, [], None
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if d.get("token") == outer.token:
                    outer.events.append(d)
                    outer.last = {"ok": True, "id": "ev1"}
                else:
                    outer.last = {"ok": False, "error": "Sai mã bí mật"}
                self.send_response(302)
                self.send_header("Location", "/ket-qua")
                self.end_headers()

            def do_GET(self):
                b = json.dumps(outer.last).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}/macros/s/x/exec"


class GCal(unittest.TestCase):
    def test_payload(self):
        p = sg.gcal_payload(ROW, "SHORT", "MA", now=1000)
        self.assertEqual((p["token"], p["side"], p["minutes"]), ("MA", "SHORT", 30))
        self.assertEqual(p["start_ms"], 1120 * 1000)                          # bắt đầu sau 2 phút -> nhắc kịp
        self.assertIn("ABCUSDT", p["title"])
        self.assertIn("SL 1.08", p["description"])
        self.assertIn("KHÔNG đặt lệnh", p["description"])

    def test_send_through_redirect(self):
        fake = FakeAppsScript("MA")
        self.addCleanup(fake.srv.shutdown)
        ok, msg = sg.gcal_send(sg.gcal_payload(ROW, "LONG", "MA"), fake.url)
        self.assertTrue(ok, msg)
        self.assertEqual(fake.events[0]["side"], "LONG")
        ok, msg = sg.gcal_send(sg.gcal_payload(ROW, "LONG", "SAI"), fake.url)
        self.assertFalse(ok)
        self.assertIn("Sai mã", msg)

    def test_only_google_url_gets_token(self):
        with mock.patch.dict(os.environ, {"GCAL_URL": "https://evil.example.com/exec", "GCAL_TOKEN": "MA"}):
            self.assertEqual(sg.gcal_config(), (None, None))
        with mock.patch.dict(os.environ, {"GCAL_URL": "https://script.google.com/macros/s/abc/exec", "GCAL_TOKEN": "MA"}):
            self.assertEqual(sg.gcal_config()[1], "MA")
        with mock.patch.dict(os.environ, {"GCAL_URL": "https://script.google.com/macros/s/abc/exec", "GCAL_TOKEN": ""}):
            self.assertEqual(sg.gcal_config(), (None, None))

    def test_notify_calls_gcal(self):
        with mock.patch.object(sg, "gcal_async") as ga, mock.patch.object(sg, "play_sound"), \
                mock.patch.object(sg.sys, "platform", "linux"), mock.patch.object(sg.shutil, "which", return_value=None):
            sg.notify([(ROW, "SHORT")], {"bao_tin_hieu": {"google_calendar": True}})
            sg.notify([(ROW, "SHORT")], {"bao_tin_hieu": {"google_calendar": False}})
        self.assertEqual(ga.call_count, 1)


class ScriptText(unittest.TestCase):
    def test_script_gets_token_once(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copy(os.path.join(ROOT, ".env.example"), tmp)
        with mock.patch.object(app, "ENV_FILE", os.path.join(tmp, ".env")), mock.patch.object(app, "BASE_DIR", tmp), \
                mock.patch.dict(os.environ, {}, clear=False):
            t1 = app.gcal_script_text()
            t2 = app.gcal_script_text()
            tok = app.env_values()["GCAL_TOKEN"]
        self.assertGreaterEqual(len(tok), 20)
        self.assertIn(f"const MA_BI_MAT = '{tok}'", t1)
        self.assertEqual(t1, t2)                                              # lấy lại script: cùng mã
        self.assertNotIn("__MA_BI_MAT__", t1)


if __name__ == "__main__":
    unittest.main()
