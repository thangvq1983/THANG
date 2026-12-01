package vn.thang.quet6.engine;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.Calendar;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TimeZone;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import vn.thang.quet6.engine.Ind.Candle;

/**
 * CHUYÊN GIA THƯỜNG TRỰC – chép đúng logic vang/chuyen_gia.py (bản máy tính). Kiểm tra khớp bằng ParityExpertTest.
 * Theo xu hướng lớn (nến ngày), chỉ vào khi nhịp hồi thất bại (nến 4h đóng lại qua EMA50 4h); SL sau đỉnh/đáy 24h + 0,5 ATR;
 * TP 2R; khối lượng theo % rủi ro (đã trừ phí). Chỉ dùng nến ĐÃ ĐÓNG.
 */
public final class Expert {
    private Expert() {
    }

    public static final long H = 3600000L;
    static final double RR = 2.0, SL_BUFFER_ATR = 0.5, SL_MIN_ATR = 1.0, CHASE_ATR = 0.5;
    public static final String[][] ASSETS = {{"XAUUSDT", "Vàng", "vang"}, {"BTCUSDT", "Bitcoin", "crypto"},
            {"ETHUSDT", "Ethereum", "crypto"}, {"BNBUSDT", "BNB", "crypto"}, {"SOLUSDT", "Solana", "crypto"}};

    /** Luật thời gian (null = không áp dụng). */
    public static final class Rules {
        public boolean weekend;
        public Integer friHour, monHour;
        public int newsHours = 3;

        public static Rules of(String kind) {
            Rules r = new Rules();
            if ("vang".equals(kind)) {
                r.weekend = true;
                r.friHour = 17;
                r.monHour = 1;
            }
            return r;
        }
    }

    /** Rủi ro: vốn, % rủi ro, phí, trượt giá, giới hạn ký quỹ, đòn bẩy tối đa. */
    public static final class Risk {
        public double capital = 1000, riskPct = 1.0, feePct = 0.05, slipPct = 0.01, marginCapPct = 33, maxLev = 20;
    }

    public static final class Event {
        public final long t;
        public final String name;

        public Event(long t, String name) {
            this.t = t;
            this.name = name;
        }
    }

    // ------------------------------------------------------------------ chỉ báo (giống vang/analysis.py)
    static double[] ema(double[] v, int n) {
        double[] out = new double[v.length];
        double k = 2.0 / (n + 1);
        for (int j = 0; j < v.length; j++) out[j] = j == 0 ? v[0] : out[j - 1] + k * (v[j] - out[j - 1]);
        return out;
    }

    static double[] atr(List<Candle> c, int n) {
        double[] tr = new double[c.size()];
        for (int j = 0; j < c.size(); j++) {
            Candle x = c.get(j);
            if (j == 0) {
                tr[j] = x.h - x.l;
            } else {
                double pc = c.get(j - 1).c;
                tr[j] = Math.max(x.h - x.l, Math.max(Math.abs(x.h - pc), Math.abs(x.l - pc)));
            }
        }
        return ema(tr, 2 * n - 1);
    }

    static int sign(double x) {
        return x > 0 ? 1 : x < 0 ? -1 : 0;
    }

    static int[] trendScore(double[] dcl, double[] e50, double[] e200, int j) {
        if (j < 0) return new int[]{0, 0, 0, 0};
        int d1 = j < 199 ? 0 : (e50[j] > e200[j] ? 1 : -1);
        int m20 = j < 20 ? 0 : sign(dcl[j] - dcl[j - 20]);
        int m60 = j < 60 ? 0 : sign(dcl[j] - dcl[j - 60]);
        return new int[]{2 * d1 + m20 + m60, 2 * d1, m20, m60};
    }

    static String h4State(double[] h4c, double[] e50, int j4, int primary) {
        if (primary == 0 || j4 < 51) return null;
        int now = sign(h4c[j4] - e50[j4]), prev = sign(h4c[j4 - 1] - e50[j4 - 1]);
        if (now == primary && prev == -primary) return "KICH_HOAT";
        if (now == -primary) return "CHO_KICH_HOAT";
        return "CHO_NHIP_HOI";
    }

    static double structStop(List<Candle> k1h, int i, int dir, double atr, double entry) {
        int a = Math.max(0, i - 23);
        if (dir < 0) {
            double hi = -Double.MAX_VALUE;
            for (int j = a; j <= i; j++) hi = Math.max(hi, k1h.get(j).h);
            return Math.max(hi + SL_BUFFER_ATR * atr, entry + SL_MIN_ATR * atr);
        }
        double lo = Double.MAX_VALUE;
        for (int j = a; j <= i; j++) lo = Math.min(lo, k1h.get(j).l);
        return Math.min(lo - SL_BUFFER_ATR * atr, entry - SL_MIN_ATR * atr);
    }

    public static Map<String, Object> planSl(int dir, double entry, double sl, Risk r, double step, double mmr) {
        double dist = Math.abs(entry - sl);
        if (dist == 0 || entry == 0) return null;
        double cost = 2 * (r.feePct + r.slipPct) / 100;
        double riskUsd = r.capital * r.riskPct / 100;
        double qty = Math.floor(riskUsd / (dist + entry * cost) / step + 1e-9) * step;
        double cap = r.capital * r.marginCapPct / 100;
        boolean giam = false;
        if (qty * entry / r.maxLev > cap) {
            qty = Math.floor(cap * r.maxLev / entry / step + 1e-9) * step;
            giam = true;
        }
        if (qty <= 0) return null;
        qty = Math.round(qty * 1e8) / 1e8;
        double notional = qty * entry;
        int lev = (int) Math.max(1, Math.min(r.maxLev, Math.ceil(notional / cap - 1e-9)));
        double liq = dir > 0 ? entry * (1 - 1.0 / lev) / (1 - mmr) : entry * (1 + 1.0 / lev) / (1 + mmr);
        Map<String, Object> m = new LinkedHashMap<String, Object>();
        m.put("huong", dir > 0 ? "LONG" : "SHORT");
        m.put("vao", entry);
        m.put("sl", sl);
        m.put("tp", entry + dir * RR * dist);
        m.put("rr", RR);
        m.put("rui_ro_pct_gia", dist / entry * 100);
        m.put("kl", qty);
        m.put("gia_tri_usdt", notional);
        m.put("don_bay", lev);
        m.put("ky_quy_usdt", notional / lev);
        m.put("rui_ro_usdt", qty * dist + notional * cost);
        m.put("loi_muc_tieu_usdt", qty * RR * dist - notional * cost);
        m.put("gia_thanh_ly_uoc_tinh", liq);
        m.put("thanh_ly_an_toan", dir > 0 ? liq < sl : liq > sl);
        m.put("giam_khoi_luong", giam);
        return m;
    }

    // ------------------------------------------------------------------ thời gian
    static int wday(long t) {           // 0 = thứ 2 ... 6 = Chủ nhật (giống Python)
        Calendar c = Calendar.getInstance(TimeZone.getTimeZone("UTC"));
        c.setTimeInMillis(t);
        return (c.get(Calendar.DAY_OF_WEEK) + 5) % 7;
    }

    static int hourUtc(long t) {
        return (int) ((t / H) % 24);
    }

    public static List<String> blocked(long t, List<Event> events, Rules r) {
        List<String> why = new ArrayList<String>();
        int w = wday(t), h = hourUtc(t);
        if (r.weekend && w >= 5) why.add("cuối tuần – thị trường vàng thế giới đóng cửa, giá Binance gần như đứng yên rồi nhảy khi mở cửa");
        if (r.friHour != null && w == 4 && h >= r.friHour) why.add("chiều tối thứ 6 – sắp đóng cửa cuối tuần");
        if (r.monHour != null && w == 0 && h < r.monHour) why.add("vừa mở cửa đầu tuần – giá còn nhảy");
        for (Event e : events) {
            if (Math.abs(t - e.t) <= r.newsHours * H) {
                why.add("trong ±" + r.newsHours + " giờ quanh tin: " + e.name);
                break;
            }
        }
        return why;
    }

    static boolean usDst(int y, int m, int d) {
        Calendar c = Calendar.getInstance(TimeZone.getTimeZone("UTC"));
        c.clear();
        c.set(y, Calendar.MARCH, 1);
        int start = 1 + (8 - c.get(Calendar.DAY_OF_WEEK)) % 7 + 7;          // CN thứ 2 của tháng 3
        c.set(y, Calendar.NOVEMBER, 1);
        int end = 1 + (8 - c.get(Calendar.DAY_OF_WEEK)) % 7;                 // CN đầu tiên của tháng 11
        int md = m * 100 + d;
        return md >= 300 + start && md < 1100 + end;
    }

    public static long nyToUtc(int y, int m, int d, int hh, int mm) {
        Calendar c = Calendar.getInstance(TimeZone.getTimeZone("UTC"));
        c.clear();
        c.set(y, m - 1, d, hh, mm, 0);
        return c.getTimeInMillis() + (usDst(y, m, d) ? 4 : 5) * H;
    }

    public static List<Event> nfpEstimates(long now, int months) {
        List<Event> out = new ArrayList<Event>();
        Calendar c = Calendar.getInstance(TimeZone.getTimeZone("UTC"));
        c.setTimeInMillis(now);
        int y = c.get(Calendar.YEAR), m0 = c.get(Calendar.MONTH);
        for (int k = -1; k < months; k++) {
            int idx = m0 + k;
            int yy = y + fdiv(idx, 12), mm = fmod(idx, 12);
            Calendar f = Calendar.getInstance(TimeZone.getTimeZone("UTC"));
            f.clear();
            f.set(yy, mm, 1);
            int wd = (f.get(Calendar.DAY_OF_WEEK) + 5) % 7;
            int day = 1 + fmod(4 - wd, 7);
            out.add(new Event(nyToUtc(yy, mm + 1, day, 8, 30), "Bảng lương NFP (ước tính – kiểm tra lại)"));
        }
        return out;
    }

    static int fdiv(int a, int b) {          // Math.floorDiv không có trong thư viện Android 23
        int q = a / b;
        return (a % b != 0 && ((a < 0) != (b < 0))) ? q - 1 : q;
    }

    static int fmod(int a, int b) {
        return a - fdiv(a, b) * b;
    }

    static final String[] MONTHS = {"january", "february", "march", "april", "may", "june", "july", "august", "september",
            "october", "november", "december"};

    static int monthOf(String s) {
        s = s.trim().toLowerCase(Locale.ROOT);
        for (int k = 0; k < 12; k++) if (MONTHS[k].equals(s) || MONTHS[k].substring(0, 3).equals(s)) return k + 1;
        return 0;
    }

    /** Trang lịch FOMC của Fed -> thời điểm công bố (14:00 New York, ngày cuối kỳ họp). */
    public static List<Event> parseFomc(String html) {
        List<Event> out = new ArrayList<Event>();
        Matcher yr = Pattern.compile("<h4>.*?(\\d{4}) FOMC Meetings.*?</h4>(.*?)(?=<h4>|\\z)", Pattern.DOTALL).matcher(html);
        Pattern p = Pattern.compile("fomc-meeting__month[^>]*>\\s*<strong>([^<]+)</strong>.*?fomc-meeting__date[^>]*>([^<]+)<", Pattern.DOTALL);
        while (yr.find()) {
            int y = Integer.parseInt(yr.group(1));
            Matcher mm = p.matcher(yr.group(2));
            while (mm.find()) {
                String mon = mm.group(1), days = mm.group(2);
                if (days.toLowerCase(Locale.ROOT).contains("notation") || days.toLowerCase(Locale.ROOT).contains("unscheduled")) continue;
                String[] parts = mon.split("/");
                int m = monthOf(parts[parts.length - 1]);
                Matcher dn = Pattern.compile("\\d+").matcher(days);
                int d = 0;
                while (dn.find()) d = Integer.parseInt(dn.group());
                if (m == 0 || d == 0) continue;
                out.add(new Event(nyToUtc(y, m, d, 14, 0), "FOMC – quyết định lãi suất" + (days.contains("*") ? " + dự báo kinh tế" : "")));
            }
        }
        return out;
    }

    // ------------------------------------------------------------------ phân tích một tài sản
    public static Map<String, Object> analyze(String sym, String name, List<Candle> k1h, List<Candle> k4h, List<Candle> k1d,
                                              double price, long now, List<Event> events, Rules rules, Risk risk,
                                              double step, double mmr) {
        Map<String, Object> out = new LinkedHashMap<String, Object>();
        List<String> notes = new ArrayList<String>(), warns = new ArrayList<String>();
        out.put("sym", sym);
        out.put("ten", name);
        out.put("gia", price);
        out.put("time", now);
        if (k1h.size() < 60 || k4h.size() < 60 || k1d.size() < 30) {
            out.put("huong", null);
            out.put("trang_thai", "THIẾU DỮ LIỆU");
            out.put("ket_luan", "Chưa đủ dữ liệu để đánh giá");
            out.put("ke_hoach", null);
            out.put("diem", 0);
            out.put("ghi_chu", notes);
            out.put("canh_bao", warns);
            return out;
        }
        double[] dcl = Ind.closes(k1d);
        double[] e50d = ema(dcl, 50), e200d = ema(dcl, 200);
        int[] ts = trendScore(dcl, e50d, e200d, k1d.size() - 1);
        int score = ts[0];
        int primary = Math.abs(score) >= 3 ? sign(score) : 0;
        double[] h4c = Ind.closes(k4h);
        double[] e50h4 = ema(h4c, 50);
        int j4 = k4h.size() - 1;
        String state = h4State(h4c, e50h4, j4, primary);
        double[] a = atr(k1h, 14);
        double atrV = a[a.length - 1];
        double hi24 = -Double.MAX_VALUE, lo24 = Double.MAX_VALUE;
        for (int j = Math.max(0, k1h.size() - 24); j < k1h.size(); j++) {
            hi24 = Math.max(hi24, k1h.get(j).h);
            lo24 = Math.min(lo24, k1h.get(j).l);
        }
        out.put("diem", score);
        Map<String, Object> parts = new LinkedHashMap<String, Object>();
        parts.put("ema_ngay", ts[1]);
        parts.put("dong_luc_20n", ts[2]);
        parts.put("dong_luc_60n", ts[3]);
        out.put("thanh_phan", parts);
        out.put("atr_1h", atrV);
        out.put("ema50_h4", e50h4[j4]);
        out.put("nen_h4_dong", h4c[j4]);
        out.put("nen_h4_luc", k4h.get(j4).t + 4 * H);
        out.put("huong", primary == 0 ? null : primary > 0 ? "LONG" : "SHORT");
        out.put("dinh_24h", hi24);
        out.put("day_24h", lo24);
        String side = primary > 0 ? "LONG" : "SHORT", ba = primary > 0 ? "trên" : "dưới";
        Map<String, Object> plan = null;
        int i = k1h.size() - 1;
        if (primary == 0) {
            out.put("trang_thai", "ĐỨNG NGOÀI");
            out.put("ket_luan", "Xu hướng lớn không rõ (điểm " + (score > 0 ? "+" : "") + score + "/4) – đứng ngoài");
        } else if ("KICH_HOAT".equals(state)) {
            double entry = h4c[j4];
            double sl = structStop(k1h, i, primary, atrV, entry);
            plan = planSl(primary, entry, sl, risk, step, mmr);
            double move = atrV != 0 ? (price - entry) * primary / atrV : 0;
            boolean hit = (price - sl) * primary <= 0;
            if (hit) {
                out.put("trang_thai", "ĐÃ HỦY");
                out.put("ket_luan", side + " đã kích hoạt nhưng giá đã chạm mức cắt lỗ – bỏ");
            } else if (move > CHASE_ATR) {
                out.put("trang_thai", "ĐÃ CHẠY XA");
                out.put("ket_luan", side + " đã kích hoạt, giá đi " + String.format(Locale.US, "%.1f", move) + " ATR – không đuổi lệnh, chờ cơ hội sau");
            } else {
                out.put("trang_thai", "CÓ THỂ VÀO");
                out.put("ket_luan", side + " NGAY – nhịp hồi vừa thất bại (nến 4h đóng " + ba + " EMA50)");
            }
            out.put("lech_atr", Math.round(move * 100) / 100.0);
        } else if ("CHO_KICH_HOAT".equals(state)) {
            double trig = e50h4[j4];
            double sl = structStop(k1h, i, primary, atrV, trig);
            plan = planSl(primary, trig, sl, risk, step, mmr);
            out.put("trang_thai", "CHỜ KÍCH HOẠT");
            out.put("kich_hoat", trig);
            out.put("ket_luan", side + " khi nến 4h đóng " + ba + " " + fmt(trig) + " (EMA50 4h) – đang có nhịp hồi ngược xu hướng");
            if (plan != null) notes.add("Hủy kế hoạch nếu giá vượt " + fmt((Double) plan.get("sl")) + " trước khi kích hoạt (nhịp hồi mạnh hơn dự kiến)");
        } else {
            out.put("trang_thai", "CHỜ NHỊP HỒI");
            out.put("ket_luan", "Xu hướng " + side + " đang chạy – không " + (primary > 0 ? "mua" : "bán") + " đuổi; chờ giá hồi qua EMA50 4h ("
                    + fmt(e50h4[j4]) + ") rồi thất bại");
        }
        out.put("ke_hoach", plan);
        if (primary != 0) {
            List<String> why = blocked(now, events, rules);
            if (!why.isEmpty()) {
                warns.addAll(why);
                if ("CÓ THỂ VÀO".equals(out.get("trang_thai"))) out.put("trang_thai", "KHÔNG VÀO LÚC NÀY");
            }
            for (Event e : events) {
                if (e.t - now >= 0 && e.t - now <= 72 * H && e.name.contains("FOMC")) {
                    warns.add("FOMC trong 72 giờ tới – giảm khối lượng hoặc đóng lệnh trước giờ công bố");
                    break;
                }
            }
        }
        out.put("ghi_chu", notes);
        out.put("canh_bao", warns);
        return out;
    }

    static String fmt(double v) {
        double a = Math.abs(v);
        return String.format(Locale.US, a >= 100 ? "%,.2f" : a >= 1 ? "%,.4f" : "%.6f", v);
    }

    // ------------------------------------------------------------------ chọn lệnh ưu tiên + độ tin cậy
    static final List<String> RANK = java.util.Arrays.asList("CÓ THỂ VÀO", "CHỜ KÍCH HOẠT", "KHÔNG VÀO LÚC NÀY", "ĐÃ CHẠY XA",
            "CHỜ NHỊP HỒI", "ĐÃ HỦY", "ĐỨNG NGOÀI", "THIẾU DỮ LIỆU");
    static final List<String> TIN_CAY = java.util.Arrays.asList("TRUNG BÌNH", "THẤP", "CHƯA KIỂM CHỨNG");

    public static String confidence(List<Object> rows) {
        if (rows == null || rows.isEmpty()) return "CHƯA KIỂM CHỨNG";
        for (Object o : rows) {
            Map<String, Object> st = Json.map(Json.list(o).get(1));
            Object r = st.get("tb_R"), n = st.get("so_lenh");
            if (r == null || Json.num(r) <= 0 || n == null || Json.num(n) < 10) return "THẤP";
        }
        return "TRUNG BÌNH";
    }

    public static String pick(List<Map<String, Object>> rows) {
        List<Map<String, Object>> c = new ArrayList<Map<String, Object>>();
        for (Map<String, Object> r : rows) {
            Object st = r.get("trang_thai");
            if (r.get("ke_hoach") != null && ("CÓ THỂ VÀO".equals(st) || "CHỜ KÍCH HOẠT".equals(st))) c.add(r);
        }
        if (c.isEmpty()) return null;
        Collections.sort(c, new Comparator<Map<String, Object>>() {
            @Override
            public int compare(Map<String, Object> a, Map<String, Object> b) {
                int x = RANK.indexOf(a.get("trang_thai")) - RANK.indexOf(b.get("trang_thai"));
                if (x != 0) return x;
                int ta = TIN_CAY.indexOf(a.get("do_tin_cay")), tb = TIN_CAY.indexOf(b.get("do_tin_cay"));
                x = (ta < 0 ? 2 : ta) - (tb < 0 ? 2 : tb);
                if (x != 0) return x;
                return Double.compare(Json.num(Json.map(a.get("ke_hoach")).get("rui_ro_pct_gia")),
                        Json.num(Json.map(b.get("ke_hoach")).get("rui_ro_pct_gia")));
            }
        });
        return (String) c.get(0).get("sym");
    }

    public static String summary(List<Map<String, Object>> rows, String picked) {
        if (picked != null) {
            for (Map<String, Object> r : rows) {
                if (picked.equals(r.get("sym")))
                    return "Ưu tiên: " + r.get("ket_luan") + " – chỉ vào MỘT lệnh này (các tài sản khác chạy cùng chiều, tránh nhân rủi ro)";
            }
        }
        for (Map<String, Object> r : rows) {
            if ("CHỜ NHỊP HỒI".equals(r.get("trang_thai")))
                return "Chưa có điểm vào: xu hướng đang chạy, chờ nhịp hồi rồi thất bại – không đuổi lệnh";
        }
        return "Đứng ngoài: chưa có tài sản nào đủ điều kiện";
    }

    // ------------------------------------------------------------------ chạy đủ 5 tài sản (dùng trong ứng dụng)
    private static List<Event> fomcCache = null;
    private static long fomcAt = 0;

    static String httpText(String url) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(20000);
        c.setReadTimeout(30000);
        try {
            if (c.getResponseCode() != 200) throw new IOException("HTTP " + c.getResponseCode());
            InputStream in = c.getInputStream();
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            byte[] buf = new byte[16384];
            int n;
            while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
            in.close();
            return new String(bo.toByteArray(), "UTF-8");
        } finally {
            c.disconnect();
        }
    }

    static synchronized List<Event> events(long now, List<String> errs) {
        if (fomcCache == null || now - fomcAt > 24 * H) {
            try {
                List<Event> f = parseFomc(httpText("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"));
                if (!f.isEmpty()) {
                    fomcCache = f;
                    fomcAt = now;
                }
            } catch (IOException e) {
                errs.add("Không tải được lịch FOMC (" + e.getMessage() + ") – chỉ dùng NFP ước tính");
            }
        }
        List<Event> ev = new ArrayList<Event>();
        if (fomcCache != null) ev.addAll(fomcCache);
        ev.addAll(nfpEstimates(now, 3));
        return ev;
    }

    /** Phân tích đủ 5 tài sản. stats: kết quả kiểm chứng (assets/chuyen_gia_kiem_chung.json). */
    public static Map<String, Object> runAll(Scanner sc, Config cfg, Map<String, Object> stats) throws IOException, InterruptedException {
        long now = System.currentTimeMillis();
        List<String> errs = new ArrayList<String>();
        List<Event> ev = events(now, errs);
        Risk risk = new Risk();
        risk.capital = cfg.capital;
        risk.riskPct = cfg.riskPct;
        Map<String, Double> steps = sc.stepSizes();
        List<Map<String, Object>> rows = new ArrayList<Map<String, Object>>();
        for (String[] a : ASSETS) {
            String sym = a[0];
            try {
                List<Candle> k1h = Scanner.parseKlines(sc.fetch("/fapi/v1/klines", sym, "1h", 500, 5), now, 1000);
                List<Candle> k4h = Scanner.parseKlines(sc.fetch("/fapi/v1/klines", sym, "4h", 500, 5), now, 1000);
                List<Candle> k1d = Scanner.parseKlines(sc.fetch("/fapi/v1/klines", sym, "1d", 1000, 5), now, 1000);
                double price = sc.lastPrice(sym);
                Double step = steps.get(sym);
                Map<String, Object> r = analyze(sym, a[1], k1h, k4h, k1d, price, now, ev, Rules.of(a[2]), risk,
                        step == null ? 0.001 : step, 0.025);
                List<Object> st = stats == null ? null : (List<Object>) stats.get(sym);
                r.put("kiem_chung", st);
                r.put("do_tin_cay", confidence(st));
                rows.add(r);
            } catch (IOException e) {
                errs.add(sym + ": " + e.getMessage());
            }
        }
        String chon = pick(rows);
        Map<String, Object> out = new LinkedHashMap<String, Object>();
        out.put("time", now);
        out.put("rows", rows);
        out.put("chon", chon);
        out.put("tom_tat", summary(rows, chon));
        out.put("loi", errs);
        return out;
    }
}
