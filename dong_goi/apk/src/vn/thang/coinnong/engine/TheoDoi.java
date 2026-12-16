package vn.thang.coinnong.engine;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/theo_doi.py: ghi tín hiệu VÀO NGAY đã báo và chấm thắng / thua bằng nến 15 phút thật. */
public final class TheoDoi {
    public static final long H = 3_600_000L, M15 = 15 * 60_000L;
    static final double PHI = 0.002;
    static final int TOI_DA = 500;
    static final long CUNG_TIN_HIEU = 72 * H, LOI_SAU = 7 * 24 * H;

    /** Số trong nến Binance (giá là chuỗi, thời gian là số). */
    static double so(Object o) { return o instanceof Number ? ((Number) o).doubleValue() : Double.parseDouble(String.valueOf(o)); }

    static long t(Map<String, Object> x, String k) { Double v = d(x, k); return v == null ? 0L : v.longValue(); }

    public static int ghi(List<Object> nk, List<Object> rows, long now) {
        int moi = 0;
        if (rows != null) for (Object o : rows) {
            Map<String, Object> r = m(o);
            Double vao = d(r, "vao"), sl = d(r, "sl");
            if (!"VAO".equals(s(r, "trang_thai")) || vao == null || vao == 0 || sl == null || sl == 0 || vao.equals(sl)) continue;
            boolean co = false;
            for (Object y : nk) {
                Map<String, Object> x = m(y);
                long dt = now - t(x, "t");
                if (s(x, "loai").equals(s(r, "loai")) && s(x, "sym").equals(s(r, "sym")) && dt >= 0 && dt < CUNG_TIN_HIEU) { co = true; break; }
            }
            if (co) continue;
            Double het = d(r, "dong_luc_ms");
            String tc = s(r, "tin_cay");
            nk.add(map("sym", s(r, "sym"), "loai", s(r, "loai"), "lenh", s(r, "lenh"), "t", (double) now, "vao", vao, "sl", sl,
                    "tp", d(r, "tp1"), "het", het != null && het != 0 ? het : (double) (now + CUNG_TIN_HIEU),
                    "manh", tc != null && tc.startsWith("⭐"), "kq", null, "R", null, "t_dong", null, "gia_dong", null));
            moi++;
        }
        while (nk.size() > TOI_DA) nk.remove(0);
        return moi;
    }

    public static Map<String, Object> cham(Map<String, Object> rec, List<Object> k15, long now) {
        int dir = "SHORT".equals(s(rec, "lenh")) ? -1 : 1;
        double e = d0(rec, "vao"), sl = d0(rec, "sl");
        Double tpo = d(rec, "tp");
        boolean coTp = tpo != null && tpo != 0;
        double tp = coTp ? tpo : 0;
        long het = t(rec, "het"), t0r = t(rec, "t");
        double risk = Math.abs(e - sl);
        Double hit = null;
        long tDong = 0;
        if (k15 != null) for (Object o : k15) {
            List<Object> x = l(o);
            long t0 = (long) so(x.get(0));
            if (t0 < t0r || t0 >= het || t0 + M15 > now) continue;
            double op = so(x.get(1)), h = so(x.get(2)), lo = so(x.get(3)), c = so(x.get(4));
            hit = null;
            if (dir < 0) { if (h >= sl) hit = Math.max(op, sl); else if (coTp && lo <= tp) hit = tp; }
            else { if (lo <= sl) hit = Math.min(op, sl); else if (coTp && h >= tp) hit = tp; }
            if (hit == null && t0 + M15 >= het) hit = c;
            if (hit != null) { tDong = t0 + M15; break; }
        }
        if (hit == null) {
            if (now > het + LOI_SAU) return with(rec, "kq", "LOI", "t_dong", (double) now);
            return null;
        }
        double R = dir * (hit - e) / risk - PHI * e / risk;
        String kq = (dir < 0 && hit >= sl) || (dir > 0 && hit <= sl) ? "SL"
                : coTp && ((dir < 0 && hit <= tp) || (dir > 0 && hit >= tp)) ? "TP" : "HET";
        return with(rec, "kq", kq, "R", R, "t_dong", (double) tDong, "gia_dong", hit);
    }

    public static List<Map<String, Object>> canCham(List<Object> nk, long now, int toiDa) {
        List<Map<String, Object>> mo = new ArrayList<>();
        for (Object o : nk) {
            Map<String, Object> x = m(o);
            if (x.get("kq") == null && now - t(x, "t") >= M15 && now - t(x, "t_kt") >= M15) mo.add(x);
        }
        Collections.sort(mo, new Comparator<Map<String, Object>>() {
            public int compare(Map<String, Object> a, Map<String, Object> b) { return Long.compare(t(a, "t_kt"), t(b, "t_kt")); }
        });
        return mo.size() > toiDa ? new ArrayList<>(mo.subList(0, toiDa)) : mo;
    }

    static double rnd(double x, int n) { return new BigDecimal(x).setScale(n, RoundingMode.HALF_EVEN).doubleValue(); }

    static Map<String, Object> nhom(String ten, List<Map<String, Object>> ds) {
        int n = 0, mo = 0, thang = 0;
        double tong = 0;
        for (Map<String, Object> x : ds) {
            String kq = s(x, "kq");
            if (kq == null) mo++;
            else if (kq.equals("SL") || kq.equals("TP") || kq.equals("HET")) {
                n++;
                double r = d0(x, "R");
                tong += r;
                if (r > 0) thang++;
            }
        }
        Map<String, Object> out = map("ten", ten, "n", n, "mo", mo);
        if (n > 0) { out.put("thang_pct", rnd(100.0 * thang / n, 1)); out.put("tb_R", rnd(tong / n, 3)); out.put("tong_R", rnd(tong, 2)); }
        return out;
    }

    public static Map<String, Object> thongKe(List<Object> nk) {
        List<Map<String, Object>> all = new ArrayList<>();
        for (Object o : nk) all.add(m(o));
        List<Object> nh = list(nhom("Tất cả", all));
        String[][] ten = {{"tin", "Tin hủy niêm yết"}, {"sap", "Long hồi – thị trường sập"}, {"nong", "Coin nóng gãy đà tăng"}};
        for (String[] k : ten) {
            List<Map<String, Object>> ds = new ArrayList<>();
            for (Map<String, Object> x : all) if (k[0].equals(s(x, "loai"))) ds.add(x);
            if (!ds.isEmpty()) nh.add(nhom(k[1], ds));
        }
        List<Map<String, Object>> ds = new ArrayList<>();
        for (Map<String, Object> x : all) if (b(x, "manh")) ds.add(x);
        if (!ds.isEmpty()) nh.add(nhom("⭐ Short mạnh", ds));
        List<Map<String, Object>> gan = new ArrayList<>(all);
        Collections.sort(gan, new Comparator<Map<String, Object>>() {
            public int compare(Map<String, Object> a, Map<String, Object> c) { return Long.compare(t(c, "t"), t(a, "t")); }
        });
        List<Object> g = new ArrayList<>();
        for (int i = 0; i < Math.min(30, gan.size()); i++) g.add(gan.get(i));
        return map("nhom", nh, "gan_day", g, "phi_pct", PHI * 100);
    }
}
