package vn.thang.quet6.engine;

import java.io.File;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import vn.thang.quet6.engine.Ind.Candle;

/**
 * So khớp Expert.java với vang/chuyen_gia.py trên cùng dữ liệu (tạo bằng test/dump_expert.py).
 * Chạy: java -cp ... vn.thang.quet6.engine.ParityExpertTest expert.json   -> in số ca / số giá trị sai, thoát 1 nếu có sai.
 */
public final class ParityExpertTest {
    static int checked = 0, bad = 0;

    static List<Candle> cs(Object raw) {
        List<Candle> out = new ArrayList<Candle>();
        for (Object o : Json.list(raw)) {
            List<Object> k = Json.list(o);
            long t = (long) Json.num(k.get(0));
            out.add(new Candle(t, Json.num(k.get(1)), Json.num(k.get(2)), Json.num(k.get(3)), Json.num(k.get(4)), 0, t));
        }
        return out;
    }

    static void eq(String what, Object py, Object jv) {
        checked++;
        boolean ok;
        if (py == null || jv == null) ok = py == jv;
        else if (py instanceof Number || jv instanceof Number) {
            double a = Json.num(py), b = Json.num(jv);
            ok = Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(a));
        } else ok = String.valueOf(py).equals(String.valueOf(jv));
        if (!ok) {
            bad++;
            if (bad <= 20) System.out.println("SAI " + what + ": python=" + py + " java=" + jv);
        }
    }

    public static void main(String[] args) throws Exception {
        String text = new String(Files.readAllBytes(new File(args[0]).toPath()), "UTF-8");
        List<Object> cases = Json.list(Json.parse(text));
        String[] planKeys = {"huong", "vao", "sl", "tp", "kl", "don_bay", "rui_ro_usdt", "loi_muc_tieu_usdt", "ky_quy_usdt",
                "gia_thanh_ly_uoc_tinh", "thanh_ly_an_toan", "giam_khoi_luong"};
        for (Object co : cases) {
            Map<String, Object> c = Json.map(co);
            String sym = (String) c.get("sym");
            List<Expert.Event> ev = new ArrayList<Expert.Event>();
            for (Object e : Json.list(c.get("events"))) {
                List<Object> x = Json.list(e);
                ev.add(new Expert.Event((long) Json.num(x.get(0)), (String) x.get(1)));
            }
            Map<String, Object> rk = Json.map(c.get("risk"));
            Expert.Risk risk = new Expert.Risk();
            risk.capital = Json.num(rk.get("von_usdt"));
            risk.riskPct = Json.num(rk.get("rui_ro_pct"));
            risk.feePct = Json.num(rk.get("phi_moi_chieu_pct"));
            risk.slipPct = Json.num(rk.get("truot_gia_pct"));
            risk.marginCapPct = Json.num(rk.get("ky_quy_toi_da_pct_von"));
            risk.maxLev = Json.num(rk.get("don_bay_toi_da"));
            Map<String, Object> r = Expert.analyze(sym, sym, cs(c.get("k1h")), cs(c.get("k4h")), cs(c.get("k1d")),
                    Json.num(c.get("price")), (long) Json.num(c.get("now")), ev, Expert.Rules.of((String) c.get("kind")), risk,
                    Json.num(c.get("step")), 0.025);
            Map<String, Object> py = Json.map(c.get("out"));
            String id = sym + "@" + (long) Json.num(c.get("now"));
            for (String k : new String[]{"trang_thai", "huong", "diem", "kich_hoat", "lech_atr", "atr_1h", "ema50_h4"})
                eq(id + " " + k, py.get(k), r.get(k));
            eq(id + " số cảnh báo", Json.list(py.get("canh_bao")).size(), ((List<?>) r.get("canh_bao")).size());
            Object pp = py.get("ke_hoach"), jp = r.get("ke_hoach");
            if (pp == null || jp == null) {
                eq(id + " ke_hoach", pp == null ? null : "có", jp == null ? null : "có");
            } else {
                Map<String, Object> pm = Json.map(pp), jm = Json.map(jp);
                for (String k : planKeys) eq(id + " ke_hoach." + k, pm.get(k), jm.get(k));
            }
        }
        System.out.println("Đã so " + cases.size() + " ca, " + checked + " giá trị, sai " + bad);
        if (bad > 0) System.exit(1);
    }
}
