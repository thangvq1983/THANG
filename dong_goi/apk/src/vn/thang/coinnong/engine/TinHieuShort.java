package vn.thang.coinnong.engine;

import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/tin_hieu_short.py – tín hiệu SHORT coin nóng (thử nghiệm), giống hệt định nghĩa đã kiểm chứng. */
public final class TinHieuShort {
    static final long H = 3_600_000L;
    static final double FUNDING_MAX = 0.0005, VOL_MIN = 20e6, GLOB_MIN = 2.0, GLOB_MANH = 3.0, TP_CHINH = 1.0, TP_PHU = 1.5;
    static final int CUA_SO = 72, TRE_MAX = 1, DON_BAY_MAX = 10;
    static final double MMR = 0.025, SL_MAX = 0.5;

    static double atr(List<K> k, int n) {
        double a = 2.0 / (2 * n - 1 + 1), e = 0;
        for (int i = 0; i < k.size(); i++) {
            K b = k.get(i);
            double tr = i == 0 ? b.h - b.l : Math.max(b.h - b.l, Math.max(Math.abs(b.h - k.get(i - 1).c), Math.abs(b.l - k.get(i - 1).c)));
            e = i == 0 ? tr : a * tr + (1 - a) * e;
        }
        return e;
    }

    /** Bản ghi mới nhất có thời điểm ≤ ts (lệch tối đa `lech` ms; lech < 0: không giới hạn). */
    public static Double giaTriLuc(List<Object> rows, long ts, String key, long lech) {
        long bt = -1; Double bv = null;
        if (rows != null) for (Object o : rows) {
            Map<String, Object> r = m(o);
            Double tt = d(r, "timestamp");
            if (tt == null || tt == 0) tt = d(r, "fundingTime");
            long t = tt == null ? 0 : tt.longValue();
            Double v = d(r, key);
            if (t <= ts && (bv == null || t > bt) && v != null) { bt = t; bv = v; }
        }
        return bv != null && (lech < 0 || ts - bt <= lech) ? bv : null;
    }

    public static Map<String, Object> danhGia(List<K> k, int i0, Double funding0, Double glob0) { return danhGia(k, i0, funding0, glob0, null); }

    /** gia: giá hiện tại; đang CHỜ mà giá đã thủng mức gãy → VÀO SỚM (vao_som), không đợi nến đóng. */
    public static Map<String, Object> danhGia(List<K> k, int i0, Double funding0, Double glob0, Double gia) {
        int n = k.size();
        double vol0 = 0;
        for (int i = Math.max(0, i0 - 23); i <= i0; i++) vol0 += k.get(i).qv;
        Map<String, Object> dk = map("funding", funding0, "vol24", vol0, "glob", glob0, "t_nong", k.get(i0).t);
        List<Object> ne = new ArrayList<>();
        if (funding0 == null) ne.add("Binance không có funding lúc coin bắt đầu nóng");
        else if (funding0 >= FUNDING_MAX) ne.add("Funding lúc bắt đầu nóng " + Fmt.fix(funding0 * 100, 3) + "% (cần dưới 0,05%)");
        if (vol0 < VOL_MIN) ne.add(Fmt.f("Volume 24h lúc bắt đầu nóng %,.0f triệu USDT (cần từ 20 triệu)", vol0 / 1e6));
        if (glob0 == null) ne.add("Binance không có tỷ lệ long/short lúc coin bắt đầu nóng");
        else if (glob0 < GLOB_MIN) ne.add("Tỷ lệ long/short lúc bắt đầu nóng " + Fmt.fix(glob0, 2) + " (cần từ 2 – đám đông phải nghiêng long)");
        int end = Math.min(n, i0 + CUA_SO), pk = i0;
        Integer j0 = null;
        for (int j = i0 + 1; j < end; j++) {
            if (k.get(j).h > k.get(pk).h) pk = j;
            else if (k.get(j).c < k.get(pk).l) { j0 = j; break; }
        }
        double dinh = k.get(pk).h, mucGay = k.get(pk).l;
        Map<String, Object> base = map("dieu_kien", dk, "dinh", dinh, "muc_gay", mucGay, "gio_tu_nong", n - 1 - i0,
                "manh", glob0 != null && glob0 >= GLOB_MANH);
        if (!ne.isEmpty()) return with(base, "trang_thai", "NE", "nhan", "Chưa đủ điều kiện short", "ly_do", ne);
        if (j0 == null) {
            if (n - 1 < i0 + CUA_SO - 1) {
                double at = atr(k, 14), sl = dinh + 0.5 * at;
                if (gia != null && gia != 0 && gia < mucGay && gia < sl) {
                    long t1 = k.get(n - 1).t + H;                 // mở nến đang chạy
                    return with(base, "trang_thai", "VAO", "vao_som", true, "nhan", "SHORT NGAY – giá vừa thủng mức gãy (vào sớm)",
                            "sl", sl, "atr", at, "t_gay", t1 + H, "tre_gio", 0, "vao_truoc_ms", t1 + H, "dong_truoc_ms", t1 + 72 * H,
                            "ly_do", list("Lúc bắt đầu nóng: funding thấp, đủ thanh khoản, đám đông nghiêng long (tỷ lệ long/short từ 2).",
                                    "Giá hiện tại " + Fmt.g6(gia) + " vừa thủng mức gãy " + Fmt.g6(mucGay) + " – vào ngay, không đợi nến 1h đóng cửa.",
                                    "Nếu nến 1h này đóng cửa lại trên mức gãy: vẫn giữ lệnh với cắt lỗ cũ (đã tính trong kiểm chứng)."));
                }
                return with(base, "trang_thai", "CHO", "sl_cho", sl, "atr", at, "nhan", "CHỜ SHORT – đặt lệnh chờ bán tại " + Fmt.g6(mucGay),
                        "ly_do", list("Đã đủ 3 điều kiện lúc coin bắt đầu nóng: funding thấp, đủ thanh khoản, đám đông nghiêng long.",
                                "Chưa gãy đà tăng. Đặt sẵn LỆNH CHỜ BÁN (Sell Stop) tại " + Fmt.g6(mucGay) + " (đáy của nến đỉnh), cắt lỗ "
                                        + Fmt.g6(sl) + ": giá thủng mức này là khớp ngay, không phải đợi nến đóng. Còn "
                                        + (i0 + CUA_SO - 1 - (n - 1)) + " giờ để chờ.",
                                "Giá lập đỉnh mới thì mức gãy dời lên: phần mềm báo, hủy lệnh chờ cũ và đặt lại."));
            }
            return with(base, "trang_thai", "HET", "nhan", "Hết thời gian chờ short (72 giờ)",
                    "ly_do", list("Giá không gãy đà tăng trong 72 giờ sau khi nóng – bỏ qua."));
        }
        int tre = n - 1 - j0;
        base.put("t_gay", k.get(j0).t + H);
        base.put("tre_gio", tre);
        if (tre > TRE_MAX)
            return with(base, "trang_thai", "QUA", "nhan", "Đã qua điểm vào short",
                    "ly_do", list("Giá đã gãy từ " + tre + " giờ trước. Chỉ được vào trong 2 giờ ngay sau khi gãy – giờ đã trễ, không đuổi theo."));
        double at = atr(k.subList(0, j0 + 1), 14), sl = dinh + 0.5 * at;
        return with(base, "trang_thai", "VAO", "nhan", "SHORT NGAY – coin đã gãy đà tăng", "sl", sl, "atr", at,
                "vao_truoc_ms", k.get(j0).t + (TRE_MAX + 2) * H, "dong_truoc_ms", k.get(j0).t + H + 72 * H,
                "ly_do", list("Lúc bắt đầu nóng: funding thấp, đủ thanh khoản, đám đông nghiêng long (tỷ lệ long/short từ 2).",
                        "Nến 1h vừa đóng cửa dưới " + Fmt.g6(mucGay) + " (đáy của nến đỉnh) – đà tăng đã gãy."));
    }

    public static Map<String, Object> keHoach(Map<String, Object> th, Double gia, double von, double ruiRoPct) {
        if (th == null) return null;
        boolean cho = "CHO".equals(s(th, "trang_thai"));
        if (!cho && !"VAO".equals(s(th, "trang_thai"))) return null;
        double sl;
        if (cho) {
            gia = d(th, "muc_gay");
            Double sc = d(th, "sl_cho");
            if (gia == null || gia == 0 || sc == null || sc == 0) return null;
            sl = sc;
        } else sl = d0(th, "sl");
        if (gia == null || gia == 0) return null;
        double risk = sl - gia;
        if (risk <= 0 || risk / gia > SL_MAX) return null;
        double pct = risk / gia;
        ruiRoPct = Math.min(ruiRoPct, 0.5);              // lợi thế yếu: tối đa 0,5% vốn mỗi lệnh
        return map("vao", gia, "sl", sl, "sl_pct", pct * 100, "tp1", gia - TP_CHINH * risk, "tp2", gia - TP_PHU * risk,
                "giu_toi_da_gio", 72, "vao_truoc_ms", th.get("vao_truoc_ms"), "dong_truoc_ms", th.get("dong_truoc_ms"), "rui_ro_pct", ruiRoPct, "rui_ro_usdt", von * ruiRoPct / 100,
                "gia_tri_lenh", von * ruiRoPct / 100 / (pct + 0.003), "don_bay_toi_da", Math.max(1, Math.min(DON_BAY_MAX, (int) (1 / (2 * (pct + 0.003) + MMR)))), "cho_kich_hoat", cho);
    }
}
