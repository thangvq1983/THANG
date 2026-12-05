package vn.thang.coinnong.engine;

import java.io.*;
import java.util.*;

/** Đọc tệp dữ liệu kiểm chứng (assets trên Android, thư mục trên máy tính). */
public final class TaiNguyen {
    public interface Doc { InputStream mo(String ten) throws IOException; }
    public static Doc doc = new Doc() { public InputStream mo(String ten) throws IOException { return new FileInputStream(new File(System.getProperty("coinnong.assets", "assets"), ten)); } };
    private static final Map<String, Object> cache = new HashMap<>();

    public static synchronized Map<String, Object> json(String ten) {
        Object o = cache.get(ten);
        if (o == null) {
            try { o = Json.parse(Binance.readAll(doc.mo(ten))); } catch (IOException e) { throw new RuntimeException("Thiếu tệp " + ten, e); }
            cache.put(ten, o);
        }
        return Json.m(o);
    }
    public static byte[] bytes(String ten) throws IOException {
        InputStream in = doc.mo(ten);
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        byte[] b = new byte[1 << 14];
        int n;
        try { while ((n = in.read(b)) > 0) o.write(b, 0, n); } finally { in.close(); }
        return o.toByteArray();
    }
}
