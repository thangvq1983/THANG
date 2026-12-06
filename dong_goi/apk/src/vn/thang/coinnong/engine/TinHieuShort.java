package vn.thang.coinnong.engine;

import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/tin_hieu_short.py – tín hiệu SHORT coin nóng (thử nghiệm), giống hệt định nghĩa đã kiểm chứng. */
public final class TinHieuShort {
    static final long H = 3_600_000L;
    static final double FUNDING_MAX = 0.0005, VOL_MIN = 20e6, GLOB_MIN = 2.0, TP_CHINH = 1.5, TP_PHU = 2.0;
    static final int CUA_SO = 72, TRE_MAX = 1;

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

    public static Map<String, Object> danhGia(List<K> k, int i0, Double funding0, Double glob0) {
        int n = k.size();
        double vol0 = 0;
        for (int i = Math.max(0, i0 - 23); i <= i0; i++) vol0 += k.get(i).qv;
        Map<String, Object> dk = map("funding", funding0, "vol24", vol0, "glob", glob0, "t_nong", k.get(i0).t);
        List<Object> ne = new ArrayList<>();
        if (funding0 == null) ne.add("Thiếu funding lúc nóng");
        else if (funding0 >= FUNDING_MAX) ne.add("Funding lúc nóng " + Fmt.fix(funding0 * 100, 3) + "% ≥ 0,05%");
        if (vol0 < VOL_MIN) ne.add(Fmt.f("Volume 24h lúc nóng %,.0f triệu < 20 triệu USDT", vol0 / 1e6));
        if (glob0 == null) ne.add("Binance không có tỷ lệ long/short tài khoản lúc nóng");
        else if (glob0 < GLOB_MIN) ne.add("Tỷ lệ tài khoản long/short lúc nóng " + Fmt.fix(glob0, 2) + " < 2 (đám đông chưa nghiêng long)");
        int end = Math.min(n, i0 + CUA_SO), pk = i0;
        Integer j0 = null;
        for (int j = i0 + 1; j < end; j++) {
            if (k.get(j).h > k.get(pk).h) pk = j;
            else if (k.get(j).c < k.get(pk).l) { j0 = j; break; }
        }
        double dinh = k.get(pk).h, mucGay = k.get(pk).l;
        Map<String, Object> base = map("dieu_kien", dk, "dinh", dinh, "muc_gay", mucGay, "gio_tu_nong", n - 1 - i0);
        if (!ne.isEmpty()) return with(base, "trang_thai", "NE", "nhan", "Không có tín hiệu short", "ly_do", ne);
        if (j0 == null) {
            if (n - 1 < i0 + CUA_SO - 1)
                return with(base, "trang_thai", "CHO", "nhan", "CHỜ SHORT – chờ nến 1h đóng dưới " + Fmt.g6(mucGay),
                        "ly_do", list("Đủ 3 điều kiện lúc nóng (funding thấp, đủ thanh khoản, đám đông nghiêng long).",
                                "Chưa gãy cấu trúc: chờ nến 1h ĐÓNG dưới đáy nến đỉnh " + Fmt.g6(mucGay)
                                        + " (còn " + (i0 + CUA_SO - 1 - (n - 1)) + " giờ)."));
            return with(base, "trang_thai", "HET", "nhan", "Hết cửa sổ 72 giờ – không có tín hiệu", "ly_do", list("Không gãy cấu trúc trong 72 giờ sau lúc nóng."));
        }
        int tre = n - 1 - j0;
        base.put("t_gay", k.get(j0).t + H);
        base.put("tre_gio", tre);
        if (tre > TRE_MAX)
            return with(base, "trang_thai", "QUA", "nhan", "Đã qua điểm vào short",
                    "ly_do", list("Gãy cấu trúc cách đây " + tre + " giờ – vào trễ hơn " + (TRE_MAX + 1) + " giờ chưa được kiểm chứng, không đuổi."));
        double at = atr(k.subList(0, j0 + 1), 14), sl = dinh + 0.5 * at;
        return with(base, "trang_thai", "VAO", "nhan", "SHORT – gãy cấu trúc sau tăng nóng (thử nghiệm)", "sl", sl, "atr", at,
                "ly_do", list("Lúc nóng: funding < 0,05%, volume ≥ 20 triệu, tỷ lệ tài khoản long/short ≥ 2.",
                        "Nến 1h đã đóng dưới đáy nến đỉnh (" + Fmt.g6(mucGay) + ") – đà tăng đã gãy."
                                + (tre > 0 ? " Tín hiệu từ 1 giờ trước, vẫn trong thời gian vào." : "")));
    }

    public static Map<String, Object> keHoach(Map<String, Object> th, Double gia, double von, double ruiRoPct) {
        if (th == null || !"VAO".equals(s(th, "trang_thai")) || gia == null || gia == 0) return null;
        double sl = d0(th, "sl"), risk = sl - gia;
        if (risk <= 0) return null;
        double pct = risk / gia;
        return map("vao", gia, "sl", sl, "sl_pct", pct * 100, "tp1", gia - TP_CHINH * risk, "tp2", gia - TP_PHU * risk,
                "giu_toi_da_gio", 72, "rui_ro_pct", ruiRoPct, "rui_ro_usdt", von * ruiRoPct / 100,
                "gia_tri_lenh", von * ruiRoPct / 100 / (pct + 0.003), "don_bay_toi_da", Math.max(1, Math.min(20, (int) (0.5 / (pct + 0.003)))));
    }
}
