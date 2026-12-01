package vn.thang.quet6.engine;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.zip.GZIPInputStream;

import vn.thang.quet6.engine.Ind.Candle;

/**
 * Quét 6 tiêu chí: chỉ API công khai Binance USDⓈ-M Futures (KHÔNG cần API key, KHÔNG đặt lệnh).
 * Tôn trọng giới hạn tần suất (theo dõi X-MBX-USED-WEIGHT-1M, nghỉ giữa request, chờ Retry-After khi 429/418),
 * tự chuyển sang địa chỉ dự phòng khi bị chặn theo khu vực (HTTP 451), có bộ nhớ đệm cho nến khung lớn.
 */
public final class Scanner {
    public static final class BinanceException extends IOException {
        public BinanceException(String m) {
            super(m);
        }
    }

    public interface Progress {
        void on(String message);
    }

    private final Config cfg;
    private String base;
    private final Object lock = new Object();
    private int usedWeight;
    private long windowStart;
    private long pauseUntil;
    public int requests;
    public long bytes;
    private final Map<String, Object[]> cache = new HashMap<String, Object[]>();   // key -> {thời điểm, dữ liệu}
    // nến đã đóng theo "SYM|khung" và OI theo "SYM" – các lượt sau chỉ tải phần mới rồi ghép vào
    private final Map<String, List<Candle>> kc = new HashMap<String, List<Candle>>();
    private final Map<String, List<double[]>> oc = new HashMap<String, List<double[]>>();
    // /futures/data/*: Binance giới hạn ~1000 request / 5 phút / IP -> tự giữ dưới 900
    private final java.util.ArrayDeque<Long> dataCalls = new java.util.ArrayDeque<Long>();
    private static final int DATA_LIMIT_5M = 900;

    public Scanner(Config cfg) {
        this.cfg = cfg;
        this.base = cfg.baseUrl;
    }

    public String base() {
        return base;
    }

    // ------------------------------------------------------------------ lưu / đọc dữ liệu nến (để app bị tắt cũng không phải tải lại từ đầu)
    private static final int CACHE_VER = 1;

    public void saveCache(java.io.File f) throws IOException {
        java.io.File tmp = new java.io.File(f.getPath() + ".tmp");
        java.io.DataOutputStream o = new java.io.DataOutputStream(new java.io.BufferedOutputStream(
                new java.util.zip.GZIPOutputStream(new java.io.FileOutputStream(tmp)), 65536));
        try {
            o.writeInt(CACHE_VER);
            o.writeInt(cfg.candles);
            synchronized (kc) {
                o.writeInt(kc.size());
                for (Map.Entry<String, List<Candle>> e : kc.entrySet()) {
                    o.writeUTF(e.getKey());
                    o.writeInt(e.getValue().size());
                    for (Candle c : e.getValue()) {
                        o.writeLong(c.t);
                        o.writeDouble(c.o);
                        o.writeDouble(c.h);
                        o.writeDouble(c.l);
                        o.writeDouble(c.c);
                        o.writeDouble(c.v);
                        o.writeLong(c.closeT);
                    }
                }
            }
            synchronized (oc) {
                o.writeInt(oc.size());
                for (Map.Entry<String, List<double[]>> e : oc.entrySet()) {
                    o.writeUTF(e.getKey());
                    o.writeInt(e.getValue().size());
                    for (double[] x : e.getValue()) {
                        o.writeDouble(x[0]);
                        o.writeDouble(x[1]);
                    }
                }
            }
        } finally {
            o.close();
        }
        if (!tmp.renameTo(f)) throw new IOException("Không lưu được bộ nhớ đệm");
    }

    /** Đọc dữ liệu đã lưu (bỏ qua nếu hỏng / khác phiên bản / quá cũ – khi đó lượt sau tải lại đủ). */
    public void loadCache(java.io.File f) {
        if (!f.exists() || System.currentTimeMillis() - f.lastModified() > 3 * 86400000L) return;
        java.io.DataInputStream in = null;
        try {
            in = new java.io.DataInputStream(new java.io.BufferedInputStream(
                    new java.util.zip.GZIPInputStream(new java.io.FileInputStream(f)), 65536));
            if (in.readInt() != CACHE_VER || in.readInt() != cfg.candles) return;
            Map<String, List<Candle>> k = new HashMap<String, List<Candle>>();
            int nk = in.readInt();
            for (int i = 0; i < nk; i++) {
                String key = in.readUTF();
                int n = in.readInt();
                List<Candle> l = new ArrayList<Candle>(n);
                for (int j = 0; j < n; j++)
                    l.add(new Candle(in.readLong(), in.readDouble(), in.readDouble(), in.readDouble(), in.readDouble(),
                            in.readDouble(), in.readLong()));
                k.put(key, l);
            }
            Map<String, List<double[]>> o = new HashMap<String, List<double[]>>();
            int no = in.readInt();
            for (int i = 0; i < no; i++) {
                String key = in.readUTF();
                int n = in.readInt();
                List<double[]> l = new ArrayList<double[]>(n);
                for (int j = 0; j < n; j++) l.add(new double[]{in.readDouble(), in.readDouble()});
                o.put(key, l);
            }
            synchronized (kc) {
                kc.putAll(k);
            }
            synchronized (oc) {
                oc.putAll(o);
            }
        } catch (Exception ignored) {
        } finally {
            if (in != null) try {
                in.close();
            } catch (IOException ignored) {
            }
        }
    }

    public int cachedSeries() {
        synchronized (kc) {
            return kc.size();
        }
    }

    // ------------------------------------------------------------------ HTTP
    private void waitWeight(int w) throws InterruptedException {
        double max = 2400 * cfg.weightPct / 100;
        while (true) {
            long wait;
            synchronized (lock) {
                long now = System.currentTimeMillis();
                if (now - windowStart > 60000) {
                    usedWeight = 0;
                    windowStart = now;
                }
                wait = Math.max(pauseUntil - now, 0);
                if (wait == 0 && usedWeight + w > max) wait = 60000 - (now - windowStart) + 500;
                if (wait == 0) {
                    usedWeight += w;
                    return;
                }
            }
            Thread.sleep(Math.min(wait, 61000));
        }
    }

    private void waitData() throws InterruptedException {
        while (true) {
            long wait;
            synchronized (dataCalls) {
                long now = System.currentTimeMillis();
                while (!dataCalls.isEmpty() && now - dataCalls.peekFirst() > 300000) dataCalls.pollFirst();
                if (dataCalls.size() < DATA_LIMIT_5M) {
                    dataCalls.addLast(now);
                    return;
                }
                wait = 300000 - (now - dataCalls.peekFirst()) + 200;
            }
            Thread.sleep(Math.min(Math.max(wait, 50), 30000));
        }
    }

    private static String readAll(InputStream in) throws IOException {
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        byte[] buf = new byte[16384];
        int n;
        while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
        in.close();
        return new String(bo.toByteArray(), "UTF-8");
    }

    private Object get(String path, Map<String, String> params, int weight, long ttlMs) throws IOException, InterruptedException {
        StringBuilder q = new StringBuilder();
        if (params != null) {
            for (Map.Entry<String, String> e : params.entrySet()) {
                q.append(q.length() == 0 ? '?' : '&').append(e.getKey()).append('=')
                        .append(URLEncoder.encode(e.getValue(), "UTF-8"));
            }
        }
        String key = path + q;
        if (ttlMs > 0) {
            synchronized (cache) {
                Object[] hit = cache.get(key);
                if (hit != null && System.currentTimeMillis() - (Long) hit[0] < ttlMs) return hit[1];
            }
        }
        Exception last = null;
        boolean dataApi = path.startsWith("/futures/data/");
        for (int attempt = 1; attempt <= cfg.retries; attempt++) {
            if (dataApi) waitData();
            waitWeight(weight);
            Thread.sleep(cfg.pauseMs);
            String cur = base;
            HttpURLConnection c = null;
            try {
                c = (HttpURLConnection) new URL(cur + key).openConnection();
                c.setConnectTimeout(cfg.timeoutMs);
                c.setReadTimeout(cfg.timeoutMs);
                c.setRequestProperty("Accept-Encoding", "gzip");
                c.setRequestProperty("User-Agent", "quet6-android/1.0");
                int code = c.getResponseCode();
                synchronized (lock) {
                    requests++;
                    String uw = c.getHeaderField("X-MBX-USED-WEIGHT-1M");
                    if (uw != null) {
                        try {
                            usedWeight = Math.max(usedWeight, Integer.parseInt(uw.trim()));
                        } catch (NumberFormatException ignored) {
                        }
                    }
                }
                if (code == 200) {
                    final long[] got = {0};
                    InputStream in = new java.io.FilterInputStream(c.getInputStream()) {   // đếm số byte thật tải qua mạng
                        @Override
                        public int read() throws IOException {
                            int b = super.read();
                            if (b >= 0) got[0]++;
                            return b;
                        }

                        @Override
                        public int read(byte[] b, int off, int len) throws IOException {
                            int n = super.read(b, off, len);
                            if (n > 0) got[0] += n;
                            return n;
                        }
                    };
                    if ("gzip".equalsIgnoreCase(c.getContentEncoding())) in = new GZIPInputStream(in);
                    String body = readAll(in);
                    synchronized (lock) {
                        bytes += got[0];
                    }
                    Object data = Json.parse(body);
                    if (ttlMs > 0) {
                        synchronized (cache) {
                            cache.put(key, new Object[]{System.currentTimeMillis(), data});
                        }
                    }
                    return data;
                }
                if (code == 451 && cfg.fallbackUrl != null && !cfg.fallbackUrl.equals(cur)) {
                    synchronized (lock) {
                        base = cfg.fallbackUrl;
                    }
                    continue;
                }
                if (code == 429 || code == 418) {
                    int ra = 60;
                    try {
                        ra = Integer.parseInt(c.getHeaderField("Retry-After").trim());
                    } catch (Exception ignored) {
                    }
                    if (ra > 300)
                        throw new BinanceException("Binance tạm chặn địa chỉ IP này " + (ra / 60) + " phút (HTTP " + code
                                + ") – hãy giảm tần suất quét rồi thử lại sau");
                    synchronized (lock) {
                        pauseUntil = System.currentTimeMillis() + ra * 1000L;
                    }
                    last = new BinanceException("HTTP " + code);
                    continue;
                }
                if (code >= 500) {
                    last = new BinanceException("HTTP " + code);
                    Thread.sleep(Math.min(30000, 1000L << attempt));
                    continue;
                }
                if (code == 451) throw new BinanceException("Binance chặn truy cập từ khu vực này (HTTP 451)");
                throw new BinanceException("HTTP " + code + " " + path);
            } catch (BinanceException e) {
                throw e;
            } catch (IOException e) {
                last = e;
                Thread.sleep(Math.min(30000, 1000L << attempt));
            } finally {
                if (c != null) c.disconnect();
            }
        }
        throw new BinanceException("Không lấy được " + path + " sau " + cfg.retries + " lần thử: " +
                (last == null ? "" : last.getMessage()));
    }

    private static Map<String, String> p(String... kv) {
        Map<String, String> m = new LinkedHashMap<String, String>();
        for (int i = 0; i + 1 < kv.length; i += 2) m.put(kv[i], kv[i + 1]);
        return m;
    }

    /** Nến API -> nến ĐÃ ĐÓNG (bỏ nến đang chạy), giữ n nến cuối. */
    public static List<Candle> parseKlines(Object raw, long nowMs, int n) {
        List<Candle> out = new ArrayList<Candle>();
        for (Object o : Json.list(raw)) {
            List<Object> k = Json.list(o);
            if (k.size() < 7) continue;
            long closeT = (long) Json.num(k.get(6));
            if (closeT >= nowMs) continue;
            out.add(new Candle((long) Json.num(k.get(0)), Json.num(k.get(1)), Json.num(k.get(2)), Json.num(k.get(3)),
                    Json.num(k.get(4)), Json.num(k.get(5)), closeT));
        }
        return out.size() > n ? new ArrayList<Candle>(out.subList(out.size() - n, out.size())) : out;
    }

    static long intervalMs(String tf) {
        if (tf.equals("15m")) return 900000L;
        if (tf.equals("1h")) return 3600000L;
        if (tf.equals("4h")) return 14400000L;
        return 86400000L;
    }

    /** n nến đã đóng gần nhất. Đã có trong bộ nhớ: chỉ tải các nến mới (hoặc không tải gì nếu chưa có nến mới đóng). */
    List<Candle> klines(String sym, String tf) throws IOException, InterruptedException {
        int n = cfg.candles;
        String key = sym + "|" + tf;
        long now = System.currentTimeMillis(), I = intervalMs(tf);
        List<Candle> old;
        synchronized (kc) {
            old = kc.get(key);
        }
        List<Candle> out = null;
        if (old != null && !old.isEmpty()) {
            Candle lastC = old.get(old.size() - 1);
            long newClosed = (now - (lastC.t + I)) / I;      // số nến mới đã đóng kể từ nến cuối đang có
            if (newClosed <= 0 && lastC.closeT < now) {
                out = old;                                    // chưa có nến mới đóng: không cần tải
            } else if (newClosed + 2 < 99) {
                Object raw = get("/fapi/v1/klines", p("symbol", sym, "interval", tf, "limit", String.valueOf(newClosed + 2)), 1, 0);
                List<Candle> add = parseKlines(raw, now, n);
                if (!add.isEmpty() && add.get(0).t <= lastC.t + I) {  // nối liền được, không hụt nến nào
                    out = new ArrayList<Candle>(old);
                    for (Candle c : add) if (c.t > lastC.t) out.add(c);
                    if (out.size() > n) out = new ArrayList<Candle>(out.subList(out.size() - n, out.size()));
                } else if (add.isEmpty()) {
                    out = old;
                }
            }
        }
        if (out == null) {   // lần đầu / nghỉ quá lâu: tải đủ n+1 nến (nến cuối đang chạy bị bỏ)
            Object raw = get("/fapi/v1/klines", p("symbol", sym, "interval", tf, "limit", String.valueOf(n + 1)),
                    n + 1 < 100 ? 1 : n + 1 < 500 ? 2 : 5, 0);
            out = parseKlines(raw, now, n);
        }
        synchronized (kc) {
            kc.put(key, out);
        }
        return out;
    }

    /** OI 1h, 25 điểm (= trọn 24 giờ thay đổi). Điểm mới chỉ có mỗi giờ: trong giờ đã tải thì dùng lại. */
    List<Double> openInterest(String sym) throws IOException, InterruptedException {
        long now = System.currentTimeMillis();
        List<double[]> old;
        synchronized (oc) {
            old = oc.get(sym);
        }
        List<double[]> out = null;
        if (old != null && !old.isEmpty()) {
            long lastTs = (long) old.get(old.size() - 1)[0];
            long missing = (now - lastTs) / 3600000L;
            if (missing <= 0 || (missing == 1 && now - lastTs < 3600000L + 120000L)) {
                out = old;                                    // điểm của giờ mới chưa có (Binance trễ ~1–2 phút)
            } else if (missing + 2 <= 25) {
                List<double[]> add = oiParse(get("/futures/data/openInterestHist",
                        p("symbol", sym, "period", "1h", "limit", String.valueOf(missing + 2)), 1, 0));
                if (!add.isEmpty() && add.get(0)[0] <= lastTs) {
                    out = new ArrayList<double[]>();
                    for (double[] x : old) if (x[0] < add.get(0)[0]) out.add(x);
                    out.addAll(add);
                }
            }
        }
        if (out == null) out = oiParse(get("/futures/data/openInterestHist", p("symbol", sym, "period", "1h", "limit", "25"), 1, 0));
        if (out.size() > 25) out = new ArrayList<double[]>(out.subList(out.size() - 25, out.size()));
        synchronized (oc) {
            oc.put(sym, out);
        }
        List<Double> v = new ArrayList<Double>();
        for (double[] x : out) v.add(x[1]);
        return v;
    }

    private static List<double[]> oiParse(Object raw) {
        List<double[]> out = new ArrayList<double[]>();
        for (Object o : Json.list(raw)) {
            Map<String, Object> m = Json.map(o);
            double ts = Json.num(m.get("timestamp")), v = Json.num(m.get("sumOpenInterest"));
            if (!Double.isNaN(ts) && !Double.isNaN(v)) out.add(new double[]{ts, v});
        }
        Collections.sort(out, new Comparator<double[]>() {
            @Override
            public int compare(double[] a, double[] b) {
                return Double.compare(a[0], b[0]);
            }
        });
        return out;
    }

    private Scoring.Input fetch(String sym, Map<String, Object> tick, Map<String, Object> prem, Map<String, Integer> fint)
            throws IOException, InterruptedException {
        Scoring.Input in = new Scoring.Input();
        in.sym = sym;
        for (String tf : new String[]{"15m", "1h", "4h", "1d"}) in.k.put(tf, klines(sym, tf));
        in.oi = openInterest(sym);
        in.fundingRate = prem == null ? Double.NaN : Json.num(prem.get("lastFundingRate"));
        Integer fi = fint.get(sym);
        in.fundingIntervalH = fi == null ? 8 : fi;
        in.lastPrice = Json.num(tick.get("lastPrice"));
        in.pct24 = Json.num(tick.get("priceChangePercent"));
        in.quoteVolume = Json.num(tick.get("quoteVolume"));
        return in;
    }

    /** Một lượt quét. Trả về kết quả dạng Map (ghi ra JSON cho giao diện). */
    public Map<String, Object> scan(final Progress prog) throws IOException, InterruptedException {
        long t0 = System.currentTimeMillis();
        int req0 = requests;
        long bytes0 = bytes;
        if (prog != null) prog.on("Đang lấy danh sách cặp giao dịch…");
        Map<String, Object> info = Json.map(get("/fapi/v1/exchangeInfo", null, 1, 3600000));
        LinkedHashSet<String> ok = new LinkedHashSet<String>();
        for (Object o : Json.list(info.get("symbols"))) {
            Map<String, Object> s = Json.map(o);
            if (!"PERPETUAL".equals(s.get("contractType")) || !"USDT".equals(s.get("quoteAsset"))
                    || !"TRADING".equals(s.get("status"))) continue;
            Object ut = s.get("underlyingType");
            if (cfg.cryptoOnly && ut != null && !"COIN".equals(ut)) continue;
            ok.add((String) s.get("symbol"));
        }
        final Map<String, Map<String, Object>> tick = new HashMap<String, Map<String, Object>>();
        for (Object o : Json.list(get("/fapi/v1/ticker/24hr", null, 40, 0))) {
            Map<String, Object> t = Json.map(o);
            if (ok.contains(t.get("symbol"))) tick.put((String) t.get("symbol"), t);
        }
        List<Map<String, Object>> liquid = new ArrayList<Map<String, Object>>();
        for (Map<String, Object> t : tick.values()) if (Json.num(t.get("quoteVolume")) >= cfg.minVolume) liquid.add(t);
        Collections.sort(liquid, new Comparator<Map<String, Object>>() {
            @Override
            public int compare(Map<String, Object> a, Map<String, Object> b) {
                return Double.compare(Json.num(a.get("priceChangePercent")), Json.num(b.get("priceChangePercent")));
            }
        });
        LinkedHashSet<String> pick = new LinkedHashSet<String>();
        if (cfg.scanAll) {
            for (int i = liquid.size() - 1; i >= 0; i--) pick.add((String) liquid.get(i).get("symbol"));
        } else {
            for (int i = 0; i < Math.min(cfg.topGainers, liquid.size()); i++)
                pick.add((String) liquid.get(liquid.size() - 1 - i).get("symbol"));
            for (int i = 0; i < Math.min(cfg.topLosers, liquid.size()); i++) pick.add((String) liquid.get(i).get("symbol"));
        }
        for (String s : cfg.always) if (tick.containsKey(s)) pick.add(s);

        final Map<String, Map<String, Object>> prem = new HashMap<String, Map<String, Object>>();
        for (Object o : Json.list(get("/fapi/v1/premiumIndex", null, 10, 0))) {
            Map<String, Object> m = Json.map(o);
            prem.put((String) m.get("symbol"), m);
        }
        final Map<String, Integer> fint = new HashMap<String, Integer>();
        try {
            for (Object o : Json.list(get("/fapi/v1/fundingInfo", null, 1, 3600000))) {
                Map<String, Object> m = Json.map(o);
                double h = Json.num(m.get("fundingIntervalHours"));
                if (!Double.isNaN(h) && h > 0) fint.put((String) m.get("symbol"), (int) h);
            }
        } catch (BinanceException ignored) {   // không có: coi mọi cặp là 8 giờ
        }

        final List<String> syms = new ArrayList<String>(pick);
        final List<String> errors = Collections.synchronizedList(new ArrayList<String>());
        final int[] done = {0};
        ExecutorService ex = Executors.newFixedThreadPool(Math.max(1, cfg.threads));
        List<Future<Map<String, Object>>> fs = new ArrayList<Future<Map<String, Object>>>();
        for (final String sym : syms) {
            fs.add(ex.submit(new Callable<Map<String, Object>>() {
                @Override
                public Map<String, Object> call() {
                    try {
                        Scoring.Input in = fetch(sym, tick.get(sym), prem.get(sym), fint);
                        return Scoring.analyze(in, cfg);
                    } catch (InterruptedException e) {
                        Thread.currentThread().interrupt();
                        return null;
                    } catch (Exception e) {   // một coin lỗi không làm hỏng cả lượt quét
                        errors.add(sym + ": " + e.getMessage());
                        return null;
                    } finally {
                        synchronized (done) {
                            done[0]++;
                            if (prog != null) prog.on("Đang phân tích " + done[0] + "/" + syms.size() + " coin…");
                        }
                    }
                }
            }));
        }
        List<Map<String, Object>> analyses = new ArrayList<Map<String, Object>>();
        try {
            for (Future<Map<String, Object>> f : fs) {
                try {
                    Map<String, Object> a = f.get();
                    if (a != null) analyses.add(a);
                } catch (java.util.concurrent.ExecutionException e) {
                    errors.add(String.valueOf(e.getCause()));
                }
            }
        } finally {
            ex.shutdownNow();
        }
        Map<String, Object> btc = null;
        for (Map<String, Object> a : analyses) if ("BTCUSDT".equals(a.get("coin"))) btc = a;
        double btc4 = btc == null ? Double.NaN : Json.num(btc.get("pct4h"));
        List<Map<String, Object>> rows = Scoring.rows(analyses, cfg, btc4);
        // tỷ lệ long/short tài khoản và taker mua/bán: chỉ tải cho các coin được hiển thị (để tham khảo, không tính điểm)
        Map<String, double[]> extra = new HashMap<String, double[]>();
        for (Map<String, Object> r : rows) {
            String sym = (String) r.get("coin");
            if (extra.containsKey(sym) || extra.size() >= 40) continue;
            double ls = Double.NaN, tk = Double.NaN;
            try {
                List<Object> a = Json.list(get("/futures/data/globalLongShortAccountRatio", p("symbol", sym, "period", "1h", "limit", "1"), 1, 0));
                if (!a.isEmpty()) ls = Json.num(Json.map(a.get(a.size() - 1)).get("longShortRatio"));
                List<Object> b = Json.list(get("/futures/data/takerlongshortRatio", p("symbol", sym, "period", "1h", "limit", "1"), 1, 0));
                if (!b.isEmpty()) tk = Json.num(Json.map(b.get(b.size() - 1)).get("buySellRatio"));
            } catch (BinanceException ignored) {
            }
            extra.put(sym, new double[]{ls, tk});
        }
        for (Map<String, Object> r : rows) {
            double[] x = extra.get(r.get("coin"));
            if (x != null) {
                Map<String, Object> a = Json.map(r.get("a"));
                a.put("lsRatio", x[0]);
                a.put("takerRatio", x[1]);
            }
        }
        synchronized (kc) {   // bỏ dữ liệu của cặp đã ngừng giao dịch
            java.util.Iterator<String> it = kc.keySet().iterator();
            while (it.hasNext()) if (!ok.contains(it.next().split("\\|")[0])) it.remove();
        }
        synchronized (oc) {
            oc.keySet().retainAll(ok);
        }
        List<Object> hot = new ArrayList<Object>();
        List<Map<String, Object>> byPct = new ArrayList<Map<String, Object>>(analyses);
        Collections.sort(byPct, new Comparator<Map<String, Object>>() {
            @Override
            public int compare(Map<String, Object> a, Map<String, Object> b) {
                return Double.compare(Json.num(b.get("pct24")), Json.num(a.get("pct24")));
            }
        });
        for (Map<String, Object> a : byPct) {
            Map<String, Object> x = Scoring.hotShort(a, cfg, btc4);
            if (x != null) {
                Map<String, Object> h = new LinkedHashMap<String, Object>();
                h.put("a", a);
                h.put("x", x);
                hot.add(h);
            }
        }
        Map<String, Object> res = new LinkedHashMap<String, Object>();
        res.put("time", System.currentTimeMillis());
        Map<String, Object> bc = null;
        if (btc != null) {
            bc = new LinkedHashMap<String, Object>();
            for (String k : new String[]{"gia", "pct24", "pct4h", "funding", "oi24", "oi4", "xuHuong1d", "xuHuong4h"})
                bc.put(k, btc.get(k));
        }
        res.put("btc", bc);
        res.put("rows", rows);
        res.put("hot", hot);
        res.put("errors", errors);
        res.put("nAll", ok.size());
        res.put("nLiquid", liquid.size());
        res.put("nAnalyzed", analyses.size());
        res.put("nPicked", syms.size());
        res.put("requests", requests - req0);
        res.put("kb", (bytes - bytes0) / 1024);
        res.put("seconds", (System.currentTimeMillis() - t0) / 1000.0);
        res.put("source", base);
        res.put("scanAll", cfg.scanAll);
        Map<String, Object> cf = new LinkedHashMap<String, Object>();
        cf.put("capital", cfg.capital);
        cf.put("riskPct", cfg.riskPct);
        cf.put("minScore", cfg.minScore);
        cf.put("minVolume", cfg.minVolume);
        cf.put("scanAll", cfg.scanAll);
        cf.put("hotPct", cfg.hotPct);
        res.put("cfg", cf);
        return res;
    }

    // ---------------------------------------------------------------- dùng cho Chuyên gia thường trực (Expert)
    /** Nến thô của một khung (đi qua bộ giới hạn tần suất / dự phòng 451 như mọi request khác). */
    public Object fetch(String path, String sym, String interval, int limit, int weight) throws IOException, InterruptedException {
        return get(path, p("symbol", sym, "interval", interval, "limit", String.valueOf(limit)), weight, 0);
    }

    public double lastPrice(String sym) throws IOException, InterruptedException {
        return Json.num(Json.map(get("/fapi/v1/ticker/price", p("symbol", sym), 1, 0)).get("price"));
    }

    /** Bước khối lượng (LOT_SIZE.stepSize) của mọi hợp đồng – exchangeInfo được lưu đệm 1 giờ. */
    public Map<String, Double> stepSizes() throws IOException, InterruptedException {
        Map<String, Double> out = new java.util.HashMap<String, Double>();
        Map<String, Object> info = Json.map(get("/fapi/v1/exchangeInfo", null, 1, 3600000));
        for (Object o : Json.list(info.get("symbols"))) {
            Map<String, Object> s = Json.map(o);
            for (Object f : Json.list(s.get("filters"))) {
                Map<String, Object> fm = Json.map(f);
                if ("LOT_SIZE".equals(fm.get("filterType"))) out.put((String) s.get("symbol"), Json.num(fm.get("stepSize")));
            }
        }
        return out;
    }
}
