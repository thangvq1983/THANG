package vn.thang.coinnong.engine;

import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/bang_lenh.py: bảng mọi coin có tín hiệu ĐÃ KIỂM CHỨNG, ghi rõ điểm vào / cắt lỗ / chốt lời. */
public final class BangLenh {
    static final long H = 3_600_000L;
    static final int CU_PHUT = 15;   // dữ liệu cũ hơn 15 phút: không hiện "VÀO NGAY"

    public static boolean duLieuCu(Map<String, Object> d, Long nowMs) {
        Double t = d(d, "time");
        return nowMs != null && nowMs != 0 && t != null && t != 0 && nowMs - t > CU_PHUT * 60_000L;
    }

    static String[] nguon(String loai) {
        if ("tin".equals(loai)) return new String[]{"Tin hủy niêm yết spot", "Đã kiểm chứng, mẫu nhỏ (24 tin)"};
        if ("sap".equals(loai)) return new String[]{"Long hồi – cả thị trường sập", "Thử nghiệm: lãi dồn vào vài cú sập lớn"};
        return new String[]{"Coin nóng gãy đà tăng", "Thử nghiệm: lợi thế yếu"};
    }

    /** ⭐ tín hiệu short mạnh (tỷ lệ long/short lúc nóng ≥ 3): ghi đè độ tin cậy. */
    static Map<String, Object> manh(Map<String, Object> r, Map<String, Object> th) {
        if (Boolean.TRUE.equals(th.get("manh"))) r.put("tin_cay", "⭐ Mạnh: thắng ~68%, +0,31R/lệnh (62 lệnh)");
        return r;
    }

    static Map<String, Object> dong(String sym, String lenh, String tt, String loai, Object gia, Object... kv) {
        String[] ng = nguon(loai);
        Map<String, Object> r = map("sym", sym, "lenh", lenh, "trang_thai", tt, "loai", loai, "nguon", ng[0], "tin_cay", ng[1], "gia", gia);
        for (String k : new String[]{"vao", "vao_tu_ms", "vao_truoc_ms", "dieu_kien", "sl", "sl_pct", "tp1", "tp2", "dong_luc_ms",
                "giu_gio", "rui_ro_usdt", "gia_tri_lenh", "don_bay"}) r.put(k, null);
        for (int i = 0; i + 1 < kv.length; i += 2) r.put((String) kv[i], kv[i + 1]);
        return r;
    }

    public static List<Object> tao(Map<String, Object> d, Map<String, List<Object>> tin, double von, double rr, Long nowMs) {
        Map<String, Map<String, Object>> out = new LinkedHashMap<>();
        List<String> syms = new ArrayList<>(tin.keySet());
        Collections.sort(syms);
        for (String sym : syms) {
            Map<String, Object> k = KetLuan.ketLuan(new HashMap<String, Object>(), null, tin.get(sym), null, null);
            Map<String, Object> e = mm(k, "tin");
            if (e == null) continue;
            Map<String, Object> p = mm(e, "ke_hoach");
            if ("SHORT".equals(s(k, "huong")) && p != null) {
                out.put(sym, dong(sym, "SHORT", "VAO", "tin", e.get("gia"), "vao", p.get("vao"), "vao_truoc_ms", e.get("vao_den_ms"),
                        "dieu_kien", "Vào ngay ở giá hiện tại", "sl", p.get("sl"), "sl_pct", p.get("sl_pct"),
                        "dong_luc_ms", p.get("thoat_luc_ms"), "giu_gio", p.get("giu_gio"), "rui_ro_usdt", p.get("rui_ro_usdt"),
                        "gia_tri_lenh", p.get("gia_tri_lenh"), "don_bay", p.get("don_bay_toi_da")));
            } else if ("cho".equals(s(k, "muc"))) {
                out.put(sym, dong(sym, "SHORT", "CHO", "tin", e.get("gia"), "vao_tu_ms", e.get("vao_tu_ms"),
                        "vao_truoc_ms", e.get("vao_den_ms"), "sl_pct", 15.0, "giu_gio", 8,
                        "dieu_kien", "Chờ đến giờ vào (30–120 phút sau tin), phần mềm sẽ báo"));
            } else out.put(sym, null);
        }
        List<Object> gs = ll(d, "giam_sau");
        if (gs != null) for (Object o : gs) {
            Map<String, Object> r = m(o), p = mm(r, "ke_hoach_long"), kl = mm(r, "kl");
            String sym = s(r, "sym");
            if (out.containsKey(sym) || !(b(r, "trong_cua_so") && p != null && kl != null && "LONG".equals(s(kl, "huong")))) continue;
            out.put(sym, dong(sym, "LONG", "VAO", "sap", r.get("gia"), "vao", p.get("vao"), "dieu_kien", "Vào ngay ở giá hiện tại",
                    "sl", p.get("sl"), "sl_pct", p.get("sl_pct"), "tp1", p.get("tp"), "dong_luc_ms", p.get("thoat_luc_ms"), "giu_gio", p.get("giu_gio"),
                    "rui_ro_usdt", p.get("rui_ro_usdt"), "gia_tri_lenh", p.get("gia_tri_lenh"), "don_bay", p.get("don_bay_toi_da")));
        }
        for (String lst : new String[]{"dang_nong", "da_nong"}) {
            List<Object> L = ll(d, lst);
            if (L != null) for (Object o : L) {
                Map<String, Object> r = m(o), th = mm(r, "tin_hieu_short"), kl = mm(r, "kl");
                String sym = s(r, "sym");
                if (out.containsKey(sym)) continue;
                if (th == null) th = new HashMap<>();
                if (kl == null) kl = new HashMap<>();
                if ("VAO".equals(s(th, "trang_thai")) && "SHORT".equals(s(kl, "huong"))) {
                    Map<String, Object> p = TinHieuShort.keHoach(th, d(r, "gia"), von, Math.min(rr, 0.5));
                    if (p == null) continue;
                    Map<String, Object> rv = dong(sym, "SHORT", "VAO", "nong", r.get("gia"), "vao", p.get("vao"), "vao_truoc_ms", p.get("vao_truoc_ms"),
                            "dieu_kien", "Vào ngay ở giá hiện tại", "sl", p.get("sl"), "sl_pct", p.get("sl_pct"), "tp1", p.get("tp1"),
                            "tp2", p.get("tp2"), "dong_luc_ms", p.get("dong_truoc_ms"), "giu_gio", 72, "rui_ro_usdt", p.get("rui_ro_usdt"),
                            "gia_tri_lenh", p.get("gia_tri_lenh"), "don_bay", p.get("don_bay_toi_da"));
                    out.put(sym, manh(rv, th));
                } else if ("CHO".equals(s(th, "trang_thai")) && "cho".equals(s(kl, "muc"))) {
                    Double t0 = d(mm(th, "dieu_kien"), "t_nong");
                    Double mg = d(th, "muc_gay");
                    Map<String, Object> p = TinHieuShort.keHoach(th, null, von, Math.min(rr, 0.5));
                    if (p == null) p = new HashMap<>();
                    Object slc = th.get("sl_cho") != null ? th.get("sl_cho") : th.get("dinh");
                    out.put(sym, manh(dong(sym, "SHORT", "CHO", "nong", r.get("gia"), "vao", th.get("muc_gay"),
                            "vao_truoc_ms", t0 == null ? null : (Object) (t0.longValue() + TinHieuShort.CUA_SO * H),
                            "dieu_kien", "Đặt LỆNH CHỜ BÁN (Stop Market) tại " + Fmt.g6(mg == null ? 0 : mg) + " – giá thủng là khớp, "
                                    + "không đợi nến đóng. Có mức mới thì hủy, đặt lại",
                            "sl", p.containsKey("sl") ? p.get("sl") : slc, "sl_pct", p.get("sl_pct"), "tp1", p.get("tp1"),
                            "tp2", p.get("tp2"), "giu_gio", 72, "rui_ro_usdt", p.get("rui_ro_usdt"),
                            "gia_tri_lenh", p.get("gia_tri_lenh"), "don_bay", p.get("don_bay_toi_da")), th));
                }
            }
        }
        List<Map<String, Object>> rows = new ArrayList<>();
        boolean cu = duLieuCu(d, nowMs);
        boolean coNow = nowMs != null && nowMs != 0;
        for (Map<String, Object> r : out.values()) {
            if (r == null) continue;
            Double han = d(r, "vao_truoc_ms");
            if ("VAO".equals(r.get("trang_thai")) && coNow && (cu || (han != null && han != 0 && nowMs > han))) continue;
            rows.add(r);
        }
        Collections.sort(rows, new Comparator<Map<String, Object>>() {
            public int compare(Map<String, Object> a, Map<String, Object> c) {
                int x = Boolean.compare(!"VAO".equals(a.get("trang_thai")), !"VAO".equals(c.get("trang_thai")));
                if (x != 0) return x;
                x = s(a, "loai").compareTo(s(c, "loai"));
                if (x != 0) return x;
                x = Boolean.compare(!s(a, "tin_cay").startsWith("⭐"), !s(c, "tin_cay").startsWith("⭐"));
                return x != 0 ? x : s(a, "sym").compareTo(s(c, "sym"));
            }
        });
        return new ArrayList<Object>(rows);
    }
}
