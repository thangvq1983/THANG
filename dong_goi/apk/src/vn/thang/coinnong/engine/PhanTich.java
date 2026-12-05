package vn.thang.coinnong.engine;

import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/phan_tich.py. */
public final class PhanTich {
    public static final long H = 3_600_000L, D = 24 * H;
    public static final double NGUONG = 0.30, FUNDING_CAO = 0.0005, THANH_KHOAN_THAP = 20e6;

    public static Map<String, Object> loadStats() { return TaiNguyen.json("thong_ke.json"); }

    static String bPump(double x) { return x < 0.5 ? "30-50" : x < 1.0 ? "50-100" : "100+"; }
    static String bFund(double x) { return x < 0 ? "am" : x < FUNDING_CAO ? "0-0.05" : "0.05+"; }
    static String bLiq(double x) { return x < THANH_KHOAN_THAP ? "<20M" : "20M+"; }
    static String bAge(double x) { return x < 60 ? "<60" : x < 365 ? "60-365" : "365+"; }

    /** -> [khoá, ô thống kê] */
    public static Object[] lookup(Map<String, Object> stats, Map<String, Object> f) {
        Map<String, String> b = new HashMap<>();
        b.put("pump", bPump(d0(f, "tang24")));
        b.put("fund", bFund(d0(f, "funding")));
        b.put("liq", bLiq(d0(f, "vol24_usdt")));
        b.put("age", bAge(d0(f, "tuoi_ngay")));
        Map<String, Object> bang = mm(stats, "bang");
        List<Object> caps = new ArrayList<>(ll(stats, "cap"));
        caps.add(new ArrayList<>());
        for (Object dims : caps) {
            StringBuilder k = new StringBuilder();
            for (Object dm : l(dims)) {
                if (k.length() > 0) k.append('|');
                k.append(dm).append('=').append(b.get((String) dm));
            }
            if (bang.containsKey(k.toString())) return new Object[]{k.toString(), m(bang.get(k.toString()))};
        }
        return new Object[]{"", m(bang.get(""))};
    }

    /** Tỷ lệ mẫu (đã sắp xếp tăng) >= x; mẫu rỗng -> null. */
    public static Double probGe(List<Object> sample, double x) {
        if (sample == null || sample.isEmpty()) return null;
        int lo = 0, hi = sample.size();
        while (lo < hi) { int mid = (lo + hi) >>> 1; if (d(sample.get(mid)) < x) lo = mid + 1; else hi = mid; }
        return 1 - (double) lo / sample.size();
    }

    public static double[] ema(double[] v, int n) {
        double k = 2.0 / (n + 1);
        double[] out = new double[v.length];
        for (int i = 0; i < v.length; i++) out[i] = i == 0 ? v[0] : out[i - 1] + k * (v[i] - out[i - 1]);
        return out;
    }

    public static double atrLast(List<K> k, int n) {
        double[] tr = new double[k.size()];
        tr[0] = k.get(0).h - k.get(0).l;
        for (int i = 1; i < k.size(); i++) {
            K a = k.get(i - 1), b = k.get(i);
            tr[i] = Math.max(b.h - b.l, Math.max(Math.abs(b.h - a.c), Math.abs(b.l - a.c)));
        }
        double[] e = ema(tr, 2 * n - 1);
        return e[e.length - 1];
    }

    public static Map<String, Object> features(List<K> k1h, double funding, Double onboardMs, long nowMs, Double price) {
        if (k1h.size() < 25) return null;
        int n = k1h.size();
        double c = k1h.get(n - 1).c;
        double hi24 = Double.NEGATIVE_INFINITY, v24 = 0;
        for (int i = n - 24; i < n; i++) { hi24 = Math.max(hi24, k1h.get(i).h); v24 += k1h.get(i).qv; }
        double p = price != null && price != 0 ? price : c;
        return map("tang24", c / k1h.get(n - 25).c - 1, "funding", funding, "vol24_usdt", v24,
                "tuoi_ngay", onboardMs != null ? (nowMs - onboardMs) / (double) D : 9999.0, "cach_dinh24", p / hi24 - 1,
                "dinh24", hi24, "atr1h", atrLast(k1h, 14), "gia", p);
    }

    public static Map<String, Object> analyze(String sym, Map<String, Object> f, Map<String, Object> stats, double von, double rr) {
        Object[] lk = lookup(stats, f);
        String key = (String) lk[0];
        Map<String, Object> cell = m(lk[1]);
        List<Object> flags = new ArrayList<>(), warns = new ArrayList<>();
        double fund = d0(f, "funding"), vol = d0(f, "vol24_usdt"), tuoi = d0(f, "tuoi_ngay"), tang = d0(f, "tang24");
        if (fund >= FUNDING_CAO)
            flags.add(Fmt.f("Funding %.3f%%/kỳ ≥ 0,05%%: lịch sử short giữ 7 ngày lỗ trung bình ở cả 2 giai đoạn kiểm chứng (bị ép giá mạnh dù trung vị vẫn giảm)", fund * 100));
        if (vol < THANH_KHOAN_THAP)
            flags.add(Fmt.f("Volume 24h %.1f triệu < 20 triệu USDT: thanh khoản mỏng, lịch sử short lỗ trung bình ở cả 2 giai đoạn; trượt giá lớn", vol / 1e6));
        if (tuoi < 60) warns.add(Fmt.f("Coin mới niêm yết %.0f ngày: biến động cực mạnh, kết quả lịch sử không ổn định", tuoi));
        if (tang >= 1.0) warns.add("Tăng ≥100%/24h: 38% số lần còn tăng thêm ≥50% trong 72h");
        double sl = d0(f, "dinh24") + 2 * d0(f, "atr1h");
        double slPct = sl / d0(f, "gia") - 1;
        List<Object> mt = ll(cell, "max_tang_72");
        Double pSl = probGe(mt, slPct);
        Double qty = slPct > 0 ? von * rr / 100 / (slPct + 0.003) : null;
        String verdict = !flags.isEmpty() ? "KHÔNG SHORT" : tang < NGUONG ? "CHƯA ĐỦ NGƯỠNG (tăng < 30% theo nến 1h)" : "CHỈ THAM KHẢO";
        return map("sym", sym, "ket_luan", verdict, "co_cam", flags, "canh_bao", warns, "dac_trung", f, "nhom", key,
                "so_mau", cell.get("n"),
                "lich_su", map("giam_24h", cell.get("giam_r24"), "giam_72h", cell.get("giam_r72"), "giam_7d", cell.get("giam_r168"),
                        "trungvi_24h", cell.get("trungvi_r24"), "trungvi_72h", cell.get("trungvi_r72"), "trungvi_7d", cell.get("trungvi_r168"),
                        "tang_them_20", probGe(mt, 0.20), "tang_them_50", probGe(mt, 0.50), "short7d_tb", cell.get("short7d_tb"),
                        "on_dinh", map("trong_mau_n", cell.get("trong_mau_n"), "trong_mau_r72", cell.get("trong_mau_trungvi_r72"),
                                "ngoai_mau_n", cell.get("ngoai_mau_n"), "ngoai_mau_r72", cell.get("ngoai_mau_trungvi_r72"))),
                "neu_short", map("sl", sl, "sl_pct", slPct * 100, "xac_suat_cham_sl_72h", pSl, "gia_tri_lenh_usdt", qty,
                        "ghi_chu", "Cắt lỗ trên đỉnh 24h + 2 ATR(1h). Xác suất chạm tính từ các lần tăng nóng tương tự (72h)."));
    }
}
