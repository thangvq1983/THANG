package vn.thang.coinnong.engine;

import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/scalping.py: số liệu cho màn hình Scalping (không phải máy báo tín hiệu). */
public final class Scalping {
    static final long PHUT = 60_000L;
    static final double SPREAD_OK = 0.05, SPREAD_NANG = 0.15, PHI_X_ATR = 3.0, SO_LENH_MIN = 20_000, VOL_TI_LE = 0.5, GIAT_5P = 3.0,
            BOM_SAP_7N = 50.0, TU_DINH = -70.0;
    static final int FUNDING_PHUT = 5;

    static double[] ema(double[] v, int n) {
        double a = 2.0 / (n + 1), e = v[0];
        double[] out = new double[v.length];
        for (int i = 0; i < v.length; i++) { e = e + a * (v[i] - e); out[i] = e; }
        return out;
    }

    static double std(double[] c, int a, int b) {   // [a, b)
        int n = b - a;
        if (n <= 0) return 0.0;
        double s = 0;
        for (int i = a; i < b; i++) s += c[i];
        double m = s / n, q = 0;
        for (int i = a; i < b; i++) q += (c[i] - m) * (c[i] - m);
        return Math.pow(q / n, 0.5);
    }

    static int dau(double x) { return x > 0 ? 1 : x < 0 ? -1 : 0; }

    /** Nến API -> mảng [t, o, h, l, c, qv, tb]. */
    static List<double[]> nen(List<Object> raw) {
        List<double[]> out = new ArrayList<>();
        if (raw == null) return out;
        for (Object o : raw) {
            List<Object> x = l(o);
            out.add(new double[]{d(x.get(0)), d(x.get(1)), d(x.get(2)), d(x.get(3)), d(x.get(4)), d(x.get(7)), d(x.get(10))});
        }
        return out;
    }

    static List<double[]> pq(List<Object> rows) {
        List<double[]> out = new ArrayList<>();
        if (rows != null) for (Object o : rows) { List<Object> x = l(o); out.add(new double[]{d(x.get(0)), d(x.get(1))}); }
        return out;
    }

    static double trong(List<double[]> rows, double mid, double pct, int ben) {
        double lo = mid * (1 - pct / 100), hi = mid * (1 + pct / 100), s = 0;
        for (double[] r : rows) if (ben < 0 ? lo <= r[0] : r[0] <= hi) s += r[0] * r[1];
        return s;
    }

    static Map<String, Object> soLenh(Map<String, Object> depth, double mid) {
        List<double[]> bids = pq(ll(depth, "bids")), asks = pq(ll(depth, "asks"));
        double m05 = trong(bids, mid, 0.5, -1), b05 = trong(asks, mid, 0.5, 1), m1 = trong(bids, mid, 1.0, -1), b1 = trong(asks, mid, 1.0, 1);
        List<Object> tuong = new ArrayList<>();
        String[] ten = {"mua", "ban"};
        List<List<double[]>> all = Arrays.asList(bids, asks);
        for (int k = 0; k < 2; k++) {
            List<double[]> gan = new ArrayList<>();
            for (double[] r : all.get(k)) if (Math.abs(r[0] / mid - 1) <= 0.02) gan.add(new double[]{r[0], r[0] * r[1]});
            if (gan.size() < 5) continue;
            double[] us = new double[gan.size()];
            for (int i = 0; i < us.length; i++) us[i] = gan.get(i)[1];
            Arrays.sort(us);
            double tv = us[us.length / 2];
            List<double[]> lon = new ArrayList<>();
            for (double[] g : gan) if (g[1] >= 3 * tv) lon.add(g);
            Collections.sort(lon, new Comparator<double[]>() { public int compare(double[] a, double[] b) { return Double.compare(-a[1], -b[1]); } });
            for (int i = 0; i < Math.min(3, lon.size()); i++) {
                double[] g = lon.get(i);
                tuong.add(map("ben", ten[k], "gia", g[0], "usdt", g[1], "cach_pct", (g[0] / mid - 1) * 100));
            }
        }
        return map("bids", bac(bids), "asks", bac(asks), "sau05", map("mua", m05, "ban", b05), "sau1", map("mua", m1, "ban", b1),
                "mat_can05", m05 + b05 > 0 ? (m05 - b05) / (m05 + b05) : 0.0, "tuong", tuong);
    }

    static List<Object> bac(List<double[]> rows) {
        List<Object> out = new ArrayList<>();
        double cum = 0;
        for (int i = 0; i < Math.min(12, rows.size()); i++) {
            double u = rows.get(i)[0] * rows.get(i)[1];
            cum += u;
            out.add(list(rows.get(i)[0], u, cum));
        }
        return out;
    }

    static Map<String, Object> dongLenh(List<Object> trades) {
        final List<double[]> tr = new ArrayList<>();   // t, p, q, m(1 = bán chủ động)
        if (trades != null) for (Object o : trades) {
            Map<String, Object> x = m(o);
            tr.add(new double[]{d0(x, "T"), d0(x, "p"), d0(x, "q"), b(x, "m") ? 1 : 0});
        }
        if (tr.isEmpty()) return map("so_gd", 0, "mua60", 0.0, "ban60", 0.0, "lenh_lon", new ArrayList<>(), "gd_moi_phut", 0.0, "phut_bao_phu", 0.0);
        double tmax = -Double.MAX_VALUE, tmin = Double.MAX_VALUE;
        for (double[] x : tr) { tmax = Math.max(tmax, x[0]); tmin = Math.min(tmin, x[0]); }
        double mua60 = 0, ban60 = 0;
        for (double[] x : tr) if (tmax - x[0] <= 60_000) { if (x[3] == 1) ban60 += x[1] * x[2]; else mua60 += x[1] * x[2]; }
        List<double[]> lon = new ArrayList<>(tr);
        Collections.sort(lon, new Comparator<double[]>() { public int compare(double[] a, double[] b) { return Double.compare(-(a[1] * a[2]), -(b[1] * b[2])); } });
        lon = new ArrayList<>(lon.subList(0, Math.min(8, lon.size())));
        Collections.sort(lon, new Comparator<double[]>() { public int compare(double[] a, double[] b) { return Double.compare(-a[0], -b[0]); } });
        List<Object> ll = new ArrayList<>();
        for (double[] x : lon) ll.add(map("t", (long) x[0], "ben", x[3] == 1 ? "ban" : "mua", "gia", x[1], "usdt", x[1] * x[2]));
        return map("so_gd", tr.size(), "mua60", mua60, "ban60", ban60, "lenh_lon", ll,
                "gd_moi_phut", tr.size() / Math.max(1.0, (tmax - tmin) / PHUT), "phut_bao_phu", (tmax - tmin) / PHUT);
    }

    static double tr(double[] a, double[] b) { return Math.max(b[2] - b[3], Math.max(Math.abs(b[2] - a[4]), Math.abs(b[3] - a[4]))); }

    static Object pyNum(Map<String, Object> o, String k) {   // giống `float(x or mặc định)` của Python: thiếu/rỗng -> null
        Object x = o == null ? null : o.get(k);
        if (x == null || "".equals(x)) return null;
        if (x instanceof Number && ((Number) x).doubleValue() == 0) return null;
        return d(x);
    }

    public static Map<String, Object> tinh(Map<String, Object> raw, Map<String, Object> cfg) {
        List<double[]> k = nen(ll(raw, "k1m"));
        int n = k.size();
        if (n < 61) return map("sym", raw.get("sym"), "loi", "Chưa đủ dữ liệu nến 1 phút (cần ít nhất 61 nến).");
        double[] c = new double[n];
        for (int i = 0; i < n; i++) c[i] = k.get(i)[4];
        double gia = c[n - 1];
        Map<String, Object> depth = mm(raw, "depth");
        if (depth == null) depth = new HashMap<>();
        List<Object> bl = ll(depth, "bids"), al = ll(depth, "asks");
        double bid = bl != null && !bl.isEmpty() ? d(l(bl.get(0)).get(0)) : gia;
        double ask = al != null && !al.isEmpty() ? d(l(al.get(0)).get(0)) : gia;
        double mid = (bid + ask) / 2;
        double spread = mid > 0 ? (ask - bid) / mid * 100 : 0.0;
        Map<String, Object> sl = bl != null && !bl.isEmpty() && al != null && !al.isEmpty() ? soLenh(depth, mid) : null;

        // ---- biến động
        double[] trs = new double[n];
        trs[0] = k.get(0)[2] - k.get(0)[3];
        for (int i = 1; i < n; i++) trs[i] = tr(k.get(i - 1), k.get(i));
        double[] at = ema(trs, 27);
        double atr1 = at[n - 1] / gia * 100;
        int n5 = n / 5;
        List<double[]> k5 = new ArrayList<>();
        for (int i = 0; i < n5; i++) {
            int a = n - 5 * (n5 - i), b = n - 5 * (n5 - i - 1);
            double h = -Double.MAX_VALUE, lo = Double.MAX_VALUE;
            for (int j = a; j < b; j++) { h = Math.max(h, k.get(j)[2]); lo = Math.min(lo, k.get(j)[3]); }
            k5.add(new double[]{0, 0, h, lo, k.get(b - 1)[4]});
        }
        double[] tr5 = new double[k5.size()];
        tr5[0] = k5.get(0)[2] - k5.get(0)[3];
        for (int i = 1; i < k5.size(); i++) tr5[i] = tr(k5.get(i - 1), k5.get(i));
        double atr5 = ema(tr5, 27)[tr5.length - 1] / gia * 100;
        double h15 = -Double.MAX_VALUE, l15 = Double.MAX_VALUE;
        for (int i = n - 15; i < n; i++) { h15 = Math.max(h15, k.get(i)[2]); l15 = Math.min(l15, k.get(i)[3]); }
        double bd15 = (h15 - l15) / gia * 100;
        double doi5 = (gia / c[n - 6] - 1) * 100;

        // ---- chỉ báo
        double[] e9 = ema(c, 9), e21 = ema(c, 21);
        double[] tp = new double[n];
        for (int i = 0; i < n; i++) tp[i] = (k.get(i)[2] + k.get(i)[3] + k.get(i)[4]) / 3;
        double[] vwapS = new double[n], sdS = new double[n];
        for (int i = 0; i < n; i++) {
            int a = Math.max(0, i - 59);
            double v = 0, pv = 0;
            for (int j = a; j <= i; j++) v += k.get(j)[5];
            for (int j = a; j <= i; j++) pv += tp[j] * k.get(j)[5];
            vwapS[i] = v > 0 ? pv / v : c[i];
            sdS[i] = std(c, a, i + 1);
        }
        double vwap = vwapS[n - 1], sd = sdS[n - 1];
        double[] up = new double[n], dn = new double[n];
        for (int i = 0; i < n; i++) { double dd = i == 0 ? 0.0 : c[i] - c[i - 1]; up[i] = Math.max(dd, 0.0); dn[i] = Math.max(-dd, 0.0); }
        double ru = ema(up, 13)[n - 1], rd = ema(dn, 13)[n - 1];
        double rsi = rd <= 0 ? 100.0 : 100 - 100 / (1 + ru / rd);
        double vol5 = 0, s60 = 0;
        for (int i = n - 5; i < n; i++) vol5 += k.get(i)[5];
        for (int i = n - 60; i < n; i++) s60 += k.get(i)[5];
        double tb5 = s60 / 12;
        double[] delta = new double[n];
        for (int i = 0; i < n; i++) delta[i] = 2 * k.get(i)[6] - k.get(i)[5];
        List<Object> cvd = new ArrayList<>();
        double cs = 0;
        for (int i = n - 60; i < n; i++) { cs += delta[i]; cvd.add(list((long) k.get(i)[0], cs)); }

        // ---- phí
        double ft = cfg.get("phi_taker") == null ? 0.05 : d0(cfg, "phi_taker"), fm = cfg.get("phi_maker") == null ? 0.02 : d0(cfg, "phi_maker");
        double phiT = 2 * ft + spread, phiL = fm + ft + spread / 2;

        // ---- funding
        Map<String, Object> prem = mm(raw, "prem");
        if (prem == null) prem = new HashMap<>();
        long nft = (long) d0(prem, "nextFundingTime");
        long now = raw.get("now") != null && d0(raw, "now") != 0 ? (long) d0(raw, "now") : (long) k.get(n - 1)[0];
        Double phutFund = nft != 0 ? (nft - now) / (double) PHUT : null;
        Object fr0 = pyNum(prem, "lastFundingRate");
        double fr = fr0 == null ? 0.0 : (Double) fr0;
        Object mk0 = pyNum(prem, "markPrice");

        // ---- lịch sử ngày
        List<double[]> kd = nen(ll(raw, "k1d"));
        Map<String, Object> ls = null;
        int nd = kd.size();
        if (nd >= 2) {
            double dinh = -Double.MAX_VALUE, day = Double.MAX_VALUE;
            for (double[] x : kd) { dinh = Math.max(dinh, x[2]); day = Math.min(day, x[3]); }
            double c7 = nd >= 8 ? kd.get(nd - 8)[4] : kd.get(0)[1];
            Double bdtb = null;
            if (nd >= 3) {
                double s = 0;
                int a = Math.max(0, nd - 8), cnt = 0;
                for (int i = a; i < nd - 1; i++) { s += (kd.get(i)[2] - kd.get(i)[3]) / kd.get(i)[1] * 100; cnt++; }
                bdtb = cnt > 0 ? s / cnt : 0.0;
            }
            ls = map("so_ngay", nd, "dinh", dinh, "day", day, "tu_dinh_pct", (gia / dinh - 1) * 100, "doi7_pct", (gia / c7 - 1) * 100,
                    "kl_hom_qua", kd.get(nd - 2)[5], "bien_do_ngay_tb", bdtb);
        }

        // ---- bảng kiểm tra
        List<Object> kt = new ArrayList<>();
        them(kt, "Chênh lệch giá mua–bán nhỏ", spread <= SPREAD_OK, Fmt.f("spread %.3f%% (cần ≤ 0.05%%)", spread), spread > SPREAD_NANG);
        them(kt, "Biến động đủ lớn so với phí", atr1 >= PHI_X_ATR * phiT,
                Fmt.f("biến động 1 phút %.3f%% · phí khứ hồi lệnh thị trường %.3f%% → phí ăn %.0f%% biến động (cần ≤ %.0f%%)",
                        atr1, phiT, atr1 > 0 ? phiT / atr1 * 100 : 999.0, 100 / PHI_X_ATR), atr1 < 1.5 * phiT);
        if (sl != null) {
            Map<String, Object> s05 = mm(sl, "sau05");
            double mn = Math.min(d0(s05, "mua"), d0(s05, "ban"));
            them(kt, "Sổ lệnh đủ dày", mn >= SO_LENH_MIN, Fmt.f("trong ±0,5%% giá: mua %,.0f · bán %,.0f USDT (cần mỗi bên ≥ 20,000 USDT)",
                    d0(s05, "mua"), d0(s05, "ban")), mn < SO_LENH_MIN / 4);
        } else them(kt, "Sổ lệnh đủ dày", false, "Không lấy được sổ lệnh", true);
        if (phutFund != null)
            them(kt, "Không sát giờ funding", phutFund > FUNDING_PHUT, Fmt.f("còn %.0f phút tới funding (%+.4f%%) – giá hay giật quanh giờ này", phutFund, fr * 100), false);
        them(kt, "Volume 5 phút không cạn", vol5 >= VOL_TI_LE * tb5, Fmt.f("5 phút qua %,.0f USDT = %.0f%% mức trung bình 1 giờ (cần ≥ %.0f%%)",
                vol5, tb5 > 0 ? vol5 / tb5 * 100 : 0.0, VOL_TI_LE * 100), false);
        them(kt, "Không có cú giật bất thường", Math.abs(doi5) <= GIAT_5P, Fmt.f("5 phút qua giá đổi %+.2f%% (ngưỡng ±3.0%%)", doi5), false);
        if (ls != null) {
            boolean ok = Math.abs(d0(ls, "doi7_pct")) < BOM_SAP_7N && d0(ls, "tu_dinh_pct") > TU_DINH;
            them(kt, "Coin không trong đợt bơm/sập", ok, Fmt.f("7 ngày: %+.0f%% · cách đỉnh %d ngày: %+.0f%% – giai đoạn này hay có giật giá, thanh lý dây chuyền, sổ lệnh mỏng đột ngột",
                    d0(ls, "doi7_pct"), nd, d0(ls, "tu_dinh_pct")), true);
        }
        int hong = 0;
        boolean nang = false;
        for (Object o : kt) { Map<String, Object> x = m(o); if (!b(x, "ok")) hong++; if (b(x, "nang")) nang = true; }
        String muc, nhan;
        if (nang || hong >= 2) { muc = "khong"; nhan = "KHÔNG NÊN SCALP LÚC NÀY"; }
        else if (hong > 0) { muc = "can_than"; nhan = "CẨN THẬN – có 1 điều kiện chưa đạt"; }
        else { muc = "duoc"; nhan = "ĐỦ ĐIỀU KIỆN ĐỂ SCALP (không phải tín hiệu thắng)"; }

        // ---- dòng lệnh
        Map<String, Object> dl = dongLenh(ll(raw, "trades"));
        for (int w : new int[]{5, 15, 60}) {
            double mu = 0, ba = 0;
            for (int i = n - w; i < n; i++) mu += k.get(i)[6];
            for (int i = n - w; i < n; i++) ba += k.get(i)[5] - k.get(i)[6];
            dl.put("mua" + w + "p", mu);
            dl.put("ban" + w + "p", ba);
        }

        // ---- bối cảnh
        double d15 = 0, d60 = 0;
        for (int i = n - 15; i < n; i++) d15 += delta[i];
        for (int i = n - 60; i < n; i++) d60 += delta[i];
        double mc = sl != null ? d0(sl, "mat_can05") : 0.0;
        String[] yt = {e9[n - 1] > e21[n - 1] ? "EMA9 trên EMA21" : "EMA9 dưới EMA21", gia > vwap ? "giá trên VWAP 1 giờ" : "giá dưới VWAP 1 giờ",
                d15 > 0 ? "15 phút qua MUA chủ động nhiều hơn" : "15 phút qua BÁN chủ động nhiều hơn",
                mc > 0.2 ? "sổ lệnh nghiêng phía mua" : mc < -0.2 ? "sổ lệnh nghiêng phía bán" : "sổ lệnh cân bằng"};
        int diem = dau(e9[n - 1] - e21[n - 1]) + dau(gia - vwap) + dau(d15) + (mc > 0.2 ? 1 : mc < -0.2 ? -1 : 0);
        double z = sd > 0 ? (gia - vwap) / sd : 0.0;
        Map<String, Object> bc = map("diem", diem, "yeu_to", list((Object[]) yt), "z_vwap", z, "rsi", rsi,
                "nghieng", diem >= 3 ? "LONG" : diem <= -3 ? "SHORT" : "LƯỠNG LỰ", "keo_cang", Math.abs(z) > 2 ? "giá đã xa VWAP hơn 2σ – dễ giật ngược" : null);

        double h60 = -Double.MAX_VALUE, l60 = Double.MAX_VALUE;
        for (int i = n - 60; i < n; i++) { h60 = Math.max(h60, k.get(i)[2]); l60 = Math.min(l60, k.get(i)[3]); }
        List<Object> mucGia = list(map("ten", "VWAP 1h", "gia", vwap), map("ten", "VWAP +2σ", "gia", vwap + 2 * sd), map("ten", "VWAP −2σ", "gia", vwap - 2 * sd),
                map("ten", "Đỉnh 60 phút", "gia", h60), map("ten", "Đáy 60 phút", "gia", l60));
        if (sl != null) for (Object o : ll(sl, "tuong")) {
            Map<String, Object> w = m(o);
            mucGia.add(map("ten", ("mua".equals(s(w, "ben")) ? "Tường mua " : "Tường bán ") + Fmt.f("%,.0f", d0(w, "usdt") / 1000) + "k", "gia", d(w, "gia")));
        }
        List<Object> nenOut = new ArrayList<>(), vw = new ArrayList<>(), l9 = new ArrayList<>(), l21 = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            double[] x = k.get(i);
            nenOut.add(list((long) x[0], x[1], x[2], x[3], x[4], x[5]));
            vw.add(vwapS[i]); l9.add(e9[i]); l21.add(e21[i]);
        }
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("sym", raw.get("sym")); out.put("time", now); out.put("gia", gia); out.put("bid", bid); out.put("ask", ask); out.put("mid", mid);
        out.put("spread_pct", spread); out.put("mark", mk0 == null ? gia : (Double) mk0); out.put("so_lenh", sl); out.put("dong_lenh", dl);
        out.put("bien_dong", map("atr1m_pct", atr1, "atr5m_pct", atr5, "bien_do15_pct", bd15, "doi5_pct", doi5));
        out.put("phi", map("taker", ft, "maker", fm, "taker_khu_hoi_pct", phiT, "limit_khu_hoi_pct", phiL, "phi_tren_bien_dong_pct", atr1 > 0 ? phiT / atr1 * 100 : null));
        out.put("chi_bao", map("ema9", e9[n - 1], "ema21", e21[n - 1], "vwap", vwap, "sd", sd, "rsi7", rsi, "vol5", vol5, "tb5", tb5, "delta15", d15, "delta60", d60));
        out.put("funding", map("rate_pct", fr * 100, "next_ms", nft, "phut_con", phutFund));
        out.put("lich_su", ls); out.put("kiem_tra", kt); out.put("muc", muc); out.put("nhan", nhan); out.put("boi_canh", bc); out.put("muc_gia", mucGia);
        out.put("nen", nenOut); out.put("duong", map("vwap", vw, "ema9", l9, "ema21", l21)); out.put("cvd", cvd);
        out.put("loc", raw.get("loc")); out.put("von", cfg.get("von")); out.put("rui_ro_pct", cfg.get("rui_ro_pct"));
        return out;
    }

    static void them(List<Object> kt, String ten, boolean ok, String ct, boolean nang) {
        kt.add(map("ten", ten, "ok", ok, "chi_tiet", ct, "nang", nang && !ok));
    }

    /** exchangeInfo -> {sym: {tick, step, min_qty, min_notional}} cho hợp đồng vĩnh cửu USDT đang giao dịch. */
    public static Map<String, Object> boLoc(Map<String, Object> info) {
        Map<String, Object> out = new LinkedHashMap<>();
        List<Object> ss = ll(info, "symbols");
        if (ss == null) return out;
        for (Object o : ss) {
            Map<String, Object> s = m(o);
            if (!"PERPETUAL".equals(s(s, "contractType")) || !"TRADING".equals(s(s, "status")) || !"USDT".equals(s(s, "quoteAsset"))) continue;
            Map<String, Map<String, Object>> f = new HashMap<>();
            List<Object> fl = ll(s, "filters");
            if (fl != null) for (Object x : fl) f.put(s(m(x), "filterType"), m(x));
            Map<String, Object> pf = f.get("PRICE_FILTER"), lot = f.get("LOT_SIZE"), mn = f.get("MIN_NOTIONAL");
            Double notional = mn == null ? null : d(mn, "notional");
            out.put(s(s, "symbol"), map("tick", pf == null ? 0.0 : d0(pf, "tickSize"), "step", lot == null ? 0.0 : d0(lot, "stepSize"),
                    "min_qty", lot == null ? 0.0 : d0(lot, "minQty"), "min_notional", notional == null || notional == 0 ? 5.0 : notional));
        }
        return out;
    }

    /** Lấy dữ liệu công khai có bộ đệm (giống Scalper của bản Python). */
    public static final class Scalper {
        final Binance cli;
        final Map<String, Object[]> cache = new HashMap<>();
        public Scalper(Binance cli) { this.cli = cli; }

        interface Lay { Object lay(); }

        Object lay(String key, Lay fn, double han) {
            Object[] hit = cache.get(key);
            if (hit != null && (System.currentTimeMillis() - (Long) hit[0]) / 1000.0 < han) return hit[1];
            Object v;
            try { v = fn.lay(); }
            catch (RuntimeException e) { if (hit != null) return hit[1]; throw e; }
            cache.put(key, new Object[]{System.currentTimeMillis(), v});
            return v;
        }

        @SuppressWarnings("unchecked")
        public synchronized Map<String, Object> raw(final String sym) {
            Map<String, Object> loc = (Map<String, Object>) lay("loc", new Lay() { public Object lay() { return boLoc(cli.exchangeInfo()); } }, 3600);
            if (!loc.containsKey(sym)) throw new IllegalArgumentException(sym + " không có hợp đồng vĩnh cửu USDT đang giao dịch trên Binance");
            if (cache.size() > 60) { Object[] l = cache.get("loc"); cache.clear(); cache.put("loc", l); }
            return map("sym", sym, "now", System.currentTimeMillis(), "loc", loc.get(sym),
                    "k1m", lay("k1m" + sym, new Lay() { public Object lay() { return cli.klines(sym, "1m", 240); } }, 5),
                    "k1d", lay("k1d" + sym, new Lay() { public Object lay() { return cli.klines(sym, "1d", 31); } }, 600),
                    "depth", lay("depth" + sym, new Lay() { public Object lay() { return cli.depth(sym, 100); } }, 2),
                    "trades", lay("trades" + sym, new Lay() { public Object lay() { return cli.aggTrades(sym, 500); } }, 8),
                    "prem", lay("prem" + sym, new Lay() { public Object lay() { return cli.premiumIndex(sym); } }, 30));
        }

        public Map<String, Object> phanTich(String sym, Map<String, Object> cfg) { return tinh(raw(sym), cfg); }
    }
}
