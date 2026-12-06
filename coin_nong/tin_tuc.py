# -*- coding: utf-8 -*-
"""
TIN NIÊM YẾT / HỦY NIÊM YẾT của Binance -> cơ hội SHORT sau tin hủy niêm yết spot.

Nguồn: trang thông báo công khai của Binance (mục "New Cryptocurrency Listing" = 48, "Delisting" = 161), không cần API key.

Kiểm chứng (coin_nong/nghien_cuu_tin/, 2024-01..2026-11, nến 1 phút thật, phí 0,3% + funding thật, cắt lỗ theo đường giá 1 phút):
- Tin "Binance Will Delist …" (hủy niêm yết SPOT) với coin vẫn còn hợp đồng vĩnh cửu: giá sập ngay (trung vị −11,7% sau 1 phút),
  rồi THƯỜNG GIẢM TIẾP. Short vào 30–120 phút sau tin, giữ 8 giờ, cắt lỗ +15%: dương ở cả hai giai đoạn
  (coin_nong/tin_tuc_kiem_chung.json). Mẫu NHỎ: 66 coin / 24 tin -> độ tin cậy hạn chế.
- Vào trong 5 phút đầu: không có lợi thế (giá hay hồi kỹ thuật).
- Tin tốt (niêm yết spot, Earn, HODLer, Launchpool): giá nhảy ngay khi có tin; long sau đó không có lợi thế, short "xả" sau tin
  cũng không chắc chắn (khoảng tin cậy chứa 0) -> chỉ hiển thị để biết, không có kịch bản.
- Tin hủy hợp đồng FUTURES: hợp đồng sẽ bị đóng cưỡng bức -> chỉ cảnh báo, không có kịch bản.
"""
import json
import os
import re
import time

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query"
MUC = (161, 48)
GIU_NGAY = 3                                # giữ tin trong 3 ngày
LINK = "https://www.binance.com/vi/support/announcement/{code}"

TEN = {"HUY_SPOT": "Hủy niêm yết spot", "HUY_FUTURES": "Hủy hợp đồng futures", "NIEM_YET_SPOT": "Niêm yết spot",
       "THEM_EARN": "Thêm vào Earn", "HODLER": "HODLer Airdrop", "LAUNCHPOOL": "Launchpool"}
TOT = {"NIEM_YET_SPOT", "THEM_EARN", "HODLER", "LAUNCHPOOL"}


def load_kiem_chung():
    with open(os.path.join(HERE, "tin_tuc_kiem_chung.json"), encoding="utf-8") as f:
        return json.load(f)


def _ma(tk):
    return re.sub(r"[^A-Z0-9]", "", tk.strip().upper())


def phan_loai(title, muc):
    """-> (loại, [mã coin]) hoặc (None, []). Giống hệt quy tắc đã dùng khi kiểm chứng (nghien_cuu_tin/classify.py)."""
    T = title or ""
    if muc == 161:
        m = re.match(r"^Binance Will Delist (.+?) on \d{4}-\d\d-\d\d", T)
        if m:
            return "HUY_SPOT", [x for x in (_ma(t) for t in re.split(r",\s*|\s*&\s*|\s+and\s+", m.group(1))) if x]
        if re.match(r"^Binance Futures Will Delist", T):
            return "HUY_FUTURES", [x + "USDT" for x in re.findall(r"([A-Z0-9]{2,20})USDT", T)]
        return None, []
    if re.match(r"^Binance Will List ", T):
        typ = "NIEM_YET_SPOT"
    elif re.match(r"^Binance Will Add .* on Earn", T):
        typ = "THEM_EARN"
    elif "HODLer Airdrops" in T:
        typ = "HODLER"
    elif "Launchpool" in T and "Introducing" in T:
        typ = "LAUNCHPOOL"
    else:
        return None, []
    return typ, re.findall(r"\(([A-Z0-9]{2,15})\)", T)


def hop_dong(tk, perps):
    """Mã coin -> hợp đồng vĩnh cửu USDT đang giao dịch (có thể dạng 1000PEPE…)."""
    if tk.endswith("USDT") and tk in perps:
        return tk
    for p in ("", "1000", "1000000", "1M", "10000"):
        s = p + tk + "USDT"
        if s in perps:
            return s
    return None


def trang_thai(typ, phut, Q):
    """Giai đoạn của tin theo số phút đã trôi qua."""
    if typ != "HUY_SPOT":
        return ("CHỈ ĐỂ BIẾT", "Tin tốt: giá đã nhảy ngay khi có tin; kiểm chứng không thấy lợi thế khi long hay short sau đó."
                if typ in TOT else "Hợp đồng futures sắp bị đóng cưỡng bức – đóng vị thế đang có, không mở lệnh mới.")
    a, b = Q["vao_tu_phut"], Q["vao_den_phut"]
    if phut < a:
        return "CHỜ", f"Chưa vào: {a} phút đầu giá hay hồi kỹ thuật (vào ngay không có lợi thế). Còn {a - phut} phút nữa."
    if phut <= b:
        return "CÓ THỂ SHORT", f"Trong cửa sổ vào lệnh ({a}–{b} phút sau tin). Giữ {Q['giu_gio']} giờ rồi đóng, cắt lỗ +{Q['sl_pct']}%."
    return "HẾT CỬA SỔ", f"Đã quá {b} phút: kiểm chứng chỉ áp dụng cho lệnh vào trong {a}–{b} phút sau tin."


def ke_hoach(gia, von, rr_pct, Q, now_ms):
    if not gia or gia <= 0:
        return None
    sl_pct = Q["sl_pct"] / 100
    rui_ro = von * min(rr_pct, 0.5) / 100            # mẫu kiểm chứng nhỏ: rủi ro tối đa 0,5% vốn dù cài cao hơn
    return {"vao": gia, "sl": gia * (1 + sl_pct), "sl_pct": Q["sl_pct"], "thoat_luc_ms": now_ms + int(Q["giu_gio"] * 3600_000),
            "giu_gio": Q["giu_gio"], "rui_ro_usdt": rui_ro, "gia_tri_lenh": rui_ro / (sl_pct + Q["phi_pct"] / 100),
            "don_bay_toi_da": max(1, min(5, int(1 / (2 * (sl_pct + 0.003) + 0.025))))}


class TinTuc:
    def __init__(self, get_json=None):
        self.get_json = get_json or self._get
        self.bai = {}                       # code -> {t, title, muc, code}
        self.msg = "Chưa chạy"
        self.loi = None
        self.kc = load_kiem_chung()

    @staticmethod
    def _get(url, params):
        import requests
        r = requests.get(url, params=params, timeout=20, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
        r.raise_for_status()
        return r.json()

    def lay(self, now_ms=None):
        """Tải trang 1 (20 bài mới nhất) của 2 mục thông báo. Lỗi mạng: giữ dữ liệu cũ."""
        now_ms = now_ms or int(time.time() * 1000)
        ok = 0
        for muc in MUC:
            try:
                d = self.get_json(URL, {"type": 1, "catalogId": muc, "pageNo": 1, "pageSize": 20})
                cs = (d.get("data") or {}).get("catalogs") or []
                for x in (cs[0].get("articles") or []) if cs else []:
                    code = x.get("code") or f"{muc}-{x.get('releaseDate')}-{x.get('title')}"
                    self.bai[code] = {"t": int(x.get("releaseDate") or 0), "title": x.get("title") or "", "muc": muc, "code": x.get("code")}
                ok += 1
            except Exception as e:
                self.loi = f"{type(e).__name__}: {e}"
        for c in [c for c, b in self.bai.items() if now_ms - b["t"] > GIU_NGAY * 86400_000]:
            del self.bai[c]
        if ok:
            self.loi = None if ok == len(MUC) else self.loi
            self.msg = f"Tin Binance cập nhật {time.strftime('%H:%M:%S', time.gmtime(time.time() + 7 * 3600))}"
        else:
            self.msg = f"Không tải được tin Binance ({self.loi})"
        return ok

    def su_kien(self, perps, gia, von, rr_pct, now_ms=None):
        """perps: tập hợp đồng đang giao dịch; gia: sym -> giá hiện tại. Trả danh sách sự kiện mới nhất trước."""
        now_ms = now_ms or int(time.time() * 1000)
        Q = self.kc["quy_tac"]
        out = []
        for b in sorted(self.bai.values(), key=lambda x: -x["t"]):
            typ, tks = phan_loai(b["title"], b["muc"])
            if not typ:
                continue
            seen = set()
            for tk in tks:
                s = hop_dong(tk, perps)
                if not s or s in seen:
                    continue
                seen.add(s)
                phut = max(0, int((now_ms - b["t"]) // 60000))
                tt, hd = trang_thai(typ, phut, Q)
                r = {"sym": s, "loai": typ, "ten_loai": TEN[typ], "t": b["t"], "phut": phut, "tieu_de": b["title"],
                     "link": LINK.format(code=b["code"]) if b.get("code") else None, "trang_thai": tt, "huong_dan": hd,
                     "gia": gia.get(s), "tot": typ in TOT}
                if typ == "HUY_SPOT":
                    r["vao_tu_ms"] = b["t"] + Q["vao_tu_phut"] * 60000
                    r["vao_den_ms"] = b["t"] + Q["vao_den_phut"] * 60000
                    if tt in ("CHỜ", "CÓ THỂ SHORT"):
                        r["ke_hoach"] = ke_hoach(gia.get(s), von, rr_pct, Q, max(now_ms, r["vao_tu_ms"]))
                out.append(r)
        return out

    def tom_tat(self):
        """Số liệu kiểm chứng gọn để hiển thị."""
        k = self.kc["ket_qua"]
        return {"quy_tac": self.kc["quy_tac"], "giai_doan": self.kc["giai_doan"],
                "vao_60": {p: k.get(f"60_{p}") for p in ("trong_mau", "ngoai_mau", "tat_ca")},
                "vao_30": k.get("30_tat_ca"), "vao_120": k.get("120_tat_ca")}
