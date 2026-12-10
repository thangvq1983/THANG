package vn.thang.coinnong.engine;

import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/ket_luan.py – kết luận LONG / SHORT / ĐỨNG NGOÀI theo những gì đã kiểm chứng. */
public final class KetLuan {
    static final String MANH_TXT = "⭐ Tín hiệu MẠNH (tỷ lệ long/short lúc nóng ≥ 3): kiểm chứng 62 lệnh thắng ~68%, +0,31R mỗi lệnh, "
            + "dương ở cả 2 giai đoạn – mẫu nhỏ, ngưỡng chọn sau khi xem dữ liệu";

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
        boolean coGia = gia != null && gia != 0;
        boolean nong = "dang_nong".equals(ds) || "da_nong".equals(ds);
        List<Object> bang = nong ? bangChiSo(info, lmb, ema20, gia) : new ArrayList<>();
        Map<String, Object> dm = diem(bang, false);
        Map<String, Object> base = map("bang", bang, "diem", dm);

        List<Object> ts = new ArrayList<>(tin == null ? Collections.emptyList() : tin);
        Collections.sort(ts, new Comparator<Object>() { public int compare(Object a, Object b) { return Double.compare(d0(m(b), "t"), d0(m(a), "t")); } });
        // hợp đồng sắp bị đóng (tin hủy futures trong 7 ngày) chặn mọi lệnh, kể cả khi có tin hủy spot mới hơn
        for (Object o : ts) {
            Map<String, Object> e = m(o);
            String hd = s(e, "huong_dan") == null ? "" : s(e, "huong_dan");
            if ("HUY_FUTURES".equals(s(e, "loai")) && d0(e, "phut") < 7 * 1440)
                return kq(base, "ĐỨNG NGOÀI", "cam", "KHÔNG VÀO LỆNH – hợp đồng sắp bị đóng", "Theo thông báo của Binance", list(hd),
                        "Đóng vị thế đang có. Không mở lệnh mới.", e);
        }
        for (Object o : ts) {
            Map<String, Object> e = m(o);
            String loai = s(e, "loai"), tt = s(e, "trang_thai"), hd = s(e, "huong_dan") == null ? "" : s(e, "huong_dan");
            if ("HUY_SPOT".equals(loai) && "CÓ THỂ SHORT".equals(tt))
                return kq(base, "SHORT", "short", "SHORT NGAY – tin hủy niêm yết spot", "Thử nghiệm: trung bình +4% đến +7% mỗi lệnh sau phí, nhưng mẫu rất nhỏ (24 tin) và ở giai đoạn 2024-01→2025-06 khoảng tin cậy còn chạm âm – kết quả thật có thể kém hơn nhiều",
                        list(hd, "Giai đoạn 2025-07 → nay: có lãi rõ. Giai đoạn 2024-01 → 2025-06: lãi trung bình dương nhưng chưa chắc chắn (mẫu nhỏ)."),
                        "Điểm vào: SHORT ngay ở giá hiện tại" + (coGia ? " (~" + Fmt.g6(gia) + ")" : "")
                                + ". Cắt lỗ: cao hơn giá vào 15%" + (coGia ? " (" + Fmt.g6(gia * 1.15) + ")" : "")
                                + ". Sau 8 giờ kể từ lúc vào thì đóng lệnh, dù lãi hay lỗ. Rủi ro tối đa 0,5% vốn.", e);
            if ("HUY_SPOT".equals(loai) && "CHỜ".equals(tt))
                return kq(base, "ĐỨNG NGOÀI", "cho", "CHỜ SHORT – tin hủy niêm yết, chưa vào", "Đã kiểm chứng (mẫu nhỏ)", list(hd),
                        "Chưa vào lệnh. Điểm vào: từ 30 đến 120 phút sau tin – phần mềm sẽ báo. Những phút đầu giá hay hồi lên.", e);
        }

        if ("giam_sau".equals(ds)) {
            Map<String, Object> ls = mm(info, "lich_su");
            if (ls == null) ls = new HashMap<>();
            bang = bangGiam(info);
            base = map("bang", bang, "diem", diem(bang, true));
            String so = Fmt.f("%,d lần tương tự: %.0f%% giá cao hơn sau 72h, %.0f%% hồi ≥20%%, nhưng %.0f%% giảm thêm ≥20%%.",
                    (long) d0(ls, "n"), d0(ls, "cao_hon_72h") * 100, d0(ls, "hoi20_72h") * 100, d0(ls, "giam_them20_72h") * 100);
            String ks = "Không short tiếp: lỗ ở cả hai giai đoạn kiểm chứng (khi cả thị trường sập: −0,39R / −0,47R mỗi lệnh).";
            if (b(info, "trong_cua_so"))
                return kq(base, "LONG", "long", "LONG HỒI NGAY – thử nghiệm (cả thị trường sập)", "Lợi thế YẾU: có lãi ở cả 2 giai đoạn nhưng dồn vào vài cú sập lớn",
                        list(so, "Đúng cách vào này (long ngay, cắt lỗ −20%, chốt lời +20%, tối đa 72 giờ): thắng 70% / 67%, +0,29R mỗi lệnh ở cả hai giai đoạn (không chốt lời, giữ đủ 72 giờ: thắng 69% / 64%, +0,21R / +0,40R – lãi tương đương nhưng thất thường hơn). Lãi vẫn dồn vào vài cú sập lớn: tính theo ngày chỉ khoảng +0,07R / +0,08R, gần một nửa số ngày sập bị lỗ.",
                                "Vào trễ quá 2 giờ thì gần như hết lợi thế.", ks),
                        "Điểm vào: LONG ngay ở giá hiện tại" + (coGia ? " (~" + Fmt.g6(gia) + ")" : "")
                                + ". Cắt lỗ: thấp hơn giá vào 20%" + (coGia ? " (" + Fmt.g6(gia * 0.8) + ")" : "")
                                + ". Chốt lời: cao hơn giá vào 20%" + (coGia ? " (" + Fmt.g6(gia * 1.2) + ")" : "")
                                + "; chưa chạm thì đóng lệnh sau 72 giờ. Rủi ro tối đa 0,5% vốn; nên chia nhỏ cho nhiều coin thay vì dồn một coin.", null);
            if ("thi_truong_sap".equals(s(info, "nhom_giam")))
                return kq(base, "ĐỨNG NGOÀI", "dung", "ĐỨNG NGOÀI – đã quá 2 giờ sau cú sập", "Vào trễ thì gần như hết lợi thế", list(so, ks),
                        "Không còn điểm vào. Không đuổi theo – chờ lần sập sau, phần mềm sẽ báo.", null);
            return kq(base, "ĐỨNG NGOÀI", "cam", "KHÔNG VÀO LỆNH – coin giảm riêng lẻ", "Coin giảm riêng lẻ: không có lợi thế hồi",
                    list(so, "Coin giảm riêng (BTC không sập) thường có lý do riêng: tin xấu, xả hàng, hủy niêm yết…", ks),
                    "Không bắt đáy, không short tiếp.", null);
        }

        if (nong) {
            Map<String, Object> ls = mm(info, "lich_su");
            Double g72 = d(ls, "giam_72h"), sq = d(ls, "tang_them_20");
            List<Object> lyDo = new ArrayList<>();
            if (g72 != null) lyDo.add(Fmt.f("Các lần tương tự: %.0f%% giá thấp hơn sau 72h", g72 * 100)
                    + (sq != null ? Fmt.f(", nhưng %.0f%% còn tăng thêm ≥20%% trước đó.", sq * 100) : "."));
            Map<String, Object> th = mm(info, "tin_hieu_short");
            if (th == null) th = new HashMap<>();
            Map<String, Object> tk = mm(loadKiemChung(), "tin_hieu_short");
            String soTh = tk != null && s(tk, "tom_tat") != null ? s(tk, "tom_tat") : "Lợi thế YẾU, chưa chắc chắn";
            String sao = th != null && Boolean.TRUE.equals(th.get("manh")) ? "⭐ " : "";
            if (!sao.isEmpty()) soTh = MANH_TXT;
            String tt = s(th, "trang_thai");
            List<Object> thLy = ll(th, "ly_do") == null ? new ArrayList<>() : ll(th, "ly_do");
            if (d0(dm, "CAM") > 0) {
                List<Object> cam = new ArrayList<>();
                for (Object o : bang) if ("CAM".equals(s(m(o), "nghieng"))) cam.add(s(m(o), "chi_so") + ": " + s(m(o), "bang_chung"));
                cam.addAll(lyDo);
                cam.add("Long coin nóng: lỗ ở mọi cách vào đã kiểm chứng.");
                if ("VAO".equals(tt)) cam.add("Có tín hiệu short gãy đà tăng nhưng bị bỏ qua cho an toàn: chỉ số hiện tại nằm trong nhóm dễ bị ép giá.");
                return kq(base, "ĐỨNG NGOÀI", "cam", "KHÔNG VÀO LỆNH – dễ bị ép giá", "Luật né đã kiểm chứng ở cả 2 giai đoạn", cam,
                        "Không short, không long coin này. Bỏ qua.", null);
            }
            Double gHt = coGia ? gia : d(info, "gia");
            double sl0 = d0(th, "sl");
            boolean coG = gHt != null && gHt != 0;
            if ("VAO".equals(tt) && !(coG && gHt < sl0 && sl0 <= gHt * 1.5)) {
                List<Object> ly = new ArrayList<>();
                ly.add(coG && sl0 <= gHt ? "Giá hiện tại đã cao hơn mức cắt lỗ " + Fmt.g6(sl0) + ": vào lúc này là chạm cắt lỗ ngay."
                        : coG ? "Cắt lỗ " + Fmt.g6(sl0) + " cách giá hiện tại quá xa (hơn 50%): rủi ro quá lớn."
                        : "Chưa có giá hiện tại để tính điểm vào.");
                ly.addAll(lyDo);
                Map<String, Object> rr = kq(base, "ĐỨNG NGOÀI", "dung", "BỎ – điểm vào SHORT không còn hợp lệ", soTh, ly,
                        "Không vào lệnh. Bỏ tín hiệu này.", null);
                rr.put("tin_hieu", th);
                return rr;
            }
            if ("VAO".equals(tt)) {
                List<Object> ly = new ArrayList<>(thLy);
                if (tk != null && ll(tk, "canh_bao") != null) ly.addAll(ll(tk, "canh_bao"));
                ly.addAll(lyDo);
                double sl = d0(th, "sl"), r = coGia ? sl - gia : 0;
                String vao = coGia && r > 0
                        ? "Điểm vào: SHORT ngay ở giá hiện tại (~" + Fmt.g6(gia) + "), chậm nhất trước giờ ghi trong khung bên dưới. Cắt lỗ: " + Fmt.g6(sl) + ". Chốt lời: "
                          + Fmt.g6(gia - 1.0 * r) + " (hoặc " + Fmt.g6(gia - 1.5 * r) + "). "
                        : "Điểm vào: SHORT ngay, chậm nhất trước giờ ghi trong khung bên dưới. Cắt lỗ: " + Fmt.g6(sl) + ". Chốt lời: 1 lần khoảng cắt lỗ (hoặc 1,5 lần). ";
                Map<String, Object> rr = kq(base, "SHORT", "short", sao + (Boolean.TRUE.equals(th.get("vao_som")) ? "SHORT NGAY – giá vừa thủng mức gãy (thử nghiệm)"
                        : "SHORT NGAY – coin đã gãy đà tăng (thử nghiệm)"), soTh, ly,
                        vao + "Quá 72 giờ chưa chạm thì đóng lệnh. Rủi ro tối đa 0,5% vốn.", null);
                rr.put("tin_hieu", th);
                return rr;
            }
            if ("CHO".equals(tt)) {
                List<Object> ly = new ArrayList<>(thLy);
                ly.addAll(lyDo);
                Map<String, Object> rr = kq(base, "ĐỨNG NGOÀI", "cho", sao + "CHỜ SHORT – đặt sẵn lệnh chờ bán", soTh, ly,
                        "Đặt sẵn LỆNH CHỜ BÁN (Sell Stop) tại " + Fmt.g6(d0(th, "muc_gay"))
                                + (d(th, "sl_cho") != null && d0(th, "sl_cho") != 0 ? ", cắt lỗ " + Fmt.g6(d0(th, "sl_cho")) : "") + ", "
                                + "chốt lời 1 lần khoảng cắt lỗ. Giá thủng mức này là khớp ngay – không cần đợi nến đóng. "
                                + "Giá lập đỉnh mới thì phần mềm báo mức mới: hủy lệnh chờ cũ, đặt lại.", null);
                rr.put("tin_hieu", th);
                return rr;
            }
            if ("NE".equals(tt) || "QUA".equals(tt) || "HET".equals(tt)) {
                List<String> parts = new ArrayList<>();
                for (Object o : thLy) parts.add(String.valueOf(o));
                lyDo.add(s(th, "nhan") + ": " + Json.join("; ", parts));
            }
            lyDo.add("Long coin nóng: lỗ ở mọi cách vào đã kiểm chứng.");
            lyDo.add("Short khi chưa có tín hiệu: lịch sử chỉ hòa vốn hoặc lỗ sau phí.");
            return kq(base, "ĐỨNG NGOÀI", "dung", "ĐỨNG NGOÀI – chưa có điểm vào", "Giá hay giảm sau khi nóng, nhưng short lúc này chỉ hòa vốn sau phí", lyDo,
                    "Chưa vào lệnh. Không long. Chỉ short khi phần mềm báo tín hiệu SHORT.", null);
        }

        if ("sap_nong".equals(ds))
            return kq(base, "ĐỨNG NGOÀI", "cho", "THEO DÕI – chưa có điểm vào", "Phần mềm đoán được giá sắp biến động mạnh, không đoán được lên hay xuống",
                    list("Long trước khi coin nóng: lỗ −0,04 đến −0,13R mỗi lệnh ở cả hai giai đoạn."),
                    "Chưa vào lệnh. Khi coin tăng ≥30%/24h phần mềm sẽ báo.", null);
        return kq(base, "ĐỨNG NGOÀI", "dung", "CHỜ – chưa có tín hiệu đã kiểm chứng",
                "Long hay short coin này lúc này: kiểm chứng trên mọi coin cho thấy không có lợi thế sau phí",
                list("Tín hiệu đã kiểm chứng chỉ có ở coin đang / đã tăng nóng, coin giảm sâu khi cả thị trường sập "
                                + "và tin hủy niêm yết. Coin này hiện không thuộc nhóm nào.",
                        "Đã thử 22 quy tắc phổ biến (xu hướng, đà, funding, mua/bán chủ động, phá đỉnh/đáy, thị trường chung) và "
                                + "cách gộp phiếu trên 758 coin 2024–2026: không quy tắc nào có lãi ổn định ở cả hai giai đoạn."),
                "Chưa vào lệnh. Phần mềm sẽ báo khi coin này có tín hiệu.", null);
    }

    public static Map<String, Object> nhanNgan(Map<String, Object> info, List<Object> tin) {
        Map<String, Object> k = ketLuan(info, null, tin, null, null);
        return map("huong", k.get("huong"), "muc", k.get("muc"), "nhan", k.get("nhan"));
    }
}
