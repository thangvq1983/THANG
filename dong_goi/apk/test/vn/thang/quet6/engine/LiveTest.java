package vn.thang.quet6.engine;

import java.util.List;
import java.util.Map;

/** Chạy thật một lượt quét bằng bản Java (trên máy tính) và in tóm tắt. */
public class LiveTest {
    public static void main(String[] args) throws Exception {
        Scanner sc = new Scanner(new Config());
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
        // lượt 2: kiểm tra bộ nhớ đệm giảm request
        int before = sc.requests;
        long b0 = sc.bytes;
        sc.scan(null);
        System.out.println("Lượt 2: " + (sc.requests - before) + " request, " + ((sc.bytes - b0) / 1024) + " KB");
        // JSON ghi ra phải đọc lại được
        Json.parse(Json.write(r));
        System.out.println("JSON OK");
    }
}
