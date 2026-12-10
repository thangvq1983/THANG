# -*- coding: utf-8 -*-
"""
Tín hiệu SHORT coin tăng nóng (thử nghiệm) – đúng định nghĩa đã kiểm chứng:

  Điều kiện đo TẠI LÚC COIN BẮT ĐẦU NÓNG (nến 1h đầu tiên giá ≥ 1,3 × giá 24h trước):
    • funding gần nhất < 0,05%      • volume 24h ≥ 20 triệu USDT
    • tỷ lệ TÀI KHOẢN long/short (toàn sàn) ≥ 2  – đám đông nghiêng long
  Điểm vào: trong 72 giờ sau lúc nóng, nến 1h ĐÓNG dưới đáy của nến tạo đỉnh cao nhất (gãy cấu trúc);
            vào ở giá mở nến kế tiếp; báo VÀO trong 2 giờ sau khi nến gãy đóng (vào trễ 1 giờ vẫn giữ lợi thế; trễ hơn: không báo).
  VÀO SỚM (3.3): khi đang CHỜ, phần mềm đưa sẵn LỆNH CHỜ BÁN (Sell Stop) đúng tại mức gãy; giá hiện tại vừa thủng mức gãy
            là báo VÀO ngay, không đợi nến đóng. Kiểm chứng cùng bộ lọc: vào gần đỉnh hơn (trung vị −9,5% so với −12,3%),
            +0,09R (trước 07/2025, 141 lệnh) / +0,16R (sau, 210 lệnh) so với đợi nến đóng +0,14R / +0,12R – tương đương.
  Cắt lỗ: đỉnh cao nhất sau lúc nóng + 0,5 × ATR(1h).  Chốt lời: 1R (chính – tỷ lệ thắng cao nhất) hoặc 1,5R.  Giữ tối đa 72 giờ.

Đo các chỉ số này ở lúc gãy cấu trúc (thay vì lúc nóng) thì lợi thế MẤT – nên phần mềm lấy lại số liệu lịch sử
đúng thời điểm nóng (funding lịch sử + tỷ lệ tài khoản long/short khung 5 phút của Binance).

LƯU Ý TRUNG THỰC: quy tắc được chọn và đo trên cùng một bộ dữ liệu (không có giai đoạn kiểm tra độc lập thật sự),
số lần ít → lợi thế thật có thể nhỏ hơn hoặc bằng 0. Chỉ dùng vốn nhỏ.
"""
H = 3_600_000
FUNDING_MAX = 0.0005
VOL_MIN = 20e6
GLOB_MIN = 2.0
GLOB_MANH = 3.0     # 3.4: ⭐ tín hiệu mạnh – kiểm chứng 62 lệnh thắng ~68%, +0,31R/lệnh (KTC90 +0,13..+0,48), dương ở cả 2 giai đoạn
CUA_SO = 72          # giờ sau lúc nóng để chờ gãy cấu trúc
TRE_MAX = 1          # báo VÀO khi nến gãy là nến vừa đóng hoặc nến trước đó (kiểm chứng: trễ 1 giờ vẫn tốt, trễ 2 giờ yếu đi)
MMR = 0.025          # ký quỹ duy trì ước tính, lấy mức cao (Binance 0,4–2,5% tùy coin) – dùng để tính đòn bẩy an toàn
DON_BAY_MAX = 10     # coin vừa tăng nóng hay giật mạnh: không quá x10
SL_MAX = 0.5         # cắt lỗ cách giá vào > 50%: rủi ro quá lớn (kiểm chứng: nhóm này ~0R) → bỏ
TP_CHINH, TP_PHU = 1.0, 1.5   # 3.1: chốt 1R thắng ~64% và lãi TB không kém 1,5R ở cả 2 giai đoạn


def _ema(v, n):
    a = 2 / (n + 1)
    out, e = [], v[0]
    for x in v:
        e = a * x + (1 - a) * e
        out.append(e)
    return out


def _atr(k, n=14):
    tr = [k[0]["h"] - k[0]["l"]] + [max(b["h"] - b["l"], abs(b["h"] - a["c"]), abs(b["l"] - a["c"])) for a, b in zip(k, k[1:])]
    return _ema(tr, 2 * n - 1)


def gia_tri_luc(rows, ts, key, lech=20 * 60_000):
    """Bản ghi mới nhất có thời điểm ≤ ts (lệch tối đa `lech`)."""
    best = None
    for r in rows or []:
        t = int(r.get("timestamp") or r.get("fundingTime") or 0)
        if t <= ts and (best is None or t > best[0]):
            try:
                best = (t, float(r.get(key)))
            except (TypeError, ValueError):
                pass
    return best[1] if best and (lech is None or ts - best[0] <= lech) else None


def danh_gia(k, i0, funding0, glob0, gia=None):
    """
    k: nến 1h đã đóng; i0: chỉ số nến lúc nóng; funding0 / glob0: số liệu tại lúc nóng (None nếu thiếu).
    gia: giá hiện tại (nến đang chạy). Đang CHỜ mà giá đã thủng mức gãy → VÀO SỚM (vao_som=True), không đợi nến đóng.
    Trả dict: trang_thai VAO / CHO / NE / QUA / HET, nhan, ly_do[], muc_gay, dinh, ke_hoach (khi VAO).
    """
    n = len(k)
    vol0 = sum(x["qv"] for x in k[max(0, i0 - 23):i0 + 1])
    dk = {"funding": funding0, "vol24": vol0, "glob": glob0, "t_nong": k[i0]["t"]}
    ne = []
    if funding0 is None:
        ne.append("Binance không có funding lúc coin bắt đầu nóng")
    elif funding0 >= FUNDING_MAX:
        ne.append(f"Funding lúc bắt đầu nóng {funding0 * 100:.3f}% (cần dưới 0,05%)")
    if vol0 < VOL_MIN:
        ne.append(f"Volume 24h lúc bắt đầu nóng {vol0 / 1e6:,.0f} triệu USDT (cần từ 20 triệu)")
    if glob0 is None:
        ne.append("Binance không có tỷ lệ long/short lúc coin bắt đầu nóng")
    elif glob0 < GLOB_MIN:
        ne.append(f"Tỷ lệ long/short lúc bắt đầu nóng {glob0:.2f} (cần từ 2 – đám đông phải nghiêng long)")
    # tìm gãy cấu trúc trong cửa sổ 72 giờ (giống hệt mô phỏng kiểm chứng)
    end = min(n, i0 + CUA_SO)
    pk = i0
    j0 = None
    for j in range(i0 + 1, end):
        if k[j]["h"] > k[pk]["h"]:
            pk = j
        elif k[j]["c"] < k[pk]["l"]:
            j0 = j
            break
    base = dict(dieu_kien=dk, dinh=k[pk]["h"], muc_gay=k[pk]["l"], gio_tu_nong=n - 1 - i0,
                manh=glob0 is not None and glob0 >= GLOB_MANH)
    if ne:
        return dict(base, trang_thai="NE", nhan="Chưa đủ điều kiện short", ly_do=ne)
    if j0 is None:
        if n - 1 < i0 + CUA_SO - 1:
            at = _atr(k)[-1]
            sl = k[pk]["h"] + 0.5 * at
            if gia and gia < k[pk]["l"] and gia < sl:
                t1 = k[-1]["t"] + H                     # mở nến đang chạy
                return dict(base, trang_thai="VAO", vao_som=True, nhan="SHORT NGAY – giá vừa thủng mức gãy (vào sớm)",
                            sl=sl, atr=at, t_gay=t1 + H, tre_gio=0, vao_truoc_ms=t1 + H, dong_truoc_ms=t1 + 72 * H,
                            ly_do=["Lúc bắt đầu nóng: funding thấp, đủ thanh khoản, đám đông nghiêng long (tỷ lệ long/short từ 2).",
                                   f"Giá hiện tại {gia:.6g} vừa thủng mức gãy {k[pk]['l']:.6g} – vào ngay, không đợi nến 1h đóng cửa.",
                                   "Nếu nến 1h này đóng cửa lại trên mức gãy: vẫn giữ lệnh với cắt lỗ cũ (đã tính trong kiểm chứng)."])
            return dict(base, trang_thai="CHO", sl_cho=sl, atr=at, nhan=f"CHỜ SHORT – đặt lệnh chờ bán tại {k[pk]['l']:.6g}",
                        ly_do=["Đã đủ 3 điều kiện lúc coin bắt đầu nóng: funding thấp, đủ thanh khoản, đám đông nghiêng long.",
                               f"Chưa gãy đà tăng. Đặt sẵn LỆNH CHỜ BÁN (Sell Stop) tại {k[pk]['l']:.6g} (đáy của nến đỉnh), "
                               f"cắt lỗ {sl:.6g}: giá thủng mức này là khớp ngay, không phải đợi nến đóng. "
                               f"Còn {i0 + CUA_SO - 1 - (n - 1)} giờ để chờ.",
                               "Giá lập đỉnh mới thì mức gãy dời lên: phần mềm báo, hủy lệnh chờ cũ và đặt lại."])
        return dict(base, trang_thai="HET", nhan="Hết thời gian chờ short (72 giờ)",
                    ly_do=["Giá không gãy đà tăng trong 72 giờ sau khi nóng – bỏ qua."])
    tre = n - 1 - j0
    base.update(t_gay=k[j0]["t"] + H, tre_gio=tre)
    if tre > TRE_MAX:
        return dict(base, trang_thai="QUA", nhan="Đã qua điểm vào short",
                    ly_do=[f"Giá đã gãy từ {tre} giờ trước. Chỉ được vào trong 2 giờ ngay sau khi gãy – giờ đã trễ, không đuổi theo."])
    at = _atr(k[:j0 + 1])[-1]
    sl = k[pk]["h"] + 0.5 * at
    return dict(base, trang_thai="VAO", nhan="SHORT NGAY – coin đã gãy đà tăng", sl=sl, atr=at,
                # vao_truoc_ms = lúc mở nến j0+3: hết 2 giờ được phép vào
                vao_truoc_ms=k[j0]["t"] + (TRE_MAX + 2) * H, dong_truoc_ms=k[j0]["t"] + H + 72 * H,
                ly_do=["Lúc bắt đầu nóng: funding thấp, đủ thanh khoản, đám đông nghiêng long (tỷ lệ long/short từ 2).",
                       f"Nến 1h vừa đóng cửa dưới {k[pk]['l']:.6g} (đáy của nến đỉnh) – đà tăng đã gãy."])


def ke_hoach(tin_hieu, gia, von, rui_ro_pct):
    """Phiếu lệnh: VAO → vào ở giá hiện tại; CHO → LỆNH CHỜ BÁN tại mức gãy (cho_kich_hoat=True). None nếu không hợp lệ."""
    if not tin_hieu or tin_hieu.get("trang_thai") not in ("VAO", "CHO"):
        return None
    if tin_hieu["trang_thai"] == "CHO":
        gia, sl = tin_hieu.get("muc_gay"), tin_hieu.get("sl_cho")
        if not gia or not sl:
            return None
    else:
        sl = tin_hieu["sl"]
    if not gia:
        return None
    risk = sl - gia
    if risk <= 0 or risk / gia > SL_MAX:
        return None
    pct = risk / gia
    rui_ro_pct = min(rui_ro_pct, 0.5)                 # lợi thế yếu: tối đa 0,5% vốn mỗi lệnh
    return {"vao": gia, "sl": sl, "sl_pct": pct * 100, "tp1": gia - TP_CHINH * risk, "tp2": gia - TP_PHU * risk,
            "giu_toi_da_gio": 72, "vao_truoc_ms": tin_hieu.get("vao_truoc_ms"), "dong_truoc_ms": tin_hieu.get("dong_truoc_ms"),
            "rui_ro_pct": rui_ro_pct, "rui_ro_usdt": von * rui_ro_pct / 100,
            "gia_tri_lenh": von * rui_ro_pct / 100 / (pct + 0.003), "don_bay_toi_da": don_bay_an_toan(pct),
            "cho_kich_hoat": tin_hieu["trang_thai"] == "CHO"}


def don_bay_an_toan(sl_pct):
    """Đòn bẩy tối đa để giá chạm CẮT LỖ trước khi bị thanh lý rất xa (khoảng cách thanh lý ≥ 2 lần khoảng cắt lỗ)."""
    return max(1, min(DON_BAY_MAX, int(1 / (2 * (sl_pct + 0.003) + MMR))))
