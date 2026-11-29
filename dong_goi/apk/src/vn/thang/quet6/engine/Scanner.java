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

    public Scanner(Config cfg) {
        this.cfg = cfg;
        this.base = cfg.baseUrl;
    }

    public String base() {
        return base;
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
        for (int attempt = 1; attempt <= cfg.retries; attempt++) {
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
                    InputStream in = c.getInputStream();
                    if ("gzip".equalsIgnoreCase(c.getContentEncoding())) in = new GZIPInputStream(in);
                    String body = readAll(in);
                    synchronized (lock) {
                        bytes += c.getContentLength() > 0 ? c.getContentLength() : body.length();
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

    private static long ttl(String tf) {
        if (tf.equals("15m")) return 60000;
        if (tf.equals("1h")) return 240000;
        if (tf.equals("4h")) return 900000;
        return 3600000;
    }

    private Scoring.Input fetch(String sym, Map<String, Object> tick, Map<String, Object> prem, Map<String, Integer> fint)
            throws IOException, InterruptedException {
        Scoring.Input in = new Scoring.Input();
        in.sym = sym;
        int n = cfg.candles;
        for (String tf : new String[]{"15m", "1h", "4h", "1d"}) {
            // lấy n+1 nến: nến cuối đang chạy bị bỏ, còn đúng n nến đã đóng
            Object raw = get("/fapi/v1/klines", p("symbol", sym, "interval", tf, "limit", String.valueOf(n + 1)),
                    n + 1 < 100 ? 1 : n + 1 < 500 ? 2 : 5, ttl(tf));
            in.k.put(tf, parseKlines(raw, System.currentTimeMillis(), n));
        }
        // 25 điểm 1h = trọn 24 giờ thay đổi (điểm đầu là mốc so sánh)
        for (Object o : Json.list(get("/futures/data/openInterestHist", p("symbol", sym, "period", "1h", "limit", "25"), 1, 0))) {
            double v = Json.num(Json.map(o).get("sumOpenInterest"));
            if (!Double.isNaN(v)) in.oi.add(v);
        }
        try {
            List<Object> ls = Json.list(get("/futures/data/globalLongShortAccountRatio",
                    p("symbol", sym, "period", "1h", "limit", "24"), 1, 0));
            if (!ls.isEmpty()) in.lsRatio = Json.num(Json.map(ls.get(ls.size() - 1)).get("longShortRatio"));
        } catch (BinanceException ignored) {
        }
        try {
            List<Object> tk = Json.list(get("/futures/data/takerlongshortRatio",
                    p("symbol", sym, "period", "1h", "limit", "24"), 1, 0));
            if (!tk.isEmpty()) in.takerRatio = Json.num(Json.map(tk.get(tk.size() - 1)).get("buySellRatio"));
        } catch (BinanceException ignored) {
        }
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
        for (int i = 0; i < Math.min(cfg.topGainers, liquid.size()); i++)
            pick.add((String) liquid.get(liquid.size() - 1 - i).get("symbol"));
        for (int i = 0; i < Math.min(cfg.topLosers, liquid.size()); i++) pick.add((String) liquid.get(i).get("symbol"));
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
        res.put("seconds", (System.currentTimeMillis() - t0) / 1000.0);
        res.put("source", base);
        Map<String, Object> cf = new LinkedHashMap<String, Object>();
        cf.put("capital", cfg.capital);
        cf.put("riskPct", cfg.riskPct);
        cf.put("minScore", cfg.minScore);
        cf.put("minVolume", cfg.minVolume);
        cf.put("hotPct", cfg.hotPct);
        res.put("cfg", cf);
        return res;
    }
}
