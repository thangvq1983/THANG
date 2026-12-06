package vn.thang.coinnong.engine;

import java.text.SimpleDateFormat;
import java.util.*;
import java.util.regex.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/tin_tuc.py: tin niêm yết / hủy niêm yết của Binance. */
public final class TinTuc {
    static final String URL = "/bapi/composite/v1/public/cms/article/list/query";
    static final int[] MUC = {161, 48};
    static final int GIU_NGAY = 3;
    static final Map<String, String> TEN = new HashMap<>();
    static final Set<String> TOT = new HashSet<>(Arrays.asList("NIEM_YET_SPOT", "THEM_EARN", "HODLER", "LAUNCHPOOL"));
    static {
        TEN.put("HUY_SPOT", "Hủy niêm yết spot"); TEN.put("HUY_FUTURES", "Hủy hợp đồng futures"); TEN.put("NIEM_YET_SPOT", "Niêm yết spot");
        TEN.put("THEM_EARN", "Thêm vào Earn"); TEN.put("HODLER", "HODLer Airdrop"); TEN.put("LAUNCHPOOL", "Launchpool");
    }

    public interface GetJson { Object get(String url) throws Exception; }

    final GetJson getJson;
    final Map<String, Map<String, Object>> bai = new LinkedHashMap<>();
    public String msg = "Chưa chạy";
    public String loi = null;
    public final Map<String, Object> kc;

    public TinTuc(GetJson g) { this.getJson = g; this.kc = loadKiemChung(); }

    public static Map<String, Object> loadKiemChung() { return TaiNguyen.json("tin_tuc_kiem_chung.json"); }

    static String ma(String tk) { return tk.trim().toUpperCase(Locale.ROOT).replaceAll("[^A-Z0-9]", ""); }

    static final Pattern P_DELIST = Pattern.compile("^Binance Will Delist (.+?) on \\d{4}-\\d\\d-\\d\\d");
    static final Pattern P_FUT = Pattern.compile("^Binance Futures Will Delist");
    static final Pattern P_FUT_SYM = Pattern.compile("([A-Z0-9]{2,20})USDT");
    static final Pattern P_LIST = Pattern.compile("^Binance Will List ");
    static final Pattern P_EARN = Pattern.compile("^Binance Will Add .* on Earn");
    static final Pattern P_PAREN = Pattern.compile("\\(([A-Z0-9]{2,15})\\)");

    /** -> [loại, danh sách mã] hoặc [null, rỗng]. */
    public static Object[] phanLoai(String T, int muc) {
        T = T == null ? "" : T;
        List<String> out = new ArrayList<>();
        if (muc == 161) {
            Matcher mt = P_DELIST.matcher(T);
            if (mt.find()) {
                for (String t : mt.group(1).split(",\\s*|\\s*&\\s*|\\s+and\\s+")) { String x = ma(t); if (!x.isEmpty()) out.add(x); }
                return new Object[]{"HUY_SPOT", out};
            }
            if (P_FUT.matcher(T).find()) {
                Matcher f = P_FUT_SYM.matcher(T);
                while (f.find()) out.add(f.group(1) + "USDT");
                return new Object[]{"HUY_FUTURES", out};
            }
            return new Object[]{null, out};
        }
        String typ;
        if (P_LIST.matcher(T).find()) typ = "NIEM_YET_SPOT";
        else if (P_EARN.matcher(T).find()) typ = "THEM_EARN";
        else if (T.contains("HODLer Airdrops")) typ = "HODLER";
        else if (T.contains("Launchpool") && T.contains("Introducing")) typ = "LAUNCHPOOL";
        else return new Object[]{null, out};
        Matcher p = P_PAREN.matcher(T);
        while (p.find()) out.add(p.group(1));
        return new Object[]{typ, out};
    }

    public static String hopDong(String tk, Set<String> perps) {
        if (tk.endsWith("USDT") && perps.contains(tk)) return tk;
        for (String p : new String[]{"", "1000", "1000000", "1M", "10000"}) {
            String s = p + tk + "USDT";
            if (perps.contains(s)) return s;
        }
        return null;
    }

    static String[] trangThai(String typ, long phut, Map<String, Object> Q) {
        if (!typ.equals("HUY_SPOT"))
            return new String[]{"CHỈ ĐỂ BIẾT", TOT.contains(typ) ? "Tin tốt: giá đã nhảy ngay khi có tin; kiểm chứng không thấy lợi thế khi long hay short sau đó."
                    : "Hợp đồng futures sắp bị đóng cưỡng bức – đóng vị thế đang có, không mở lệnh mới."};
        long a = (long) d0(Q, "vao_tu_phut"), b = (long) d0(Q, "vao_den_phut");
        if (phut < a) return new String[]{"CHỜ", "Chưa vào: " + a + " phút đầu giá hay hồi kỹ thuật (vào ngay không có lợi thế). Còn " + (a - phut) + " phút nữa."};
        if (phut <= b) return new String[]{"CÓ THỂ SHORT", "Trong cửa sổ vào lệnh (" + a + "–" + b + " phút sau tin). Giữ " + num(Q.get("giu_gio"))
                + " giờ rồi đóng, cắt lỗ +" + num(Q.get("sl_pct")) + "%."};
        return new String[]{"HẾT CỬA SỔ", "Đã quá " + b + " phút: kiểm chứng chỉ áp dụng cho lệnh vào trong " + a + "–" + b + " phút sau tin."};
    }

    static String num(Object o) {
        Double x = d(o);
        if (x == null) return String.valueOf(o);
        return x == Math.rint(x) ? String.valueOf(x.longValue()) : String.valueOf(x);
    }

    static Map<String, Object> keHoach(Double gia, double von, double rr, Map<String, Object> Q, long nowMs) {
        if (gia == null || gia <= 0) return null;
        double slPct = d0(Q, "sl_pct") / 100, ruiRo = von * Math.min(rr, 0.5) / 100;   // tối đa 0,5% vốn
        return map("vao", gia, "sl", gia * (1 + slPct), "sl_pct", Q.get("sl_pct"), "thoat_luc_ms", (double) (nowMs + (long) (d0(Q, "giu_gio") * 3600_000)),
                "giu_gio", Q.get("giu_gio"), "rui_ro_usdt", ruiRo, "gia_tri_lenh", ruiRo / (slPct + d0(Q, "phi_pct") / 100),
                "don_bay_toi_da", (double) Math.max(1, Math.min(5, (int) (1 / (2 * (slPct + 0.003) + 0.025)))));
    }

    public synchronized int lay(long nowMs) {
        int ok = 0;
        for (int muc : MUC) {
            try {
                Map<String, Object> d = m(getJson.get(URL + "?type=1&catalogId=" + muc + "&pageNo=1&pageSize=20"));
                List<Object> cs = ll(mm(d, "data"), "catalogs");
                List<Object> arts = cs != null && !cs.isEmpty() ? ll(m(cs.get(0)), "articles") : null;
                if (arts != null) for (Object o : arts) {
                    Map<String, Object> x = m(o);
                    String code = s(x, "code");
                    String key = code != null ? code : muc + "-" + s(x, "releaseDate") + "-" + s(x, "title");
                    bai.put(key, map("t", d0(x, "releaseDate"), "title", s(x, "title") == null ? "" : s(x, "title"), "muc", (double) muc, "code", code));
                }
                ok++;
            } catch (Exception e) {
                loi = e.getClass().getSimpleName() + ": " + e.getMessage();
            }
        }
        for (Iterator<Map<String, Object>> it = bai.values().iterator(); it.hasNext(); ) if (nowMs - d0(it.next(), "t") > GIU_NGAY * 86400_000L) it.remove();
        if (ok > 0) {
            if (ok == MUC.length) loi = null;
            msg = "Tin Binance cập nhật " + Fmt.gioVN("HH:mm:ss", System.currentTimeMillis());
        } else msg = "Không tải được tin Binance (" + loi + ")";
        return ok;
    }

    public synchronized List<Object> suKien(Set<String> perps, Map<String, Double> gia, double von, double rr, long nowMs) {
        Map<String, Object> Q = mm(kc, "quy_tac");
        List<Map<String, Object>> bs = new ArrayList<>(bai.values());
        Collections.sort(bs, new Comparator<Map<String, Object>>() { public int compare(Map<String, Object> a, Map<String, Object> b) { return Double.compare(d0(b, "t"), d0(a, "t")); } });
        List<Object> out = new ArrayList<>();
        for (Map<String, Object> b : bs) {
            Object[] pl = phanLoai(s(b, "title"), (int) d0(b, "muc"));
            String typ = (String) pl[0];
            if (typ == null) continue;
            Set<String> seen = new HashSet<>();
            @SuppressWarnings("unchecked") List<String> tks = (List<String>) pl[1];
            for (String tk : tks) {
                String s = hopDong(tk, perps);
                if (s == null || seen.contains(s)) continue;
                seen.add(s);
                long t = (long) d0(b, "t");
                long phut = Math.max(0, (nowMs - t) / 60000);
                String[] tt = trangThai(typ, phut, Q);
                String code = s(b, "code");
                Map<String, Object> r = map("sym", s, "loai", typ, "ten_loai", TEN.get(typ), "t", (double) t, "phut", (double) phut,
                        "tieu_de", s(b, "title"), "link", code != null ? "https://www.binance.com/vi/support/announcement/" + code : null,
                        "trang_thai", tt[0], "huong_dan", tt[1], "gia", gia.get(s), "tot", TOT.contains(typ));
                if (typ.equals("HUY_SPOT")) {
                    long tu = t + (long) d0(Q, "vao_tu_phut") * 60000, den = t + (long) d0(Q, "vao_den_phut") * 60000;
                    r.put("vao_tu_ms", (double) tu);
                    r.put("vao_den_ms", (double) den);
                    if (tt[0].equals("CHỜ") || tt[0].equals("CÓ THỂ SHORT")) r.put("ke_hoach", keHoach(gia.get(s), von, rr, Q, Math.max(nowMs, tu)));
                }
                out.add(r);
            }
        }
        return out;
    }

    public Map<String, Object> tomTat() {
        Map<String, Object> k = mm(kc, "ket_qua");
        return map("quy_tac", kc.get("quy_tac"), "giai_doan", kc.get("giai_doan"),
                "vao_60", map("trong_mau", k.get("60_trong_mau"), "ngoai_mau", k.get("60_ngoai_mau"), "tat_ca", k.get("60_tat_ca")),
                "vao_30", k.get("30_tat_ca"), "vao_120", k.get("120_tat_ca"));
    }
}
