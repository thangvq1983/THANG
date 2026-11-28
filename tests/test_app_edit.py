# -*- coding: utf-8 -*-
"""Test trang điền Telegram (file .env) trên ứng dụng: ghi đúng file .env, không bao giờ hiện lại khoá, chỉ nhận đúng tên khoá."""
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import app  # noqa: E402


class EnvEditor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        shutil.copy(os.path.join(ROOT, ".env.example"), self.tmp)
        for p in (mock.patch.object(app, "ENV_FILE", os.path.join(self.tmp, ".env")),
                  mock.patch.object(app, "BASE_DIR", self.tmp),
                  mock.patch.dict(os.environ, {}, clear=False)):
            p.start()
            self.addCleanup(p.stop)

    def test_save_keep_and_clear(self):
        app.save_env({"TELEGRAM_BOT_TOKEN": "  12:AbC 123\n"})
        self.assertEqual(app.env_values()["TELEGRAM_BOT_TOKEN"], "12:AbC123")         # bỏ dấu cách / xuống dòng khi dán
        self.assertEqual(os.environ["TELEGRAM_BOT_TOKEN"], "12:AbC123")
        app.save_env({"TELEGRAM_CHAT_ID": "999"})                                        # khoá khác giữ nguyên
        v = app.env_values()
        self.assertEqual((v["TELEGRAM_BOT_TOKEN"], v["TELEGRAM_CHAT_ID"]), ("12:AbC123", "999"))
        app.save_env({"TELEGRAM_CHAT_ID": ""})
        self.assertEqual(app.env_values()["TELEGRAM_CHAT_ID"], "")
        self.assertNotIn("TELEGRAM_CHAT_ID", os.environ)
        text = open(app.ENV_FILE, encoding="utf-8").read()
        self.assertIn("@BotFather", text)                                                # giữ chú thích của file mẫu
        if os.name == "posix":
            self.assertEqual(os.stat(app.ENV_FILE).st_mode & 0o777, 0o600)

    def test_page_never_shows_secret(self):
        app.save_env({"TELEGRAM_BOT_TOKEN": "SIEU-BI-MAT-123"})
        page = app.env_page()
        self.assertNotIn("SIEU-BI-MAT-123", page)
        self.assertIn("đã điền", page)

    def test_unknown_key_ignored(self):
        app.save_env({"PATH_HACK": "x", "BINANCE_API_KEY": "x"})                         # chỉ nhận khoá Telegram
        self.assertNotIn("PATH_HACK", app.env_values())
        self.assertNotIn("BINANCE_API_KEY", app.env_values())


if __name__ == "__main__":
    unittest.main()
