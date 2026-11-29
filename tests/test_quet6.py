# -*- coding: utf-8 -*-
"""Gom các test của công cụ quét 6 tiêu chí (quet6/tests) vào bộ test chung."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def load_tests(loader, tests, pattern):
    return loader.discover(os.path.join(ROOT, "quet6", "tests"), pattern="test_*.py", top_level_dir=ROOT)
