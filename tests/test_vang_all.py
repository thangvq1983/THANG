# -*- coding: utf-8 -*-
"""Gom các test của bộ phân tích vàng (vang/tests) vào bộ test chung."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def load_tests(loader, tests, pattern):
    return loader.discover(os.path.join(ROOT, "vang", "tests"), pattern="test_*.py", top_level_dir=ROOT)
