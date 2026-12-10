package vn.thang.coinnong.engine;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của cau_hinh.py: cau_hinh.json + .env (bí mật, không bao giờ trả giá trị ra ngoài). */
public final class CauHinh {
    public static final String[] BI_MAT = {"TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "GCAL_URL", "GCAL_TOKEN"};
    static final String[] TB = {"windows", "am_thanh", "telegram", "google_calendar", "coin_vua_nong", "tin_huy_niem_yet", "coin_giam_sau", "tin_hieu_short", "chi_short_manh", "dau_hieu_giam", "bat_dau_chay"};
    final File path, envPath;
    public volatile Map<String, Object> c;

    public CauHinh(File thuMuc) {
        path = new File(thuMuc, "cau_hinh.json");
        envPath = new File(thuMuc, ".env");
        c = doc();
    }

    static Map<String, Object> macDinh() {
        Map<String, Object> tb = new LinkedHashMap<>();
        for (String k : TB) tb.put(k, !k.equals("google_calendar") && !k.equals("chi_short_manh"));
        return map("von_usdt", 1000.0, "rui_ro_pct", 1.0, "cap_nhat_phut", 1.0, "port", 8687.0, "tu_dong_cap_nhat", false, "chay_nen", false, "thong_bao", tb,
                "du_lieu", map("san_khac", true, "oi_tat_ca", true));
    }

    static Map<String, Object> sao(Map<String, Object> a) { return m(Json.parse(Json.dump(a))); }

    static Map<String, Object> gop(Map<String, Object> a, Map<String, Object> b) {
        if (b == null) return a;
        for (Map.Entry<String, Object> e : b.entrySet()) {
            Object v = e.getValue();
            Object cu = a.get(e.getKey());
            if (v instanceof Map && cu instanceof Map) gop(m(cu), m(v));
            else if (cu instanceof Map) continue;                    // sai kiểu (vd. "thong_bao": null) – giữ nguyên, không tắt hết thông báo
            else if (a.containsKey(e.getKey())) a.put(e.getKey(), v);
        }
        return a;
    }

    static Map<String, Object> chuanHoa(Map<String, Object> c) {
        Map<String, Object> md = macDinh();
        Object[][] gh = {{"von_usdt", 10.0, 1e9}, {"rui_ro_pct", 0.1, 5.0}, {"cap_nhat_phut", 1.0, 30.0}};
        for (Object[] g : gh) {
            Double v = d(c.get(g[0]));
            c.put((String) g[0], v == null || v.isNaN() ? md.get(g[0]) : Math.min((Double) g[2], Math.max((Double) g[1], v)));
        }
        c.put("cap_nhat_phut", (double) (long) d0(c, "cap_nhat_phut"));
        Double p = d(c.get("port"));
        long port = p == null ? 8687 : p.longValue();
        if (port < 1024 || port > 65535) port = 8687;
        c.put("port", (double) port);
        c.put("tu_dong_cap_nhat", Json.b(c, "tu_dong_cap_nhat"));
        c.put("chay_nen", Json.b(c, "chay_nen"));
        Map<String, Object> tb = mm(c, "thong_bao");
        if (tb == null) { tb = new LinkedHashMap<>(); c.put("thong_bao", tb); }
        for (String k : TB) tb.put(k, Json.b(tb, k));
        Map<String, Object> dl = mm(c, "du_lieu");
        if (dl == null) { dl = new LinkedHashMap<>(); c.put("du_lieu", dl); }
        for (String k : new String[]{"san_khac", "oi_tat_ca"}) dl.put(k, dl.containsKey(k) ? Json.b(dl, k) : true);
        return c;
    }

    Map<String, Object> doc() {
        Map<String, Object> c = macDinh();
        try { gop(c, m(Json.parse(readFile(path)))); } catch (Exception ignored) {}
        return chuanHoa(c);
    }

    public synchronized Map<String, Object> luu(Map<String, Object> moi) throws IOException {
        Map<String, Object> n = chuanHoa(gop(sao(c), moi == null ? new HashMap<>() : moi));
        writeFile(path, Json.dump(n));
        c = n;
        return n;
    }

    public double von() { return d0(c, "von_usdt"); }
    public double rr() { return d0(c, "rui_ro_pct"); }
    public Map<String, Object> tb() { return mm(c, "thong_bao"); }
    public boolean duLieu(String k) { Map<String, Object> dl = mm(c, "du_lieu"); return dl == null || !dl.containsKey(k) || Json.b(dl, k); }

    public Map<String, String> env() {
        Map<String, String> v = new LinkedHashMap<>();
        if (!envPath.exists()) return v;
        try {
            for (String ln : readFile(envPath).split("\r?\n")) {
                ln = ln.trim();
                if (ln.isEmpty() || ln.startsWith("#") || !ln.contains("=")) continue;
                int i = ln.indexOf('=');
                String k = ln.substring(0, i).trim(), x = ln.substring(i + 1).trim();
                if (x.length() >= 2 && x.charAt(0) == x.charAt(x.length() - 1) && (x.charAt(0) == '"' || x.charAt(0) == '\'')) x = x.substring(1, x.length() - 1);
                v.put(k, x);
            }
        } catch (IOException ignored) {}
        return v;
    }

    public Map<String, Object> trangThaiBiMat() {
        Map<String, String> e = env();
        Map<String, Object> r = new LinkedHashMap<>();
        for (String k : BI_MAT) r.put(k, e.get(k) != null && !e.get(k).isEmpty());
        return r;
    }

    public synchronized void luuBiMat(Map<String, Object> thayDoi) throws IOException {
        Map<String, String> sach = new LinkedHashMap<>();
        if (thayDoi != null) for (String k : BI_MAT) {
            Object v = thayDoi.get(k);
            if (v != null && !v.toString().trim().isEmpty()) sach.put(k, v.toString().trim());
        }
        for (String v : sach.values()) if (v.contains("\r") || v.contains("\n") || v.contains("\u0000")) throw new IllegalArgumentException("Giá trị không được chứa xuống dòng");
        if (sach.isEmpty()) return;
        List<String> out = new ArrayList<>();
        Set<String> done = new HashSet<>();
        if (envPath.exists()) for (String ln : readFile(envPath).split("\r?\n")) {
            String k = ln.contains("=") && !ln.trim().startsWith("#") ? ln.split("=", 2)[0].trim() : null;
            if (k != null && sach.containsKey(k)) { done.add(k); out.add(k + "=" + sach.get(k)); continue; }
            if (!ln.isEmpty()) out.add(ln);
        }
        for (Map.Entry<String, String> e : sach.entrySet()) if (!done.contains(e.getKey())) out.add(e.getKey() + "=" + e.getValue());
        writeFile(envPath, Json.join("\n", out) + "\n");
    }

    public static String readFile(File f) throws IOException { return Binance.readAll(new FileInputStream(f)); }

    public static void writeFile(File f, String s) throws IOException {
        File tmp = new File(f.getPath() + ".tmp");
        try (OutputStream o = new FileOutputStream(tmp)) { o.write(s.getBytes(StandardCharsets.UTF_8)); }
        if (!tmp.renameTo(f)) { f.delete(); if (!tmp.renameTo(f)) throw new IOException("Không ghi được " + f.getName()); }
    }
}
