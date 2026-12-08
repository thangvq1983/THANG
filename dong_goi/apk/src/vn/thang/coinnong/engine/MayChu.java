package vn.thang.coinnong.engine;

import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;
import static vn.thang.coinnong.engine.Json.*;

/** Máy chủ HTTP nội bộ (127.0.0.1) phục vụ đúng các API của bản máy tính để dùng chung giao diện. */
public final class MayChu {
    final Core core;
    final int port;
    ServerSocket ss;
    final ExecutorService pool = Executors.newCachedThreadPool(new ThreadFactory() { public Thread newThread(Runnable r) { Thread t = new Thread(r, "http"); t.setDaemon(true); return t; } });
    volatile byte[] page, lwc, icon;
    /** Khoá ngẫu nhiên mỗi lần chạy (Android): chỉ giao diện của ứng dụng biết – app khác trên máy không đổi được cài đặt. */
    public volatile String khoa = null;

    public MayChu(Core core, int port) { this.core = core; this.port = port; }

    public void batDau() throws IOException {
        ss = new ServerSocket();
        ss.setReuseAddress(true);
        ss.bind(new InetSocketAddress(InetAddress.getByName("127.0.0.1"), port), 50);
        Thread t = new Thread(new Runnable() { public void run() {
            while (!ss.isClosed()) {
                try { final Socket s = ss.accept(); pool.execute(new Runnable() { public void run() { phucVu(s); } }); } catch (IOException e) { if (ss.isClosed()) return; }
            }
        } }, "http-accept");
        t.setDaemon(true);
        t.start();
    }

    public void dung() { try { ss.close(); } catch (Exception ignored) {} pool.shutdownNow(); }

    static String readLine(InputStream in) throws IOException {
        ByteArrayOutputStream b = new ByteArrayOutputStream();
        int c;
        while ((c = in.read()) >= 0) {
            if (c == '\n') break;
            if (c != '\r') b.write(c);
            if (b.size() > 16384) throw new IOException("Dòng quá dài");
        }
        if (c < 0 && b.size() == 0) return null;
        return new String(b.toByteArray(), StandardCharsets.UTF_8);
    }

    void phucVu(Socket s) {
        try {
            s.setSoTimeout(30000);
            InputStream in = new BufferedInputStream(s.getInputStream());
            OutputStream out = new BufferedOutputStream(s.getOutputStream(), 1 << 16);
            String rl = readLine(in);
            if (rl == null) return;
            String[] p = rl.split(" ");
            if (p.length < 2) return;
            Map<String, String> h = new HashMap<>();
            String ln;
            while ((ln = readLine(in)) != null && !ln.isEmpty()) {
                int i = ln.indexOf(':');
                if (i > 0) h.put(ln.substring(0, i).trim().toLowerCase(Locale.ROOT), ln.substring(i + 1).trim());
            }
            byte[] body = new byte[0];
            int n = 0;
            try { n = Integer.parseInt(Json.get(h, "content-length", "0")); } catch (NumberFormatException ignored) {}
            if (n > 0 && n < 1_000_000) {
                body = new byte[n];
                int off = 0, r;
                while (off < n && (r = in.read(body, off, n - off)) > 0) off += r;
            }
            Object[] res;
            try { res = xuLy(p[0], p[1], h, body); }
            catch (Throwable e) { res = json(map("error", e.getClass().getSimpleName() + ": " + e.getMessage()), 200); }
            byte[] data = (byte[]) res[1];
            int code = (Integer) res[0];
            String head = "HTTP/1.1 " + code + (code == 200 ? " OK" : code == 403 ? " Forbidden" : " Not Found") + "\r\nContent-Type: " + res[2]
                    + "\r\nCache-Control: no-store\r\nContent-Length: " + data.length + "\r\nConnection: close\r\n\r\n";
            out.write(head.getBytes(StandardCharsets.ISO_8859_1));
            if (!"HEAD".equals(p[0])) out.write(data);
            out.flush();
        } catch (IOException ignored) {
        } finally {
            try { s.close(); } catch (IOException ignored) {}
        }
    }

    static Object[] json(Object o, int code) { return new Object[]{code, Json.dump(o).getBytes(StandardCharsets.UTF_8), "application/json; charset=utf-8"}; }
    static Object[] raw(int code, String s) { return new Object[]{code, s.getBytes(StandardCharsets.UTF_8), "application/json; charset=utf-8"}; }

    boolean hostOk(Map<String, String> h) {
        String x = h.get("host");
        return ("127.0.0.1:" + port).equals(x) || ("localhost:" + port).equals(x);
    }

    boolean originOk(Map<String, String> h) {
        String o = h.get("origin");
        if (o == null) return true;
        return (o.equals("http://127.0.0.1:" + port) || o.equals("http://localhost:" + port)) && Json.get(h, "content-type", "").startsWith("application/json");
    }

    static Map<String, String> query(String path) {
        Map<String, String> q = new HashMap<>();
        int i = path.indexOf('?');
        if (i < 0) return q;
        for (String kv : path.substring(i + 1).split("&")) {
            String[] a = kv.split("=", 2);
            try { q.put(URLDecoder.decode(a[0], "UTF-8"), a.length > 1 ? URLDecoder.decode(a[1], "UTF-8") : ""); } catch (Exception ignored) {}
        }
        return q;
    }

    byte[] tep(String ten) throws IOException { return TaiNguyen.bytes(ten); }

    Object[] xuLy(String method, String full, Map<String, String> h, byte[] body) throws Exception {
        if (!hostOk(h)) return raw(403, "{\"error\":\"forbidden\"}");
        String p = full.split("\\?", 2)[0];
        Map<String, String> q = query(full);
        if (method.equals("GET") || method.equals("HEAD")) {
            if (p.equals("/") || p.equals("/index.html")) { if (page == null) page = tep("index.html"); return new Object[]{200, page, "text/html; charset=utf-8"}; }
            if (p.equals("/static/lwc.js")) { if (lwc == null) lwc = tep("lwc.js"); return new Object[]{200, lwc, "application/javascript; charset=utf-8"}; }
            if (p.equals("/static/icon.png") || p.equals("/favicon.ico")) { if (icon == null) icon = tep("icon.png"); return new Object[]{200, icon, "image/png"}; }
            if (p.equals("/api/status")) return json(map("app", "coin_nong", "busy", core.busy, "phien_ban", Core.PHIEN_BAN), 200);
            if (p.equals("/api/san")) return json(core.duLieuSan(), 200);
            if (p.equals("/api/kiem_chung")) return json(core.duLieuKiemChung(), 200);
            if (p.equals("/api/cai_dat")) return json(core.caiDat(), 200);
            if (p.equals("/api/scalp")) return json(core.duLieuScalp(q), 200);
            if (p.equals("/api/san/coin") || p.equals("/api/nen") || p.equals("/api/oi")) {
                StringBuilder sb = new StringBuilder();
                for (char c : Json.get(q, "s", "").toUpperCase(Locale.ROOT).toCharArray()) if (Character.isLetterOrDigit(c) && c < 128) sb.append(c);
                String sym = sb.length() > 30 ? sb.substring(0, 30) : sb.toString();
                ThiTruong t = core.tt;
                if (t == null || sym.isEmpty()) return json(map("error", "Đang tải dữ liệu lần đầu (khoảng 1–3 phút)…"), 200);
                String tf = Json.get(q, "tf", "1h");
                int lim;
                try { lim = Integer.parseInt(Json.get(q, "limit", "500")); } catch (NumberFormatException e) { lim = 500; }
                if (p.equals("/api/nen")) return json(t.nen(sym, tf, lim), 200);
                if (p.equals("/api/oi")) return json(t.lmb.bieuDo(sym, tf, lim), 200);
                return json(core.chiTietCoin(sym), 200);
            }
            return raw(404, "{\"error\":\"not found\"}");
        }
        if (!method.equals("POST")) return raw(404, "{\"error\":\"not found\"}");
        if (!originOk(h)) return raw(403, "{\"error\":\"forbidden\"}");
        String k = khoa;
        String kh = h.get("x-khoa");
        if (k == null || kh == null || !java.security.MessageDigest.isEqual(k.getBytes(StandardCharsets.UTF_8), kh.getBytes(StandardCharsets.UTF_8)))
            return raw(403, "{\"error\":\"khoa\",\"thong_bao\":\"Hãy mở lại ứng dụng Coin Nóng để đổi cài đặt.\"}");
        Map<String, Object> b = null;
        try { b = m(Json.parse(new String(body, StandardCharsets.UTF_8))); } catch (Exception ignored) {}
        if (b == null) b = new HashMap<>();
        switch (p) {
            case "/api/cai_dat": {
                try { core.CFG.luuBiMat(mm(b, "bi_mat")); }
                catch (IllegalArgumentException e) { return json(with(core.caiDat(), "ok", false, "thong_bao", e.getMessage()), 200); }
                boolean nen0 = Json.b(core.CFG.c, "chay_nen");
                core.CFG.luu(mm(b, "cau_hinh"));
                if (Json.b(core.CFG.c, "chay_nen") != nen0) core.nt.doiCheDo(Json.b(core.CFG.c, "chay_nen"));
                if (core.tuDong()) core.lamMoi();                // thủ công: lưu cài đặt không tự tải lại dữ liệu
                return json(with(core.caiDat(), "ok", true, "thong_bao", "Đã lưu."), 200);
            }
            case "/api/khoi_dong": {
                String m = core.nt.datKhoiDong(Json.b(b, "bat"));
                return json(map("ok", true, "thong_bao", m, "khoi_dong", core.nt.khoiDong()), 200);
            }
            case "/api/pin":
                return json(map("ok", true, "thong_bao", core.nt.moCaiDatPin()), 200);
            case "/api/thu_thong_bao":
                return json(core.thuThongBao(), 200);
            case "/api/lam_moi":
                core.lamMoi();
                return json(map("ok", true), 200);
            case "/api/thoat":
                new Thread(new Runnable() { public void run() { try { Thread.sleep(500); } catch (InterruptedException ignored) {} core.nt.thoat(); } }).start();
                return json(map("ok", true), 200);
            default:
                return raw(404, "{\"error\":\"not found\"}");
        }
    }
}
