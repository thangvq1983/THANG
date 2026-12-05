# -*- coding: utf-8 -*-
"""Gom các test của bộ phân tích coin tăng nóng (coin_nong/tests) vào bộ test chung."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def load_tests(loader, tests, pattern):
    return loader.discover(os.path.join(ROOT, "coin_nong", "tests"), pattern="test_*.py", top_level_dir=ROOT)
