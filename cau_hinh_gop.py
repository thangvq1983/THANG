# -*- coding: utf-8 -*-
"""
Gộp cấu hình: MẶC ĐỊNH (do bộ cài ghi mới mỗi lần cập nhật) + file của người dùng (chỉ ghi đè những mục có trong đó).

Vì sao: bộ cài giữ nguyên config.yaml của người dùng khi cập nhật (để không mất chỉnh sửa). Nếu file đó là bản CŨ
(thiếu mục mới, vd vang/config.yaml của bản 1.20 chưa có `tai_san`), phần mềm từng báo lỗi KeyError.
Quy tắc:
  - mặc định: config_mac_dinh.yaml (bộ cài Windows) hoặc config.mau.yaml (bản Android) – nếu không có thì config.yaml.
  - file người dùng có `phien_ban_cau_hinh`  -> gộp đầy đủ (người dùng thắng ở mọi mục họ ghi).
  - file người dùng KHÔNG có `phien_ban_cau_hinh` (bản cũ = bản sao mặc định cũ) -> chỉ giữ các mục cá nhân
    (giu_lai, vd vốn, % rủi ro, tin tự nhập, thông báo); mọi mục khác theo mặc định mới.
"""
import copy
import os

import yaml

DEFAULT_NAMES = ("config_mac_dinh.yaml", "config.mau.yaml")


def deep_merge(base, over):
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def _get(d, path):
    for p in path.split("."):
        if not isinstance(d, dict) or p not in d:
            return None, False
        d = d[p]
    return d, True


def _set(d, path, v):
    ps = path.split(".")
    for p in ps[:-1]:
        d = d.setdefault(p, {})
    d[ps[-1]] = copy.deepcopy(v)


def load(folder, giu_lai=(), user_path=None):
    """Trả (cấu hình đã gộp, ghi chú cho người dùng hoặc None)."""
    base_path = next((os.path.join(folder, n) for n in DEFAULT_NAMES if os.path.exists(os.path.join(folder, n))), None)
    user_path = user_path or os.path.join(folder, "config.yaml")
    if base_path is None:                               # bản mã nguồn: config.yaml chính là mặc định
        with open(user_path, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}, None
    with open(base_path, encoding="utf-8") as f:
        base = yaml.safe_load(f) or {}
    if not os.path.exists(user_path) or os.path.abspath(user_path) == os.path.abspath(base_path):
        return base, None
    with open(user_path, encoding="utf-8") as f:
        user = yaml.safe_load(f) or {}
    if "phien_ban_cau_hinh" in user:
        return deep_merge(base, user), None
    kept = {}
    for path in giu_lai:                                # file cũ: chỉ giữ mục cá nhân
        v, ok = _get(user, path)
        if ok:
            _set(kept, path, v)
    note = ("config.yaml là bản cũ – đã dùng cấu hình mặc định mới, chỉ giữ cài đặt cá nhân của bạn ("
            + ", ".join(giu_lai) + ")")
    return deep_merge(base, kept), note
