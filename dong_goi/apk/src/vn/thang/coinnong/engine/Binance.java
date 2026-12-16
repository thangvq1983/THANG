package vn.thang.coinnong.engine;

import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/**
 * Client đọc dữ liệu công khai của Binance USDⓈ-M Futures (không API key, không đặt lệnh) – bản Java của binance_client.py.
 * Giới hạn weight/phút, giới hạn 1000 lần/5 phút cho /futures/data, xử lý 429/418/5xx, HTTP 451 -> www.binance.com.
 */
public class Binance {
    public static class BinanceError extends RuntimeException { public BinanceError(String m) { super(m); } }

    /** Cho phép thay nguồn dữ liệu khi kiểm thử (đọc file ghi sẵn). */
    public interface Nguon { String get(String path, Map<String, Object> params) throws IOException; }

    static final class Limiter {
        final int max; final long windowMs; final ArrayDeque<Long> calls = new ArrayDeque<>();
        Limiter(int max, long windowMs) { this.max = max; this.windowMs = windowMs; }
        void acquire() {
            while (true) {
                long wait;
                synchronized (this) {
                    long now = System.currentTimeMillis();
                    while (!calls.isEmpty() && now - calls.peekFirst() >= windowMs) calls.pollFirst();
                    if (calls.size() < max) { calls.addLast(now); return; }
                    wait = windowMs - (now - calls.peekFirst()) + 100;
                }
                sleep(wait);
            }
        }
    }

    String baseUrl = "https://fapi.binance.com";
    final String fallbackUrl = "https://www.binance.com";
    int weightLimit = 2400;
    int usedWeight = 0;
    long weightMinute = System.currentTimeMillis() / 60000;
    long pauseUntil = 0;
    final Limiter dataLimiter = new Limiter(900, 300_000);
    final Limiter fundingLimiter = new Limiter(400, 300_000);
    public Nguon nguon = null;
    public int requestCount = 0;
    final int maxRetries = 5;

    static void sleep(long ms) {
        try { Thread.sleep(Math.max(1, ms)); } catch (InterruptedException e) { Thread.currentThread().interrupt(); throw new BinanceError("Bị ngắt"); }
    }

    void reserve(int weight) {
        while (true) {
            long wait;
            synchronized (this) {
                long now = System.currentTimeMillis();
                if (now < pauseUntil) wait = pauseUntil - now;
                else {
                    long minute = now / 60000;
                    if (minute != weightMinute) { weightMinute = minute; usedWeight = 0; }
                    if (usedWeight + weight <= weightLimit * 0.8) { usedWeight += weight; return; }
                    wait = 60000 - (now % 60000) + 500;
                }
            }
            sleep(wait);
        }
    }

    static String qs(Map<String, Object> p) {
        if (p == null || p.isEmpty()) return "";
        StringBuilder b = new StringBuilder("?");
        for (Map.Entry<String, Object> e : p.entrySet()) {
            if (b.length() > 1) b.append('&');
            Object v = e.getValue();
            String sv = v instanceof Double && ((Double) v) == Math.rint((Double) v) ? String.valueOf(((Double) v).longValue()) : String.valueOf(v);
            try { b.append(e.getKey()).append('=').append(URLEncoder.encode(sv, "UTF-8")); } catch (UnsupportedEncodingException x) { throw new RuntimeException(x); }
        }
        return b.toString();
    }

    public Object get(String path, Map<String, Object> params, int weight, Limiter limiter) {
        if (nguon != null) {
            try { return Json.parse(nguon.get(path, params)); } catch (IOException e) { throw new BinanceError(e.toString()); }
        }
        Exception last = null;
        Random rnd = new Random();
        for (int attempt = 1; attempt <= maxRetries; attempt++) {
            if (limiter != null) limiter.acquire();
            reserve(weight);
            HttpURLConnection c = null;
            int status;
            String body;
            String base;
            synchronized (this) { base = baseUrl; }
            try {
                c = (HttpURLConnection) new URL(base + path + qs(params)).openConnection();
                c.setConnectTimeout(15000);
                c.setReadTimeout(20000);
                c.setRequestProperty("User-Agent", "coin-nong-android/2.2");
                status = c.getResponseCode();
                InputStream in = status >= 400 ? c.getErrorStream() : c.getInputStream();
                body = in == null ? "" : readAll(in);
                String w = c.getHeaderField("X-MBX-USED-WEIGHT-1m");
                if (w != null && w.matches("\\d+")) synchronized (this) {
                    if (System.currentTimeMillis() / 60000 == weightMinute) usedWeight = Math.max(usedWeight, Integer.parseInt(w));
                }
            } catch (IOException e) {
                last = e;
                if (c != null) c.disconnect();
                sleep((long) (Math.min(60, Math.pow(2, attempt)) * 1000 + rnd.nextInt(1000)));
                continue;
            }
            requestCount++;
            if (status == 200) {
                try { return Json.parse(body); } catch (RuntimeException e) {
                    last = e;
                    sleep((long) (Math.min(60, Math.pow(2, attempt)) * 1000));
                    continue;
                }
            }
            if (status == 451) {
                boolean sw = false;
                synchronized (this) { if (!baseUrl.equals(fallbackUrl)) { baseUrl = fallbackUrl; sw = true; } else if (!base.equals(baseUrl)) sw = true; }
                if (sw) continue;
                throw new BinanceError("Binance chặn truy cập từ khu vực của địa chỉ IP này (HTTP 451).");
            }
            if (status == 429 || status == 418) {
                long wait = (status == 429 ? 60 : 120);
                try { wait = Math.max(1, (long) Double.parseDouble(c.getHeaderField("Retry-After"))); } catch (Exception ignored) {}
                synchronized (this) { pauseUntil = Math.max(pauseUntil, System.currentTimeMillis() + wait * 1000); }
                if (status == 418 && wait > 900) throw new BinanceError("IP bị cấm " + wait + " giây (HTTP 418). Hãy chạy lại sau.");
                sleep(wait * 1000);
                continue;
            }
            if (status >= 500) {
                last = new BinanceError("HTTP " + status);
                sleep((long) (Math.min(60, Math.pow(2, attempt)) * 1000 + rnd.nextInt(1000)));
                continue;
            }
            throw new BinanceError("HTTP " + status + " tại " + path + " -> " + (body.length() > 200 ? body.substring(0, 200) : body));
        }
        throw new BinanceError("Gọi " + path + " thất bại sau " + maxRetries + " lần thử: " + last);
    }

    public static String readAll(InputStream in) throws IOException {
        ByteArrayOutputStream o = new ByteArrayOutputStream(1 << 16);
        byte[] buf = new byte[1 << 14];
        int n;
        try { while ((n = in.read(buf)) > 0) o.write(buf, 0, n); } finally { in.close(); }
        return new String(o.toByteArray(), StandardCharsets.UTF_8);
    }

    static int klineWeight(int limit) { return limit < 100 ? 1 : limit < 500 ? 2 : limit <= 1000 ? 5 : 10; }

    // ---------------- endpoint
    public Map<String, Object> exchangeInfo() {
        Map<String, Object> d = Json.m(get("/fapi/v1/exchangeInfo", null, 1, null));
        List<Object> rl = Json.ll(d, "rateLimits");
        if (rl != null) for (Object o : rl) {
            Map<String, Object> r = Json.m(o);
            if ("REQUEST_WEIGHT".equals(Json.s(r, "rateLimitType")) && "MINUTE".equals(Json.s(r, "interval"))
                    && Json.d0(r, "intervalNum") == 1) weightLimit = (int) Json.d0(r, "limit");
        }
        return d;
    }
    public List<Object> ticker24h() { return Json.l(get("/fapi/v1/ticker/24hr", null, 40, null)); }
    public List<Object> fundingRate(String s, int limit) {
        return Json.l(get("/fapi/v1/fundingRate", Json.map("symbol", s, "limit", limit), 0, fundingLimiter));
    }
    /** Các kỳ funding ĐÃ CHỐT của mọi coin trong [a, b] (tối đa 1000 bản ghi). */
    public List<Object> fundingRateAll(long a, long b) {
        return Json.l(get("/fapi/v1/fundingRate", Json.map("startTime", a, "endTime", b, "limit", 1000), 0, fundingLimiter));
    }
    /** Tỷ lệ tài khoản long/short khung 5 phút quanh thời điểm ts (giống dữ liệu kiểm chứng). */
    public List<Object> globalLongShortLuc(String s, long ts) {
        return Json.l(get("/futures/data/globalLongShortAccountRatio", Json.map("symbol", s, "period", "5m", "startTime", ts - 30 * 60_000L, "endTime", ts, "limit", 10), 0, dataLimiter));
    }
    public List<Object> premiumIndexAll() { return Json.l(get("/fapi/v1/premiumIndex", null, 10, null)); }
    List<Object> data(String path, String sym, String period, int limit) {
        return Json.l(get(path, Json.map("symbol", sym, "period", period, "limit", limit), 0, dataLimiter));
    }
    public List<Object> oiHist(String s, String p, int n) { return data("/futures/data/openInterestHist", s, p, n); }
    public List<Object> globalLongShort(String s, String p, int n) { return data("/futures/data/globalLongShortAccountRatio", s, p, n); }
    public List<Object> topLongShortPosition(String s, String p, int n) { return data("/futures/data/topLongShortPositionRatio", s, p, n); }
    public List<Object> takerRatio(String s, String p, int n) { return data("/futures/data/takerlongshortRatio", s, p, n); }
    /** Sổ lệnh futures: weight 2 (≤50), 5 (100), 10 (500), 20 (1000). */
    public Map<String, Object> depth(String sym, int limit) {
        int w = limit <= 50 ? 2 : limit <= 100 ? 5 : limit <= 500 ? 10 : 20;
        return Json.m(get("/fapi/v1/depth", Json.map("symbol", sym, "limit", limit), w, null));
    }
    /** Giao dịch khớp gần nhất (gộp): weight 20. */
    public List<Object> aggTrades(String sym, int limit) {
        return Json.l(get("/fapi/v1/aggTrades", Json.map("symbol", sym, "limit", Math.min(limit, 1000)), 20, null));
    }
    public Map<String, Object> premiumIndex(String sym) { return Json.m(get("/fapi/v1/premiumIndex", Json.map("symbol", sym), 1, null)); }
    /** Nến từ một mốc thời gian (startTime). */
    public List<Object> klinesTu(String sym, String interval, long startMs, int limit) {
        return Json.l(get("/fapi/v1/klines", Json.map("symbol", sym, "interval", interval, "startTime", startMs, "limit", limit), klineWeight(limit), null));
    }

    public List<Object> klines(String sym, String interval, int limit) {
        return Json.l(get("/fapi/v1/klines", Json.map("symbol", sym, "interval", interval, "limit", limit), klineWeight(limit), null));
    }
}
