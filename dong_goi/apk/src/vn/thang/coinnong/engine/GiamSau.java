package vn.thang.coinnong.engine;

import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/giam_sau.py. */
public final class GiamSau {
    static final long H = 3_600_000L;
    static final double NGUONG = -0.20;
    static final double TP_PCT = 20.0;   // 3.4: chốt lời +20% (1R)

    public static Map<String, Object> loadKiemChung() { return TaiNguyen.json("giam_sau_kiem_chung.json"); }

    static final int DOT_GIO = 24;   // các coin sập do thị trường trong 24 giờ qua tính là CÙNG MỘT ĐỢT

    /** Chia tổng tối đa tongPct% vốn cho MỌI coin của đợt sập (24 giờ qua, kể cả coin đã hết giờ vào). */
    static void chiaRuiRo(List<Map<String, Object>> rows, double tongPct) {
        List<Map<String, Object>> ds = new ArrayList<>();
        int dot = 0;
        for (Map<String, Object> r : rows) {
            if (!"thi_truong_sap".equals(s(r, "nhom_giam")) || d0(r, "gio_tu_su_kien") >= DOT_GIO) continue;
            dot++;
            if (Json.b(r, "trong_cua_so") && mm(r, "ke_hoach_long") != null) ds.add(r);
        }
        if (ds.isEmpty()) return;
        double tran = tongPct / dot;
        for (Map<String, Object> r : ds) mm(r, "ke_hoach_long").put("so_coin_cung_dot", (double) dot);
        for (Map<String, Object> r : ds) {
            Map<String, Object> kh = mm(r, "ke_hoach_long");
            double cu = d0(kh, "rui_ro_pct");
            if (cu > tran) {
                double f = tran / cu;
                kh.put("rui_ro_pct", tran);
                kh.put("rui_ro_usdt", d0(kh, "rui_ro_usdt") * f);
                kh.put("gia_tri_lenh", d0(kh, "gia_tri_lenh") * f);
            }
        }
    }

    public static Integer suKienGiam(List<K> k, int gio) {
        int n = k.size();
        Integer last = null;
        for (int i = Math.max(24, n - gio - 72); i < n; i++) {
            K a = k.get(i - 24), b = k.get(i);
            if (b.t - a.t != 24 * H || a.c <= 0) continue;
            if (b.c / a.c - 1 <= NGUONG && (last == null || i - last > 72)) last = i;
        }
        return last != null && last >= n - gio ? last : null;
    }

    public static Map<String, Object> danhGia(List<K> k, int i0, Map<String, Object> row, double btc24, Map<String, Object> Kc,
                                              double von, double rr, long nowMs) {
        Map<String, Object> Q = mm(Kc, "quy_tac");
        double e = k.get(i0).c;
        double giam = e / k.get(i0 - 24).c - 1;
        int gioTu = k.size() - 1 - i0;
        String nhom = btc24 < d0(Q, "btc24_toi_da") ? "thi_truong_sap" : "rieng_coin";
        Map<String, Object> ls = mm(mm(mm(Kc, "nhom"), nhom), "tat_ca");
        double day = Double.MAX_VALUE;
        for (int j = i0; j < k.size(); j++) day = Math.min(day, k.get(j).l);
        Double g0 = d(row, "gia");
        double gia = g0 != null && g0 != 0 ? g0 : k.get(k.size() - 1).c;
        boolean tcs = nhom.equals("thi_truong_sap") && gioTu < d0(Q, "vao_trong_gio");
        List<Object> cb = new ArrayList<>();
        if (d0(row, "vol24") < 20e6) cb.add("Volume 24h < 20 triệu USDT: thanh khoản mỏng, trượt giá lớn");
        Map<String, Object> kh = null;
        if (tcs && gia != 0) {                 // chỉ có kế hoạch khi còn trong 2 giờ đầu
            double r = Math.min(rr, 0.5), slPct = d0(Q, "sl_pct") / 100;
            kh = map("vao", gia, "sl", gia * (1 - slPct), "sl_pct", Q.get("sl_pct"), "tp", gia * (1 + TP_PCT / 100), "tp_pct", TP_PCT, "giu_gio", Q.get("giu_gio"),
                    "thoat_luc_ms", (double) (nowMs + (long) (d0(Q, "giu_gio") * H)), "rui_ro_pct", r,
                    "rui_ro_usdt", von * r / 100, "gia_tri_lenh", von * r / 100 / (slPct + 0.003),
                    "don_bay_toi_da", (double) Math.max(1, Math.min(3, (int) (1 / (2 * (slPct + 0.003) + 0.025)))));
        }
        return with(row, "gio_tu_su_kien", (double) gioTu, "giam_luc_phat_hien", giam, "gia_luc_phat_hien", e, "btc24_luc_do", btc24,
                "nhom_giam", nhom, "ten_nhom", nhom.equals("thi_truong_sap") ? "Cả thị trường sập" : "Giảm riêng lẻ",
                "day_sau_giam", day, "cach_day", day != 0 ? gia / day - 1 : null, "so_voi_luc_phat_hien", gia / e - 1,
                "trong_cua_so", tcs, "lich_su", ls, "canh_bao", cb, "ke_hoach_long", kh);
    }
}
