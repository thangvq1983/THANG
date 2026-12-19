package vn.thang.coinnong.engine;

import java.io.*;
import java.text.SimpleDateFormat;
import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của app.py: luồng nền + dữ liệu cho giao diện + thông báo. Không phụ thuộc Android. */
public final class Core {
    public static final String PHIEN_BAN = "3.5.1";

    /** Phần riêng của nền tảng (Android / máy tính). */
    public interface NenTang {
        String ten();                                   // "android" | "desktop"
        void thongBao(String tieuDe, List<Object> dong, String sym, boolean amThanh);
        boolean khoiDong();
        String datKhoiDong(boolean bat);                // trả thông báo
        void thoat();
        String moCaiDatPin();                           // trả thông báo
        void trangThai(String msg);                     // cập nhật dòng chạy nền
        void doiCheDo(boolean chayNen);                 // bật / tắt chạy nền (dịch vụ tiền cảnh + giữ máy thức)
    }

    public final File thuMuc;
    public final CauHinh CFG;
    public final NenTang nt;
    public final Binance cli = new Binance();
    public volatile ThiTruong tt;
    TinTuc tin;
    public volatile boolean busy = false;
    public volatile String msg = "Đang khởi động…", loi = null;
    volatile boolean lanDau = true, daNap = false;
    volatile int soLuot = 0;
    final List<Object> canhBao = new ArrayList<>();
    volatile Map<String, Object> tinOut = map("su_kien", new ArrayList<>(), "msg", "Chưa chạy");
    final Object kick = new Object();
    volatile boolean kicked = false, dung = false;
    final Object notifyLock = new Object();
    /** Gửi thông báo (Telegram có thể chậm tới 20 giây) trên luồng riêng để không chặn việc cập nhật dữ liệu. */
    final java.util.concurrent.ExecutorService guiPool = java.util.concurrent.Executors.newSingleThreadExecutor(new java.util.concurrent.ThreadFactory() {
        public Thread newThread(Runnable r) { Thread t = new Thread(r, "gui-thong-bao"); t.setDaemon(true); return t; } });

    static final long GUI_TOI_DA_MS = 10 * 60_000L;   // tin chờ gửi quá 10 phút (mạng chậm/mất): bỏ – "vào trước HH:MM" có thể đã quá hạn

    void guiSau(final String tieu, final List<Object> dong, final String sym) {
        final Map<String, Object> tb = CFG.tb();
        final long t0 = System.currentTimeMillis();
        guiPool.execute(new Runnable() { public void run() {
            if (System.currentTimeMillis() - t0 > GUI_TOI_DA_MS) return;
            try { gui(tieu, dong, sym, tb); } catch (Exception ignored) {}
        } });
    }
    public Binance.Nguon nguonTin = null;     // để kiểm thử

    public Core(File thuMuc, NenTang nt) {
        this.thuMuc = thuMuc;
        thuMuc.mkdirs();
        this.CFG = new CauHinh(thuMuc);
        this.nt = nt;
    }

    File daBao() { return new File(thuMuc, "da_bao.json"); }

    private ThongBao.Deduper ddMem = null;
    /** Danh sách "đã báo" giữ trong bộ nhớ (file chỉ để lưu): ghi file lỗi không làm báo lặp. Gọi trong notifyLock. */
    ThongBao.Deduper dd() { if (ddMem == null) ddMem = new ThongBao.Deduper(daBao(), 72); return ddMem; }

    /** Chỉ ghi nhận khoá (lượt đầu, hoặc loại thông báo đang tắt) – bật lại sau không bị dồn báo coin cũ. */
    List<Object[]> ghiNhan(List<Object[]> items, double now) {
        synchronized (notifyLock) {
            ThongBao.Deduper dd = dd();
            List<String> ks = new ArrayList<>();
            for (Object[] x : items) if (dd.moi((String) x[0], now)) ks.add((String) x[0]);
            dd.ghi(ks, now);
        }
        return new ArrayList<>();
    }

    Map<String, List<Object>> tinTheoCoin() {
        Map<String, List<Object>> tin = new HashMap<>();
        for (Object e : ll(tinOut, "su_kien")) {
            String sy = s(m(e), "sym");
            if (!tin.containsKey(sy)) tin.put(sy, new ArrayList<Object>());
            tin.get(sy).add(e);
        }
        return tin;
    }

    // ---------------------------------------------------------------- thông báo
    void themCanhBao(String loai, String tieuDe, List<Object> dong, String sym, double now) {
        synchronized (canhBao) {
            canhBao.add(map("ts", (double) (long) (now * 1000), "loai", loai, "tieu_de", tieuDe, "dong", dong, "sym", sym));
            while (canhBao.size() > 60) canhBao.remove(0);
        }
    }

    /** Gửi qua mọi kênh đang bật. Trả kết quả từng kênh. */
    public List<Object[]> gui(final String tieuDe, List<Object> dong, String sym, Map<String, Object> tb) {
        List<Object[]> kq = new ArrayList<>();
        if (Json.b(tb, "windows")) {
            try { nt.thongBao(tieuDe, dong, sym, Json.b(tb, "am_thanh")); kq.add(new Object[]{"điện thoại", true, ""}); }
            catch (Exception e) { kq.add(new Object[]{"điện thoại", false, e.getMessage() != null ? e.getMessage() : e.getClass().getSimpleName()}); }
        }
        Map<String, String> env = CFG.env();
        StringBuilder text = new StringBuilder(tieuDe);
        for (Object x : dong) text.append('\n').append(x);
        if (Json.b(tb, "telegram") && env.get("TELEGRAM_BOT_TOKEN") != null && !env.get("TELEGRAM_BOT_TOKEN").isEmpty()) {
            Object[] r = ThongBao.telegram(env.get("TELEGRAM_BOT_TOKEN"), env.get("TELEGRAM_CHAT_ID"), text + "\n(Phần mềm không đặt lệnh – tự kiểm tra trước khi vào)");
            kq.add(new Object[]{"telegram", r[0], r[1]});
        }
        if (Json.b(tb, "google_calendar") && env.get("GCAL_URL") != null && !env.get("GCAL_URL").isEmpty()) {
            final String mt = text.substring(tieuDe.length()).trim();
            final Map<String, String> ev = env;
            new Thread(new Runnable() { public void run() { ThongBao.gcal(ev.get("GCAL_URL"), ev.get("GCAL_TOKEN"), tieuDe, mt); } }, "gcal").start();
            kq.add(new Object[]{"google_calendar", true, "đang gửi"});
        }
        return kq;
    }

    List<Object[]> guiThongBao(List<Object[]> items, double now, String loai) {
        List<Object[]> moi = new ArrayList<>();
        if (items.isEmpty()) return moi;
        synchronized (notifyLock) {
            ThongBao.Deduper dd = dd();
            List<String> ks = new ArrayList<>();
            for (Object[] x : items) if (dd.moi((String) x[0], now)) moi.add(x);
            for (Object[] x : moi) {
                @SuppressWarnings("unchecked") List<Object> dong = (List<Object>) x[2];
                themCanhBao(loai, (String) x[1], dong, (String) x[3], now);
                guiSau((String) x[1], dong, (String) x[3]);
                ks.add((String) x[0]);
            }
            dd.ghi(ks, now);
        }
        return moi;
    }

    static String base(String sym) { return sym.replace("USDT", ""); }

    static String oiTxt(Map<String, Object> r) {
        Map<String, Object> o = mm(r, "oi");
        List<String> p = new ArrayList<>();
        String[][] ks = {{"oi4", "OI 4h"}, {"oi24", "24h"}};
        for (String[] k : ks) { Double v = d(o, k[0]); if (v != null) p.add(k[1] + " " + Fmt.f("%+.0f%%", v * 100)); }
        return p.isEmpty() ? "" : " · " + Json.join(" · ", p);
    }

    List<Object[]> baoCoinNong(Map<String, Object> out, double now, boolean gieo) {
        List<Object[]> items = new ArrayList<>();
        for (Object o : ll(out, "dang_nong")) {
            Map<String, Object> r = m(o);
            Map<String, Object> f = mm(r, "dac_trung"), l = mm(r, "lich_su");
            Map<String, Object> kl = KetLuan.nhanNgan(with(r, "danh_sach", "dang_nong"), null);
            List<Object> dong = list(Fmt.f("Kết luận: %s · funding %.3f%% · KL 24h %.0fM USDT", kl.get("nhan"), d0(r, "funding") * 100, d0(r, "vol24") / 1e6) + oiTxt(r),
                    Fmt.f("%d lần tương tự: %.0f%% giá thấp hơn sau 72h, %.0f%% còn tăng ≥20%% – không long",
                            (long) d0(r, "so_mau"), d0(l, "giam_72h") * 100, d0(l, "tang_them_20") * 100));
            items.add(new Object[]{"nong|" + s(r, "sym"), Fmt.f("🔥 %s tăng nóng %+.0f%%/24h", base(s(r, "sym")), d0(f, "tang24") * 100), dong, s(r, "sym")});
        }
        if (gieo || !Json.b(CFG.tb(), "coin_vua_nong")) return ghiNhan(items, now);
        return guiThongBao(items, now, "nong");
    }

    List<Object[]> baoTinHieuShort(Map<String, Object> out, double now) {
        List<Object[]> items = new ArrayList<>();
        Map<String, List<Object>> tin = tinTheoCoin();
        for (String lst : new String[]{"dang_nong", "da_nong"}) for (Object o : ll(out, lst)) {
            Map<String, Object> r = m(o), th = mm(r, "tin_hieu_short");
            if (th == null || !("VAO".equals(s(th, "trang_thai")) || "CHO".equals(s(th, "trang_thai")))) continue;
            Map<String, Object> k = KetLuan.ketLuan(with(r, "danh_sach", lst), null, tin.get(s(r, "sym")), null, d(r, "gia"));
            if (Json.b(CFG.tb(), "chi_short_manh") && !Boolean.TRUE.equals(th.get("manh"))) continue;   // chỉ tín hiệu ⭐ mạnh
            String sao = Boolean.TRUE.equals(th.get("manh")) ? "⭐ " : "";
            if ("CHO".equals(s(th, "trang_thai"))) {      // vào sớm: LỆNH CHỜ BÁN tại mức gãy; mức đổi thì báo lại
                Map<String, Object> kh = "cho".equals(k.get("muc")) && k.get("tin") == null
                        ? TinHieuShort.keHoach(th, null, CFG.von(), Math.min(CFG.rr(), 0.5)) : null;
                if (kh == null) continue;
                List<Object> dong = list("Đặt LỆNH CHỜ BÁN (Sell Stop) tại " + Fmt.g6(d0(kh, "vao")) + " · Cắt lỗ: " + Fmt.g6(d0(kh, "sl"))
                                + " · Chốt lời: " + Fmt.g6(d0(kh, "tp1")) + " (hoặc " + Fmt.g6(d0(kh, "tp2")) + ")",
                        "Khối lượng ~" + Fmt.comma0(d0(kh, "gia_tri_lenh")) + " USDT (chạm cắt lỗ mất " + Fmt.fix(d0(kh, "rui_ro_usdt"), 2)
                                + " USDT) · giá hiện tại " + Fmt.g6(d0(r, "gia")),
                        "Giá thủng mức này là khớp ngay, không cần đợi nến 1h đóng. Có thông báo mức mới thì hủy lệnh chờ cũ, đặt lại. "
                                + "Thử nghiệm, lợi thế nhỏ." + oiTxt(r));
                items.add(new Object[]{"shortcho|" + s(r, "sym") + "|" + Fmt.g8(d0(th, "muc_gay")), "⏳ ĐẶT LỆNH CHỜ SHORT " + sao + base(s(r, "sym"))
                        + " tại " + Fmt.g6(d0(kh, "vao")), dong, s(r, "sym")});
                continue;
            }
            if (!"short".equals(k.get("muc")) || k.get("tin") != null) continue;   // luật né / tin hủy hợp đồng chặn, hoặc lệnh theo tin
            Map<String, Object> kh = TinHieuShort.keHoach(th, d(r, "gia"), CFG.von(), Math.min(CFG.rr(), 0.5));
            if (kh == null) continue;
            List<Object> dong = list("Vào lệnh: SHORT ở giá ~" + Fmt.g6(d0(kh, "vao")) + " · Cắt lỗ: " + Fmt.g6(d0(kh, "sl")) + " · Chốt lời: "
                            + Fmt.g6(d0(kh, "tp1")) + " (hoặc " + Fmt.g6(d0(kh, "tp2")) + ")",
                    "Đóng lệnh lúc " + (d0(kh, "dong_truoc_ms") > 0 ? Fmt.gioVN("HH:mm dd/MM", (long) d0(kh, "dong_truoc_ms")) : "–") + " nếu chưa chạm · Khối lượng ~"
                            + Fmt.comma0(d0(kh, "gia_tri_lenh")) + " USDT (chạm cắt lỗ mất " + Fmt.fix(d0(kh, "rui_ro_usdt"), 2) + " USDT)",
                    "Thử nghiệm, lợi thế nhỏ (~+0,1R/lệnh). Quá giờ vào thì bỏ, không đuổi theo." + oiTxt(r));
            items.add(new Object[]{"short|" + s(r, "sym") + "|" + (long) d0(th, "t_gay"), "🔻 SHORT NGAY " + sao + base(s(r, "sym"))
                    + (Boolean.TRUE.equals(th.get("vao_som")) ? " – giá vừa thủng mức gãy" : " – vào trước " + hm(d0(kh, "vao_truoc_ms"))), dong, s(r, "sym")});
        }
        if (!Json.b(CFG.tb(), "tin_hieu_short")) return ghiNhan(items, now);
        return guiThongBao(items, now, "short");
    }

    /** Coin có đủ 3/3 dấu hiệu sắp giảm (4h): cảnh báo, không phải lệnh short – như app.bao_dau_hieu. */
    List<Object[]> baoDauHieu(Map<String, Object> out, double now, boolean gieo) {
        Map<String, Object> tk = TongHop.thongKeDauHieu(3);
        Map<String, Object> a = tk == null ? null : mm(tk, "truoc"), b = tk == null ? null : mm(tk, "sau");
        List<Object[]> items = new ArrayList<>();
        for (Object o : ll(out, "tat_ca")) {
            Map<String, Object> r = m(o), dh = mm(r, "dh");
            if (dh == null || d0(dh, "so") != 3) continue;
            List<Object> dong = list(Fmt.f("Tăng 24h %+.0f%% (top 10%%) · volume x%.1f so với TB 7 ngày (top 10%%) · funding %.4f%% (thấp nhất 10%%)",
                            d0(r, "r24") * 100, d0(r, "vsurge"), d0(r, "funding") * 100) + oiTxt(r),
                    Fmt.f("Lịch sử: %.0f–%.0f%% số lần giá thấp hơn sau 4h (bình thường 53%%), trung bình %+.1f%% đến %+.1f%%.",
                            d0(a, "giam4") * 100, d0(b, "giam4") * 100, d0(a, "tb4"), d0(b, "tb4")),
                    "CẢNH BÁO, không phải lệnh short: sau phí + funding chưa có lãi chắc chắn. Đừng long đuổi; đang long thì cân nhắc chốt lời.");
            items.add(new Object[]{"dh|" + s(r, "sym"), "⚠️ " + base(s(r, "sym")) + " dấu hiệu SẮP GIẢM (4h tới) – đủ 3/3", dong, s(r, "sym")});
        }
        if (gieo || !Json.b(CFG.tb(), "dau_hieu_giam")) return ghiNhan(items, now);
        return guiThongBao(items, now, "dh");
    }

    static String dsBd(List<Map<String, Object>> L) {
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < Math.min(6, L.size()); i++) {
            if (i > 0) b.append(", ");
            b.append(base(s(L.get(i), "sym"))).append(' ').append(Fmt.f("%+.0f%%", d0(mm(L.get(i), "bd"), "r4") * 100));
        }
        if (L.size() > 6) b.append(" … +").append(L.size() - 6);
        return b.toString();
    }

    /** BÁO SỚM coin vừa bắt đầu chạy mạnh (±10%/4h) – gộp 1 thông báo mỗi lượt, như app.bao_bat_dau. */
    List<Map<String, Object>> baoBatDau(Map<String, Object> out, double now, boolean gieo) {
        List<Map<String, Object>> moi = new ArrayList<>();
        List<Map<String, Object>> rows = new ArrayList<>();
        for (Object o : ll(out, "tat_ca")) { Map<String, Object> bd = mm(m(o), "bd"); if (bd != null && d0(bd, "gio") <= 1) rows.add(m(o)); }
        if (rows.isEmpty()) return moi;
        synchronized (notifyLock) {
            ThongBao.Deduper dd = dd();
            for (Map<String, Object> r : rows) if (dd.moi(khoaBd(r), now)) moi.add(r);
            if (moi.isEmpty()) return moi;
            List<String> ks = new ArrayList<>();
            for (Map<String, Object> r : moi) ks.add(khoaBd(r));
            if (gieo || !Json.b(CFG.tb(), "bat_dau_chay")) { dd.ghi(ks, now); return new ArrayList<>(); }
            List<Map<String, Object>> tang = new ArrayList<>(), giam = new ArrayList<>();
            for (Map<String, Object> r : moi) ("tang".equals(s(mm(r, "bd"), "huong")) ? tang : giam).add(r);
            Collections.sort(tang, new Comparator<Map<String, Object>>() { public int compare(Map<String, Object> a, Map<String, Object> b) { return Double.compare(d0(mm(b, "bd"), "r4"), d0(mm(a, "bd"), "r4")); } });
            Collections.sort(giam, new Comparator<Map<String, Object>>() { public int compare(Map<String, Object> a, Map<String, Object> b) { return Double.compare(d0(mm(a, "bd"), "r4"), d0(mm(b, "bd"), "r4")); } });
            List<String> phan = new ArrayList<>();
            if (!tang.isEmpty()) phan.add("🚀 " + tang.size() + " coin bắt đầu TĂNG");
            if (!giam.isEmpty()) phan.add("🔻 " + giam.size() + " coin bắt đầu GIẢM");
            String tieu = "⏱️ Báo sớm: " + Json.join(" · ", phan) + " (4 giờ qua)";
            Map<String, Object> nhom = mm(BatDau.loadKiemChung(), "nhom");
            Map<String, Object> g = nhom == null ? null : mm(nhom, tang.isEmpty() ? "giam" : "tang");
            double a = d0(g == null ? null : mm(g, "truoc"), "tiep10"), b2 = d0(g == null ? null : mm(g, "sau"), "tiep10");
            List<Object> dong = new ArrayList<>();
            if (!tang.isEmpty()) dong.add("Tăng: " + dsBd(tang));
            if (!giam.isEmpty()) dong.add("Giảm: " + dsBd(giam));
            dong.add(Fmt.f("Lịch sử: chỉ khoảng %.0f–%.0f%% số lần chạy tiếp thêm 10%% trong 24h, số lần quay đầu 10%% gần bằng.", Math.min(a, b2) * 100, Math.max(a, b2) * 100));
            dong.add("CHỈ ĐỂ THEO DÕI – không phải lệnh LONG/SHORT: vào theo hay ngược hướng đều chưa có lãi ổn định sau phí.");
            Map<String, Object> top = tang.isEmpty() ? giam.get(0) : tang.get(0);
            themCanhBao("bd", tieu, dong, s(top, "sym"), now);
            guiSau(tieu, dong, s(top, "sym"));
            dd.ghi(ks, now);
        }
        return moi;
    }

    static String khoaBd(Map<String, Object> r) { return "bd|" + s(r, "sym") + "|" + (long) d0(mm(r, "bd"), "t"); }

    List<Map<String, Object>> baoGiamSau(Map<String, Object> out, double now) {
        List<Map<String, Object>> moi = new ArrayList<>();
        List<Map<String, Object>> rows = new ArrayList<>();
        Map<String, List<Object>> tin = tinTheoCoin();
        for (Object o : ll(out, "giam_sau")) {
            Map<String, Object> r = m(o);
            if (!Json.b(r, "trong_cua_so") || mm(r, "ke_hoach_long") == null) continue;
            if (!"LONG".equals(KetLuan.ketLuan(with(r, "danh_sach", "giam_sau"), null, tin.get(s(r, "sym")), null, null).get("huong"))) continue;
            rows.add(r);
        }
        if (rows.isEmpty()) return moi;
        synchronized (notifyLock) {
            ThongBao.Deduper dd = dd();
            for (Map<String, Object> r : rows) if (dd.moi(khoaGiam(r), now)) moi.add(r);
            if (moi.isEmpty()) return moi;
            if (!Json.b(CFG.tb(), "coin_giam_sau")) {
                List<String> ks = new ArrayList<>();
                for (Map<String, Object> r : moi) ks.add(khoaGiam(r));
                dd.ghi(ks, now);
                return new ArrayList<>();
            }
            Collections.sort(moi, new Comparator<Map<String, Object>>() { public int compare(Map<String, Object> a, Map<String, Object> b) { return Double.compare(d0(a, "giam_luc_phat_hien"), d0(b, "giam_luc_phat_hien")); } });
            Map<String, Object> top = moi.get(0);
            String tieu = Fmt.f("📉 Thị trường sập (BTC %+.1f%%/24h) – LONG HỒI NGAY %d coin (thử nghiệm)", d0(top, "btc24_luc_do") * 100, moi.size());
            StringBuilder b = new StringBuilder();
            for (int i = 0; i < Math.min(8, moi.size()); i++) {
                if (i > 0) b.append(", ");
                b.append(base(s(moi.get(i), "sym"))).append(' ').append(Fmt.f("%.0f%%", d0(moi.get(i), "giam_luc_phat_hien") * 100));
            }
            if (moi.size() > 8) b.append(" … +").append(moi.size() - 8);
            Map<String, Object> khT = mm(top, "ke_hoach_long");
            Double nDot = d(khT, "so_coin_cung_dot");
            List<Object> dong = list(b.toString(), "Vào lệnh: LONG ngay ở giá hiện tại, trong 2 giờ đầu · Cắt lỗ: thấp hơn giá vào 20% · Chốt lời: cao hơn giá vào 20% · chưa chạm thì đóng lệnh 72 giờ sau khi vào",
                    Fmt.f("Rủi ro: TỔNG tối đa 1%% vốn cho CẢ ĐỢT sập (~%.2f%% mỗi coin, %d coin cùng đợt) – đã vào đủ 1%% thì không vào thêm. Lợi thế yếu, thử nghiệm.",
                            d0(khT, "rui_ro_pct"), nDot != null ? nDot.longValue() : (long) moi.size()));
            themCanhBao("giam", tieu, dong, s(top, "sym"), now);
            guiSau(tieu, dong, s(top, "sym"));
            List<String> ks = new ArrayList<>();
            for (Map<String, Object> r : moi) ks.add(khoaGiam(r));
            dd.ghi(ks, now);
        }
        return moi;
    }

    static String pyFloat(double x) {
        if (x == Math.rint(x) && Math.abs(x) < 1e16) return String.valueOf(x);       // 2.0
        return String.valueOf(x);
    }

    static String khoaGiam(Map<String, Object> r) { return "giam|" + s(r, "sym") + "|" + pyFloat(d0(r, "gia_luc_phat_hien")); }

    static String hm(double ms) { return ms > 0 ? Fmt.gioVN("HH:mm", (long) ms) : "–"; }

    List<Object[]> baoTin(List<Object> ev, double now) {
        if (!Json.b(CFG.tb(), "tin_huy_niem_yet")) return new ArrayList<>();
        // (tin: giữ như bản máy tính – tắt thì không báo; trạng thái CHỜ/CÓ THỂ SHORT chỉ kéo dài 2 giờ nên không dồn báo)
        List<Object[]> items = new ArrayList<>();
        for (Object o : ev) {
            Map<String, Object> r = m(o);
            String tt = s(r, "trang_thai");
            if (!"HUY_SPOT".equals(s(r, "loai")) || !("CHỜ".equals(tt) || "CÓ THỂ SHORT".equals(tt))) continue;
            Map<String, Object> p = mm(r, "ke_hoach");
            if ("CÓ THỂ SHORT".equals(tt) && (p == null || p.isEmpty())) continue;   // chưa có giá: chờ lượt sau để báo kèm điểm vào
            String b = base(s(r, "sym"));
            String tieu = "CHỜ".equals(tt) ? "📰 Tin hủy niêm yết " + b + " – CHƯA VÀO, chờ tới " + hm(d0(r, "vao_tu_ms")) + " mới short"
                    : "🔻 SHORT NGAY " + b + " – tin hủy niêm yết, vào trước " + hm(d0(r, "vao_den_ms"));
            List<Object> dong = list(s(r, "tieu_de"), s(r, "huong_dan"));
            if (p != null && !p.isEmpty())
                dong.add("Vào lệnh: SHORT ở giá ~" + Fmt.g6(d0(p, "vao")) + " · Cắt lỗ: " + Fmt.g6(d0(p, "sl")) + " (+" + TinTuc.num(p.get("sl_pct")) + "%) · đóng lệnh sau "
                        + TinTuc.num(p.get("giu_gio")) + " giờ · " + Fmt.f("khối lượng ~%.0f USDT (rủi ro 0,5%% vốn)", d0(p, "gia_tri_lenh")));
            dong.add("Mẫu kiểm chứng nhỏ (24 tin) – rủi ro nhỏ, luôn đặt cắt lỗ");
            items.add(new Object[]{"tin|" + s(r, "sym") + "|" + (long) d0(r, "t") + "|" + tt, tieu, dong, s(r, "sym")});
        }
        return guiThongBao(items, now, "tin");
    }

    // ---------------------------------------------------------------- luồng nền
    void chayThiTruong() {
        busy = true;
        try {
            if (tt == null) tt = new ThiTruong(cli, CFG.von(), CFG.rr());
            tt.von = CFG.von();
            tt.rr = CFG.rr();
            tt.sanKhacBat = CFG.duLieu("san_khac");
            tt.oiTatCaBat = CFG.duLieu("oi_tat_ca");
            if (!daNap) { daNap = true; tt.napBoDem(new File(thuMuc, "nen_1h.bin")); }
            Map<String, Object> out = tt.update();
            msg = tt.msg;
            loi = null;
            double now = System.currentTimeMillis() / 1000.0;
            // Lượt đầu chỉ ghi nhận (không báo lại) khi dịch vụ NỀN khởi động lại. Chế độ thủ công: lượt khi mở ứng dụng
            // chính là lượt cập nhật – phải báo bình thường (chống trùng 72h đã tránh báo lặp).
            boolean gieo = lanDau && daBao().exists() && Json.b(CFG.c, "chay_nen");
            soLuot++;
            lanDau = tt.loadedHour == null && soLuot < 3;     // lượt đầu chưa tải đủ nến: tiếp tục chỉ ghi nhận (tối đa 3 lượt)
            // mỗi loại thông báo tách riêng: một loại lỗi không chặn các loại khác
            try { baoCoinNong(out, now, gieo); } catch (Throwable e) { System.err.println("báo coin nóng: " + e); }
            try { baoGiamSau(out, now); } catch (Throwable e) { System.err.println("báo giảm sâu: " + e); }
            try { baoTinHieuShort(out, now); } catch (Throwable e) { System.err.println("báo short: " + e); }
            try { baoDauHieu(out, now, gieo); } catch (Throwable e) { System.err.println("báo dấu hiệu: " + e); }
            try { baoBatDau(out, now, gieo); } catch (Throwable e) { System.err.println("báo sớm: " + e); }
            try { theoDoiBuoc(); } catch (Throwable e) { System.err.println("kết quả thật: " + e); }
            tt.luuBoDem(new File(thuMuc, "nen_1h.bin"));
        } catch (Throwable e) {
            loi = e.getClass().getSimpleName() + ": " + e.getMessage();
            msg = "Lỗi tải dữ liệu – sẽ thử lại";
        } finally {
            busy = false;
            try { nt.trangThai(msg); } catch (Exception ignored) {}
        }
    }

    public void lamMoi() { synchronized (kick) { kicked = true; kick.notifyAll(); } }

    /** Tuổi dữ liệu thị trường (ms); rất lớn nếu chưa có. */
    public long tuoiDuLieuMs() {
        ThiTruong t = tt;
        Double tm = t == null || t.out == null ? null : d(t.out, "time");
        return tm == null ? Long.MAX_VALUE : System.currentTimeMillis() - tm.longValue();
    }

    /** Tự cập nhật theo chu kỳ? Tắt (mặc định trên điện thoại) = chỉ cập nhật khi mở ứng dụng và khi bấm 🔄. */
    public boolean tuDong() { return Json.b(CFG.c, "tu_dong_cap_nhat") || Json.b(CFG.c, "chay_nen"); }

    void vongThiTruong() {
        while (!dung) {
            try { chayThiTruong(); } catch (Throwable ignored) {}
            if (!tuDong()) {                                   // thủ công: tin sàn cập nhật cùng lúc, rồi chờ người dùng bấm 🔄
                try { chayTin(); } catch (Throwable e) { tinOut = with(tinOut, "msg", "Lỗi đọc tin Binance: " + e.getClass().getSimpleName()); }
                if (!busy && loi == null && tt != null) msg = tt.msg + " · bấm 🔄 để cập nhật";
            }
            // chạy nền: tối thiểu 3 phút/lượt để đỡ hao pin (tín hiệu short có cửa sổ vào 1–2 giờ nên vẫn kịp)
            long phut = (long) Math.max(Json.b(CFG.c, "chay_nen") ? 3 : 1, d0(CFG.c, "cap_nhat_phut"));
            long until = System.currentTimeMillis() + phut * 60_000;
            synchronized (kick) {
                while (!kicked && !dung && (!tuDong() || System.currentTimeMillis() < until)) {
                    try { kick.wait(tuDong() ? Math.max(1, until - System.currentTimeMillis()) : 60_000); } catch (InterruptedException e) { return; }
                }
                kicked = false;
            }
        }
    }

    synchronized void chayTin() {
        if (tin == null) tin = new TinTuc(new TinTuc.GetJson() { public Object get(String u) throws Exception {
            if (nguonTin != null) return Json.parse(nguonTin.get(u, null));
            java.net.HttpURLConnection c = (java.net.HttpURLConnection) new java.net.URL("https://www.binance.com" + u).openConnection();
            c.setConnectTimeout(15000);
            c.setReadTimeout(20000);
            c.setRequestProperty("User-Agent", "Mozilla/5.0");
            c.setRequestProperty("Accept", "application/json");
            if (c.getResponseCode() != 200) throw new IOException("HTTP " + c.getResponseCode());
            return Json.parse(Binance.readAll(c.getInputStream()));
        } });
        long nowMs = System.currentTimeMillis();
        tin.lay(nowMs);
        Set<String> perps;
        Map<String, Double> gia = new HashMap<>();
        ThiTruong t = tt;
        if (t != null && !t.onboard.isEmpty()) {
            perps = new HashSet<>(t.onboard.keySet());
            for (Map.Entry<String, Map<String, Object>> e : t.tick.entrySet()) { Double p = d(e.getValue(), "lastPrice"); if (p != null) gia.put(e.getKey(), p); }
        } else {
            perps = new HashSet<>();
            for (Object o : ll(cli.exchangeInfo(), "symbols")) {
                Map<String, Object> x = m(o);
                if ("PERPETUAL".equals(s(x, "contractType")) && "USDT".equals(s(x, "quoteAsset")) && "TRADING".equals(s(x, "status"))) perps.add(s(x, "symbol"));
            }
            for (Object o : cli.ticker24h()) { Map<String, Object> x = m(o); Double p = d(x, "lastPrice"); if (p != null) gia.put(s(x, "symbol"), p); }
        }
        List<Object> ev = tin.suKien(perps, gia, CFG.von(), CFG.rr(), nowMs);
        tinOut = map("su_kien", ev, "msg", tin.msg, "kiem_chung", tin.tomTat(), "time", (double) nowMs);
        baoTin(ev, nowMs / 1000.0);
    }

    void vongTin() {
        try { Thread.sleep(5000); } catch (InterruptedException e) { return; }
        while (!dung) {
            if (tuDong()) try { chayTin(); } catch (Throwable e) { tinOut = with(tinOut, "msg", "Lỗi đọc tin Binance: " + e.getClass().getSimpleName()); }
            try { Thread.sleep(60_000); } catch (InterruptedException e) { return; }
        }
    }

    public void batDau() {
        Thread a = new Thread(new Runnable() { public void run() { vongThiTruong(); } }, "thi-truong");
        a.setDaemon(true);
        a.start();
        Thread b = new Thread(new Runnable() { public void run() { vongTin(); } }, "tin");
        b.setDaemon(true);
        b.start();
    }

    public void dung() { dung = true; lamMoi(); }

    // ---------------------------------------------------------------- dữ liệu cho giao diện
    public Map<String, Object> duLieuSan() {
        ThiTruong t = tt;
        Map<String, Object> o = t != null ? t.out : null;
        if (o == null) o = map("sap_nong", new ArrayList<>(), "dang_nong", new ArrayList<>(), "da_nong", new ArrayList<>(), "tat_ca", new ArrayList<>(), "chua_co", true);
        Map<String, Object> d = new LinkedHashMap<>();
        for (String k : new String[]{"sap_nong", "dang_nong", "da_nong", "giam_sau", "tat_ca", "btc24", "so_coin", "time", "chua_co", "tong_quan", "sap_niem_yet"})
            if (o.containsKey(k)) d.put(k, o.get(k));
        Map<String, List<Object>> tin = new HashMap<>();
        Map<String, Object> to = tinOut;
        for (Object e : ll(to, "su_kien")) {
            String sy = s(m(e), "sym");
            if (!tin.containsKey(sy)) tin.put(sy, new ArrayList<Object>());
            tin.get(sy).add(e);
        }
        for (String lst : new String[]{"sap_nong", "dang_nong", "da_nong", "giam_sau"}) {
            List<Object> L = new ArrayList<>();
            List<Object> src = ll(d, lst);
            if (src != null) for (Object r : src) {
                Map<String, Object> rr = m(r);
                L.add(with(rr, "kl", KetLuan.nhanNgan(with(rr, "danh_sach", lst), tin.get(s(rr, "sym")))));
            }
            d.put(lst, L);
        }
        d.put("tat_ca", quyetDinhTatCa(d, tin));
        d.put("bang_lenh", BangLenh.tao(d, tin, CFG.von(), CFG.rr(), System.currentTimeMillis()));
        d.put("du_lieu_cu", BangLenh.duLieuCu(d, System.currentTimeMillis()));
        synchronized (nkLock) {
            List<Object> cp = new ArrayList<>();
            for (Object x : nk()) cp.add(new LinkedHashMap<>(m(x)));
            d.put("theo_doi", TheoDoi.thongKe(cp));
        }
        List<Object> cb;
        synchronized (canhBao) { cb = new ArrayList<>(canhBao.subList(Math.max(0, canhBao.size() - 20), canhBao.size())); }
        d.put("busy", busy);
        d.put("message", t != null && busy ? t.msg : msg);
        d.put("loi", loi);
        d.put("tin", to);
        d.put("canh_bao", cb);
        d.put("phien_ban", PHIEN_BAN);
        d.put("von", CFG.von());
        d.put("rui_ro_pct", CFG.rr());
        d.put("thu_cong", !tuDong());
        return d;
    }

    // ------------------------------------------------------------ kết quả thật của tín hiệu
    final Object nkLock = new Object();
    List<Object> nk = null;

    File nkTep() { return new File(thuMuc, "nhat_ky_tin_hieu.json"); }

    List<Object> nk() {            // gọi khi đã giữ nkLock
        if (nk == null) {
            nk = new ArrayList<>();
            try {
                List<Object> L = l(Json.parse(CauHinh.readFile(nkTep())));
                if (L != null) for (Object o : L) if (m(o) != null && m(o).containsKey("sym")) nk.add(o);
            } catch (Exception ignored) {}
        }
        return nk;
    }

    /** Ghi tín hiệu VÀO NGAY mới, chấm các lệnh đang mở bằng nến 15 phút thật (tối đa 6 lệnh mỗi lượt). */
    void theoDoiBuoc() {
        long now = System.currentTimeMillis();
        List<Object> rows = ll(duLieuSan(), "bang_lenh");
        boolean doi;
        List<Map<String, Object>> cho = new ArrayList<>();
        synchronized (nkLock) {
            doi = TheoDoi.ghi(nk(), rows, now) > 0;
            for (Map<String, Object> x : TheoDoi.canCham(nk, now, 6)) cho.add(new LinkedHashMap<>(x));
        }
        for (Map<String, Object> x : cho) {
            Map<String, Object> r;
            try {
                long can = (Math.min(now, (long) d0(x, "het")) - (long) d0(x, "t")) / TheoDoi.M15 + 2;
                r = TheoDoi.cham(x, cli.klinesTu(s(x, "sym"), "15m", (long) d0(x, "t"), (int) Math.max(2, Math.min(1000, can))), now);
            } catch (Exception e) {
                r = TheoDoi.cham(x, new ArrayList<Object>(), now);
            }
            synchronized (nkLock) {
                for (int i = 0; i < nk.size(); i++) {
                    Map<String, Object> y = m(nk.get(i));
                    if (s(y, "sym").equals(s(x, "sym")) && s(y, "loai").equals(s(x, "loai")) && d0(y, "t") == d0(x, "t")) {
                        nk.set(i, with(r != null ? r : y, "t_kt", (double) now));
                        doi = true;
                    }
                }
            }
        }
        if (doi) synchronized (nkLock) {
            try { CauHinh.writeFile(nkTep(), Json.dump(nk)); } catch (IOException ignored) {}
        }
    }

    /** Quyết định cuối cho mọi coin: kết luận của danh sách coin đang nằm (giảm sâu ưu tiên), không có thì CHỜ. */
    static List<Object> quyetDinhTatCa(Map<String, Object> d, Map<String, List<Object>> tin) {
        Map<String, Map<String, Object>> kl = new HashMap<>();
        for (String lst : new String[]{"sap_nong", "da_nong", "dang_nong", "giam_sau"}) {
            List<Object> L = ll(d, lst);
            if (L != null) for (Object r : L) kl.put(s(m(r), "sym"), mm(m(r), "kl"));
        }
        List<Object> out = new ArrayList<>();
        List<Object> all = ll(d, "tat_ca");
        if (all != null) for (Object x : all) {
            Map<String, Object> r = m(x);
            String sy = s(r, "sym");
            Map<String, Object> k = kl.get(sy);
            if (k == null && tin.get(sy) != null && !tin.get(sy).isEmpty()) k = KetLuan.nhanNgan(new HashMap<String, Object>(), tin.get(sy));
            Map<String, Object> q = TongHop.quyetDinh(k, mm(r, "ph"));
            out.add(with(r, "qd", map("lenh", q.get("lenh"), "nhan", q.get("nhan"))));
        }
        return out;
    }

    public Map<String, Object> duLieuKiemChung() {
        Map<String, Object> st = PhanTich.loadStats(), M = DuBao.loadModel();
        Map<String, Object> cn = new LinkedHashMap<>();
        for (String k : new String[]{"so_su_kien", "so_coin", "giai_doan", "dinh_nghia", "chi_phi", "chien_luoc"}) cn.put(k, st.get(k));
        List<Object> bins = new ArrayList<>();
        for (Object o : ll(M, "bins")) { Map<String, Object> b = m(o); Map<String, Object> x = map("phan_vi", b.get("phan_vi")); x.putAll(mm(b, "ngoai_mau")); bins.add(x); }
        return map("coin_nong", cn, "sap_nong", map("goc", M.get("goc"), "bins", bins), "tin", TinTuc.loadKiemChung(), "oi", LucMuaBan.loadKiemChung(),
                "ket_luan", KetLuan.loadKiemChung(), "giam_sau", GiamSau.loadKiemChung(), "tong_hop", TongHop.loadKiemChung(), "dau_hieu", TongHop.loadDauHieu(), "bat_dau", BatDau.loadKiemChung());
    }

    private Scalping.Scalper scalper;

    static double so(Map<String, String> q, String k, double mac, double lo, double hi) {
        String v = q.get(k);
        if (v == null) return mac;
        try { double x = Double.parseDouble(v); return Double.isNaN(x) ? mac : Math.min(hi, Math.max(lo, x)); }
        catch (NumberFormatException e) { return mac; }
    }

    /** Màn hình Scalping: số liệu thời gian thực của 1 coin (mặc định EVAAUSDT) – giống du_lieu_scalp của bản máy tính. */
    public Map<String, Object> duLieuScalp(Map<String, String> q) {
        StringBuilder sb = new StringBuilder();
        String s0 = q.get("s") == null ? "EVAAUSDT" : q.get("s");
        for (char ch : s0.toUpperCase(Locale.ROOT).toCharArray()) if (Character.isLetterOrDigit(ch)) sb.append(ch);
        String sym = sb.length() > 30 ? sb.substring(0, 30) : sb.toString();
        if (sym.isEmpty()) sym = "EVAAUSDT";
        if (!sym.endsWith("USDT")) sym += "USDT";
        synchronized (this) { if (scalper == null) scalper = new Scalping.Scalper(cli); }
        Map<String, Object> cfg = map("phi_taker", so(q, "ft", 0.05, 0.0, 0.2), "phi_maker", so(q, "fm", 0.02, -0.02, 0.2), "von", CFG.von(), "rui_ro_pct", CFG.rr());
        Map<String, Object> out;
        try { out = scalper.phanTich(sym, cfg); }
        catch (IllegalArgumentException e) { return map("sym", sym, "loi", e.getMessage()); }
        catch (Exception e) { return map("sym", sym, "loi", "Không lấy được dữ liệu Binance (" + e.getClass().getSimpleName() + ") – đang thử lại"); }
        if ("1".equals(q.get("kc"))) out.put("kiem_chung", TaiNguyen.json("scalping_kiem_chung.json"));
        return out;
    }

    public Map<String, Object> caiDat() {
        return map("cau_hinh", CFG.c, "bi_mat", CFG.trangThaiBiMat(), "khoi_dong", nt.khoiDong(), "la_windows", false,
                "nen_tang", nt.ten(), "phien_ban", PHIEN_BAN, "thu_muc", thuMuc.getPath());
    }

    public Map<String, Object> chiTietCoin(String sym) {
        ThiTruong t = tt;
        Map<String, Object> ct = t.chiTiet(sym);
        List<Object> tinC = new ArrayList<>();
        for (Object e : ll(tinOut, "su_kien")) if (sym.equals(s(m(e), "sym"))) tinC.add(e);
        Map<String, Object> k = KetLuan.ketLuan(mm(ct, "info"), mm(ct, "luc_mua_ban"), tinC, d(ct, "ema20_1h"), d(ct, "gia"));
        Map<String, Object> th = mm(k, "tin_hieu");
        if (th != null) {
            if ("short".equals(s(k, "muc")) || "cho".equals(s(k, "muc"))) k.put("ke_hoach_short", TinHieuShort.keHoach(th, d(ct, "gia"), CFG.von(), Math.min(CFG.rr(), 0.5)));
            Map<String, Object> tk = mm(KetLuan.loadKiemChung(), "tin_hieu_short");
            k.put("thong_ke_short", tk == null ? null : tk.get("ket_qua"));
        }
        ct.put("ket_luan", k);
        Map<String, Object> thp = mm(ct, "tong_hop");
        ct.put("quyet_dinh", TongHop.quyetDinh(k, thp == null ? null : mm(thp, "phieu")));
        return ct;
    }

    public Map<String, Object> thuThongBao() {
        List<Object> kq = new ArrayList<>();
        Map<String, Object> tb = with(CFG.tb(), "google_calendar", false);
        for (Object[] r : gui("🔔 Coin Nóng – thử thông báo", list("Nếu bạn thấy tin này, thông báo đã hoạt động."), "", tb))
            kq.add(map("kenh", r[0], "ok", r[1], "ghi_chu", r[2]));
        themCanhBao("thu", "🔔 Thử thông báo", list("Đã gửi tới các kênh đang bật"), "", System.currentTimeMillis() / 1000.0);
        return map("ok", true, "ket_qua", kq);
    }
}
