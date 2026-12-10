# -*- coding: utf-8 -*-
"""
Cài đặt của Coin Nóng.
- cau_hinh.json: vốn, % rủi ro, tần suất cập nhật, bật/tắt từng loại thông báo (sửa trong trang Cài đặt).
- .env: thông tin bí mật (Telegram, Google Calendar). Không bao giờ in/ghi log giá trị bí mật.
"""
import copy
import json
import os
import threading

MAC_DINH = {
    "von_usdt": 1000.0,
    "rui_ro_pct": 1.0,
    "cap_nhat_phut": 1,
    "port": 8687,
    "thong_bao": {
        "windows": True,            # thông báo Windows 10/11 (góc phải màn hình)
        "am_thanh": True,
        "telegram": True,           # cần TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID
        "google_calendar": False,   # cần GCAL_URL + GCAL_TOKEN
        "coin_vua_nong": True,      # coin vừa tăng ≥30%/24h
        "tin_huy_niem_yet": True,   # tin hủy niêm yết spot (kịch bản short có kiểm chứng)
        "coin_giam_sau": True,      # coin giảm sâu khi cả thị trường sập (long hồi – thử nghiệm)
        "tin_hieu_short": True,     # coin nóng gãy cấu trúc đủ điều kiện short (thử nghiệm)
        "chi_short_manh": False,    # chỉ báo tín hiệu short ⭐ mạnh (tỷ lệ long/short lúc nóng ≥ 3) – ít lệnh, tỷ lệ thắng cao hơn
        "bat_dau_chay": True,       # báo sớm coin bắt đầu tăng/giảm mạnh (±10%/4h) – để theo dõi, không phải lệnh
        "dau_hieu_giam": True,      # coin có đủ 3/3 dấu hiệu sắp giảm trong 4h (cảnh báo, không phải lệnh)
    },
    "du_lieu": {
        "san_khac": True,           # funding / OI / giá của OKX, Bybit, Bitget, Gate, Hyperliquid (+ Sợ hãi & Tham lam, CoinGecko)
        "oi_tat_ca": True,          # OI + tỷ lệ long/short Binance cho MỌI coin (tải dần, mỗi lượt vài chục coin)
    },
}
GIOI_HAN = {"von_usdt": (10, 1e9), "rui_ro_pct": (0.1, 5), "cap_nhat_phut": (1, 30)}
BI_MAT = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "GCAL_URL", "GCAL_TOKEN")
_lock = threading.Lock()


def _decode(raw):
    """Notepad có thể lưu .env dạng UTF-8, UTF-8 có BOM, UTF-16 hoặc ANSI."""
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def doc_env(path):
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


def ghi_env(path, thay_doi):
    """Cập nhật các khoá trong .env, giữ nguyên dòng khác."""
    lines = []
    if os.path.exists(path):
        with open(path, "rb") as f:
            lines = _decode(f.read()).splitlines()
    done = set()
    out = []
    for ln in lines:
        k = ln.split("=", 1)[0].strip() if "=" in ln and not ln.strip().startswith("#") else None
        if k in thay_doi:
            done.add(k)
            if thay_doi[k]:
                out.append(f"{k}={thay_doi[k]}")
            continue
        out.append(ln)
    for k, v in thay_doi.items():
        if k not in done and v:
            out.append(f"{k}={v}")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out).rstrip("\n") + "\n")
    os.replace(tmp, path)


def _gop(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict):
            _gop(a[k], v)
        elif isinstance(a.get(k), dict):
            continue                    # sai kiểu (vd. "thong_bao": null) – giữ nguyên mặc định
        elif k in a:
            a[k] = v
    return a


def chuan_hoa(c):
    for k, (lo, hi) in GIOI_HAN.items():
        try:
            c[k] = min(hi, max(lo, float(c[k])))
        except (TypeError, ValueError):
            c[k] = MAC_DINH[k]
    c["cap_nhat_phut"] = int(c["cap_nhat_phut"])
    try:
        c["port"] = int(c["port"])
    except (TypeError, ValueError):
        c["port"] = MAC_DINH["port"]
    if not 1024 <= c["port"] <= 65535:
        c["port"] = MAC_DINH["port"]
    for k in MAC_DINH["thong_bao"]:
        c["thong_bao"][k] = bool(c["thong_bao"].get(k))
    if not isinstance(c.get("du_lieu"), dict):
        c["du_lieu"] = copy.deepcopy(MAC_DINH["du_lieu"])
    for k in MAC_DINH["du_lieu"]:
        c["du_lieu"][k] = bool(c["du_lieu"].get(k, MAC_DINH["du_lieu"][k]))
    return c


class CauHinh:
    def __init__(self, thu_muc):
        self.thu_muc = thu_muc
        self.path = os.path.join(thu_muc, "cau_hinh.json")
        self.env_path = os.path.join(thu_muc, ".env")
        self.c = self.doc()

    def doc(self):
        c = copy.deepcopy(MAC_DINH)
        try:
            with open(self.path, encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                _gop(c, d)
        except Exception:                   # tệp hỏng/sai kiểu: dùng mặc định, không làm sập phần mềm
            pass
        return chuan_hoa(c)

    def luu(self, moi):
        with _lock:
            c = chuan_hoa(_gop(copy.deepcopy(self.c), moi or {}))
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(c, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
            self.c = c
        return c

    def env(self):
        return doc_env(self.env_path)

    def trang_thai_bi_mat(self):
        """Chỉ cho biết đã điền hay chưa – không bao giờ trả giá trị."""
        e = self.env()
        return {k: bool(e.get(k)) for k in BI_MAT}

    def luu_bi_mat(self, thay_doi):
        sach = {k: str(v).strip() for k, v in (thay_doi or {}).items() if k in BI_MAT and v is not None and str(v).strip()}
        if any(ch in v for v in sach.values() for ch in "\r\n\x00"):
            raise ValueError("Giá trị không được chứa xuống dòng")
        if sach:
            ghi_env(self.env_path, sach)
