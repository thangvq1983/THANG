package vn.thang.coinnong.engine;

import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của thong_bao.py: chống báo trùng, Telegram, Google Calendar. Không ghi log token / URL bí mật. */
public final class ThongBao {
    static final String GCAL_PREFIX = "https://script.google.com/macros/s/";

    /** Mỗi khoá chỉ báo lại sau `gio` giờ, lưu ra file. */
    public static final class Deduper {
        final File path; final double gio; Map<String, Object> seen;
        public Deduper(File path, double gio) {
            this.path = path; this.gio = gio;
            try { seen = m(Json.parse(CauHinh.readFile(path))); } catch (Exception e) { seen = null; }
            if (seen == null) seen = new LinkedHashMap<>();
        }
        public boolean moi(String k, double now) { Double last = d(seen.get(k)); return last == null || now - last >= gio * 3600; }
        public void ghi(List<String> ks, double now) {
            for (String k : ks) seen.put(k, now);
            for (Iterator<Object> it = seen.values().iterator(); it.hasNext(); ) { Double v = d(it.next()); if (v == null || now - v >= 7 * 86400) it.remove(); }
            try { CauHinh.writeFile(path, Json.dump(seen)); } catch (IOException ignored) {}
        }
    }

    static Object[] post(String url, String body, int timeoutMs) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(timeoutMs);
        c.setReadTimeout(timeoutMs);
        c.setRequestMethod("POST");
        c.setDoOutput(true);
        c.setRequestProperty("Content-Type", "application/json");
        try (OutputStream o = c.getOutputStream()) { o.write(body.getBytes(StandardCharsets.UTF_8)); }
        int st = c.getResponseCode();
        InputStream in = st >= 400 ? c.getErrorStream() : c.getInputStream();
        return new Object[]{st, in == null ? "" : Binance.readAll(in)};
    }

    public static Object[] telegram(String token, String chat, String text) {
        if (token == null || token.isEmpty() || chat == null || chat.isEmpty()) return new Object[]{false, "Chưa điền Telegram"};
        if (!token.matches("[A-Za-z0-9:_-]+")) return new Object[]{false, "Token Telegram không hợp lệ"};
        try {
            Object[] r = post("https://api.telegram.org/bot" + token + "/sendMessage",
                    Json.dump(map("chat_id", chat, "text", text.length() > 4000 ? text.substring(0, 4000) : text, "disable_web_page_preview", true)), 10000);
            if ((Integer) r[0] != 200) return new Object[]{false, "Telegram trả lỗi HTTP " + r[0] + " – kiểm tra token / chat ID"};
            return new Object[]{true, "Đã gửi Telegram"};
        } catch (Exception e) {
            return new Object[]{false, "Không gửi được Telegram: " + e.getClass().getSimpleName()};
        }
    }

    public static Object[] gcal(String url, String token, String tieuDe, String moTa) {
        if (url == null || !url.startsWith(GCAL_PREFIX) || token == null || token.isEmpty()) return new Object[]{false, "Chưa điền Google Calendar"};
        try {
            String u = tieuDe == null ? "" : tieuDe.toUpperCase(Locale.ROOT);   // hướng theo nội dung, không mặc định SHORT
            String side = u.contains("LONG") ? "LONG" : u.contains("SHORT") ? "SHORT" : "INFO";
            Object[] r = post(url, Json.dump(map("token", token, "title", tieuDe, "description", moTa, "side", side,
                    "start_ms", (double) (System.currentTimeMillis() + 120_000), "minutes", 30.0, "remind_min", 1.0)), 20000);
            Map<String, Object> d = m(Json.parse((String) r[1]));
            boolean ok = Json.b(d, "ok");
            return new Object[]{ok, d != null && d.get("error") != null ? s(d, "error") : "Đã tạo sự kiện trên Google Calendar"};
        } catch (Exception e) {
            return new Object[]{false, "Không gửi được Google Calendar: " + e.getClass().getSimpleName()};
        }
    }
}
