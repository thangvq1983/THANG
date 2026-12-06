package vn.thang.coinnong.engine;

import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/tong_hop.py: chỉ số mọi coin, phiếu 6 chỉ số (tham khảo), quyết định cuối LONG / SHORT / CHỜ. */
public final class TongHop {
    static final double VOL_MIN = 20e6;
    static Map<String, Object> KC = null, DH = null;

    public static synchronized Map<String, Object> loadDauHieu() {
        if (DH == null) {
            try { DH = TaiNguyen.json("dau_hieu_kiem_chung.json"); } catch (Exception e) { DH = new LinkedHashMap<>(); }
        }
        return DH;
    }

    public static synchronized Map<String, Object> loadKiemChung() {
        if (KC == null) {
            try { KC = TaiNguyen.json("tong_hop_kiem_chung.json"); } catch (Exception e) { KC = new LinkedHashMap<>(); }
        }
        return KC;
    }

    static double emaCuoi(List<K> k, int n) {
        double a = 2.0 / (n + 1), e = k.get(0).c;
        for (int i = 1; i < k.size(); i++) e = e + a * (k.get(i).c - e);
        return e;
    }

    public static Map<String, Object> chiSo(List<K> k) {
        int n = k.size();
        if (n < 30) return null;
        double c = k.get(n - 1).c;
        double qv24 = 0, tb24 = 0;
        for (int i = n - 24; i < n; i++) { qv24 += k.get(i).qv; tb24 += k.get(i).tb; }
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("r4", r(k, 4)); out.put("r24", r(k, 24)); out.put("r7", r(k, 168));
        out.put("xe20", n >= 480 ? (Object) (c / emaCuoi(k, 480) - 1) : null);
        out.put("taker", qv24 > 0 ? (Object) (tb24 / qv24) : null);
        if (n >= 192) {
            double s = 0;
            for (int i = n - 192; i < n - 24; i++) s += k.get(i).qv;
            out.put("vsurge", qv24 / (s / 7 + 1));
        } else out.put("vsurge", null);
        out.put("pos30", null);
        if (n >= 720) {
            double hi = -Double.MAX_VALUE, lo = Double.MAX_VALUE;
            for (int i = n - 720; i < n; i++) { hi = Math.max(hi, k.get(i).h); lo = Math.min(lo, k.get(i).l); }
            out.put("pos30", hi > lo ? (c - lo) / (hi - lo) : 0.5);
        }
        double s = 0;
        int m = 0;
        for (int i = n - 24; i < n; i++) {
            K a = k.get(i - 1), b = k.get(i);
            s += Math.max(b.h - b.l, Math.max(Math.abs(b.h - a.c), Math.abs(b.l - a.c)));
            m++;
        }
        out.put("atrp", m > 0 && c != 0 ? (Object) (s / m / c) : null);
        return out;
    }

    static Double r(List<K> k, int h) {
        int n = k.size();
        if (n <= h) return null;
        double b = k.get(n - 1 - h).c;
        return b != 0 ? k.get(n - 1).c / b - 1 : null;
    }

    public static Double phanVi(Double v, List<Double> mau) {
        if (v == null || mau == null || mau.isEmpty()) return null;
        int lo = 0, hi = mau.size();
        while (lo < hi) { int m = (lo + hi) >>> 1; if (mau.get(m) < v) lo = m + 1; else hi = m; }
        return (double) lo / mau.size();
    }

    public static Map<String, List<Double>> mauXepHang(List<Map<String, Object>> rows) {
        Map<String, List<Double>> out = new LinkedHashMap<>();
        for (String key : new String[]{"r7", "funding", "taker", "r24", "vsurge"}) {
            List<Double> a = new ArrayList<>();
            for (Map<String, Object> r : rows) {
                Double v = d(r, "vol24");
                if ((v == null ? 0 : v) < VOL_MIN) continue;
                Double x = d(r, key);
                if (x != null) a.add(x);
            }
            Collections.sort(a);
            out.put(key, a);
        }
        return out;
    }

    /** Hạng phần trăm giống pandas rank(pct=True) – như tong_hop.hang. */
    public static Double hang(Double v, List<Double> mau) {
        if (v == null || mau == null || mau.isEmpty()) return null;
        int lo = 0, hi = mau.size();
        while (lo < hi) { int m = (lo + hi) >>> 1; if (mau.get(m) < v) lo = m + 1; else hi = m; }
        int a = lo;
        hi = mau.size();
        while (lo < hi) { int m = (lo + hi) >>> 1; if (mau.get(m) <= v) lo = m + 1; else hi = m; }
        int b = lo;
        if (b == a) return (a + 1.0) / (mau.size() + 1);
        return (a + (b - a + 1) / 2.0) / mau.size();
    }

    static Map<String, Object> dh(String ma, String ten, String gt, Double h, boolean dat, String dk) {
        return map("ma", ma, "ten", ten, "gia_tri", gt, "hang", h, "dat", dat, "dk", dk);
    }

    /** 3 dấu hiệu báo trước giá GIẢM trong 4h – như tong_hop.dau_hieu. */
    public static Map<String, Object> dauHieu(Map<String, Object> r, Map<String, List<Double>> mau) {
        Double v24 = d(r, "vol24");
        if ((v24 == null ? 0 : v24) < VOL_MIN || mau == null || mau.isEmpty()) return null;
        Double ha = hang(d(r, "r24"), mau.get("r24")), hv = hang(d(r, "vsurge"), mau.get("vsurge")), hf = hang(d(r, "funding"), mau.get("funding"));
        Double vs = d(r, "vsurge"), fu = d(r, "funding");
        List<Object> ds = new ArrayList<>();
        ds.add(dh("tang24", "Tăng mạnh nhất 24h", p(d(r, "r24"), 1), ha, ha != null && ha >= 0.9, "thay đổi 24h thuộc 10% coin tăng mạnh nhất"));
        ds.add(dh("vol", "Volume đột biến", vs == null ? "–" : "x" + Fmt.fix(vs, 1) + " so với TB 7 ngày", hv, hv != null && hv >= 0.9,
                "volume 24h so với trung bình 7 ngày thuộc 10% cao nhất"));
        ds.add(dh("fund", "Funding âm nhất", Fmt.fix((fu == null || fu == 0 ? 0.0 : fu) * 100, 4) + "%", hf, hf != null && hf <= 0.1,
                "funding thuộc 10% thấp nhất (đám đông short nặng nhất)"));
        List<Object> ma = new ArrayList<>();
        for (Object o : ds) if (Boolean.TRUE.equals(m(o).get("dat"))) ma.add(m(o).get("ma"));
        return map("so", (double) ma.size(), "ma", ma, "ds", ds);
    }

    public static Map<String, Object> thongKeDauHieu(int so) {
        List<Object> mu = ll(loadDauHieu(), "muc");
        if (mu != null) for (Object o : mu) if (String.valueOf(so).equals(s(m(o), "ma"))) return m(o);
        return null;
    }

    /** Giống f"{x * 100:+.{d}f}%" của Python. */
    static String p(Double x, int dd) {
        if (x == null) return "–";
        double v = x * 100;
        String s = Fmt.fix(v, dd);
        if (v < 0 && !s.startsWith("-")) s = "-" + s;
        else if (v >= 0 && !s.startsWith("-")) s = "+" + s;
        return s + "%";
    }

    static Map<String, Object> mot(String ten, String gt, int huong, String y) { return map("ten", ten, "gia_tri", gt, "huong", (double) huong, "y", y); }

    public static Map<String, Object> phieu(Map<String, Object> r, Map<String, List<Double>> mau, Map<String, Object> tt) {
        List<Object> ct = new ArrayList<>();
        Double xe = d(r, "xe20"), r7 = d(r, "r7");
        int h = xe != null && r7 != null && xe > 0 && r7 > 0 ? 1 : xe != null && r7 != null && xe < 0 && r7 < 0 ? -1 : 0;
        ct.add(mot("Xu hướng coin", "giá " + p(xe, 1) + " so với EMA 20 ngày · 7 ngày " + p(r7, 1), h,
                "trên EMA và tăng 7 ngày → LONG; dưới EMA và giảm 7 ngày → SHORT"));
        Double pv = phanVi(r7, mau == null ? null : mau.get("r7"));
        ct.add(mot("Đà 7 ngày so với thị trường", pv == null ? "–" : "mạnh hơn " + Fmt.fix(pv * 100, 0) + "% số coin",
                pv == null ? 0 : pv >= 0.8 ? 1 : pv <= 0.2 ? -1 : 0, "top 20% → LONG; đáy 20% → SHORT"));
        Double fu = d(r, "funding");
        Double pf = phanVi(fu, mau == null ? null : mau.get("funding"));
        ct.add(mot("Funding (ngược đám đông)", Fmt.fix((fu == null || fu == 0 ? 0.0 : fu) * 100, 4) + "%",
                pf == null ? 0 : pf <= 0.2 ? 1 : pf >= 0.8 ? -1 : 0, "funding thấp nhất 20% (đám đông short) → LONG; cao nhất 20% → SHORT"));
        Double tk = d(r, "taker");
        Double pt = phanVi(tk, mau == null ? null : mau.get("taker"));
        ct.add(mot("Mua/bán chủ động 24h", tk == null ? "–" : "mua " + Fmt.fix(tk * 100, 1) + "% khối lượng",
                pt == null ? 0 : pt >= 0.8 ? 1 : pt <= 0.2 ? -1 : 0, "mua chủ động top 20% → LONG; đáy 20% → SHORT"));
        Map<String, Object> btc = tt == null ? null : mm(tt, "btc");
        Double br = tt == null ? null : d(tt, "ty_le_tren_ema20d"), bx = btc == null ? null : d(btc, "xe20");
        ct.add(mot("Thị trường chung", br == null ? "–" : Fmt.fix(br * 100, 0) + "% coin trên EMA 20 ngày · BTC " + p(bx, 1) + " so với EMA",
                br == null || bx == null ? 0 : br > 0.6 && bx > 0 ? 1 : br < 0.4 && bx < 0 ? -1 : 0,
                ">60% coin trên EMA và BTC trên EMA → LONG; <40% và BTC dưới EMA → SHORT"));
        Double b7 = btc == null ? null : d(btc, "r7");
        ct.add(mot("BTC 7 ngày", p(b7, 1), b7 == null ? 0 : b7 > 0 ? 1 : -1, "BTC tăng 7 ngày → LONG; giảm → SHORT"));
        int dsum = 0;
        for (Object o : ct) dsum += (int) d0(m(o), "huong");
        return map("diem", (double) dsum, "chi_tiet", ct, "nghieng", dsum >= 2 ? "LONG" : dsum <= -2 ? "SHORT" : "TRUNG LẬP");
    }

    public static Map<String, Object> quyetDinh(Map<String, Object> kl, Map<String, Object> ph) {
        if (kl == null) kl = new HashMap<>();
        String kc = s(mm(loadKiemChung(), "phieu"), "tom_tat");
        if (kc == null || kc.isEmpty()) kc = "gộp phiếu không có lãi ổn định qua kiểm chứng";
        String h = s(kl, "huong");
        if ("LONG".equals(h) || "SHORT".equals(h))
            return map("lenh", h, "nhan", kl.get("nhan"), "nguon", "Tín hiệu đã kiểm chứng riêng",
                    "ly_do", "Có tín hiệu đã kiểm chứng – xem thẻ Kết luận để biết điểm vào, cắt lỗ, chốt lời.");
        if ("cam".equals(s(kl, "muc")))
            return map("lenh", "KHÔNG VÀO", "nhan", kl.get("nhan"), "nguon", "Luật né đã kiểm chứng",
                    "ly_do", "Coin này nằm trong nhóm dễ thua lỗ – không mở lệnh.");
        String y = "Chưa có tín hiệu đã kiểm chứng – chưa vào lệnh.";
        if (ph != null && !"TRUNG LẬP".equals(s(ph, "nghieng"))) {
            int dd = (int) d0(ph, "diem");
            y += " Phiếu tổng hợp " + (dd >= 0 ? "+" : "") + dd + " nghiêng " + s(ph, "nghieng") + ", nhưng chỉ để tham khảo: " + kc + ".";
        }
        Object nhan = kl.get("nhan");
        return map("lenh", "CHỜ", "nhan", nhan != null && !nhan.toString().isEmpty() ? nhan : "CHỜ – chưa có tín hiệu", "nguon", "Không có tín hiệu", "ly_do", y);
    }
}
