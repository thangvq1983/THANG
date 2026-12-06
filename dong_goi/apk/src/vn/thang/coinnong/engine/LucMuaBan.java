package vn.thang.coinnong.engine;

import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/luc_mua_ban.py (OI, mua/bán chủ động, long/short). */
public final class LucMuaBan {
    static final long H = 3_600_000L;
    final Binance cli;
    final long ttlMs;
    final Map<String, Object[]> cache = new HashMap<>();
    final Map<String, Object[]> ccache = new HashMap<>();
    public final Map<String, Object> K;

    public LucMuaBan(Binance cli) { this.cli = cli; this.ttlMs = 300_000; this.K = loadKiemChung(); }

    public static Map<String, Object> loadKiemChung() { return TaiNguyen.json("oi_kiem_chung.json"); }

    static long ts(Map<String, Object> r) { Double t = d(r, "timestamp"); return t == null ? 0 : t.longValue(); }

    static Double at(List<Object> rows, long t, String key) {
        long bt = Long.MIN_VALUE; Double bv = null; boolean found = false;
        for (Object o : rows) {
            Map<String, Object> r = m(o);
            long x = ts(r);
            if (x <= t && (!found || x > bt)) { bt = x; bv = d(r, key); found = true; }
        }
        if (!found || t - bt > 20 * 60_000L) return null;
        return bv;
    }

    static Double tb(List<Object> rows, long t0, long t1, String key) {
        double s = 0; int n = 0;
        for (Object o : rows) {
            Map<String, Object> r = m(o);
            long x = ts(r);
            if (t0 < x && x <= t1) { Double v = d(r, key); if (v != null) { s += v; n++; } }
        }
        return n > 0 ? s / n : null;
    }

    static Double tiLe(Double a, Double b) { return a != null && b != null && b != 0 ? a / b - 1 : null; }
    static boolean co(List<Object> x) { return x != null && !x.isEmpty(); }

    public static Map<String, Object> tinh(List<Object> oi, List<Object> glob, List<Object> top, List<Object> taker, Double vol24) {
        if (!co(oi)) return null;
        long T = 0;
        for (Object o : oi) T = Math.max(T, ts(m(o)));
        Double nowOi = at(oi, T, "sumOpenInterest"), oiv = at(oi, T, "sumOpenInterestValue");
        Double gNow = co(glob) ? at(glob, T, "longShortRatio") : null, g24 = co(glob) ? at(glob, T - 24 * H, "longShortRatio") : null;
        Double tNow = co(top) ? at(top, T, "longShortRatio") : null, t24 = co(top) ? at(top, T - 24 * H, "longShortRatio") : null;
        return map("t", (double) T, "oi", nowOi, "oi_usdt", oiv,
                "oi4", tiLe(nowOi, at(oi, T - 4 * H, "sumOpenInterest")),
                "oi24", tiLe(nowOi, at(oi, T - 24 * H, "sumOpenInterest")),
                "oiv_vol", oiv != null && oiv != 0 && vol24 != null && vol24 != 0 ? oiv / vol24 : null,
                "taker1", co(taker) ? tb(taker, T - H, T, "buySellRatio") : null,
                "taker4", co(taker) ? tb(taker, T - 4 * H, T, "buySellRatio") : null,
                "top", tNow, "top_d24", tNow != null && t24 != null ? tNow - t24 : null,
                "glob", gNow, "glob_d24", gNow != null && g24 != null ? gNow - g24 : null,
                "glob_long_pct", co(glob) ? at(glob, T, "longAccount") : null);
    }

    public static Map<String, Object> xepNhom(Map<String, Object> ct, Map<String, Object> K) {
        Map<String, Object> out = new LinkedHashMap<>();
        for (Map.Entry<String, Object> e : mm(K, "chi_so").entrySet()) {
            Double v = ct == null ? null : d(ct, e.getKey());
            if (v == null) continue;
            Map<String, Object> spec = m(e.getValue());
            List<Object> nh = ll(spec, "nhom");
            for (int i = 0; i < nh.size(); i++) {
                Map<String, Object> g = m(nh.get(i));
                Double tu = d(g, "tu"), den = d(g, "den");
                if ((tu == null || v >= tu) && (den == null || v < den)) {
                    out.put(e.getKey(), map("ten", spec.get("ten"), "nhom", (double) (i + 1), "tat_ca", g.get("tat_ca"),
                            "trong_mau", g.get("trong_mau"), "ngoai_mau", g.get("ngoai_mau")));
                    break;
                }
            }
        }
        return out;
    }

    public static List<Object> nhanDinh(Map<String, Object> ct) {
        List<Object> out = new ArrayList<>();
        if (ct == null) return out;
        Double oi24 = d(ct, "oi24"), tk = d(ct, "taker1"), g = d(ct, "glob");
        if (oi24 != null) {
            if (oi24 >= 0.4) out.add(Fmt.f("OI tăng mạnh %+.0f%%/24h: nhiều hợp đồng mới mở, đòn bẩy dồn vào – biến động hai chiều lớn.", oi24 * 100));
            else if (oi24 <= -0.1) out.add(Fmt.f("OI giảm %.0f%%/24h: vị thế đang đóng bớt (chốt lời / thanh lý).", oi24 * 100));
        }
        if (tk != null) {
            if (tk >= 1.1) out.add(Fmt.f("Mua chủ động lấn át 1h qua (mua/bán %.2f).", tk));
            else if (tk <= 0.9) out.add(Fmt.f("Bán chủ động lấn át 1h qua (mua/bán %.2f).", tk));
            else out.add(Fmt.f("Mua và bán chủ động cân bằng 1h qua (%.2f).", tk));
        }
        if (g != null) {
            if (g >= 2) out.add(Fmt.f("Đám đông nghiêng mạnh về LONG (%.2f tài khoản long cho mỗi tài khoản short).", g));
            else if (g <= 0.8) out.add(Fmt.f("Đám đông nghiêng về SHORT (%.2f) – dễ bị ép short nếu giá tiếp tục tăng.", g));
        }
        return out;
    }

    public Map<String, Object> lay(String s, Double vol24) {
        long now = System.currentTimeMillis();
        Object[] hit;
        synchronized (cache) { hit = cache.get(s); }
        Map<String, Object> ct;
        if (hit != null && now - (Long) hit[0] < ttlMs) ct = m(hit[1]);
        else {
            List<Object> oi = cli.oiHist(s, "5m", 300), glob = cli.globalLongShort(s, "5m", 300);
            List<Object> top = cli.topLongShortPosition(s, "5m", 300), taker = cli.takerRatio(s, "5m", 48);
            ct = tinh(oi, glob, top, taker, null);
            synchronized (cache) {
                if (cache.size() > 300) cache.clear();
                cache.put(s, new Object[]{now, ct});
            }
        }
        if (ct == null) return null;
        ct = new LinkedHashMap<>(ct);
        if (vol24 != null && vol24 != 0 && d(ct, "oi_usdt") != null && d(ct, "oi_usdt") != 0) ct.put("oiv_vol", d(ct, "oi_usdt") / vol24);
        return ct;
    }

    /** Bản nhẹ cho MỌI coin (2 lần gọi): OI thay đổi 4h/24h + tỷ lệ tài khoản long/short. */
    public Map<String, Object> layNhe(String s) {
        List<Object> oi = cli.oiHist(s, "1h", 25), glob = cli.globalLongShort(s, "1h", 2);
        if (!co(oi)) return null;
        long T = 0;
        for (Object o : oi) T = Math.max(T, ts(m(o)));
        Double nowOi = at(oi, T, "sumOpenInterest");
        Double g = null;
        if (co(glob)) { long Tg = 0; for (Object o : glob) Tg = Math.max(Tg, ts(m(o))); g = at(glob, Tg, "longShortRatio"); }
        return map("t", (double) T, "oi_usdt", at(oi, T, "sumOpenInterestValue"),
                "oi4", tiLe(nowOi, at(oi, T - 4 * H, "sumOpenInterest")), "oi24", tiLe(nowOi, at(oi, T - 24 * H, "sumOpenInterest")), "glob", g);
    }

    static final Set<String> TF_OI = new HashSet<>(Arrays.asList("5m", "15m", "1h", "4h", "1d"));

    public List<Object> bieuDo(String s, String tf, int limit) {
        String p = TF_OI.contains(tf) ? tf : "1h";
        limit = Math.max(30, Math.min(500, limit));
        String key = s + "|" + p + "|" + limit;
        Object[] hit;
        synchronized (ccache) { hit = ccache.get(key); }
        if (hit != null && System.currentTimeMillis() - (Long) hit[0] < 60_000) return l(hit[1]);
        List<Object> rows = cli.oiHist(s, p, limit);
        List<double[]> data = new ArrayList<>();
        for (Object o : rows) {
            Double v = d(m(o), "sumOpenInterestValue");
            if (v != null) data.add(new double[]{ts(m(o)), v});
        }
        Collections.sort(data, new Comparator<double[]>() { public int compare(double[] a, double[] b) { return Double.compare(a[0], b[0]) != 0 ? Double.compare(a[0], b[0]) : Double.compare(a[1], b[1]); } });
        List<Object> out = new ArrayList<>();
        for (double[] x : data) out.add(x);
        synchronized (ccache) {
            if (ccache.size() > 100) ccache.clear();
            ccache.put(key, new Object[]{System.currentTimeMillis(), out});
        }
        return out;
    }
}
