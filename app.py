# -*- coding: utf-8 -*-
"""
COIN NÓNG – phần mềm theo dõi coin tăng nóng trên Binance Futures (USDⓈ-M).

Chỉ đọc dữ liệu công khai (không cần API key, KHÔNG đặt lệnh). Chạy một máy chủ nội bộ (127.0.0.1) và mở giao diện
trong một cửa sổ ứng dụng riêng (Edge/Chrome chế độ ứng dụng). Đóng cửa sổ: phần mềm vẫn chạy nền để báo tin;
thoát hẳn bằng nút "Thoát" trong trang Cài đặt.

Cách chạy:  python app.py          (mở cửa sổ)
            python app.py --nen    (chỉ chạy nền – dùng khi khởi động cùng Windows)
"""
import hmac
import json
import logging
import logging.handlers
import os
import secrets
import socket
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

import cau_hinh as CH  # noqa: E402

GIO_VN = timezone(timedelta(hours=7))   # mọi giờ hiển thị / thông báo theo giờ Việt Nam, không theo múi giờ của máy
import cua_so  # noqa: E402
import thong_bao as TB  # noqa: E402
from binance_client import BinanceFutures  # noqa: E402
from coin_nong import ket_luan as KL  # noqa: E402
from coin_nong import giam_sau as GS  # noqa: E402
from coin_nong import tong_hop as TH  # noqa: E402
from coin_nong import bang_lenh as BL  # noqa: E402
from coin_nong import scalping as SC  # noqa: E402

PHIEN_BAN = "3.5.1"
DATA_DIR = os.path.join(BASE_DIR, "du_lieu")
os.makedirs(DATA_DIR, exist_ok=True)
log = logging.getLogger("coin_nong")

CFG = CH.CauHinh(BASE_DIR)
S = {"tt": None, "tin": None, "cli": None, "busy": False, "msg": "Đang khởi động…", "loi": None,
     "kick": threading.Event(), "lan_dau": True, "canh_bao": [], "tin_out": {"su_kien": [], "msg": "Chưa chạy"},
     "bat_dau": time.time()}
NOTIFY_LOCK = threading.Lock()
_GUI_Q = []
_GUI_CV = threading.Condition()
GUI_TOI_DA_GIAY = 10 * 60


def _luong_gui():
    """Gửi thông báo tuần tự trên luồng riêng: Telegram chậm/không tới được không làm treo việc cập nhật dữ liệu."""
    while True:
        with _GUI_CV:
            while not _GUI_Q:
                _GUI_CV.wait()
            tieu_de, dong, url, cfg, env, t0 = _GUI_Q.pop(0)
        if time.time() - t0 > GUI_TOI_DA_GIAY:          # mạng chậm/mất lâu: tin "vào trước HH:MM" có thể đã quá hạn → bỏ
            log.warning("Bỏ thông báo quá cũ (%.0f phút): %s", (time.time() - t0) / 60, tieu_de)
            continue
        try:
            for kenh, ok, ghi_chu in TB.gui(tieu_de, dong, url, cfg, env):
                if not ok:
                    log.warning("Gửi %s không thành công: %s", kenh, ghi_chu)
        except Exception:
            log.exception("Lỗi khi gửi thông báo")


def gui_sau(tieu_de, dong, sym):
    c = CFG.c
    with _GUI_CV:
        if not any(t.name == "gui-thong-bao" for t in threading.enumerate()):
            threading.Thread(target=_luong_gui, name="gui-thong-bao", daemon=True).start()
        _GUI_Q.append((tieu_de, dong, f"http://127.0.0.1:{c['port']}/?s={urllib.parse.quote(sym)}", dict(c["thong_bao"]), CFG.env(), time.time()))
        _GUI_CV.notify()


def setup_logging():
    h = logging.handlers.RotatingFileHandler(os.path.join(DATA_DIR, "coin_nong.log"), maxBytes=2_000_000, backupCount=2,
                                             encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(h)
    log.setLevel(logging.INFO)
    if sys.stderr is None or "pythonw" in os.path.basename(sys.executable).lower():
        sys.stdout = sys.stderr = open(os.path.join(DATA_DIR, "console.log"), "a", encoding="utf-8", buffering=1)


def client():
    if S["cli"] is None:
        S["cli"] = BinanceFutures(fallback_url="https://www.binance.com")   # fapi bị chặn theo khu vực -> www.binance.com
    return S["cli"]


# ---------------------------------------------------------------- thông báo
_DD = None


def _dd():
    """Danh sách "đã báo" giữ trong bộ nhớ (file chỉ để lưu khi tắt/mở): ghi file lỗi cũng không làm báo lặp lại mỗi lượt.
    Luôn gọi trong NOTIFY_LOCK."""
    global _DD
    if _DD is None:
        _DD = TB.Deduper(os.path.join(DATA_DIR, "da_bao.json"), gio=72)
    return _DD


def ghi_nhan(items, now):
    """Chỉ ghi nhận các khoá (không báo): lượt đầu sau khi mở phần mềm, hoặc loại thông báo đang tắt –
    để bật lại sau không bị dồn báo những coin cũ."""
    with NOTIFY_LOCK:
        dd = _dd()
        dd.ghi([x[0] for x in items if dd.moi(x[0], now)], now)
    return []


def tin_theo_coin():
    tin = {}
    for e in (S["tin_out"] or {}).get("su_kien") or []:
        tin.setdefault(e["sym"], []).append(e)
    return tin


def them_canh_bao(loai, tieu_de, dong, sym, now):
    S["canh_bao"].append({"ts": int(now * 1000), "loai": loai, "tieu_de": tieu_de, "dong": dong, "sym": sym})
    S["canh_bao"] = S["canh_bao"][-60:]


def gui_thong_bao(items, now, loai):
    """items: [(khoá chống trùng, tiêu đề, các dòng, sym)] -> chỉ gửi khoá chưa báo trong 72h."""
    if not items:
        return []
    with NOTIFY_LOCK:
        dd = _dd()
        moi = [x for x in items if dd.moi(x[0], now)]
        for khoa, tieu_de, dong, sym in moi:
            them_canh_bao(loai, tieu_de, dong, sym, now)
            gui_sau(tieu_de, dong, sym)
        dd.ghi([x[0] for x in moi], now)
    return moi


def oi_txt(r):
    """' · OI 4h +x% · 24h +y%' cho thông báo (rỗng nếu Binance chưa có OI)."""
    o = r.get("oi") or {}
    p = [f"{ten} {o[k] * 100:+.0f}%" for k, ten in (("oi4", "OI 4h"), ("oi24", "24h")) if o.get(k) is not None]
    return (" · " + " · ".join(p)) if p else ""


def bao_coin_nong(out, now, gieo=False):
    """Báo coin VỪA vào danh sách Đang nóng. gieo=True (lượt đầu sau khi mở phần mềm): chỉ ghi nhận, không báo."""
    items = []
    for r in out.get("dang_nong") or []:
        f = r.get("dac_trung") or {}
        l = r.get("lich_su") or {}
        base = r["sym"].replace("USDT", "")
        kl = KL.nhan_ngan(dict(r, danh_sach="dang_nong"))
        dong = [f"Kết luận: {kl['nhan']} · funding {(r.get('funding') or 0) * 100:.3f}% · KL 24h {(r.get('vol24') or 0) / 1e6:.0f}M USDT{oi_txt(r)}",
                f"{r.get('so_mau') or 0} lần tương tự: {(l.get('giam_72h') or 0) * 100:.0f}% giá thấp hơn sau 72h, "
                f"{(l.get('tang_them_20') or 0) * 100:.0f}% còn tăng ≥20% – không long"]
        items.append((f"nong|{r['sym']}", f"🔥 {base} tăng nóng {f.get('tang24', 0) * 100:+.0f}%/24h", dong, r["sym"]))
    if gieo or not CFG.c["thong_bao"]["coin_vua_nong"]:
        return ghi_nhan(items, now)
    return gui_thong_bao(items, now, "nong")


def gan_ke_hoach_short(ct):
    """Phiếu lệnh + số liệu kiểm chứng cho tín hiệu short (khi kết luận là SHORT theo tín hiệu, hoặc đang CHỜ)."""
    from coin_nong import tin_hieu_short as THS
    k = ct.get("ket_luan") or {}
    th = k.get("tin_hieu")
    if not th:
        return
    if k.get("muc") in ("short", "cho"):              # CHO: phiếu LỆNH CHỜ BÁN tại mức gãy
        k["ke_hoach_short"] = THS.ke_hoach(th, ct.get("gia"), CFG.c["von_usdt"], min(CFG.c["rui_ro_pct"], 0.5))
    k["thong_ke_short"] = (KL.load_kiem_chung().get("tin_hieu_short") or {}).get("ket_qua")


def bao_tin_hieu_short(out, now):
    """Coin nóng có tín hiệu SHORT (gãy cấu trúc + đủ điều kiện lúc nóng) – báo một lần cho mỗi lần gãy."""
    from coin_nong import tin_hieu_short as THS
    c = CFG.c
    tin = tin_theo_coin()
    items = []
    for lst in ("dang_nong", "da_nong"):
        for r in out.get(lst) or []:
            th = r.get("tin_hieu_short") or {}
            if th.get("trang_thai") not in ("VAO", "CHO"):
                continue
            if c["thong_bao"].get("chi_short_manh") and not th.get("manh"):
                continue                                  # người dùng chỉ muốn tín hiệu ⭐ mạnh
            k = KL.ket_luan(dict(r, danh_sach=lst), None, tin.get(r["sym"]), None, r.get("gia"))
            base = ("⭐ " if th.get("manh") else "") + r["sym"].replace("USDT", "")
            gio = lambda ms, f="%H:%M": datetime.fromtimestamp(ms / 1000, GIO_VN).strftime(f) if ms else "–"
            if th["trang_thai"] == "CHO":
                # vào sớm: đưa LỆNH CHỜ BÁN tại mức gãy ngay khi đủ điều kiện; mức gãy đổi (đỉnh mới) thì báo lại
                kh = THS.ke_hoach(th, None, c["von_usdt"], min(c["rui_ro_pct"], 0.5)) if k["muc"] == "cho" and not k.get("tin") else None
                if not kh:
                    continue
                dong = [f"Đặt LỆNH CHỜ BÁN (Sell Stop) tại {kh['vao']:.6g} · Cắt lỗ: {kh['sl']:.6g} · Chốt lời: {kh['tp1']:.6g} (hoặc {kh['tp2']:.6g})",
                        f"Khối lượng ~{kh['gia_tri_lenh']:,.0f} USDT (chạm cắt lỗ mất {kh['rui_ro_usdt']:.2f} USDT) · giá hiện tại {r.get('gia') or 0:.6g}",
                        "Giá thủng mức này là khớp ngay, không cần đợi nến 1h đóng. Có thông báo mức mới thì hủy lệnh chờ cũ, đặt lại. "
                        "Thử nghiệm, lợi thế nhỏ." + oi_txt(r)]
                items.append((f"shortcho|{r['sym']}|{th.get('muc_gay'):.8g}", f"⏳ ĐẶT LỆNH CHỜ SHORT {base} tại {kh['vao']:.6g}", dong, r["sym"]))
                continue
            if k["muc"] != "short" or k.get("tin"):       # bị luật né / tin hủy hợp đồng chặn, hoặc là lệnh theo tin (báo riêng)
                continue
            kh = THS.ke_hoach(th, r.get("gia"), c["von_usdt"], min(c["rui_ro_pct"], 0.5))
            if not kh:
                continue
            dong = [f"Vào lệnh: SHORT ở giá ~{kh['vao']:.6g} · Cắt lỗ: {kh['sl']:.6g} · Chốt lời: {kh['tp1']:.6g} (hoặc {kh['tp2']:.6g})",
                    f"Đóng lệnh lúc {gio(kh.get('dong_truoc_ms'), '%H:%M %d/%m')} nếu chưa chạm · Khối lượng ~{kh['gia_tri_lenh']:,.0f} USDT "
                    f"(chạm cắt lỗ mất {kh['rui_ro_usdt']:.2f} USDT)",
                    "Thử nghiệm, lợi thế nhỏ (~+0,1R/lệnh). Quá giờ vào thì bỏ, không đuổi theo." + oi_txt(r)]
            tieu = (f"🔻 SHORT NGAY {base} – giá vừa thủng mức gãy" if th.get("vao_som")
                    else f"🔻 SHORT NGAY {base} – vào trước {gio(kh.get('vao_truoc_ms'))}")
            items.append((f"short|{r['sym']}|{th.get('t_gay')}", tieu, dong, r["sym"]))
    if not c["thong_bao"].get("tin_hieu_short", True):
        return ghi_nhan(items, now)
    return gui_thong_bao(items, now, "short")


def bao_giam_sau(out, now):
    """Coin giảm sâu khi CẢ THỊ TRƯỜNG SẬP, trong 2 giờ đầu: gộp thành MỘT thông báo (lúc sập có thể hàng trăm coin)."""
    tin = tin_theo_coin()
    rows = [r for r in out.get("giam_sau") or [] if r.get("trong_cua_so") and r.get("ke_hoach_long")
            and KL.ket_luan(dict(r, danh_sach="giam_sau"), None, tin.get(r["sym"]))["huong"] == "LONG"]
    if not rows:
        return []
    with NOTIFY_LOCK:
        dd = _dd()
        moi = [r for r in rows if dd.moi(f"giam|{r['sym']}|{r['gia_luc_phat_hien']}", now)]
        if not moi:
            return []
        if not CFG.c["thong_bao"].get("coin_giam_sau"):
            dd.ghi([f"giam|{r['sym']}|{r['gia_luc_phat_hien']}" for r in moi], now)
            return []
        moi.sort(key=lambda r: r["giam_luc_phat_hien"])
        top = moi[0]
        tieu = (f"📉 Thị trường sập (BTC {top['btc24_luc_do'] * 100:+.1f}%/24h) – LONG HỒI NGAY {len(moi)} coin (thử nghiệm)")
        dong = [", ".join(f"{r['sym'].replace('USDT', '')} {r['giam_luc_phat_hien'] * 100:.0f}%" for r in moi[:8])
                + (f" … +{len(moi) - 8}" if len(moi) > 8 else ""),
                "Vào lệnh: LONG ngay ở giá hiện tại, trong 2 giờ đầu · Cắt lỗ: thấp hơn giá vào 20% · Chốt lời: cao hơn giá vào 20% · chưa chạm thì đóng lệnh 72 giờ sau khi vào",
                f"Rủi ro: TỔNG tối đa 1% vốn cho CẢ ĐỢT sập (~{top['ke_hoach_long']['rui_ro_pct']:.2f}% mỗi coin, "
                f"{top['ke_hoach_long'].get('so_coin_cung_dot', len(moi))} coin cùng đợt) – đã vào đủ 1% thì không vào thêm. Lợi thế yếu, thử nghiệm."]
        them_canh_bao("giam", tieu, dong, top["sym"], now)
        gui_sau(tieu, dong, top["sym"])
        dd.ghi([f"giam|{r['sym']}|{r['gia_luc_phat_hien']}" for r in moi], now)
    return moi


def bao_tin(ev, now):
    """Mỗi tin hủy niêm yết spot báo 2 lần: khi phát hiện (CHỜ) và khi tới cửa sổ vào lệnh (CÓ THỂ SHORT)."""
    if not CFG.c["thong_bao"]["tin_huy_niem_yet"]:
        return []
    items = []
    for r in ev:
        if r["loai"] != "HUY_SPOT" or r["trang_thai"] not in ("CHỜ", "CÓ THỂ SHORT"):
            continue
        p = r.get("ke_hoach") or {}
        if r["trang_thai"] == "CÓ THỂ SHORT" and not p:     # chưa có giá (vừa mở phần mềm): chờ lượt sau để báo kèm điểm vào
            continue
        base = r["sym"].replace("USDT", "")
        if r["trang_thai"] == "CHỜ":
            tieu = f"📰 Tin hủy niêm yết {base} – CHƯA VÀO, chờ tới {datetime.fromtimestamp(r['vao_tu_ms'] / 1000, GIO_VN):%H:%M} mới short"
        else:
            tieu = f"🔻 SHORT NGAY {base} – tin hủy niêm yết, vào trước {datetime.fromtimestamp(r['vao_den_ms'] / 1000, GIO_VN):%H:%M}"
        dong = [r["tieu_de"], r["huong_dan"]]
        if p:
            dong.append(f"Vào lệnh: SHORT ở giá ~{p['vao']:.6g} · Cắt lỗ: {p['sl']:.6g} (+{p['sl_pct']}%) · đóng lệnh sau {p['giu_gio']} giờ · "
                        f"khối lượng ~{p['gia_tri_lenh']:.0f} USDT (rủi ro 0,5% vốn)")
        dong.append("Mẫu kiểm chứng nhỏ (24 tin) – rủi ro nhỏ, luôn đặt cắt lỗ")
        items.append((f"tin|{r['sym']}|{r['t']}|{r['trang_thai']}", tieu, dong, r["sym"]))
    return gui_thong_bao(items, now, "tin")


def bao_dau_hieu(out, now, gieo=False):
    """Coin có đủ 3/3 dấu hiệu sắp giảm (4h): CẢNH BÁO, không phải lệnh short. Mỗi coin báo tối đa 1 lần / 72h."""
    tk = TH.thong_ke_dau_hieu(3) or {}
    a, b = tk.get("truoc") or {}, tk.get("sau") or {}
    items = []
    for r in out.get("tat_ca") or []:
        d = r.get("dh") or {}
        if d.get("so") != 3:
            continue
        base = r["sym"].replace("USDT", "")
        dong = [f"Tăng 24h {(r.get('r24') or 0) * 100:+.0f}% (top 10%) · volume x{(r.get('vsurge') or 0):.1f} so với TB 7 ngày (top 10%) · "
                f"funding {(r.get('funding') or 0) * 100:.4f}% (thấp nhất 10%){oi_txt(r)}",
                f"Lịch sử: {(a.get('giam4') or 0) * 100:.0f}–{(b.get('giam4') or 0) * 100:.0f}% số lần giá thấp hơn sau 4h "
                f"(bình thường 53%), trung bình {a.get('tb4', 0):+.1f}% đến {b.get('tb4', 0):+.1f}%.",
                "CẢNH BÁO, không phải lệnh short: sau phí + funding chưa có lãi chắc chắn. Đừng long đuổi; đang long thì cân nhắc chốt lời."]
        items.append((f"dh|{r['sym']}", f"⚠️ {base} dấu hiệu SẮP GIẢM (4h tới) – đủ 3/3", dong, r["sym"]))
    if gieo or not CFG.c["thong_bao"].get("dau_hieu_giam", True):
        return ghi_nhan(items, now)
    return gui_thong_bao(items, now, "dh")


def bao_bat_dau(out, now, gieo=False):
    """BÁO SỚM coin vừa bắt đầu chạy mạnh (±10%/4h, nến 1h vừa đóng). Gộp mọi coin mới trong lượt thành 1 thông báo."""
    rows = [r for r in out.get("tat_ca") or [] if (r.get("bd") or {}).get("gio", 9) <= 1]
    khoa = lambda r: f"bd|{r['sym']}|{r['bd']['t']}"
    with NOTIFY_LOCK:
        dd = _dd()
        moi = [r for r in rows if dd.moi(khoa(r), now)]
        if not moi:
            return []
        if gieo or not CFG.c["thong_bao"].get("bat_dau_chay", True):
            dd.ghi([khoa(r) for r in moi], now)
            return []
        tang = sorted([r for r in moi if r["bd"]["huong"] == "tang"], key=lambda r: -r["bd"]["r4"])
        giam = sorted([r for r in moi if r["bd"]["huong"] == "giam"], key=lambda r: r["bd"]["r4"])
        ds = lambda L: ", ".join(f"{r['sym'].replace('USDT', '')} {r['bd']['r4'] * 100:+.0f}%" for r in L[:6]) + (f" … +{len(L) - 6}" if len(L) > 6 else "")
        phan = ([f"🚀 {len(tang)} coin bắt đầu TĂNG"] if tang else []) + ([f"🔻 {len(giam)} coin bắt đầu GIẢM"] if giam else [])
        tieu = "⏱️ Báo sớm: " + " · ".join(phan) + " (4 giờ qua)"
        nhom = (load_bat_dau().get("nhom") or {})
        def ls(h):
            a, b = (nhom.get(h) or {}).get("truoc") or {}, (nhom.get(h) or {}).get("sau") or {}
            return f"{min(a.get('tiep10', 0), b.get('tiep10', 0)) * 100:.0f}–{max(a.get('tiep10', 0), b.get('tiep10', 0)) * 100:.0f}%"
        dong = ([f"Tăng: {ds(tang)}"] if tang else []) + ([f"Giảm: {ds(giam)}"] if giam else []) + [
            f"Lịch sử: chỉ khoảng {ls('tang') if tang else ls('giam')} số lần chạy tiếp thêm 10% trong 24h, số lần quay đầu 10% gần bằng.",
            "CHỈ ĐỂ THEO DÕI – không phải lệnh LONG/SHORT: vào theo hay ngược hướng đều chưa có lãi ổn định sau phí."]
        top = (tang or giam)[0]
        them_canh_bao("bd", tieu, dong, top["sym"], now)
        gui_sau(tieu, dong, top["sym"])
        dd.ghi([khoa(r) for r in moi], now)
    return moi


_BD = None


def load_bat_dau():
    global _BD
    if _BD is None:
        try:
            from coin_nong import bat_dau as BD
            _BD = BD.load_kiem_chung()
        except Exception:
            _BD = {}
    return _BD


# ---------------------------------------------------------------- kết quả thật của tín hiệu
_NK = {"ds": None}
_NK_LOCK = threading.Lock()


def _nk_tep():
    return os.path.join(DATA_DIR, "nhat_ky_tin_hieu.json")


def _nk():
    """Nhật ký tín hiệu (gọi khi đã giữ _NK_LOCK)."""
    if _NK["ds"] is None:
        try:
            with open(_nk_tep(), encoding="utf-8") as f:
                _NK["ds"] = [x for x in json.load(f) if isinstance(x, dict) and "sym" in x]
        except Exception:
            _NK["ds"] = []
    return _NK["ds"]


def _nk_luu():
    tmp = _nk_tep() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(_NK["ds"], f, ensure_ascii=False)
    os.replace(tmp, _nk_tep())


def theo_doi_buoc():
    """Ghi tín hiệu VÀO NGAY mới vào nhật ký, chấm các lệnh đang mở bằng nến 15 phút thật (tối đa 6 lệnh mỗi lượt)."""
    from coin_nong import theo_doi as TD
    now = int(time.time() * 1000)
    rows = du_lieu_san().get("bang_lenh") or []
    with _NK_LOCK:
        nk = _nk()
        doi = TD.ghi(nk, rows, now) > 0
        cho = [dict(x) for x in TD.can_cham(nk, now)]
    cli = client()
    for x in cho:
        try:
            can = int((min(now, x["het"]) - x["t"]) // TD.M15) + 2
            k = cli.klines(x["sym"], "15m", limit=max(2, min(1000, can)), start_time=x["t"])
            r = TD.cham(x, k, now)
        except Exception as e:
            log.warning("Chấm tín hiệu %s lỗi: %s", x["sym"], e)
            r = TD.cham(x, [], now)          # chỉ đánh dấu LOI khi đã quá hạn rất lâu
        with _NK_LOCK:
            for i, y in enumerate(_NK["ds"]):
                if (y["sym"], y["loai"], y["t"]) == (x["sym"], x["loai"], x["t"]):
                    _NK["ds"][i] = dict(r or y, t_kt=now)
                    doi = True
    if doi:
        with _NK_LOCK:
            _nk_luu()


# ---------------------------------------------------------------- luồng nền
def chay_thi_truong():
    from coin_nong.thi_truong import ThiTruong
    S["busy"] = True
    try:
        c = CFG.c
        if S["tt"] is None:
            S["tt"] = ThiTruong(client(), c["von_usdt"], c["rui_ro_pct"])
        tt = S["tt"]
        tt.von, tt.rr = c["von_usdt"], c["rui_ro_pct"]
        tt.san_khac_bat, tt.oi_tat_ca_bat = c["du_lieu"]["san_khac"], c["du_lieu"]["oi_tat_ca"]
        out = tt.update()
        S["msg"], S["loi"] = tt.msg, None
        gieo = S["lan_dau"]
        # Còn gieo (chỉ ghi nhận) khi lượt đầu chưa tải đủ nến (< 90% coin) – tối đa 3 lượt – để coin tải muộn không bị báo nhầm là "mới"
        S["so_luot"] = S.get("so_luot", 0) + 1
        S["lan_dau"] = tt.loaded_hour is None and S["so_luot"] < 3
        for ten, f in (("coin nóng", lambda: bao_coin_nong(out, time.time(), gieo=gieo)),
                       ("giảm sâu", lambda: bao_giam_sau(out, time.time())),
                       ("short", lambda: bao_tin_hieu_short(out, time.time())),
                       ("dấu hiệu", lambda: bao_dau_hieu(out, time.time(), gieo=gieo)),
                       ("báo sớm", lambda: bao_bat_dau(out, time.time(), gieo=gieo)),
                       ("kết quả thật", theo_doi_buoc)):
            try:                                      # một loại thông báo lỗi không chặn các loại khác
                f()
            except Exception:
                log.exception("Lỗi khi báo %s", ten)
    except Exception as e:
        S["loi"] = f"{type(e).__name__}: {e}"
        S["msg"] = "Lỗi tải dữ liệu – sẽ thử lại"
        log.exception("Lượt cập nhật lỗi")
    finally:
        S["busy"] = False


def vong_thi_truong():
    while True:
        try:
            chay_thi_truong()
        except Exception:                                   # không để luồng nền chết vì một lỗi bất ngờ
            log.exception("Luồng thị trường lỗi")
        if S["kick"].wait(max(1, CFG.c["cap_nhat_phut"]) * 60):
            S["kick"].clear()


def chay_tin(now=None):
    from coin_nong.tin_tuc import TinTuc
    if S["tin"] is None:
        S["tin"] = TinTuc()
    T = S["tin"]
    T.lay()
    now = now or time.time()
    tt = S["tt"]
    if tt and tt.onboard:
        perps = set(tt.onboard)
        gia = {s: float(x["lastPrice"]) for s, x in (tt.tick or {}).items() if x.get("lastPrice")}
    else:
        cli = client()
        info = cli.exchange_info()
        perps = {x["symbol"] for x in info["symbols"] if x.get("contractType") == "PERPETUAL"
                 and x.get("quoteAsset") == "USDT" and x.get("status") == "TRADING"}
        gia = {x["symbol"]: float(x["lastPrice"]) for x in cli.ticker_24h() if x.get("lastPrice")}
    c = CFG.c
    ev = T.su_kien(perps, gia, c["von_usdt"], c["rui_ro_pct"], int(now * 1000))
    S["tin_out"] = {"su_kien": ev, "msg": T.msg, "kiem_chung": T.tom_tat(), "time": int(now * 1000)}
    bao_tin(ev, now)


def vong_tin():
    time.sleep(5)
    while True:
        try:
            chay_tin()
        except Exception as e:
            S["tin_out"] = dict(S["tin_out"], msg=f"Lỗi đọc tin Binance: {type(e).__name__}")
            log.exception("Luồng tin lỗi")
        time.sleep(60)


# ---------------------------------------------------------------- dữ liệu cho giao diện
def quyet_dinh_tat_ca(d, tin):
    """Quyết định cuối cho mọi coin: lấy kết luận của danh sách coin đang nằm (giảm sâu ưu tiên), không có thì CHỜ."""
    kl = {}
    for lst in ("sap_nong", "da_nong", "dang_nong", "giam_sau"):            # sau ghi đè trước: giảm sâu ưu tiên nhất
        for r in d.get(lst) or []:
            kl[r["sym"]] = r["kl"]
    out = []
    for r in d.get("tat_ca") or []:
        k = kl.get(r["sym"])
        if k is None and tin.get(r["sym"]):
            k = KL.nhan_ngan({}, tin[r["sym"]])
        q = TH.quyet_dinh(k, r.get("ph"))
        out.append(dict(r, qd={"lenh": q["lenh"], "nhan": q["nhan"]}))
    return out


def du_lieu_san():
    tt = S["tt"]
    o = (tt.out if tt else None) or {"sap_nong": [], "dang_nong": [], "da_nong": [], "tat_ca": [], "chua_co": True}
    keep = ("sap_nong", "dang_nong", "da_nong", "giam_sau", "tat_ca", "btc24", "so_coin", "time", "chua_co", "tong_quan", "sap_niem_yet")
    d = {k: o[k] for k in keep if k in o}
    tin = {}
    for e in (S["tin_out"] or {}).get("su_kien") or []:
        tin.setdefault(e["sym"], []).append(e)
    for lst in ("sap_nong", "dang_nong", "da_nong", "giam_sau"):  # nhãn kết luận gọn cho từng dòng (bản sao, không sửa dữ liệu gốc)
        d[lst] = [dict(r, kl=KL.nhan_ngan(dict(r, danh_sach=lst), tin.get(r["sym"]))) for r in d.get(lst) or []]
    d["tat_ca"] = quyet_dinh_tat_ca(d, tin)
    now_ms = int(time.time() * 1000)
    d["bang_lenh"] = BL.tao(d, tin, CFG.c["von_usdt"], CFG.c["rui_ro_pct"], now_ms)
    d["du_lieu_cu"] = BL.du_lieu_cu(d, now_ms)
    from coin_nong import theo_doi as TD
    with _NK_LOCK:
        d["theo_doi"] = TD.thong_ke([dict(x) for x in _nk()])
    d.update(busy=S["busy"], message=(tt.msg if tt and S["busy"] else S["msg"]), loi=S["loi"], tin=S["tin_out"],
             canh_bao=S["canh_bao"][-20:], phien_ban=PHIEN_BAN, von=CFG.c["von_usdt"], rui_ro_pct=CFG.c["rui_ro_pct"])
    return d


_SCALP = {"x": None}
_SCALP_LOCK = threading.Lock()


def _so(q, k, mac, lo, hi):
    try:
        v = float((q.get(k) or [mac])[0])
    except (TypeError, ValueError):
        return mac
    return mac if v != v else min(hi, max(lo, v))


def du_lieu_scalp(q):
    """Màn hình Scalping: số liệu thời gian thực của 1 coin (mặc định EVAAUSDT)."""
    sym = "".join(ch for ch in (q.get("s") or ["EVAAUSDT"])[0].upper() if ch.isalnum())[:30] or "EVAAUSDT"
    if not sym.endswith("USDT"):
        sym += "USDT"
    with _SCALP_LOCK:
        if _SCALP["x"] is None:
            _SCALP["x"] = SC.Scalper(client())
    cfg = {"phi_taker": _so(q, "ft", 0.05, 0.0, 0.2), "phi_maker": _so(q, "fm", 0.02, -0.02, 0.2),
           "von": CFG.c["von_usdt"], "rui_ro_pct": CFG.c["rui_ro_pct"]}
    try:
        out = _SCALP["x"].phan_tich(sym, cfg)
    except ValueError as e:
        return {"sym": sym, "loi": str(e)}
    except Exception as e:
        return {"sym": sym, "loi": f"Không lấy được dữ liệu Binance ({type(e).__name__}) – đang thử lại"}
    if (q.get("kc") or ["0"])[0] == "1":
        out["kiem_chung"] = SC.load_kiem_chung()
    return out


def du_lieu_kiem_chung():
    from coin_nong import phan_tich as PT
    from coin_nong import du_bao as DB
    from coin_nong import tin_tuc as TN
    from coin_nong import luc_mua_ban as LMB
    st = PT.load_stats()
    M = DB.load_model()
    return {"coin_nong": {k: st.get(k) for k in ("so_su_kien", "so_coin", "giai_doan", "dinh_nghia", "chi_phi", "chien_luoc")},
            "sap_nong": {"goc": M.get("goc"), "bins": [{"phan_vi": b["phan_vi"], **b["ngoai_mau"]} for b in M["bins"]]},
            "tin": TN.load_kiem_chung(), "oi": LMB.load_kiem_chung(), "ket_luan": KL.load_kiem_chung(),
            "giam_sau": GS.load_kiem_chung(), "tong_hop": TH.load_kiem_chung(), "dau_hieu": TH.load_dau_hieu(), "bat_dau": load_bat_dau()}


def cai_dat():
    return {"cau_hinh": CFG.c, "bi_mat": CFG.trang_thai_bi_mat(), "khoi_dong": cua_so.khoi_dong_cung_windows(),
            "la_windows": cua_so.IS_WIN, "phien_ban": PHIEN_BAN, "thu_muc": BASE_DIR}


# ---------------------------------------------------------------- máy chủ nội bộ
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False, default=str))

    def _host_ok(self):
        """Chỉ phục vụ đúng địa chỉ nội bộ (chặn DNS rebinding: tên miền lạ trỏ về 127.0.0.1)."""
        port = self.server.server_address[1]
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def _origin_ok(self):
        """POST: không có Origin (tiến trình trên máy, ví dụ bộ cài) hoặc đúng trang của phần mềm và gửi JSON.
        Từ chối Origin 'null' (iframe sandbox / trang data:) và mọi trang web khác."""
        o = self.headers.get("Origin")
        if o is None:
            return True
        port = self.server.server_address[1]
        return o in (f"http://127.0.0.1:{port}", f"http://localhost:{port}") and \
            (self.headers.get("Content-Type") or "").startswith("application/json")

    def _q(self):
        return urllib.parse.parse_qs(self.path.split("?", 1)[1] if "?" in self.path else "")

    def do_GET(self):
        if not self._host_ok():
            return self._send(403, '{"error":"forbidden"}')
        p = self.path.split("?", 1)[0]
        q = self._q()
        if p in ("/", "/index.html"):
            from giao_dien.san import PAGE
            return self._send(200, PAGE, "text/html; charset=utf-8")
        if p == "/static/lwc.js":
            with open(os.path.join(BASE_DIR, "giao_dien", "lwc.js"), "rb") as f:
                return self._send(200, f.read(), "application/javascript; charset=utf-8")
        if p in ("/static/icon.png", "/favicon.ico"):
            with open(os.path.join(BASE_DIR, "icon.png"), "rb") as f:
                return self._send(200, f.read(), "image/png")
        if p == "/api/status":
            return self._json({"app": "coin_nong", "busy": S["busy"], "phien_ban": PHIEN_BAN})
        if p in ("/api/san", "/api/kiem_chung"):
            try:
                return self._json(du_lieu_san() if p == "/api/san" else du_lieu_kiem_chung())
            except Exception as e:
                log.exception("Lỗi tạo dữ liệu %s", p)
                return self._json({"error": f"{type(e).__name__}", "loi": "Lỗi tạo dữ liệu – đang thử lại"}, 500)
        if p == "/api/cai_dat":
            return self._json(cai_dat())
        if p == "/api/scalp":
            return self._json(du_lieu_scalp(q))
        if p in ("/api/san/coin", "/api/nen", "/api/oi"):
            sym = "".join(ch for ch in (q.get("s") or [""])[0].upper() if ch.isalnum())[:30]
            tt = S["tt"]
            if not tt or not sym:
                return self._json({"error": "Đang tải dữ liệu lần đầu (khoảng 2–3 phút)…"})
            try:
                tf, lim = (q.get("tf") or ["1h"])[0], (q.get("limit") or ["500"])[0]
                if p == "/api/nen":
                    return self._json(tt.nen(sym, tf, lim))
                if p == "/api/oi":
                    return self._json(tt.lmb.bieu_do(sym, tf, lim))
                ct = tt.chi_tiet(sym)
                tin = [e for e in (S["tin_out"] or {}).get("su_kien") or [] if e.get("sym") == sym]
                ct["ket_luan"] = KL.ket_luan(ct.get("info"), ct.get("luc_mua_ban"), tin, ct.get("ema20_1h"), ct.get("gia"))
                ct["quyet_dinh"] = TH.quyet_dinh(ct["ket_luan"], (ct.get("tong_hop") or {}).get("phieu"))
                gan_ke_hoach_short(ct)
                return self._json(ct)
            except Exception as e:
                return self._json({"error": f"{type(e).__name__}: {e}"})
        self._send(404, '{"error":"not found"}')

    def _khoa_ok(self):
        """Đúng khoá phiên (cửa sổ phần mềm nhận khoá qua #k=…). Trang mở từ chỗ khác chỉ xem được, không đổi được gì."""
        return bool(KHOA) and hmac.compare_digest(self.headers.get("X-Khoa") or "", KHOA)

    def do_POST(self):
        p = self.path.split("?", 1)[0]
        if not (self._host_ok() and self._origin_ok()):
            return self._send(403, '{"error":"forbidden"}')                 # chặn trang web lạ gọi vào máy chủ nội bộ
        if p != "/api/lam_moi" and not self._khoa_ok():
            return self._json({"ok": False, "error": "khoa", "thong_bao": "Hãy mở phần mềm từ biểu tượng Coin Nóng để đổi cài đặt."}, 403)
        try:
            n = max(0, min(int(self.headers.get("Content-Length") or 0), 65536))
        except ValueError:
            n = 0
        try:
            body = json.loads(self.rfile.read(n) or b"{}") if n else {}
        except ValueError:
            body = {}
        if not isinstance(body, dict):
            body = {}
        if p == "/api/cai_dat":
            if not isinstance(body.get("bi_mat") or {}, dict) or not isinstance(body.get("cau_hinh") or {}, dict):
                return self._json(dict(cai_dat(), ok=False, thong_bao="Dữ liệu cài đặt không hợp lệ."))
            old_port = CFG.c["port"]
            try:
                CFG.luu_bi_mat(body.get("bi_mat") or {})
            except ValueError as e:
                return self._json(dict(cai_dat(), ok=False, thong_bao=str(e)))
            CFG.luu(body.get("cau_hinh") or {})
            S["kick"].set()
            return self._json(dict(cai_dat(), ok=True, thong_bao="Đã lưu." + (
                " Cổng mới có hiệu lực sau khi mở lại phần mềm." if CFG.c["port"] != old_port else "")))
        if p == "/api/khoi_dong":
            ok, m = cua_so.dat_khoi_dong(bool(body.get("bat")), os.path.join(BASE_DIR, "app.py"),
                                         os.path.join(os.path.dirname(BASE_DIR), "CoinNong.ico"))
            return self._json({"ok": ok, "thong_bao": m, "khoi_dong": cua_so.khoi_dong_cung_windows()})
        if p == "/api/thu_thong_bao":
            kq = TB.gui("🔔 Coin Nóng – thử thông báo", ["Nếu bạn thấy tin này, thông báo đã hoạt động."],
                        f"http://127.0.0.1:{CFG.c['port']}/", dict(CFG.c["thong_bao"], google_calendar=False), CFG.env())
            with NOTIFY_LOCK:
                them_canh_bao("thu", "🔔 Thử thông báo", ["Đã gửi tới các kênh đang bật"], "", time.time())
            return self._json({"ok": True, "ket_qua": [{"kenh": a, "ok": b, "ghi_chu": c} for a, b, c in kq]})
        if p == "/api/lam_moi":
            S["kick"].set()
            return self._json({"ok": True})
        if p == "/api/thoat":
            self._json({"ok": True})
            threading.Thread(target=lambda: (time.sleep(0.5), os._exit(0)), daemon=True).start()
            return
        self._send(404, '{"error":"not found"}')


class Server(ThreadingHTTPServer):
    allow_reuse_address = not sys.platform.startswith("win")
    daemon_threads = True

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def dang_chay(url):
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url + "api/status", timeout=1.5) as r:
            return json.loads(r.read() or b"{}").get("app") == "coin_nong"
    except Exception:
        return False


KHOA = None          # khoá truy cập: mọi lệnh POST (lưu cài đặt, thoát…) phải gửi đúng khoá này


def _tep_khoa():
    return os.path.join(DATA_DIR, "khoa_phien")


def tao_khoa():
    """Khoá ngẫu nhiên mỗi lần chạy; lưu vào thư mục dữ liệu để lần mở cửa sổ sau (khi đã chạy nền) đọc lại."""
    global KHOA
    KHOA = secrets.token_hex(16)
    try:
        with open(_tep_khoa(), "w", encoding="utf-8") as f:
            f.write(KHOA)
        os.chmod(_tep_khoa(), 0o600)
    except OSError as e:
        log.warning("Không lưu được khoá phiên: %s", e)


def doc_khoa():
    try:
        with open(_tep_khoa(), encoding="utf-8") as f:
            k = f.read().strip()
        return k if k and all(ch in "0123456789abcdef" for ch in k) else ""
    except OSError:
        return ""


def mo_giao_dien(url, khoa=None):
    k = khoa if khoa is not None else KHOA
    cua_so.mo_cua_so(url + (f"#k={k}" if k else ""), os.path.join(DATA_DIR, "cua_so"))


def main():
    nen = "--nen" in sys.argv
    port = CFG.c["port"]
    url = f"http://127.0.0.1:{port}/"
    if dang_chay(url):                       # đang chạy nền: chỉ mở lại cửa sổ
        if not nen:
            mo_giao_dien(url, doc_khoa())
        return
    try:
        httpd = Server(("127.0.0.1", port), Handler)
    except OSError:
        print(f"Cổng {port} đang bị chương trình khác dùng – đổi 'port' trong cau_hinh.json.")
        return
    setup_logging()
    tao_khoa()
    log.info("Coin Nóng %s khởi động tại %s", PHIEN_BAN, url)
    threading.Thread(target=vong_thi_truong, daemon=True, name="thi-truong").start()
    threading.Thread(target=vong_tin, daemon=True, name="tin").start()
    if not nen:
        threading.Timer(0.6, lambda: mo_giao_dien(url)).start()
    print(f"Coin Nóng đang chạy tại {url}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
