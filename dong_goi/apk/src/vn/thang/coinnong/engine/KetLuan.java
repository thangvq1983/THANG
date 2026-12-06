package vn.thang.coinnong.engine;

import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/ket_luan.py – kết luận LONG / SHORT / ĐỨNG NGOÀI theo những gì đã kiểm chứng. */
public final class KetLuan {
    static final double FUNDING_CAO = 0.0005, THANH_KHOAN_THAP = 20e6;

    public static Map<String, Object> loadKiemChung() { return TaiNguyen.json("ket_luan_kiem_chung.json"); }

    static String pct(Double x) { return Fmt.pct(x, 0); }
    static Map<String, Object> dong(String ten, String gt, String ng, String bc) {
        return map("chi_so", ten, "gia_tri", gt, "nghieng", ng, "bang_chung", bc);
    }

    /** Lấy f.get(k, mặc định) như Python: có khoá (kể cả null) thì dùng giá trị khoá. */
    static Double get(Map<String, Object> f, String k, Double def) { return f != null && f.containsKey(k) ? d(f.get(k)) : def; }

    public static List<Object> bangChiSo(Map<String, Object> info, Map<String, Object> lmb, Double ema20, Double gia) {
        List<Object> rows = new ArrayList<>();
        if (info == null) info = new HashMap<>();
        Map<String, Object> f = mm(info, "dac_trung");
        if (f == null) f = new HashMap<>();
        Double tang = get(f, "tang24", d(info, "tang_luc_nong"));
        if (tang != null) {
            if (tang >= 0.5) rows.add(dong("Mức tăng 24h", pct(tang), "SHORT", "Tăng ≥50%: 72–81% số lần giá thấp hơn sau 72h (nhóm 30–50%: 66%)"));
            else rows.add(dong("Mức tăng 24h", pct(tang), "", "Tăng 30–50%: 66% số lần giá thấp hơn sau 72h – mức chung"));
        }
        Double fund = d(info, "funding");
        if (fund != null) {
            String v = Fmt.f("%.3f%%", fund * 100);
            if (fund >= FUNDING_CAO) rows.add(dong("Funding", v, "CAM", "≥0,05%: short giữ 7 ngày lỗ trung bình ở cả 2 giai đoạn – bị ép giá"));
            else if (fund < 0) rows.add(dong("Funding", v, "LONG", "Âm: phe short đang đông và trả phí – dễ bị ép short"));
            else rows.add(dong("Funding", v, "", "Bình thường"));
        }
        Double vol = d(info, "vol24");
        if (vol != null && vol != 0)
            rows.add(dong("Volume 24h", Fmt.f("%,.0f triệu USDT", vol / 1e6), vol < THANH_KHOAN_THAP ? "CAM" : "",
                    vol < THANH_KHOAN_THAP ? "< 20 triệu: short lỗ trung bình ở cả 2 giai đoạn, trượt giá lớn" : "Đủ thanh khoản"));
        Double tuoi = d(f, "tuoi_ngay");
        if (tuoi != null && tuoi < 60) rows.add(dong("Tuổi coin", Fmt.f("%.0f ngày", tuoi), "", "Coin mới < 60 ngày: biến động cực mạnh, thống kê không ổn định"));
        Double cd = get(info, "cach_dinh", d(f, "cach_dinh24"));
        if (cd != null)
            rows.add(dong("Cách đỉnh", Fmt.pct(cd, 1), cd <= -0.10 ? "SHORT" : "", cd <= -0.10 ? "Đã rời đỉnh ≥10%: đà tăng đã gãy" : "Còn sát đỉnh: đà tăng chưa gãy"));
        if (ema20 != null && ema20 != 0 && gia != null && gia != 0) {
            boolean duoi = gia < ema20;
            rows.add(dong("Giá so với EMA20 (1h)", duoi ? "DƯỚI" : "TRÊN", duoi ? "SHORT" : "LONG",
                    duoi ? "Dưới EMA20: đà tăng đã gãy (điều kiện tối thiểu nếu muốn short)" : "Trên EMA20: còn đà tăng – short lúc này hay bị ép"));
        }
        Map<String, Object> ls = mm(info, "lich_su");
        if (ls != null && d(ls, "giam_72h") != null) {
            double g = d(ls, "giam_72h");
            Double t20 = d(ls, "tang_them_20");
            rows.add(dong("Nhóm lịch sử giống nhất", Fmt.f("%.0f%% giảm sau 72h", g * 100), g >= 0.70 ? "SHORT" : "",
                    "Trung vị 72h " + pct(d(ls, "trungvi_72h")) + "; còn tăng thêm ≥20%: " + (t20 == null ? "–" : Fmt.f("%.0f%%", t20 * 100))));
        }
        Map<String, Object> nhom = lmb == null ? null : mm(lmb, "nhom");
        Map<String, Object> ct = lmb == null ? null : mm(lmb, "chi_so");
        if (nhom == null) nhom = new HashMap<>();
        if (ct == null) ct = new HashMap<>();
        String[][] ks = {{"oi24", "OI thay đổi 24h"}, {"oi4", "OI thay đổi 4h"}, {"glob", "Tài khoản long/short"}, {"taker1", "Mua/bán chủ động 1h"}};
        for (String[] kk : ks) {
            Double v = d(ct, kk[0]);
            if (v == null) continue;
            String fv = kk[0].startsWith("oi") ? pct(v) : Fmt.f("%.2f", v);
            Map<String, Object> g = mm(nhom, kk[0]);
            if (g != null && !g.isEmpty()) {
                Map<String, Object> ta = mm(g, "tat_ca");
                Double p = d(ta, "giam72"), sq = d(ta, "squeeze20");
                String ng = p != null && p >= 0.70 ? "SHORT" : p != null && p <= 0.63 ? "LONG" : "";
                long nn = (long) d0(g, "nhom");
                rows.add(dong(kk[1], fv, ng, p != null && sq != null ? Fmt.f("Nhóm %d/5: %.0f%% giảm sau 72h, %.0f%% còn tăng ≥20%%", nn, p * 100, sq * 100) : "Nhóm " + nn + "/5"));
            } else rows.add(dong(kk[1], fv, "", "Chỉ để biết lực mua bán"));
        }
        return rows;
    }

    public static List<Object> bangGiam(Map<String, Object> info) {
        List<Object> rows = new ArrayList<>();
        Double g = d(info, "giam_luc_phat_hien");
        if (g != null) rows.add(dong("Mức giảm 24h lúc phát hiện", pct(g), "",
                "Giảm càng sâu thì hồi càng mạnh trong mẫu, nhưng nhóm ≥30% chủ yếu từ 1–2 cú sập lớn – không dùng để chấm"));
        Double b = d(info, "btc24_luc_do");
        if (b != null) rows.add(dong("BTC 24h lúc đó", Fmt.pct(b, 1), b < -0.03 ? "LONG" : "CAM",
                b < -0.03 ? "BTC < −3%: cả thị trường sập – nhóm có hồi" : "Coin giảm riêng lẻ – nhóm không có lợi thế hồi"));
        Double h = d(info, "gio_tu_su_kien");
        if (h != null) rows.add(dong("Thời gian từ lúc giảm sâu", h.longValue() + " giờ", h < 2 ? "LONG" : "", h < 2 ? "Trong 2 giờ đầu" : "Vào trễ: lợi thế gần như mất"));
        Double cd = d(info, "cach_day");
        if (cd != null) rows.add(dong("Đã bật khỏi đáy", Fmt.pct(cd, 1), "", "Giá hiện tại so với đáy thấp nhất từ lúc giảm sâu"));
        Double fund = d(info, "funding");
        if (fund != null) rows.add(dong("Funding", Fmt.f("%.3f%%", fund * 100), fund < 0 ? "LONG" : "", fund < 0 ? "Âm: phe short đông – dễ bị ép ngược" : "Bình thường"));
        Double vol = d(info, "vol24");
        if (vol != null && vol != 0) rows.add(dong("Volume 24h", Fmt.f("%,.0f triệu USDT", vol / 1e6), "",
                vol < THANH_KHOAN_THAP ? "< 20 triệu: thanh khoản mỏng, trượt giá lớn" : "Đủ thanh khoản"));
        return rows;
    }

    static Map<String, Object> diem(List<Object> bang, boolean camZero) {
        int s = 0, l = 0, c = 0;
        for (Object o : bang) {
            String n = s(m(o), "nghieng");
            if ("SHORT".equals(n)) s++; else if ("LONG".equals(n)) l++; else if ("CAM".equals(n)) c++;
        }
        return map("SHORT", (double) s, "LONG", (double) l, "CAM", (double) (camZero ? 0 : c));
    }

    static Map<String, Object> kq(Map<String, Object> base, String huong, String muc, String nhan, String dtc, List<Object> lyDo, String nbb, Object tin) {
        Map<String, Object> r = with(base, "huong", huong, "muc", muc, "nhan", nhan, "do_tin_cay", dtc, "ly_do", lyDo, "neu_bat_buoc", nbb);
        if (tin != null) r.put("tin", tin);
        return r;
    }

    public static Map<String, Object> ketLuan(Map<String, Object> info, Map<String, Object> lmb, List<Object> tin, Double ema20, Double gia) {
        if (info == null) info = new HashMap<>();
        String ds = s(info, "danh_sach");
        boolean nong = "dang_nong".equals(ds) || "da_nong".equals(ds);
        List<Object> bang = nong ? bangChiSo(info, lmb, ema20, gia) : new ArrayList<>();
        Map<String, Object> dm = diem(bang, false);
        Map<String, Object> base = map("bang", bang, "diem", dm);

        List<Object> ts = new ArrayList<>(tin == null ? Collections.emptyList() : tin);
        Collections.sort(ts, new Comparator<Object>() { public int compare(Object a, Object b) { return Double.compare(d0(m(b), "t"), d0(m(a), "t")); } });
        for (Object o : ts) {
            Map<String, Object> e = m(o);
            String loai = s(e, "loai"), tt = s(e, "trang_thai"), hd = s(e, "huong_dan") == null ? "" : s(e, "huong_dan");
            if ("HUY_SPOT".equals(loai) && "CÓ THỂ SHORT".equals(tt))
                return kq(base, "SHORT", "short", "SHORT – theo tin hủy niêm yết spot", "Có kiểm chứng: +6,2%/lệnh ngoài mẫu (sau phí), mẫu nhỏ 24 tin",
                        list(hd, "Đây là kịch bản duy nhất dương ở cả hai giai đoạn kiểm chứng."),
                        "Rủi ro nhỏ (≤1% vốn), luôn đặt cắt lỗ +15%, đóng lệnh sau 8 giờ.", e);
            if ("HUY_SPOT".equals(loai) && "CHỜ".equals(tt))
                return kq(base, "ĐỨNG NGOÀI", "cho", "CHỜ SHORT – tin hủy niêm yết", "Có kiểm chứng (mẫu nhỏ)", list(hd),
                        "Không vào sớm: những phút đầu giá hay hồi kỹ thuật.", e);
            if ("HUY_FUTURES".equals(loai) && d0(e, "phut") < 7 * 1440)
                return kq(base, "ĐỨNG NGOÀI", "cam", "ĐỨNG NGOÀI – hợp đồng sắp bị đóng", "Theo thông báo của Binance", list(hd),
                        "Đóng vị thế đang có, không mở lệnh mới.", e);
        }

        if ("giam_sau".equals(ds)) {
            Map<String, Object> ls = mm(info, "lich_su");
            if (ls == null) ls = new HashMap<>();
            bang = bangGiam(info);
            base = map("bang", bang, "diem", diem(bang, true));
            String so = Fmt.f("%,d lần tương tự: %.0f%% giá cao hơn sau 72h, %.0f%% hồi ≥20%%, nhưng %.0f%% giảm thêm ≥20%%.",
                    (long) d0(ls, "n"), d0(ls, "cao_hon_72h") * 100, d0(ls, "hoi20_72h") * 100, d0(ls, "giam_them20_72h") * 100);
            String ks = "Short tiếp sau khi giảm sâu: lỗ ở cả hai giai đoạn kiểm chứng (−0,31R / −0,16R mỗi lệnh).";
            if (b(info, "trong_cua_so"))
                return kq(base, "LONG", "long", "LONG HỒI – thử nghiệm (cả thị trường sập)", "Lợi thế YẾU: dương ở cả 2 giai đoạn nhưng dồn vào vài cú sập lớn",
                        list(so, "Long ngay, giữ 72h: +6,3% (trong mẫu) / +11,4% (ngoài mẫu) mỗi lệnh; tính theo ngày chỉ +2,1%, khoảng 55% số ngày sập có lãi.",
                                "Vào trễ quá 2 giờ thì lợi thế gần như mất.", ks),
                        "Rủi ro ≤0,5% vốn, cắt lỗ −20%, giữ tối đa 72 giờ rồi đóng. Nên chia nhỏ cho nhiều coin cùng lúc thay vì dồn một coin.", null);
            if ("thi_truong_sap".equals(s(info, "nhom_giam")))
                return kq(base, "ĐỨNG NGOÀI", "dung", "ĐỨNG NGOÀI – đã quá 2 giờ sau cú sập", "Vào trễ: lợi thế kiểm chứng gần như mất", list(so, ks),
                        "Không đuổi theo. Chờ lần sập kế tiếp – phần mềm sẽ báo.", null);
            return kq(base, "ĐỨNG NGOÀI", "cam", "ĐỨNG NGOÀI – KHÔNG LONG, KHÔNG SHORT", "Coin giảm riêng lẻ: không có lợi thế hồi",
                    list(so, "Coin giảm riêng (BTC không sập) thường có lý do riêng: tin xấu, xả hàng, hủy niêm yết…", ks),
                    "Không bắt đáy coin giảm riêng lẻ.", null);
        }

        if (nong) {
            Map<String, Object> ls = mm(info, "lich_su");
            Double g72 = d(ls, "giam_72h"), sq = d(ls, "tang_them_20");
            List<Object> lyDo = new ArrayList<>();
            if (g72 != null) lyDo.add(Fmt.f("Nhóm lịch sử giống nhất: %.0f%% số lần giá thấp hơn sau 72h", g72 * 100)
                    + (sq != null ? Fmt.f(", nhưng %.0f%% số lần còn tăng thêm ≥20%% trước đó.", sq * 100) : "."));
            if (d0(dm, "CAM") > 0) {
                List<Object> cam = new ArrayList<>();
                for (Object o : bang) if ("CAM".equals(s(m(o), "nghieng"))) cam.add(s(m(o), "chi_so") + ": " + s(m(o), "bang_chung"));
                cam.addAll(lyDo);
                cam.add("Long coin nóng: âm ở mọi cách vào đã kiểm chứng.");
                return kq(base, "ĐỨNG NGOÀI", "cam", "ĐỨNG NGOÀI – KHÔNG SHORT, KHÔNG LONG", "Luật né đã kiểm chứng ở cả 2 giai đoạn", cam,
                        "Không có chiều nào đáng vào. Bỏ qua coin này.", null);
            }
            Map<String, Object> th = mm(info, "tin_hieu_short");
            if (th == null) th = new HashMap<>();
            Map<String, Object> tk = mm(loadKiemChung(), "tin_hieu_short");
            String soTh = tk != null && s(tk, "tom_tat") != null ? s(tk, "tom_tat") : "Lợi thế YẾU, chưa chắc chắn";
            String tt = s(th, "trang_thai");
            List<Object> thLy = ll(th, "ly_do") == null ? new ArrayList<>() : ll(th, "ly_do");
            if ("VAO".equals(tt)) {
                List<Object> ly = new ArrayList<>(thLy);
                if (tk != null && ll(tk, "canh_bao") != null) ly.addAll(ll(tk, "canh_bao"));
                ly.addAll(lyDo);
                Map<String, Object> r = kq(base, "SHORT", "short", "SHORT – tín hiệu gãy cấu trúc (thử nghiệm)", soTh, ly,
                        "Vào short ngay (chậm nhất 1 giờ sau tín hiệu). Cắt lỗ " + Fmt.g6(d0(th, "sl")) + " (đỉnh + 0,5 ATR), "
                                + "chốt lời 1,5R (hoặc 2R), đóng lệnh sau tối đa 72 giờ. Rủi ro ≤0,5% vốn mỗi lệnh.", null);
                r.put("tin_hieu", th);
                return r;
            }
            if ("CHO".equals(tt)) {
                List<Object> ly = new ArrayList<>(thLy);
                ly.addAll(lyDo);
                Map<String, Object> r = kq(base, "ĐỨNG NGOÀI", "cho", s(th, "nhan") != null ? s(th, "nhan") : "CHỜ SHORT", soTh, ly,
                        "Chưa vào. Phần mềm sẽ báo khi nến 1h đóng dưới mức gãy (cần bấm 🔄 nếu đang ở chế độ thủ công).", null);
                r.put("tin_hieu", th);
                return r;
            }
            if ("NE".equals(tt) || "QUA".equals(tt) || "HET".equals(tt)) {
                List<String> parts = new ArrayList<>();
                for (Object o : thLy) parts.add(String.valueOf(o));
                lyDo.add("Tín hiệu short: " + s(th, "nhan") + " – " + Json.join("; ", parts));
            }
            boolean duoi = ema20 != null && ema20 != 0 && gia != null && gia != 0 && gia < ema20;
            lyDo.add("Long coin nóng: âm ở mọi cách vào đã kiểm chứng (long hồi EMA20: −0,10R/lệnh ngoài mẫu).");
            lyDo.add("Short coin nóng: trung bình sau phí ≈ 0 đến âm – chưa có lợi thế; gộp 20 chỉ số cũng không cải thiện ngoài mẫu.");
            return kq(base, "ĐỨNG NGOÀI", "dung", "ĐỨNG NGOÀI – nghiêng SHORT", "Hướng giảm có thật nhưng lãi sau phí ≈ 0", lyDo,
                    duoi ? "Nếu vẫn muốn vào: CHỈ SHORT (giá đã dưới EMA20 1h – đà đã gãy), cắt lỗ trên đỉnh 24h + 2 ATR, rủi ro ≤0,5% vốn. Kỳ vọng lịch sử ≈ 0R/lệnh."
                            : "Nếu vẫn muốn vào: CHỈ SHORT và chờ giá đóng nến 1h dưới EMA20 (hiện còn trên – short lúc này hay bị ép), cắt lỗ trên đỉnh 24h + 2 ATR, rủi ro ≤0,5% vốn.", null);
        }

        if ("sap_nong".equals(ds))
            return kq(base, "ĐỨNG NGOÀI", "cho", "ĐỨNG NGOÀI – chờ coin nóng thật", "Mô hình đoán được ĐỘ MẠNH biến động, không đoán được chiều",
                    list("Long trước trong nhóm 'sắp nóng': −0,04 đến −0,13R/lệnh ở cả hai giai đoạn."),
                    "Đưa vào danh sách theo dõi; khi coin tăng ≥30%/24h phần mềm sẽ báo.", null);
        return kq(base, "ĐỨNG NGOÀI", "dung", "ĐỨNG NGOÀI – không phải coin nóng", "", list("Phần mềm chỉ đánh giá coin sắp / đang / đã tăng nóng."), "", null);
    }

    public static Map<String, Object> nhanNgan(Map<String, Object> info, List<Object> tin) {
        Map<String, Object> k = ketLuan(info, null, tin, null, null);
        return map("huong", k.get("huong"), "muc", k.get("muc"), "nhan", k.get("nhan"));
    }
}
