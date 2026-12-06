package vn.thang.coinnong.engine;

import java.io.*;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;
import java.util.regex.Pattern;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/san_khac.py: OKX, Bybit, Bitget, Gate, Hyperliquid + Sợ hãi & Tham lam + CoinGecko. */
public final class SanKhac {
    public static final String[] SAN = {"OKX", "Bybit", "Bitget", "Gate", "Hyperliquid"};
    static final Pattern TIEN_TO = Pattern.compile("^(1000000|100000|10000|1000|1M)(?=[A-Z0-9]{2,})");

    /** Cho phép thay nguồn khi kiểm thử. post == null: GET. */
    public interface Nguon { String get(String url, String post) throws IOException; }
    public static volatile Nguon nguon = null;

    public static String chuanHoa(String base) {
        if (base == null) base = "";
        String b = base.toUpperCase(Locale.ROOT);
        if (b.startsWith("K") && base.startsWith("k")) b = b.substring(1);
        return TIEN_TO.matcher(b).replaceFirst("");
    }

    public static String khoaBinance(String sym) { return chuanHoa(sym.endsWith("USDT") ? sym.substring(0, sym.length() - 4) : sym); }

    static Double f(Object x) {
        if (x == null) return null;
        try {
            double v = x instanceof Number ? ((Number) x).doubleValue() : Double.parseDouble(x.toString());
            return Double.isNaN(v) ? null : v;
        } catch (NumberFormatException e) { return null; }
    }

    static Map<String, Object> dong(Double gia, Double pct24, Double vol24, Double funding, Double oi) {
        return map("gia", gia, "pct24", pct24, "vol24", vol24, "funding", funding, "oi", oi);
    }

    // ------------------------------------------------------------------ bộ đọc từng sàn
    public static Map<String, Map<String, Object>> docOkx(Object tick, Object fund, Object oi) {
        Map<String, Map<String, Object>> out = new LinkedHashMap<>();
        List<Object> a = ll(m(tick), "data");
        if (a != null) for (Object o : a) {
            Map<String, Object> t = m(o);
            String i = s(t, "instId");
            if (i == null || !i.endsWith("-USDT-SWAP")) continue;
            Double g = f(t.get("last")), op = f(t.get("open24h")), vc = f(t.get("volCcy24h"));
            boolean gOk = g != null && g != 0;
            out.put(chuanHoa(i.substring(0, i.length() - 10)), dong(g, gOk && op != null && op != 0 ? (g / op - 1) * 100 : null,
                    vc != null && gOk ? vc * g : null, null, null));
        }
        List<Object> b = ll(m(fund), "data");
        if (b != null) for (Object o : b) {
            Map<String, Object> r = m(o);
            String i = s(r, "instId");
            String k = i != null && i.endsWith("-USDT-SWAP") ? chuanHoa(i.substring(0, i.length() - 10)) : null;
            if (k != null && out.containsKey(k)) out.get(k).put("funding", f(r.get("fundingRate")));
        }
        List<Object> c = ll(m(oi), "data");
        if (c != null) for (Object o : c) {
            Map<String, Object> r = m(o);
            String i = s(r, "instId");
            String k = i != null && i.endsWith("-USDT-SWAP") ? chuanHoa(i.substring(0, i.length() - 10)) : null;
            if (k != null && out.containsKey(k)) out.get(k).put("oi", f(r.get("oiUsd")));
        }
        return out;
    }

    public static Map<String, Map<String, Object>> docBybit(Object j) {
        Map<String, Map<String, Object>> out = new LinkedHashMap<>();
        List<Object> a = ll(mm(m(j), "result"), "list");
        if (a != null) for (Object o : a) {
            Map<String, Object> t = m(o);
            String s = s(t, "symbol");
            if (s == null || !s.endsWith("USDT")) continue;
            Double p = f(t.get("price24hPcnt"));
            out.put(chuanHoa(s.substring(0, s.length() - 4)), dong(f(t.get("lastPrice")), p != null ? p * 100 : null,
                    f(t.get("turnover24h")), f(t.get("fundingRate")), f(t.get("openInterestValue"))));
        }
        return out;
    }

    public static Map<String, Map<String, Object>> docBitget(Object j) {
        Map<String, Map<String, Object>> out = new LinkedHashMap<>();
        List<Object> a = ll(m(j), "data");
        if (a != null) for (Object o : a) {
            Map<String, Object> t = m(o);
            String s = s(t, "symbol");
            if (s == null || !s.endsWith("USDT")) continue;
            Double p = f(t.get("change24h")), h = f(t.get("holdingAmount")), mk = f(t.get("markPrice"));
            out.put(chuanHoa(s.substring(0, s.length() - 4)), dong(f(t.get("lastPr")), p != null ? p * 100 : null,
                    f(t.get("usdtVolume")), f(t.get("fundingRate")), h != null && mk != null && mk != 0 ? h * mk : null));
        }
        return out;
    }

    public static Map<String, Map<String, Object>> docGate(Object j) {
        Map<String, Map<String, Object>> out = new LinkedHashMap<>();
        List<Object> a = l(j);
        if (a != null) for (Object o : a) {
            Map<String, Object> t = m(o);
            String s = s(t, "contract");
            if (s == null || !s.endsWith("_USDT")) continue;
            Double n = f(t.get("total_size")), q = f(t.get("quanto_multiplier")), mk = f(t.get("mark_price"));
            out.put(chuanHoa(s.substring(0, s.length() - 5)), dong(f(t.get("last")), f(t.get("change_percentage")),
                    f(t.get("volume_24h_quote")), f(t.get("funding_rate")), n != null && q != null && mk != null ? n * q * mk : null));
        }
        return out;
    }

    public static Map<String, Map<String, Object>> docHyperliquid(Object j) {
        Map<String, Map<String, Object>> out = new LinkedHashMap<>();
        List<Object> a = l(j);
        if (a == null || a.size() < 2) return out;
        List<Object> u = ll(m(a.get(0)), "universe"), c = l(a.get(1));
        if (u == null || c == null) return out;
        for (int i = 0; i < Math.min(u.size(), c.size()); i++) {
            Map<String, Object> uu = m(u.get(i)), cc = m(c.get(i));
            if (Boolean.TRUE.equals(uu.get("isDelisted"))) continue;
            Double g = f(cc.get("markPx")), op = f(cc.get("prevDayPx")), fr = f(cc.get("funding")), oi = f(cc.get("openInterest"));
            boolean gOk = g != null && g != 0;
            out.put(chuanHoa(s(uu, "name")), dong(g, gOk && op != null && op != 0 ? (g / op - 1) * 100 : null,
                    f(cc.get("dayNtlVlm")), fr != null ? fr * 8 : null, oi != null && gOk ? oi * g : null));
        }
        return out;
    }

    // ------------------------------------------------------------------ tổng hợp
    public static Map<String, Object> tongHopCoin(String khoa, Map<String, Map<String, Map<String, Object>>> san, Map<String, Object> binance) {
        Map<String, Object> rows = new LinkedHashMap<>();
        if (binance != null) rows.put("Binance", binance);
        for (String ten : SAN) {
            Map<String, Map<String, Object>> d = san == null ? null : san.get(ten);
            Map<String, Object> r = d == null ? null : d.get(khoa);
            if (r != null) rows.put(ten, r);
        }
        double w = 0, sfo = 0, sf = 0, oiSum = 0, volSum = 0;
        int nf = 0, duong = 0, am = 0, noi = 0, nvol = 0;
        for (Object o : rows.values()) {
            Map<String, Object> r = m(o);
            Double fu = d(r, "funding"), oi = d(r, "oi"), vol = d(r, "vol24");
            double oiv = oi == null ? 0 : oi;
            if (fu != null) { w += oiv; sfo += fu * oiv; sf += fu; nf++; if (fu > 0) duong++; if (fu < 0) am++; }
            if (oi != null && oi != 0) { oiSum += oi; noi++; }
            if (vol != null && vol != 0) { volSum += vol; nvol++; }
        }
        return map("san", rows, "so_san", (double) rows.size(),
                "funding_tb", w > 0 ? (Double) (sfo / w) : (nf > 0 ? (Double) (sf / nf) : null),
                "funding_duong", (double) duong, "funding_am", (double) am,
                "oi_tong", noi > 0 ? oiSum : null, "vol_tong", nvol > 0 ? volSum : null);
    }

    public static Map<String, Object> thiTruongChung(List<Map<String, Object>> rows, Map<String, Map<String, Map<String, Object>>> san,
                                                     Map<String, Object> fng, Map<String, Object> cg) {
        int n = rows.size(), tang = 0, tren = 0, trenEma = 0;
        List<Double> fs = new ArrayList<>();
        Map<String, Object> btc = null;
        for (Map<String, Object> r : rows) {
            Double p = d(r, "pct24");
            if ((p == null ? 0 : p) > 0) tang++;
            Double xe = d(r, "xe20");
            if (xe != null) { tren++; if (xe > 0) trenEma++; }
            Double fu = d(r, "funding");
            if (fu != null) fs.add(fu);
            if (btc == null && "BTCUSDT".equals(s(r, "sym"))) btc = r;
        }
        Collections.sort(fs);
        Map<String, Object> oiSan = new LinkedHashMap<>();
        for (String ten : SAN) {
            Map<String, Map<String, Object>> dd = san == null ? null : san.get(ten);
            if (dd == null || dd.isEmpty()) continue;
            double sum = 0;
            for (Map<String, Object> r : dd.values()) { Double oi = d(r, "oi"); if (oi != null && oi != 0) sum += oi; }
            oiSan.put(ten, sum);
        }
        Map<String, Object> b = null;
        if (btc != null) {
            b = new LinkedHashMap<>();
            for (String key : new String[]{"gia", "pct24", "r7", "xe20", "funding"}) b.put(key, btc.get(key));
        }
        return map("so_coin", (double) n, "ty_le_tang24", n > 0 ? (double) tang / n : null,
                "ty_le_tren_ema20d", tren > 0 ? (double) trenEma / tren : null,
                "funding_trung_vi", fs.isEmpty() ? null : fs.get(fs.size() / 2), "btc", b, "oi_san", oiSan, "fng", fng, "cg", cg);
    }

    // ------------------------------------------------------------------ bộ đệm + tải song song
    final long ttlMs;
    public volatile Map<String, Map<String, Map<String, Object>>> data = new LinkedHashMap<>();
    public volatile Map<String, Object> trangThai = new LinkedHashMap<>();
    public volatile Map<String, Object> fng = null, cg = null;
    volatile long t = 0;
    final List<Object[]> lichSu = new ArrayList<>();     // {thời điểm ms, Map<sàn, Map<khóa, oi>>}

    public SanKhac() { this(600_000L); }
    public SanKhac(long ttlMs) { this.ttlMs = ttlMs; }

    static String http(String url, String post) throws IOException {
        Nguon n = nguon;
        if (n != null) return n.get(url, post);
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        try {
            c.setConnectTimeout(20_000);
            c.setReadTimeout(20_000);
            c.setRequestProperty("User-Agent", "CoinNong/2");
            if (post != null) {
                c.setRequestMethod("POST");
                c.setDoOutput(true);
                c.setRequestProperty("Content-Type", "application/json");
                OutputStream os = c.getOutputStream();
                os.write(post.getBytes(StandardCharsets.UTF_8));
                os.close();
            }
            int code = c.getResponseCode();
            if (code >= 400) throw new IOException("HTTPError");
            return Binance.readAll(c.getInputStream());
        } finally {
            c.disconnect();
        }
    }

    static Object get(String url) throws IOException { return Json.parse(http(url, null)); }

    Object taiNguon(String ten) throws IOException {
        if (ten.equals("OKX")) return docOkx(get("https://www.okx.com/api/v5/market/tickers?instType=SWAP"),
                get("https://www.okx.com/api/v5/public/funding-rate?instId=ANY"), get("https://www.okx.com/api/v5/public/open-interest?instType=SWAP"));
        if (ten.equals("Bybit")) return docBybit(get("https://api.bybit.com/v5/market/tickers?category=linear"));
        if (ten.equals("Bitget")) return docBitget(get("https://api.bitget.com/api/v2/mix/market/tickers?productType=USDT-FUTURES"));
        if (ten.equals("Gate")) return docGate(get("https://api.gateio.ws/api/v4/futures/usdt/tickers"));
        if (ten.equals("Hyperliquid")) return docHyperliquid(Json.parse(http("https://api.hyperliquid.xyz/info", "{\"type\":\"metaAndAssetCtxs\"}")));
        if (ten.equals("_fng")) return get("https://api.alternative.me/fng/?limit=2");
        return get("https://api.coingecko.com/api/v3/global");
    }

    @SuppressWarnings("unchecked")
    public synchronized Map<String, Map<String, Map<String, Object>>> lay(long nowMs) {
        if (nowMs - t < ttlMs && !data.isEmpty()) return data;
        final String[] tat = {"OKX", "Bybit", "Bitget", "Gate", "Hyperliquid", "_fng", "_cg"};
        ExecutorService ex = Executors.newFixedThreadPool(tat.length);
        Map<String, Object> kq = new HashMap<>();
        try {
            Map<String, Future<Object>> fut = new LinkedHashMap<>();
            for (final String ten : tat) fut.put(ten, ex.submit(new Callable<Object>() { public Object call() throws Exception { return taiNguon(ten); } }));
            for (Map.Entry<String, Future<Object>> e : fut.entrySet()) {
                try { kq.put(e.getKey(), e.getValue().get(60, TimeUnit.SECONDS)); }
                catch (ExecutionException x) { kq.put(e.getKey(), x.getCause() instanceof Exception ? x.getCause() : new Exception(x)); }
                catch (Exception x) { kq.put(e.getKey(), x); }
            }
        } finally { ex.shutdownNow(); }
        Map<String, Map<String, Map<String, Object>>> moi = new LinkedHashMap<>();
        Map<String, Object> tt = new LinkedHashMap<>();
        for (String ten : SAN) {
            Object v = kq.get(ten);
            if (v instanceof Exception || v == null || ((Map<String, Object>) v).isEmpty()) {
                tt.put(ten, v instanceof Exception ? "lỗi: " + (v instanceof IOException && "HTTPError".equals(((Exception) v).getMessage()) ? "HTTPError" : v.getClass().getSimpleName()) : "không có dữ liệu");
                if (data.containsKey(ten)) moi.put(ten, data.get(ten));
            } else {
                moi.put(ten, (Map<String, Map<String, Object>>) v);
                tt.put(ten, ((Map<String, Object>) v).size() + " coin");
            }
        }
        Object fg = kq.get("_fng");
        if (fg != null && !(fg instanceof Exception)) {
            try {
                List<Object> dd = ll(m(fg), "data");
                Map<String, Object> d0 = m(dd.get(0));
                fng = map("gia_tri", (double) Integer.parseInt(s(d0, "value")), "nhan", s(d0, "value_classification"),
                        "hom_qua", dd.size() > 1 ? (Object) (double) Integer.parseInt(s(m(dd.get(1)), "value")) : null);
            } catch (Exception ignored) { }
        }
        Object c = kq.get("_cg");
        if (c != null && !(c instanceof Exception)) {
            try {
                Map<String, Object> dd = mm(m(c), "data");
                Map<String, Object> pct = mm(dd, "market_cap_percentage");
                Double vh = d(mm(dd, "total_market_cap"), "usd"), p24 = d(dd, "market_cap_change_percentage_24h_usd"), btc = d(pct, "btc");
                if (vh != null && p24 != null && btc != null)
                    cg = map("von_hoa_usd", vh, "von_hoa_pct24", p24, "btc_ty_trong", btc, "eth_ty_trong", d(pct, "eth"));
            } catch (Exception ignored) { }
        }
        data = moi; trangThai = tt; t = nowMs;
        ghiLichSu(nowMs);
        return moi;
    }

    void ghiLichSu(long nowMs) {
        Map<String, Map<String, Double>> snap = new LinkedHashMap<>();
        for (Map.Entry<String, Map<String, Map<String, Object>>> e : data.entrySet()) {
            Object st = trangThai.get(e.getKey());
            if (st != null && st.toString().startsWith("lỗi")) continue;
            Map<String, Double> x = new HashMap<>();
            for (Map.Entry<String, Map<String, Object>> r : e.getValue().entrySet()) {
                Double oi = d(r.getValue(), "oi");
                if (oi != null && oi != 0) x.put(r.getKey(), oi);
            }
            snap.put(e.getKey(), x);
        }
        synchronized (lichSu) {
            lichSu.add(new Object[]{nowMs, snap});
            Iterator<Object[]> it = lichSu.iterator();
            while (it.hasNext()) if (nowMs - (Long) it.next()[0] > 26 * 3600_000L) it.remove();
        }
    }

    @SuppressWarnings("unchecked")
    public Double oiDoi(String khoa, int gio, long nowMs) {
        synchronized (lichSu) {
            if (lichSu.isEmpty()) return null;
            Object[] cu = null;
            for (Object[] x : lichSu) if (nowMs - (Long) x[0] >= gio * 3600_000L - 900_000L) cu = x;
            if (cu == null) return null;
            Map<String, Map<String, Double>> a = (Map<String, Map<String, Double>>) cu[1], b = (Map<String, Map<String, Double>>) lichSu.get(lichSu.size() - 1)[1];
            double old = 0, nw = 0;
            for (String ten : a.keySet()) {
                if (!b.containsKey(ten)) continue;
                Double x = a.get(ten).get(khoa), y = b.get(ten).get(khoa);
                if (x != null && y != null) { old += x; nw += y; }
            }
            return old > 0 ? nw / old - 1 : null;
        }
    }
}
