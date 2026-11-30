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
        cfg.minScore = 2;   // giống dump_python.py (nhiều dòng để so sánh)
        int n = 0;
        Map<String, Object> root = Json.map(Json.parse(text));
        java.util.List<Map<String, Object>> all = new java.util.ArrayList<Map<String, Object>>();
        for (Object o : Json.list(root.get("cases"))) {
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
            if (a != null) all.add(a);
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
                else for (String k : new String[]{"sl", "tp1", "tp2", "rr", "klCoin", "rrMuc", "canGan", "slGoc"}) eq(s + " " + sd + " " + k, ep.get(k), gp.get(k));
            }
        }
        // danh sách kết quả: thứ tự, trạng thái, số lý do bỏ qua / cảnh báo, đòn bẩy, ký quỹ
        List<Map<String, Object>> rows = Scoring.rows(all, cfg, 2.5);
        List<Object> er = Json.list(root.get("rows"));
        eq("số dòng kết quả", er.size(), rows.size());
        for (int i = 0; i < Math.min(er.size(), rows.size()); i++) {
            Map<String, Object> e = Json.map(er.get(i)), g = rows.get(i);
            String w = "dòng " + (i + 1) + " " + e.get("coin") + " " + e.get("huong");
            eq(w + " coin", e.get("coin"), g.get("coin"));
            eq(w + " hướng", e.get("huong"), g.get("huong"));
            eq(w + " trạng thái", e.get("trangThai"), g.get("trangThai"));
            eq(w + " số lý do bỏ qua", e.get("nBoQua"), Json.list(g.get("boQua")).size());
            eq(w + " số cảnh báo", e.get("nCanhBao"), Json.list(g.get("canhBao")).size());
            eq(w + " đòn bẩy", e.get("donBay"), g.get("donBay"));
            eq(w + " ký quỹ", e.get("kyQuy"), g.get("kyQuy"));
        }
        System.out.println("Đã so " + n + " coin + " + rows.size() + " dòng kết quả, " + checks + " giá trị, sai " + fails);
        if (fails > 0) System.exit(1);
    }
}
