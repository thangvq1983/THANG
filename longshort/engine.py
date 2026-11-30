# -*- coding: utf-8 -*-
"""
Engine chạy trực tiếp: mỗi lượt quét
  1. lấy danh sách coin (đủ thanh khoản, niêm yết >= 30 ngày) + dữ liệu thị trường chung;
  2. chấm 5 module + bộ quyết định cho từng coin (bối cảnh BTC tính một lần);
  3. quản lý THIẾT LẬP: hết hạn sau 6 nến H1, bị phủ quyết, hoặc có NẾN KÍCH HOẠT -> phát TÍN HIỆU
     (xếp hạng A/B/C + hiệu chuẩn bằng kho tín hiệu quá khứ + phản biện có thêm sổ lệnh);
  4. CHẠY THỬ TRÊN GIẤY: tự theo dõi mỗi tín hiệu tới stop / mục tiêu / 72 giờ, ghi R sau phí;
  5. TỰ GIÁM SÁT: so 30 tín hiệu gần nhất của từng nhóm với cận dưới backtest; tụt dưới -> nhóm chỉ theo dõi + cảnh báo;
  6. ghi kết quả JSON cho bảng điều khiển, gửi cảnh báo (Telegram / thông báo máy tính) khi có tín hiệu.
Phần mềm KHÔNG đặt lệnh.
"""
import json
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor

import yaml

from longshort import calibrate, decision as Dz
from longshort.data import Live
from longshort.modules import btc_context
from longshort.store import Store

log = logging.getLogger("scanner")
HERE = os.path.dirname(os.path.abspath(__file__))
H = 3_600_000


def load_cfg(path=None):
    p = path or os.path.join(HERE, "config.yaml")
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def out_dir(cfg):
    d = cfg["dau_ra"]["thu_muc"]
    d = d if os.path.isabs(d) else os.path.join(os.path.dirname(HERE), d)
    os.makedirs(d, exist_ok=True)
    return d


def liq_series(listener, sym, hours=25):
    """Chuỗi thanh lý theo giờ (USDT) từ luồng forceOrder – chỉ khi luồng đã chạy đủ lâu."""
    if listener is None or not getattr(listener, "connected", False):
        return None
    now = int(time.time() * 1000)
    if now - listener.started_ms < hours * H:
        return None
    lo, sh = [0.0] * hours, [0.0] * hours
    with listener.lock:
        for ts, side, usd in listener.data.get(sym, ()):
            i = hours - 1 - int((now - ts) // H)
            if 0 <= i < hours:
                (lo if side == "SELL" else sh)[i] += usd
    return {"long": lo, "short": sh}


def paper_check(live, sig, cfg, now):
    """Kết quả chạy thử trên giấy của một tín hiệu: (kết quả, R sau phí) hoặc None nếu lệnh còn mở."""
    R = cfg["rui_ro"]
    d = json.loads(sig["data"] or "{}")
    pl = d.get("plan") or {}
    k15 = live.kc.get((sig["symbol"], "15m", False)) or []
    if not k15 or k15[-1]["t"] < now - 2 * H:          # coin không còn trong lượt quét: tải riêng nến 15m
        try:
            k15 = live.klines(sig["symbol"], "15m", 700)
        except Exception:
            return None
    fut = [k for k in k15 if sig["ts"] <= k["t"] < sig["ts"] + 72 * H]
    if not fut:
        return None
    sg = 1 if sig["direction"] > 0 else -1
    e, stop, tgt = fut[0]["o"], sig["stop"], sig["target"]
    if (stop - e) * sg >= 0 or (tgt - e) * sg <= 0:   # giá mở cửa đã vượt stop / mục tiêu: lệnh không vào được
        return "bo_qua", None
    risk = abs(e - stop) or 1e-12
    res = None
    for k in fut:
        if (sg > 0 and k["l"] <= stop) or (sg < 0 and k["h"] >= stop):
            res, xp = "stop", stop
            break
        if (sg > 0 and k["h"] >= tgt) or (sg < 0 and k["l"] <= tgt):
            res, xp = "muc_tieu", tgt
            break
    if res is None:
        if now - sig["ts"] < 72 * H or fut[-1]["t"] < sig["ts"] + 71 * H:
            return None                                    # chưa đủ 72 giờ (hoặc chưa có đủ nến tới mốc 72 giờ)
        res, xp = "het_gio", fut[-1]["c"]
    cost = (pl.get("chi_phi_pct") or 2 * (R["phi_moi_chieu_pct"] + R["truot_gia_pct"])) / 100 * e / risk
    return res, sg * (xp - e) / risk - cost


def self_monitor(store, calib, n=30):
    """Nhóm nào có kỳ vọng 30 tín hiệu thật gần nhất thấp hơn cận dưới backtest -> chỉ theo dõi."""
    groups = {}
    for r in store.paper_by_group():
        groups.setdefault(calibrate.key(r["direction"], r["grade_raw"], r["regime"], r["kind"]), []).append(r["paper_r"])
    flagged = {}
    for k, rs in groups.items():
        if len(rs) < n:
            continue
        bt = (calib.t.get("nhom") or {}).get(k)
        m = sum(rs[-n:]) / n
        if bt and bt.get("lo") is not None and m < bt["lo"]:
            flagged[k] = {"thuc_te": m, "can_duoi_backtest": bt["lo"]}
    return flagged


def compact(res):
    """Thu gọn kết quả phân tích để lưu JSON / hiển thị (bỏ nến)."""
    keep = {k: res[k] for k in ("sym", "t", "gia", "tong", "huong", "ket_luan", "phu_quyet", "nong", "che_do",
                                "che_do_ct", "da_khung", "dong_thuan", "bon_cung_dau", "dung_che_do", "phan_bien",
                                "ke_hoach", "kieu", "trong_so", "ticker")}
    keep["modules"] = {m: {"diem": v["diem"], "ly_do": v["ly_do"], "chi_tiet": v["chi_tiet"], "du": v["du_lieu_du"]}
                       for m, v in res["modules"].items()}
    keep["cum_thanh_ly"] = sorted(res.get("cum_thanh_ly") or [], key=lambda x: -x[1])[:12]
    return keep


class Engine:
    def __init__(self, q6cfg, db_path, cfg=None, listener=None, notify=None):
        self.cfg = cfg or load_cfg()
        self.live = Live(self.cfg, q6cfg)
        self.db_path = db_path
        self.listener = listener
        self.notify = notify
        self.last = None
        self.light = {}

    def scan(self, progress=None):
        cfg = self.cfg
        t0 = time.time()
        store = Store(self.db_path)
        try:
            return self._scan(store, progress, t0)
        finally:
            store.conn.close()

    def _scan(self, store, progress, t0):
        cfg = self.cfg
        calib = calibrate.Calib.load()
        live = self.live
        syms, tick = live.universe()
        prem, fint = live.market()
        if progress:
            progress(f"Đang lấy dữ liệu {len(syms)} coin…")
        live.spot_symbols()                                   # khởi tạo trước khi chạy song song
        btc = live.snapshot("BTCUSDT", tick, prem, fint)
        now = int(time.time() * 1000)
        bmod = btc_context.score(btc, cfg, now)
        jctx = store.journal_ctx(now, cfg["rui_ro"]["rui_ro_pct"])
        snaps, errors = {"BTCUSDT": btc}, []
        done = [0]

        def get(sym):
            try:
                sn = btc if sym == "BTCUSDT" else live.snapshot(sym, tick, prem, fint)
                sn["liq"] = liq_series(self.listener, sym)
                return sym, sn, None
            except Exception as e:
                return sym, None, f"{sym}: {e}"
            finally:
                done[0] += 1
                if progress and done[0] % 10 == 0:
                    progress(f"Đang lấy dữ liệu {done[0]}/{len(syms)} coin…")
        with ThreadPoolExecutor(max_workers=4) as ex:
            for sym, sn, err in ex.map(get, syms):
                if sn:
                    snaps[sym] = sn
                elif err:
                    errors.append(err)
        # dữ liệu gọn cho biểu đồ trang chi tiết
        self.light = {s: {"k4h": sn["k4h"][-150:], "k1h": sn["k1h"][-96:], "s1h": (sn.get("s1h") or [])[-96:],
                          "oi": sn.get("oi") or [], "funding": sn.get("funding") or []} for s, sn in snaps.items()}
        if progress:
            progress("Đang chấm điểm…")
        results = {}
        for sym, sn in snaps.items():
            try:
                results[sym] = Dz.analyze(sn, btc, cfg, now, jctx, btc_mod=bmod)
            except Exception as e:
                errors.append(f"{sym}: {e}")
                log.exception("Lỗi chấm điểm %s", sym)
        # ---- thiết lập đang chờ: hết hạn / phủ quyết / kích hoạt
        new_signals = []
        active = {s["symbol"]: s for s in store.active_setups()}
        for sym, st in active.items():
            if now > st["expires_at"]:
                store.set_status(st["id"], "HẾT HẠN")
                continue
            sn = snaps.get(sym)
            if not sn:
                continue
            data = json.loads(st["data"])
            r2 = Dz.analyze(sn, btc, cfg, now, jctx, btc_mod=bmod, force_dir=st["direction"])
            hard = [v for v in r2["phu_quyet"] if not v.startswith("chưa đồng thuận")]
            if hard and any(x.startswith(("BTC", "ngược", "ba khung", "biến động", "thanh khoản", "đã ", "còn dưới"))
                            for x in hard):
                store.set_status(st["id"], "BỊ PHỦ QUYẾT")
                continue
            fired = not hard and Dz.trigger(st["direction"], sn, data)
            data["nen_da_xet"] = sn["k1h"][-1]["t"]           # mỗi nến H1 chỉ xét kích hoạt một lần
            store.set_data(st["id"], data)
            if fired:
                sn["depth"] = live.depth(sym)
                r2["phan_bien"] = Dz.counter_args(st["direction"], sn, btc, r2["modules"], r2["cum_thanh_ly"],
                                                  r2["ke_hoach"], cfg)
                g, miss, stats, raw = Dz.grade(r2, True, calib, cfg)
                sid = store.add_signal(st["id"], r2, g, raw, r2["ke_hoach"])
                store.set_status(st["id"], "ĐÃ KÍCH HOẠT")
                sig = {"id": sid, "res": compact(r2), "hang": g, "hang_tho": raw, "thieu": miss, "thong_ke": stats,
                       "rong": calib.broad(st["direction"], raw)}
                new_signals.append(sig)
        active = {s["symbol"] for s in store.active_setups()}
        cool = cfg["quyet_dinh"]["het_han_nen_h1"] * H        # vừa có tín hiệu cùng hướng thì không tạo lại thiết lập ngay
        for sym, r in results.items():
            if r["huong"] and r["ket_luan"] != "ĐỨNG NGOÀI" and sym not in active \
                    and not store.recent_signal(sym, r["huong"], now - cool):
                store.add_setup(Dz.new_setup(r, snaps[sym], cfg))
        # ---- chạy thử trên giấy + tự giám sát
        for sig in store.open_paper():
            pr = paper_check(live, sig, cfg, now)
            if pr:
                store.set_paper(sig["id"], pr[0], pr[1])
        flagged = self_monitor(store, calib)
        for s in new_signals:
            k = calibrate.key(s["res"]["huong"], s["hang_tho"], s["res"]["che_do"], s["res"]["kieu"])
            if k in flagged:
                s["chi_theo_doi"] = flagged[k]
                s["hang"] = "C"
        # ---- ghi kết quả
        rows = sorted((compact(r) for r in results.values()), key=lambda x: -abs(x["tong"]))
        setups = [dict(s, data=None) for s in store.conn.execute(
            "SELECT * FROM setups ORDER BY ts DESC LIMIT 100").fetchall()]
        out = {"time": now, "rows": rows, "setups": setups, "signals": store.signals(100), "moi": new_signals,
               "btc": compact(results["BTCUSDT"]) if "BTCUSDT" in results else None,
               "trang_thai": {"so_coin": len(syms), "phan_tich": len(results), "loi": errors[:20], "giay": time.time() - t0,
                              "request": live.fut.so_request, "nguon": live.fut.base,
                              "tre": {s: sn["tre"] for s, sn in snaps.items() if sn.get("tre")},
                              "thanh_ly": bool(self.listener and getattr(self.listener, "connected", False)),
                              "nhom_chi_theo_doi": flagged, "hieu_chuan": calib.meta()},
               "cfg": {"nguong_long": cfg["quyet_dinh"]["nguong_long"], "nguong_short": cfg["quyet_dinh"]["nguong_short"],
                       "von": cfg["rui_ro"]["von_usdt"], "rui_ro_pct": cfg["rui_ro"]["rui_ro_pct"]}}
        d = out_dir(cfg)
        tmp = os.path.join(d, "moi_nhat.json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, default=str)
        os.replace(tmp, os.path.join(d, "moi_nhat.json"))
        to_notify = [x for x in new_signals if x["hang"] in (cfg["dau_ra"].get("bao_hang") or ["A", "B"])]
        if to_notify and self.notify:
            try:
                self.notify(to_notify, cfg)
            except Exception:
                log.exception("Không gửi được cảnh báo tín hiệu Long/Short")
        self.last = out
        return out


def message(sig):
    """Nội dung cảnh báo (Telegram / thông báo) theo tài liệu: coin, hướng, tổng điểm, điểm từng module,
    vùng vào, stop, mục tiêu, R:R sau phí, khối lượng + đòn bẩy, ba lý do chính, điều kiện mất hiệu lực."""
    r = sig["res"]
    p = r["ke_hoach"] or {}
    name = {"btc": "BTC", "wyckoff": "Wyckoff", "phai_sinh": "Phái sinh", "order_flow": "Order flow", "coin_nong": "Nóng"}
    adv = {"A": "vào lệnh với rủi ro đầy đủ", "B": "vào NỬA khối lượng hoặc chờ thêm xác nhận",
           "C": "chỉ theo dõi – không vào lệnh"}[sig.get("hang", "C")]
    lines = [f"{'🟢 LONG' if r['huong'] > 0 else '🔴 SHORT'} {r['sym']} · hạng {sig['hang']} ({adv}) · tổng điểm {r['tong']:+.0f}",
             "Điểm: " + " · ".join(f"{name[m]} {v['diem']:+d}" for m, v in r["modules"].items()),
             f"Vào {p.get('vao', 0):.6g} · Stop {p.get('stop', 0):.6g} · Mục tiêu {p.get('muc_tieu', 0):.6g} · "
             f"R:R sau phí {p.get('rr', 0):.2f}",
             f"Khối lượng {p.get('kl_coin', 0):.6g} (~{p.get('kl_usdt', 0):,.0f} USDT) · đòn bẩy {p.get('don_bay')}x"]
    reasons = []
    for m in ("wyckoff", "phai_sinh", "order_flow", "coin_nong", "btc"):
        v = r["modules"][m]
        if v["diem"] and (v["diem"] > 0) == (r["huong"] > 0):
            reasons.append(v["ly_do"][0])
    lines.append("Lý do: " + " | ".join(reasons[:3]))
    lines.append(f"Mất hiệu lực nếu giá {'xuống dưới' if r['huong'] > 0 else 'lên trên'} {p.get('diem_sai', 0):.6g}")
    st = sig.get("thong_ke")
    lines.append(f"Quá khứ cùng loại: {st['n']} tín hiệu, thắng {st['thang']:.0f}%, TB {st['R_tb']:+.2f}R" if st and st.get("n")
                 else "Quá khứ cùng loại: chưa đủ dữ liệu")
    lines.append("Tham khảo – không phải khuyến nghị đầu tư. Phần mềm không đặt lệnh.")
    return lines
