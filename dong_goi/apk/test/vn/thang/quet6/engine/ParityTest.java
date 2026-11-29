package vn.thang.quet6.engine;

import java.io.File;
import java.nio.file.Files;
import java.util.List;
import java.util.Map;

/**
 * Kiểm tra bản Java cho kết quả GIỐNG HỆT bản Python (quet6) trên cùng dữ liệu thật.
 * Dữ liệu tạo bằng test/dump_python.py. Chạy: java -cp ... vn.thang.quet6.engine.ParityTest ra.json
 */
public class ParityTest {
    static int fails = 0, checks = 0;

    static void eq(String what, Object exp, Object got) {
        checks++;
        boolean ok;
        if (exp == null) ok = got == null || (got instanceof Double && ((Double) got).isNaN());
        else if (exp instanceof Number || got instanceof Number) {
            double a = Json.num(exp), b = Json.num(got);
            ok = Math.abs(a - b) <= 1e-9 * Math.max(1, Math.max(Math.abs(a), Math.abs(b)));
        } else ok = exp.equals(got);
        if (!ok) {
            fails++;
            System.out.println("  SAI " + what + ": Python=" + exp + " Java=" + got);
        }
    }

    public static void main(String[] args) throws Exception {
        String text = new String(Files.readAllBytes(new File(args[0]).toPath()), "UTF-8");
        Config cfg = new Config();
        int n = 0;
        for (Object o : Json.list(Json.parse(text))) {
            Map<String, Object> c = Json.map(o);
            Scoring.Input in = new Scoring.Input();
            in.sym = (String) c.get("sym");
            long now = (long) Json.num(c.get("now"));
            Map<String, Object> kl = Json.map(c.get("klines"));
            for (String tf : new String[]{"15m", "1h", "4h", "1d"}) in.k.put(tf, Scanner.parseKlines(kl.get(tf), now, 200));
            for (Object x : Json.list(c.get("oi"))) in.oi.add(Json.num(Json.map(x).get("sumOpenInterest")));
            in.fundingRate = Json.num(c.get("rate"));
            in.fundingIntervalH = (int) Json.num(c.get("fi"));
            Map<String, Object> t = Json.map(c.get("ticker"));
            in.lastPrice = Json.num(t.get("lastPrice"));
            in.pct24 = Json.num(t.get("priceChangePercent"));
            in.quoteVolume = Json.num(t.get("quoteVolume"));
            Map<String, Object> a = Scoring.analyze(in, cfg);
            Map<String, Object> e = Json.map(c.get("expected"));
            String s = in.sym;
            if (c.get("expected") == null) {
                eq(s + " analyze", null, a);
                continue;
            }
            n++;
            for (String k : new String[]{"pct4h", "funding", "oi4", "oi24", "rsi1h", "rsi4h", "hoTro", "khangCu",
                    "xuHuong1d", "xuHuong4h"}) eq(s + " " + k, e.get(k), a.get(k));
            Map<String, Object> hot = Scoring.hotShort(a, cfg, 2.5);
            eq(s + " hot", e.get("hot"), hot == null ? null : hot.get("nhan"));
            for (String sd : new String[]{"LONG", "SHORT"}) {
                Map<String, Object> es = Json.map(Json.map(e.get("side")).get(sd));
                Map<String, Object> gs = Json.map(Json.map(a.get("side")).get(sd));
                eq(s + " " + sd + " diem", es.get("diem"), gs.get("diem"));
                List<Object> et = Json.list(es.get("tieuChi")), gt = Json.list(gs.get("tieuChi"));
                for (int i = 0; i < 6; i++) eq(s + " " + sd + " tieu chi " + (i + 1), et.get(i), gt.get(i));
                Map<String, Object> ep = Json.map(es.get("plan")), gp = Json.map(gs.get("keHoach"));
                if (es.get("plan") == null) eq(s + " " + sd + " plan", null, gs.get("keHoach"));
                else for (String k : new String[]{"sl", "tp1", "tp2", "rr", "klCoin"}) eq(s + " " + sd + " " + k, ep.get(k), gp.get(k));
            }
        }
        System.out.println("Đã so " + n + " coin, " + checks + " giá trị, sai " + fails);
        if (fails > 0) System.exit(1);
    }
}
