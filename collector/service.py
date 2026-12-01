# -*- coding: utf-8 -*-
"""
Dịch vụ thu thập chạy nền – dùng chung cho lệnh `python collect.py loop` và cho app (app.py tự chạy khi mở phần mềm).

  quét nhanh mỗi chu_ky.nhanh_phut, chi tiết mỗi chu_ky.chi_tiet_phut, bối cảnh mỗi chu_ky.boi_canh_phut,
  luồng thanh lý chạy nền liên tục, dọn dữ liệu cũ mỗi 6 giờ.
extra_fn(): hàm trả thêm danh sách coin cần quét chi tiết (vd các coin đang có kết luận trên trang chính của app).
Mọi lỗi chỉ ghi log + trạng thái; lượt sau chạy lại bình thường. IP bị cấm (HTTP 418): nghỉ tới hết hạn, không gửi request.
"""
import logging
import os
import threading
import time

from . import snapshot as SN
from .db import DB
from .fetch import Collector
from .liq import LiqListener

log = logging.getLogger("collector")


class Service(threading.Thread):
    def __init__(self, cfg, base_dir, extra_fn=None, client=None):
        super().__init__(daemon=True, name="thu-thap-du-lieu")
        self.cfg = cfg
        self.dir = base_dir
        self.db = DB(os.path.join(base_dir, cfg["db"]))
        self.col = Collector(cfg, self.db, client=client)
        self.extra_fn = extra_fn
        self.liq = LiqListener(cfg["ws_thanh_ly"], self.db)
        self.stop_flag = threading.Event()
        self.kick = threading.Event()
        self.busy = None
        self.msg = "Đang khởi động…"
        self.last = {}
        self.detail_syms = []
        self.next = {"nhanh": 0.0, "chi_tiet": 0.0, "boi_canh": 0.0, "don_dep": time.time() + 600}

    # ---------------------------------------------------------------- trạng thái cho giao diện
    def status(self):
        return {"busy": self.busy, "message": self.msg, "thanh_ly_ket_noi": self.liq.connected,
                "thanh_ly_so_tin": self.liq.count, "lan_cuoi": dict(self.last), "chi_tiet": list(self.detail_syms),
                "cam_ip_con_giay": max(0, round(self.col.cli.banned_until - time.time()))}

    def snapshot(self, sym, candles=False):
        """Snapshot một coin dựng trực tiếp từ DB (an toàn khi gọi từ luồng khác)."""
        return SN.build(self.db, self.cfg, sym.upper(), with_candles=candles, ctx=SN.market_context(self.db, self.cfg))

    def market(self):
        return SN.market_context(self.db, self.cfg)

    def request_detail(self):
        """Yêu cầu quét chi tiết sớm (vd sau khi có kết luận mới)."""
        self.next["chi_tiet"] = 0.0
        self.kick.set()

    # ---------------------------------------------------------------- vòng chạy
    def _symbols(self):
        syms = self.col.pick()
        if self.extra_fn:
            try:
                ok = self.col.trading()
                for s in self.extra_fn() or []:
                    s = str(s).upper()
                    if s in ok and s not in syms:
                        syms.append(s)
            except Exception:
                log.exception("Không lấy được danh sách coin bổ sung")
        return syms

    def step(self):
        cc = self.cfg["chu_ky"]
        now = time.time()
        if self.col.cli.banned_until > now:
            self.msg = f"IP đang bị Binance cấm tạm thời – nghỉ {self.col.cli.banned_until - now:.0f} giây"
            log.error(self.msg)
            return min(self.col.cli.banned_until - now + 1, 600)
        if now >= self.next["boi_canh"]:
            self.next["boi_canh"] = now + cc["boi_canh_phut"] * 60
            self.busy = "boi_canh"
            self.col.context()
            self.last["boi_canh"] = int(time.time() * 1000)
        if now >= self.next["nhanh"]:
            self.next["nhanh"] = now + cc["nhanh_phut"] * 60
            self.busy = "nhanh"
            self.msg = "Đang quét nhanh tất cả cặp…"
            r = self.col.quick()
            self.last["nhanh"] = int(time.time() * 1000)
            os.makedirs(os.path.join(self.dir, "snapshots"), exist_ok=True)
            SN._dump(SN.overview(self.db, self.cfg), os.path.join(self.dir, "snapshots", "_tong_quan.json"))
            self.msg = f"Quét nhanh xong {time.strftime('%H:%M:%S')}: {r['coin']} cặp" + (f", {len(r['loi'])} lỗi" if r["loi"] else "")
        if time.time() >= self.next["chi_tiet"]:
            self.next["chi_tiet"] = time.time() + cc["chi_tiet_phut"] * 60
            self.busy = "chi_tiet"
            syms = self._symbols()
            self.detail_syms = syms
            self.msg = f"Đang lấy dữ liệu chi tiết {len(syms)} coin…"
            log.info("Quét chi tiết %d coin: %s", len(syms), ", ".join(syms))
            r = self.col.detail(syms)
            SN.write(self.cfg, self.dir, self.db, syms)
            self.last["chi_tiet"] = int(time.time() * 1000)
            self.msg = (f"Dữ liệu cập nhật {time.strftime('%H:%M:%S')}: {len(syms)} coin chi tiết, "
                        f"thanh lý {'đang nhận' if self.liq.connected else 'mất kết nối'}" + (f", {len(r['loi'])} lỗi" if r["loi"] else ""))
        if time.time() >= self.next["don_dep"]:
            self.next["don_dep"] = time.time() + 6 * 3600
            n = self.db.prune(self.cfg["luu_tru"]["giu_ngay"])
            if n:
                log.info("Dọn dữ liệu cũ: xoá %d dòng", n)
        self.busy = None
        return max(5.0, min(self.next.values()) - time.time())

    def run(self):
        self.liq.start()
        log.info("Dịch vụ thu thập: nhanh %d′, chi tiết %d′, bối cảnh %d′", self.cfg["chu_ky"]["nhanh_phut"],
                 self.cfg["chu_ky"]["chi_tiet_phut"], self.cfg["chu_ky"]["boi_canh_phut"])
        while not self.stop_flag.is_set():
            try:
                wait = self.step()
            except Exception as e:
                self.busy = None
                self.msg = f"Lỗi: {type(e).__name__}: {str(e)[:150]} – thử lại sau 60 giây"
                log.exception("Lượt thu thập lỗi")
                wait = 60
            self.kick.wait(wait)
            self.kick.clear()
        self.liq.stop()

    def stop(self):
        self.stop_flag.set()
        self.kick.set()
