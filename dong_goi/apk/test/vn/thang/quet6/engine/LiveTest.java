package vn.thang.quet6.engine;

import java.util.List;
import java.util.Map;

/** Chạy thật một lượt quét bằng bản Java (trên máy tính) và in tóm tắt. */
public class LiveTest {
    public static void main(String[] args) throws Exception {
        Config cf = new Config();
        if (System.getProperty("top") != null) cf.scanAll = false;
        Scanner sc = new Scanner(cf);
        java.io.File cacheF = new java.io.File(System.getProperty("java.io.tmpdir"), "quet6_nen.bin");
        Map<String, Object> r = sc.scan(null);
        if (args.length > 0) java.nio.file.Files.write(new java.io.File(args[0]).toPath(), Json.write(r).getBytes("UTF-8"));
        System.out.println("Nguồn " + r.get("source") + " · " + r.get("nAnalyzed") + "/" + r.get("nPicked") + " coin · "
                + r.get("requests") + " request · " + r.get("seconds") + " giây · " + (sc.bytes / 1024) + " KB");
        System.out.println("BTC: " + Json.write(r.get("btc")));
        for (Object o : Json.list(r.get("rows"))) {
            Map<String, Object> x = Json.map(o);
            Map<String, Object> p = Json.map(x.get("keHoach"));
            System.out.println("  " + x.get("coin") + " " + x.get("huong") + " " + x.get("diem") + "/6 rr=" + p.get("rr")
                    + " canhBao=" + x.get("canhBao"));
        }
        for (Object o : Json.list(r.get("hot"))) {
            Map<String, Object> h = Json.map(o);
            System.out.println("  NÓNG " + Json.map(h.get("a")).get("coin") + " " + Json.map(h.get("x")).get("nhan"));
        }
        List<Object> err = Json.list(r.get("errors"));
        System.out.println("Lỗi: " + err);
        // lượt 2: chỉ tải phần mới
        int before = sc.requests;
        long b0 = sc.bytes;
        Map<String, Object> r2 = sc.scan(null);
        System.out.println("Lượt 2: " + (sc.requests - before) + " request, " + ((sc.bytes - b0) / 1024) + " KB, "
                + r2.get("seconds") + " giây, " + Json.list(r2.get("rows")).size() + " dòng");
        // lưu / đọc lại bộ nhớ đệm (giả lập app bị tắt rồi mở lại)
        long t = System.currentTimeMillis();
        sc.saveCache(cacheF);
        System.out.println("Lưu bộ nhớ đệm: " + (cacheF.length() / 1024) + " KB, " + (System.currentTimeMillis() - t) + " ms");
        Scanner sc2 = new Scanner(cf);
        sc2.loadCache(cacheF);
        Map<String, Object> r3 = sc2.scan(null);
        System.out.println("Sau khi mở lại: " + sc2.cachedSeries() + " chuỗi nến, " + r3.get("requests") + " request, "
                + (sc2.bytes / 1024) + " KB, " + r3.get("seconds") + " giây");
        // nến ghép dần (bộ nhớ đệm + nến mới) phải giống hệt tải lại toàn bộ
        Scanner fresh = new Scanner(cf);
        int same = 0, diff = 0;
        List<Object> rws = Json.list(r3.get("rows"));
        String[] syms = {"BTCUSDT", "ETHUSDT", "SOLUSDT", "DOGEUSDT", "XRPUSDT"};
        for (String sym : syms) {
            for (String tf : new String[]{"15m", "1h", "4h", "1d"}) {
                List<Ind.Candle> a = sc2.klines(sym, tf), b = fresh.klines(sym, tf);
                boolean eq = a.size() == b.size();
                for (int i = 0; eq && i < a.size(); i++) {
                    Ind.Candle x = a.get(i), y = b.get(i);
                    eq = x.t == y.t && x.o == y.o && x.h == y.h && x.l == y.l && x.c == y.c && x.v == y.v;
                }
                if (eq) same++;
                else {
                    diff++;
                    System.out.println("  KHÁC " + sym + " " + tf + " " + a.size() + "/" + b.size());
                }
            }
        }
        System.out.println("So khớp nến ghép dần với tải lại toàn bộ: " + same + " giống, " + diff + " khác");
        // JSON ghi ra phải đọc lại được
        Json.parse(Json.write(r));
        System.out.println("JSON OK");
    }

    static Object stripTime(Map<String, Object> r) {
        Map<String, Object> m = new java.util.LinkedHashMap<String, Object>();
        m.put("rows", r.get("rows"));
        m.put("hot", r.get("hot"));
        m.put("btc", r.get("btc"));
        return m;
    }
}
