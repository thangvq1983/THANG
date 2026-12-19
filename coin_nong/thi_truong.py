# -*- coding: utf-8 -*-
"""
Theo dõi toàn thị trường USDT-M cho màn hình giao dịch: giữ 760 nến 1h ĐÃ ĐÓNG của mọi cặp (lần đầu ~2 phút,
sau đó mỗi giờ chỉ tải vài nến mới), giá + funding mỗi phút, và chia coin thành 3 danh sách:

  SẮP NÓNG   – coin chưa tăng ≥30%/24h, xếp theo điểm "sắp biến động mạnh" (coin_nong/du_bao.py)
  ĐANG NÓNG  – tăng ≥30% so với 24h trước (nến 1h đã đóng) và giá còn gần đỉnh 24h
  ĐÃ NÓNG    – có lần tăng nóng trong 72h qua nhưng giá đã rời đỉnh (đang yếu đi)

Mọi con số là thống kê lịch sử (coin_nong/thong_ke.json, coin_nong/mo_hinh_sap_nong.json), không phải lệnh.
"""
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from coin_nong import bat_dau as BD
from coin_nong import du_bao as DB
from coin_nong import giam_sau as GS
from coin_nong import luc_mua_ban as LMB
from coin_nong import phan_tich as PT
from coin_nong import san_khac as SK
from coin_nong import tin_hieu_short as THS
from coin_nong import tong_hop as TH

H = 3_600_000
LUONG = 6                      # số luồng tải nến song song
GIU = 760                      # số nến 1h giữ mỗi coin (cần 721 cho điểm sắp nóng)
LOAI = {"XAUUSDT", "XAGUSDT", "PAXGUSDT", "XAUTUSDT", "USDCUSDT", "FDUSDUSDT", "BTCDOMUSDT"}


def parse(raw, now_ms):
    return [{"t": int(x[0]), "o": float(x[1]), "h": float(x[2]), "l": float(x[3]), "c": float(x[4]),
             "qv": float(x[7]), "tb": float(x[10])} for x in raw if int(x[6]) < now_ms]


def ema(v, n):
    k, e, out = 2 / (n + 1), None, []
    for x in v:
        e = x if e is None else e + k * (x - e)
        out.append(e)
    return out


def atr1h(k, n=14):
    tr = [k[0]["h"] - k[0]["l"]] + [max(b["h"] - b["l"], abs(b["h"] - a["c"]), abs(b["l"] - a["c"])) for a, b in zip(k, k[1:])]
    return ema(tr, 2 * n - 1)[-1]


def su_kien_gan(k, gio=72, onboard=None):
    """
    Lần tăng nóng gần nhất (chỉ số nến 1h) nếu nó nằm trong `gio` giờ qua, hoặc None – ĐÚNG định nghĩa đã kiểm chứng:
    nến 1h đóng ≥ 1,3 × giá 24h trước; là lần ĐẦU TIÊN sau ít nhất 72 giờ không có lần nóng nào; coin đã niêm yết ≥ 7 ngày.
    (Không được "trượt" sang nến sau khi lần nóng thật đã quá 72 giờ – nếu không sẽ báo SHORT ngoài khoảng đã kiểm chứng.)
    """
    n = len(k)
    last = None
    for i in range(24, n):
        if k[i]["c"] >= 1.3 * k[i - 24]["c"] and k[i]["t"] - k[i - 24]["t"] == 24 * H and (last is None or i - last > 72):
            if onboard and k[i]["t"] + H - onboard < 7 * 24 * H:
                continue
            last = i
    return last if last is not None and last >= n - gio else None


def gay_cau_truc(k, i0):
    """Quy tắc 'cạn đà' đã kiểm chứng: sau lần tăng nóng, nến 1h đóng dưới đáy của nến tạo đỉnh cao nhất."""
    pk = i0
    for j in range(i0 + 1, len(k)):
        if k[j]["h"] > k[pk]["h"]:
            pk = j
        elif k[j]["c"] < k[pk]["l"]:
            return True, pk
    return False, pk


class ThiTruong:
    def __init__(self, cli, von=1000.0, rui_ro_pct=1.0):
        self.cli = cli
        self.k = {}                    # sym -> nến 1h đã đóng
        self.onboard = {}
        self.sap_ny = []               # coin sắp niêm yết (PENDING_TRADING)
        self.tick, self.prem = {}, {}
        self.stats = PT.load_stats()
        self.model = DB.load_model()
        self.gs = GS.load_kiem_chung()
        self.von, self.rr = von, rui_ro_pct
        self.out = None
        self.msg = "Chưa chạy"
        self.loaded_hour = None
        self.lock = threading.Lock()
        self.kc = {}                   # bộ đệm nến cho biểu đồ
        self.lmb = LMB.LucMuaBan(cli)  # OI, mua/bán chủ động, long/short (bộ đệm 5 phút/coin)
        self.luc_nong = {}             # (sym, t_nong) -> (funding, glob) tại lúc nóng – không đổi nên giữ mãi
        self.sk = SK.SanKhac()         # OKX, Bybit, Bitget, Gate, Hyperliquid + chỉ số toàn thị trường (đệm 10 phút)
        self.oi_nhe = {}               # sym -> (thời điểm tải, OI 4h/24h + long/short) cho MỌI coin, tải dần
        self.san_khac_bat, self.oi_tat_ca_bat, self.oi_moi_luot = True, True, 40
        self.mau, self.tong_quan = {}, {}
        self.fchot, self.fchot_t = {}, 0  # sym -> (thời điểm, funding kỳ gần nhất ĐÃ CHỐT)

    # ------------------------------------------------------------------ dữ liệu
    def _universe(self):
        info = self.cli.exchange_info()
        coin = lambda s: (s.get("contractType") == "PERPETUAL" and s.get("quoteAsset") == "USDT"
                          and (s.get("underlyingType") or "COIN") == "COIN" and s["symbol"] not in LOAI)
        # Tự cập nhật coin mới mỗi giờ từ Binance; bỏ hợp đồng chỉ số (BTCDOM, ALL…) và cổ phiếu/hàng hóa TradFi.
        self.onboard = {s["symbol"]: s.get("onboardDate") for s in info["symbols"] if coin(s) and s.get("status") == "TRADING"}
        self.sap_ny = sorted(({"sym": s["symbol"], "t": s.get("onboardDate")} for s in info["symbols"]
                              if coin(s) and s.get("status") == "PENDING_TRADING"
                              and (s.get("onboardDate") or 0) > time.time() * 1000 - 24 * H), key=lambda x: x["t"] or 0)

    def _mot_coin(self, s, hour, now_ms):
        k = self.k.get(s)
        if k and hour * H - k[-1]["t"] <= 10 * H:            # đã có: chỉ tải vài nến mới (weight 1)
            new = parse(self.cli.klines(s, "1h", limit=int((hour * H - k[-1]["t"]) // H) + 2), now_ms)
            last = k[-1]["t"]
            k = k + [x for x in new if x["t"] > last]
        else:
            k = parse(self.cli.klines(s, "1h", limit=GIU + 1), now_ms)
        return k[-GIU:]

    def _klines(self, now_ms):
        """Tải nến 1h song song (bộ giới hạn weight của client giữ dưới mức Binance cho phép).
        Mất mạng giữa chừng: dừng sau nhiều lỗi liên tiếp thay vì thử lần lượt hàng trăm coin."""
        hour = now_ms // H
        if self.loaded_hour == hour:
            return
        syms = sorted(self.onboard)
        ok = loi = lien_tiep = 0
        with ThreadPoolExecutor(max_workers=LUONG) as ex:
            futs = {ex.submit(self._mot_coin, s, hour, now_ms): s for s in syms}
            for n, f in enumerate(as_completed(futs)):
                s = futs[f]
                try:
                    self.k[s] = f.result()
                    ok += 1
                    lien_tiep = 0
                except Exception:
                    loi += 1
                    lien_tiep += 1
                    if lien_tiep >= 15:
                        for x in futs:
                            x.cancel()
                        raise RuntimeError("Mất kết nối Binance khi tải nến 1h – sẽ thử lại")
                if n % 25 == 0:
                    self.msg = f"Đang tải nến 1h {n}/{len(syms)} coin…"
        for s in list(self.k):
            if s not in self.onboard:
                del self.k[s]
        if ok >= 0.9 * len(syms):                         # chỉ coi là xong giờ này khi tải được gần hết
            self.loaded_hour = hour

    def update(self, now_ms=None):
        now_ms = now_ms or int(time.time() * 1000)
        if not self.onboard or (now_ms // H) != self.loaded_hour:
            self._universe()
        self._klines(now_ms)
        self.tick = {t["symbol"]: t for t in self.cli.ticker_24h() if t["symbol"] in self.onboard}
        self.prem = {p["symbol"]: p for p in self.cli.premium_index_all()}
        self._lay_funding_chot(now_ms)
        out = self.compute(now_ms)
        if self.out is None:                               # lần đầu: hiện danh sách ngay; các lượt sau chỉ thay khi đã gắn đủ tín hiệu
            with self.lock:
                self.out = out
        out = dict(out, dang_nong=[dict(r) for r in out["dang_nong"]], da_nong=[dict(r) for r in out["da_nong"]])
        self._gan_oi(out)
        self._gan_tin_hieu(out)
        self._gan_tong_hop(out, now_ms)
        with self.lock:
            self.out = out
        self.msg = f"Cập nhật {time.strftime('%H:%M:%S', time.gmtime(time.time() + 7 * 3600))} · {len(self.k)} coin"
        return out

    def _gan_oi(self, out):
        """Gắn OI / lực mua bán cho coin đang nóng và đã nóng (lỗi một coin không làm hỏng cả lượt)."""
        for lst in ("dang_nong", "da_nong"):
            for r in out.get(lst) or []:
                try:
                    ct = self.lmb.lay(r["sym"], r.get("vol24"))
                except Exception:
                    ct = None
                r["oi"] = ct
                if ct and lst == "dang_nong":
                    r["oi_nhom"] = LMB.xep_nhom(ct, self.lmb.K)

    def _lay_oi_nhe(self, rows, now):
        """Tải dần OI + long/short Binance cho mọi coin: mỗi lượt tối đa `oi_moi_luot` coin cũ nhất (ưu tiên KL lớn), đệm 30 phút."""
        can = [r["sym"] for r in rows if now - self.oi_nhe.get(r["sym"], (0, None))[0] > 1800]
        can = can[:self.oi_moi_luot]
        if not can:
            return
        with ThreadPoolExecutor(max_workers=4) as ex:
            futs = {ex.submit(self.lmb.lay_nhe, s): s for s in can}
            for f in as_completed(futs):
                try:
                    self.oi_nhe[futs[f]] = (now, f.result())
                except Exception:
                    self.oi_nhe[futs[f]] = (now - 1500, None)     # lỗi: thử lại sau ~5 phút

    def _gan_tong_hop(self, out, now_ms):
        """Chỉ số cho MỌI coin + các sàn khác + thị trường chung + phiếu. Lỗi ở đây không làm hỏng danh sách chính."""
        rows = out.get("tat_ca") or []
        now = now_ms / 1000
        if self.oi_tat_ca_bat:
            try:
                self._lay_oi_nhe(rows, now)
            except Exception:
                pass
        san = {}
        if self.san_khac_bat:
            try:
                san = self.sk.lay(now=now)
            except Exception:
                san = self.sk.data or {}
        nong = {r["sym"]: r.get("oi") for lst in ("dang_nong", "da_nong") for r in out.get(lst) or [] if r.get("oi")}
        moi = []
        for r in rows:
            r = dict(r)
            o = nong.get(r["sym"]) or (self.oi_nhe.get(r["sym"]) or (0, None))[1]
            if o:
                r["oi"] = {k: o.get(k) for k in ("oi4", "oi24", "glob", "oi_usdt")}
            if san:
                kh = SK.khoa_binance(r["sym"])
                t = SK.tong_hop_coin(kh, san)
                if t["so_san"]:
                    r["sk"] = {"so_san": t["so_san"], "funding_tb": t["funding_tb"], "duong": t["funding_duong"], "am": t["funding_am"],
                               "oi_tong": t["oi_tong"], "oi4": self.sk.oi_doi(kh, 4, now), "oi24": self.sk.oi_doi(kh, 24, now)}
            moi.append(r)
        tq = SK.thi_truong_chung(moi, san, fng=self.sk.fng, cg=self.sk.cg)
        tq["trang_thai_san"] = dict(self.sk.trang_thai) if self.san_khac_bat else {t: "tắt" for t in SK.SAN}
        tq["oi_da_co"] = sum(1 for r in moi if r.get("oi"))
        mau = TH.mau_xep_hang(moi)
        for r in moi:
            p = TH.phieu(r, mau, tq)
            r["ph"] = {"diem": p["diem"], "nghieng": p["nghieng"]}
            d = TH.dau_hieu(r, mau)
            if d and d["so"]:
                r["dh"] = {"so": d["so"], "ma": d["ma"]}
        out["tat_ca"] = moi
        out["tong_quan"] = tq
        self.mau, self.tong_quan = mau, tq

    def _so_lieu_luc_nong(self, s, t_nong):
        """Funding + tỷ lệ tài khoản long/short ĐÚNG lúc nóng (điều kiện của tín hiệu short đã kiểm chứng)."""
        key = (s, t_nong)
        if key in self.luc_nong:
            return self.luc_nong[key]
        fr = self.cli.funding_rate(s, 100)
        T = t_nong + H                                     # lúc nến nóng đóng
        g = self.cli.global_long_short_luc(s, T)           # khung 5 phút, giống dữ liệu kiểm chứng
        val = (THS.gia_tri_luc(fr, t_nong, "fundingRate", lech=None) if fr else None,
               THS.gia_tri_luc(g, T, "longShortRatio"))
        if len(self.luc_nong) > 500:
            self.luc_nong.clear()
        self.luc_nong[key] = val
        return val

    def _gan_tin_hieu(self, out):
        """Tín hiệu SHORT (thử nghiệm) cho coin đang / đã nóng – lỗi một coin không làm hỏng cả lượt."""
        for lst in ("dang_nong", "da_nong"):
            for r in out.get(lst) or []:
                k = self.k.get(r["sym"]) or []
                i0 = su_kien_gan(k, onboard=self.onboard.get(r["sym"]))
                if i0 is None:
                    r["tin_hieu_short"] = None
                    continue
                try:
                    f0, g0 = self._so_lieu_luc_nong(r["sym"], k[i0]["t"])
                    r["tin_hieu_short"] = THS.danh_gia(k, i0, f0, g0, r.get("gia"))
                except Exception as e:
                    r["tin_hieu_short"] = {"trang_thai": "LOI", "nhan": f"Không lấy được số liệu lúc nóng: {type(e).__name__}", "ly_do": []}

    def luc_mua_ban(self, s, vol24=None, so_sanh=False):
        try:
            ct = self.lmb.lay(s, vol24)
        except Exception as e:
            return {"loi": f"Không lấy được OI: {type(e).__name__}"}
        if not ct:
            return {"loi": "Binance chưa có dữ liệu OI cho coin này"}
        return {"chi_so": ct, "nhan_dinh": LMB.nhan_dinh(ct), "nhom": LMB.xep_nhom(ct, self.lmb.K) if so_sanh else None,
                "mo_ta": self.lmb.K["mo_ta"]}

    # ------------------------------------------------------------------ phân tích
    def _price(self, s):
        t = self.tick.get(s)
        return float(t["lastPrice"]) if t else self.k[s][-1]["c"]

    def _lay_funding_chot(self, now_ms):
        """Funding ĐÃ CHỐT gần nhất của mọi coin (kiểm chứng dùng số này, không dùng funding dự kiến). Làm mới mỗi 5 phút."""
        if now_ms - self.fchot_t < 5 * 60_000:
            return
        try:
            moi = {}
            for a, b in ((now_ms - 9 * H, now_ms - 4 * H), (now_ms - 4 * H + 1, now_ms)):
                for r in self.cli.funding_rate_all(a, b) or []:
                    t = int(r.get("fundingTime") or 0)
                    if r.get("symbol") and t >= moi.get(r["symbol"], (0, 0))[0]:
                        moi[r["symbol"]] = (t, float(r.get("fundingRate") or 0))
            if moi:
                self.fchot, self.fchot_t = moi, now_ms
        except Exception:
            self.fchot_t = now_ms - 4 * 60_000             # lỗi: thử lại sau ~1 phút, tạm dùng funding dự kiến

    def _funding_du_kien(self, s):
        try:
            return float((self.prem.get(s) or {}).get("lastFundingRate") or 0)
        except ValueError:
            return 0.0

    def _funding(self, s):
        """Funding kỳ GẦN NHẤT ĐÃ CHỐT (giống kiểm chứng); thiếu thì dùng funding dự kiến."""
        x = self.fchot.get(s)
        return x[1] if x else self._funding_du_kien(s)

    def _row(self, s):
        t = self.tick.get(s) or {}
        k = self.k.get(s) or []
        return {"sym": s, "gia": self._price(s) if k or t else None, "pct24": float(t.get("priceChangePercent") or 0),
                "vol24": float(t.get("quoteVolume") or 0), "funding": self._funding(s), "funding_du_kien": self._funding_du_kien(s)}

    def _row_day_du(self, s, k):
        """Dòng của danh sách 'Toàn thị trường': thêm chỉ số từ nến 1h (4h, 7 ngày, EMA 20 ngày, mua chủ động…)."""
        r = self._row(s)
        c = TH.chi_so(k)
        if c:
            r.update({key: c[key] for key in ("r4", "r24", "r7", "xe20", "taker", "vsurge", "pos30", "atrp")})
        r["bd"] = BD.su_kien(k, r.get("gia"))
        r["ny"] = self.onboard.get(s)                    # thời điểm niêm yết hợp đồng (ms)           # báo sớm: coin bắt đầu chạy mạnh (±10%/4h)
        return r

    def compute(self, now_ms):
        btc = self.k.get("BTCUSDT") or []
        btc24 = btc[-1]["c"] / btc[-25]["c"] - 1 if len(btc) >= 25 else 0.0
        btc_map = {x["t"]: j for j, x in enumerate(btc)}
        sap, dang, da, giam, all_rows = [], [], [], [], []
        for s, k in self.k.items():
            if not k:
                continue
            all_rows.append(self._row_day_du(s, k))      # coin mới niêm yết (<30 nến) vẫn hiện ở Toàn thị trường
            if len(k) < 30:
                continue
            row = self._row(s)
            price = row["gia"]
            f = PT.features(k, row["funding"], self.onboard.get(s), now_ms, price=price)
            if f is None:
                continue
            i0 = su_kien_gan(k, onboard=self.onboard.get(s))
            ig = GS.su_kien_giam(k)
            if ig is not None:
                bj = btc_map.get(k[ig]["t"])
                b24 = btc[bj]["c"] / btc[bj - 24]["c"] - 1 if bj is not None and bj >= 24 else btc24
                giam.append(GS.danh_gia(k, ig, row, b24, self.gs, self.von, self.rr, now_ms))
            if f["tang24"] >= PT.NGUONG and f["cach_dinh24"] > -0.15:
                a = PT.analyze(s, f, self.stats, self.von, self.rr)
                a.update(row)
                dang.append(a)
            elif i0 is not None:
                da.append(self._da_nong(s, k, i0, row, now_ms))
            elif ig is None and len(k) >= DB.CAN and DB.trong_pham_vi(f["tang24"], self.model):
                ff = DB.features(k[-DB.CAN:], btc24)
                sc = DB.score(ff, self.model)
                r = dict(row, diem=sc, xs=DB.calib(sc, self.model), dac_trung={
                    "tang24": ff[0], "tang4h": ff[1], "tang7d": ff[2], "vol4x": ff[3], "vol24x": ff[4], "mua_chu_dong4h": ff[5],
                    "bien_do72h": ff[7], "cach_dinh30d": ff[8], "atr_x": ff[10], "vol24_usdt": 10 ** ff[11] - 1},
                    canh_bao=[])
                if r["dac_trung"]["vol24_usdt"] < PT.THANH_KHOAN_THAP:
                    r["canh_bao"].append("Volume 24h < 20 triệu USDT: thanh khoản mỏng, trượt giá lớn")
                sap.append(r)
        sap.sort(key=lambda r: -r["diem"])
        dang.sort(key=lambda r: -r["dac_trung"]["tang24"])
        da.sort(key=lambda r: r["gio_tu_su_kien"])
        GS.chia_rui_ro(giam)
        giam.sort(key=lambda r: (not r["trong_cua_so"], r["gio_tu_su_kien"], r["giam_luc_phat_hien"]))
        all_rows.sort(key=lambda r: -r["vol24"])
        return {"time": now_ms, "sap_nong": sap[:40], "dang_nong": dang, "da_nong": da, "giam_sau": giam, "tat_ca": all_rows,
                "btc24": btc24, "so_coin": len(self.k), "sap_niem_yet": list(self.sap_ny),
                "mo_hinh": {"goc": self.model["goc"], "bins": [{"phan_vi": b["phan_vi"], **b["ngoai_mau"]} for b in self.model["bins"]]},
                "tong_ket": {"so_su_kien": self.stats.get("so_su_kien"), "so_coin": self.stats.get("so_coin"),
                             "giai_doan": self.stats.get("giai_doan"), "dinh_nghia": self.stats.get("dinh_nghia"),
                             "chien_luoc": self.stats.get("chien_luoc"), "chi_phi": self.stats.get("chi_phi")}}

    def _da_nong(self, s, k, i0, row, now_ms):
        try:                                               # nhóm lịch sử theo funding LÚC NÓNG (như kiểm chứng), không phải funding hiện tại
            fn = self._so_lieu_luc_nong(s, k[i0]["t"])[0]
        except Exception:
            fn = None
        f0 = PT.features(k[:i0 + 1], row["funding"] if fn is None else fn, self.onboard.get(s), k[i0]["t"] + H)
        key, cell = PT.lookup(self.stats, f0)
        broke, pk = gay_cau_truc(k, i0)
        price = row["gia"]
        peak = max(x["h"] for x in k[i0:])
        e = k[i0]["c"]
        return dict(row, gio_tu_su_kien=(len(k) - 1 - i0), tang_luc_nong=f0["tang24"], gia_luc_nong=e, dinh_sau_nong=peak,
                    cach_dinh=price / peak - 1, so_voi_luc_nong=price / e - 1, gay_cau_truc=broke, nhom=key, so_mau=cell["n"],
                    lich_su={"giam_72h": cell.get("giam_r72"), "trungvi_72h": cell.get("trungvi_r72"), "giam_7d": cell.get("giam_r168"),
                             "trungvi_7d": cell.get("trungvi_r168"),
                             "tang_them_20": PT.prob_ge(cell.get("max_tang_72") or [], 0.20),
                             "tang_them_50": PT.prob_ge(cell.get("max_tang_72") or [], 0.50)},
                    canh_bao=([f"Funding {row['funding'] * 100:.3f}% ≥ 0,05%: lịch sử short lỗ trung bình"] if row["funding"] >= PT.FUNDING_CAO else [])
                    + (["Volume 24h < 20 triệu USDT: thanh khoản mỏng"] if row["vol24"] < PT.THANH_KHOAN_THAP else []))

    # ------------------------------------------------------------------ chi tiết + biểu đồ
    def chi_tiet(self, s):
        """Kịch bản LONG / SHORT với cắt lỗ, chốt lời, khối lượng theo % rủi ro – kèm kết quả kiểm chứng của đúng kịch bản đó."""
        out = self.out or {}
        k = self.k.get(s)
        info = None
        for lst in ("sap_nong", "dang_nong", "da_nong", "giam_sau"):
            for r in out.get(lst) or []:
                # coin vừa nóng vừa từng giảm sâu: giảm sâu chỉ được ưu tiên khi còn trong cửa sổ long hồi
                if r["sym"] == s and (lst != "giam_sau" or info is None or r.get("trong_cua_so")):
                    info = dict(r, danh_sach=lst)
        if not k or len(k) < 30:
            return {"sym": s, "info": info, "ke_hoach": None}
        price = self._price(s)
        at = atr1h(k)
        hi24 = max(x["h"] for x in k[-24:])
        lo24 = min(x["l"] for x in k[-24:])
        plans = {}
        nong = bool(info and info["danh_sach"] in ("dang_nong", "da_nong"))
        # coin nóng: short cắt lỗ trên đỉnh 24h + 2 ATR (như kiểm chứng); coin khác: ±2 ATR(1h) quanh giá
        for side, sl in (("LONG", price - 2 * at), ("SHORT", (max(hi24, price) if nong else price) + 2 * at)):
            risk = abs(price - sl)
            if risk <= 0 or sl <= 0:
                continue
            d = 1 if side == "LONG" else -1
            pct = risk / price
            tp = lambda r: price + d * r * risk if price + d * r * risk > 0 else None
            plans[side] = {"vao": price, "sl": sl, "sl_pct": pct * 100, "tp1": tp(1.5), "tp2": tp(2), "tp3": tp(3),
                           "qua_xa": pct > 0.25,
                           "gia_tri_lenh": self.von * self.rr / 100 / (pct + 0.003), "rui_ro_usdt": self.von * self.rr / 100,
                           "don_bay_toi_da": max(1, min(20, int(1 / (2 * (pct + 0.003) + 0.01))))}
        st = (out.get("tong_ket") or {}).get("chien_luoc") or {}
        kiem_chung = {
            "LONG": {"ten": "Long coin trong top 'sắp nóng' (vào ngay hoặc chờ phá đỉnh 24h), cắt lỗ 2 ATR(1h)",
                     "trong_mau": "−0,06 đến −0,13R/lệnh", "ngoai_mau": "−0,04 đến −0,12R/lệnh"},
            "SHORT": {"ten": "Short khi cạn đà (gãy cấu trúc 1h) sau tăng nóng",
                      "trong_mau": f"{(st.get('Short khi cạn đà (gãy cấu trúc 1h)') or {}).get('TP2.0', {}).get('trong_mau', {}).get('tbR', '–')}R/lệnh",
                      "ngoai_mau": f"{(st.get('Short khi cạn đà (gãy cấu trúc 1h)') or {}).get('TP2.0', {}).get('ngoai_mau', {}).get('tbR', '–')}R/lệnh"}}
        lmb = self.luc_mua_ban(s, float((self.tick.get(s) or {}).get("quoteVolume") or 0) or None,
                               so_sanh=bool(info and info["danh_sach"] == "dang_nong"))
        e20 = ema([x["c"] for x in k], 20)[-1]
        th = self.tong_hop_coin(s, lmb)
        return {"tong_hop": th, "sym": s, "info": info, "gia": price, "atr1h": at, "ema20_1h": e20, "luc_mua_ban": lmb, "dinh24": hi24, "day24": lo24, "funding": self._funding(s),
                "ke_hoach": plans, "kiem_chung": kiem_chung, "von": self.von, "rui_ro_pct": self.rr}

    def tong_hop_coin(self, s, lmb=None):
        """Mọi chỉ số của một coin: Binance (nến, funding, OI), các sàn khác, thị trường chung, phiếu."""
        out = self.out or {}
        r = next((x for x in out.get("tat_ca") or [] if x["sym"] == s), None)
        if r is None:
            return None
        r = dict(r)
        ct = (lmb or {}).get("chi_so") if isinstance(lmb, dict) else None
        if ct:
            r["oi"] = {k: ct.get(k) for k in ("oi4", "oi24", "glob", "oi_usdt")}
        bn = {"gia": r.get("gia"), "pct24": r.get("pct24"), "vol24": r.get("vol24"), "funding": r.get("funding"),
              "oi": (r.get("oi") or {}).get("oi_usdt")}
        kh = SK.khoa_binance(s)
        san = SK.tong_hop_coin(kh, self.sk.data if self.san_khac_bat else {}, bn)
        t_out = out.get("time", 0) / 1000 or None
        san["oi4_san_khac"], san["oi24_san_khac"] = self.sk.oi_doi(kh, 4, t_out), self.sk.oi_doi(kh, 24, t_out)
        dh = TH.dau_hieu(r, self.mau)
        if dh:
            dh["thong_ke"] = TH.thong_ke_dau_hieu(dh["so"]) if dh["so"] >= 2 else None
        return {"coin": r, "san": san, "phieu": TH.phieu(r, self.mau, self.tong_quan), "tong_quan": self.tong_quan, "dau_hieu": dh}

    def nen(self, s, tf="1h", limit=500):
        tf = tf if tf in ("1m", "5m", "15m", "1h", "4h", "1d", "1w") else "1h"
        limit = max(2, min(1000, int(limit)))
        key = (s, tf, limit)
        hit = self.kc.get(key)
        if hit and time.time() - hit[0] < 10:
            return hit[1]
        raw = self.cli.klines(s, tf, limit=limit)
        data = [[int(x[0]), float(x[1]), float(x[2]), float(x[3]), float(x[4]), float(x[7])] for x in raw]
        if len(self.kc) > 200:
            self.kc.clear()
        self.kc[key] = (time.time(), data)
        return data
