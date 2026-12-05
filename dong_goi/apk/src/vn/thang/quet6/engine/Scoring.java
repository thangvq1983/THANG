package vn.thang.quet6.engine;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import vn.thang.quet6.engine.Ind.Candle;
import vn.thang.quet6.engine.Ind.Frame;
import vn.thang.quet6.engine.Ind.Pt;

/** Chấm điểm 6 tiêu chí – chép đúng logic quet6/scoring.py. */
public final class Scoring {
    public static final String[] TIEU_CHI = {"Xu hướng 1d/4h", "Sát hỗ trợ/kháng cự", "OI xác nhận", "Funding",
            "Phá cấu trúc/phân kỳ 1h", "R:R ≥ 2"};
    public static final String[] NGAN = {"XH", "S/R", "OI", "FR", "BOS/PK", "RR"};

    private Scoring() {
    }

    static boolean trend(Frame f, boolean isLong) {
        if (f == null || Double.isNaN(f.price) || Double.isNaN(f.ema50)) return false;
        double p = f.price;
        boolean ok = isLong ? p > f.ema50 : p < f.ema50;
        if (!Double.isNaN(f.ema200)) ok = ok && (isLong ? p > f.ema200 : p < f.ema200);
        return ok;
    }

    static String trendLabel(Frame f) {
        if (trend(f, true)) return "TĂNG";
        if (trend(f, false)) return "GIẢM";
        return "LƯNG CHỪNG";
    }

    /** % thay đổi OI giữa điểm mới nhất và `hours` giờ trước (dữ liệu 1h). */
    public static double oiChange(List<Double> pts, int hours) {
        if (pts == null || pts.size() < 2) return Double.NaN;
        int n = pts.size();
        if (n <= hours) return Ind.pct(pts.get(n - 1), pts.get(0));
        return Ind.pct(pts.get(n - 1), pts.get(n - 1 - hours));
    }

    public static double funding8h(double rate, int intervalH) {
        if (Double.isNaN(rate)) return Double.NaN;
        return rate * 100 * 8 / (intervalH > 0 ? intervalH : 8);
    }

    /**
     * Kế hoạch lệnh (null nếu không lập được) – giống quet6/scoring.py plan().
     * Tiêu chí 6 dùng cắt lỗ GỐC (swing 1h + 0.5 ATR) và mức S/R kế tiếp; lệnh gợi ý dùng cắt lỗ rộng slWiden lần,
     * TP1 = tp1R × R, TP2 = tp2R × R (đã kiểm chứng 6 tháng dữ liệu – backtest/KET_QUA_6TC.md).
     */
    public static Map<String, Object> plan(boolean isLong, double price, List<Candle> c1h, double atr1h,
                                           List<Double> sup, List<Double> res, Config cfg) {
        if (Double.isNaN(price) || price == 0 || Double.isNaN(atr1h) || atr1h == 0) return null;
        List<Pt>[] p = Ind.pivots(c1h, cfg.swingK);
        double pad = cfg.slPadAtr * atr1h;
        double swing, base;
        Double near;
        List<Double> targets = new ArrayList<Double>();
        if (!isLong) {
            swing = Double.NaN;
            for (int j = p[0].size() - 1; j >= 0; j--) {
                if (p[0].get(j).p > price) { swing = p[0].get(j).p; break; }
            }
            if (Double.isNaN(swing)) {
                swing = Double.NEGATIVE_INFINITY;
                for (int j = Math.max(0, c1h.size() - 20); j < c1h.size(); j++) swing = Math.max(swing, c1h.get(j).h);
            }
            base = Math.max(swing, price) + pad - price;
            for (double x : sup) if (price - x >= cfg.tpMinR * base) targets.add(x);
            near = sup.isEmpty() ? null : sup.get(0);
        } else {
            swing = Double.NaN;
            for (int j = p[1].size() - 1; j >= 0; j--) {
                if (p[1].get(j).p < price) { swing = p[1].get(j).p; break; }
            }
            if (Double.isNaN(swing)) {
                swing = Double.POSITIVE_INFINITY;
                for (int j = Math.max(0, c1h.size() - 20); j < c1h.size(); j++) swing = Math.min(swing, c1h.get(j).l);
            }
            base = price - (Math.min(swing, price) - pad);
            for (double x : res) if (x - price >= cfg.tpMinR * base) targets.add(x);
            near = res.isEmpty() ? null : res.get(0);
        }
        if (!(base > 0)) return null;
        int sg = isLong ? 1 : -1;
        Double rrMuc = targets.isEmpty() ? null : Math.abs(targets.get(0) - price) / base;
        double risk = base * cfg.slWiden;
        double sl = price - sg * risk;
        double tp1 = price + sg * cfg.tp1R * risk;
        double tp2 = price + sg * cfg.tp2R * risk;
        if (tp1 <= 0 || sl <= 0) return null;
        if (tp2 <= 0) tp2 = tp1 / 2;
        double w = cfg.entryZoneAtr * atr1h;
        double zLo = isLong ? price - w : price, zHi = isLong ? price : price + w;
        double riskUsdt = cfg.capital * cfg.riskPct / 100;
        double qty = riskUsdt / (risk + price * 0.0012);   // phí 2 chiều + trượt giá 0,12%: lỗ thật ở SL = rủi ro đã đặt
        Double canGan = near != null && Math.abs(near - price) < Math.abs(tp1 - price) ? near : null;
        Map<String, Object> m = new LinkedHashMap<String, Object>();
        m.put("vao", price);
        m.put("vungTu", zLo);
        m.put("vungDen", zHi);
        m.put("sl", sl);
        m.put("tp1", tp1);
        m.put("tp2", tp2);
        m.put("rr", Math.abs(tp1 - price) / risk);
        m.put("rr2", Math.abs(tp2 - price) / risk);
        m.put("ruiRoPct", risk / price * 100);
        m.put("klCoin", qty);
        m.put("klUsdt", qty * price);
        m.put("ruiRoUsdt", riskUsdt);
        m.put("tp1TuMuc", !targets.isEmpty());
        m.put("rrMuc", rrMuc);
        m.put("mucTp", targets.isEmpty() ? null : targets.get(0));
        m.put("canGan", canGan);
        m.put("slGoc", price - sg * base);
        return m;
    }

    /** Dữ liệu thô của một coin. */
    public static final class Input {
        public String sym;
        public Map<String, List<Candle>> k = new LinkedHashMap<String, List<Candle>>();
        public List<Double> oi = new ArrayList<Double>();
        public double fundingRate = Double.NaN;
        public int fundingIntervalH = 8;
        public double lastPrice = Double.NaN, pct24 = Double.NaN, quoteVolume = 0;
        public double lsRatio = Double.NaN, takerRatio = Double.NaN;
    }

    public static Map<String, Object> analyze(Input in, Config cfg) {
        Map<String, Frame> fr = new LinkedHashMap<String, Frame>();
        String[] tfs = {"15m", "1h", "4h", "1d"};
        for (String tf : tfs) {
            List<Candle> cs = in.k.get(tf);
            if (cs != null && !cs.isEmpty()) fr.put(tf, Ind.frame(cs, cfg));
        }
        if (!fr.containsKey("1h") || !fr.containsKey("4h")) return null;
        double price = !Double.isNaN(in.lastPrice) && in.lastPrice != 0 ? in.lastPrice : fr.get("1h").price;
        List<Candle> c1h = in.k.get("1h"), c4h = in.k.get("4h");
        List<Candle> c1d = in.k.get("1d") != null ? in.k.get("1d") : new ArrayList<Candle>();
        Ind.Structure st1h = Ind.structure(c1h, cfg.swingK, cfg.bosRecent);
        Ind.Structure st4h = Ind.structure(c4h, cfg.swingK, cfg.bosRecent);
        boolean[] dv1h = Ind.divergence(c1h, fr.get("1h").rsiList, cfg.swingK, cfg.divLookback);
        boolean[] dv4h = Ind.divergence(c4h, fr.get("4h").rsiList, cfg.swingK, cfg.divLookback);
        List<List<Candle>> sets = new ArrayList<List<Candle>>();
        sets.add(c4h);
        sets.add(c1d);
        List<Double>[] lv = Ind.levels(sets, price, cfg.swingK);
        List<Double> sup = lv[0], res = lv[1];
        double atr4 = fr.get("4h").atr, atr1 = fr.get("1h").atr;
        int h = cfg.oiHours;
        double oi4 = oiChange(in.oi, h), oi24 = oiChange(in.oi, 24);
        double p4 = c1h.size() > h ? Ind.pct(c1h.get(c1h.size() - 1).c, c1h.get(c1h.size() - 1 - h).c) : Double.NaN;
        double fund = funding8h(in.fundingRate, in.fundingIntervalH);

        Map<String, Object> out = new LinkedHashMap<String, Object>();
        out.put("coin", in.sym);
        out.put("gia", price);
        out.put("pct24", in.pct24);
        out.put("pct4h", p4);
        out.put("funding", fund);
        out.put("oi4", oi4);
        out.put("oi24", oi24);
        out.put("rsi1h", fr.get("1h").rsi);
        out.put("rsi4h", fr.get("4h").rsi);
        out.put("volX1h", fr.get("1h").volX);
        out.put("xuHuong1d", fr.containsKey("1d") ? trendLabel(fr.get("1d")) : "THIẾU DỮ LIỆU");
        out.put("xuHuong4h", trendLabel(fr.get("4h")));
        out.put("cauTruc1h", st1h.trend);
        out.put("phaXuong1h", st1h.breakDown);
        out.put("phaLen1h", st1h.breakUp);
        out.put("lh1h", st1h.lh);
        out.put("ll1h", st1h.ll);
        out.put("phanKyGiam1h", dv1h[0]);
        out.put("phanKyTang1h", dv1h[1]);
        out.put("phanKyGiam4h", dv4h[0]);
        out.put("phanKyTang4h", dv4h[1]);
        out.put("cauTruc4h", st4h.trend);
        out.put("hoTro", sup.isEmpty() ? null : sup.get(0));
        out.put("khangCu", res.isEmpty() ? null : res.get(0));
        out.put("volume24h", in.quoteVolume);
        out.put("lsRatio", in.lsRatio);
        out.put("takerRatio", in.takerRatio);

        boolean up = !Double.isNaN(p4) && p4 >= cfg.priceMinPct;
        boolean dn = !Double.isNaN(p4) && p4 <= -cfg.priceMinPct;
        boolean oiu = !Double.isNaN(oi4) && oi4 >= cfg.oiMinPct;
        boolean oid = !Double.isNaN(oi4) && oi4 <= -cfg.oiMinPct;
        Map<String, Object> sides = new LinkedHashMap<String, Object>();
        for (int s = 0; s < 2; s++) {
            boolean L = s == 0;
            List<Frame> tfr = new ArrayList<Frame>();
            if (fr.containsKey("1d")) tfr.add(fr.get("1d"));
            tfr.add(fr.get("4h"));
            boolean c1;
            if (cfg.trendBothFrames) {
                c1 = tfr.size() == 2;
                for (Frame f : tfr) c1 = c1 && trend(f, L);
            } else {
                c1 = false;
                for (Frame f : tfr) c1 = c1 || trend(f, L);
            }
            Double lvl = L ? (sup.isEmpty() ? null : sup.get(0)) : (res.isEmpty() ? null : res.get(0));
            boolean c2 = lvl != null && !Double.isNaN(atr4) && Math.abs(price - lvl) <= cfg.zoneAtr * atr4;
            boolean c3 = L ? ((up && oiu) || (dn && oid)) : ((up && oid) || (dn && oiu));
            boolean c4 = !Double.isNaN(fund) && (L ? fund < cfg.fundingLong : fund > cfg.fundingShort);
            boolean c5 = L ? (st1h.breakUp || dv1h[1]) : (st1h.breakDown || dv1h[0]);
            Map<String, Object> pl = plan(L, price, c1h, atr1, sup, res, cfg);
            // tiêu chí 6 (đề bài): khoảng tới mức cản kế tiếp ≥ minRR × rủi ro gốc
            boolean c6 = pl != null && pl.get("rrMuc") != null && (Double) pl.get("rrMuc") >= cfg.minRR - 1e-9;
            List<Object> crit = new ArrayList<Object>();
            crit.add(c1);
            crit.add(c2);
            crit.add(c3);
            crit.add(c4);
            crit.add(c5);
            crit.add(c6);
            int score = 0;
            for (Object o : crit) if (Boolean.TRUE.equals(o)) score++;
            Map<String, Object> sd = new LinkedHashMap<String, Object>();
            sd.put("diem", score);
            sd.put("tieuChi", crit);
            sd.put("keHoach", pl);
            sd.put("muc", lvl);
            sides.put(L ? "LONG" : "SHORT", sd);
        }
        out.put("side", sides);
        return out;
    }

    static double d(Map<String, Object> m, String k) {
        return Json.num(m.get(k));
    }

    static boolean b(Map<String, Object> m, String k) {
        return Boolean.TRUE.equals(m.get(k));
    }

    /** Nhãn SHORT coin tăng nóng (null nếu coin không tăng nóng). */
    public static Map<String, Object> hotShort(Map<String, Object> a, Config cfg, double btc4h) {
        double p24 = d(a, "pct24");
        if (Double.isNaN(p24) || p24 <= cfg.hotPct) return null;
        List<Object> reasons = new ArrayList<Object>(), warn = new ArrayList<Object>();
        double f = d(a, "funding"), oi24 = d(a, "oi24"), oi4 = d(a, "oi4");
        if (!Double.isNaN(f) && f < cfg.hotDangerFunding)
            reasons.add(String.format(java.util.Locale.US, "funding %+.3f%% < %s%% (phe short đang bị ép trả phí rất cao)",
                    f, fmtNum(cfg.hotDangerFunding)));
        if (!Double.isNaN(f) && f >= cfg.hotHighFunding)
            reasons.add(String.format(java.util.Locale.US, "funding %+.3f%% ≥ %s%% – lịch sử: short coin nóng funding cao lỗ trung bình (bị ép giá)",
                    f, fmtNum(cfg.hotHighFunding)));
        double vol = d(a, "volume24h");
        if (!Double.isNaN(vol) && vol < cfg.hotMinVolume)
            reasons.add(String.format(java.util.Locale.US, "volume 24h %.1fM < %sM USDT – thanh khoản mỏng, dễ bị kéo ép short",
                    vol / 1e6, fmtNum(cfg.hotMinVolume / 1e6)));
        if (!Double.isNaN(oi24) && oi24 >= cfg.hotOiRise && p24 > 0 && (Double.isNaN(oi4) || oi4 > 0))
            reasons.add(String.format(java.util.Locale.US, "OI vẫn tăng mạnh cùng giá (OI 24h %+.1f%%)", oi24));
        boolean broke = b(a, "phaXuong1h") || (b(a, "lh1h") && b(a, "ll1h"));
        String label;
        if (!reasons.isEmpty()) {
            label = "NGUY HIỂM - KHÔNG SHORT";
        } else if (!broke) {
            label = "THEO DÕI";
            reasons.add("chưa phá cấu trúc 1h");
        } else if (!Double.isNaN(oi4) && oi4 < 0 && !Double.isNaN(f) && f > 0) {
            label = "CẠN ĐÀ – CHƯA CÓ LỢI THẾ";
            reasons.add("đã phá cấu trúc 1h, OI giảm, funding dương – nhưng kiểm chứng 4.325 lần tăng nóng: short khi cạn đà vẫn lỗ trung bình sau phí");
        } else {
            label = "THEO DÕI";
            List<String> miss = new ArrayList<String>();
            if (!(!Double.isNaN(oi4) && oi4 < 0)) miss.add("OI chưa giảm");
            if (!(!Double.isNaN(f) && f > 0)) miss.add("funding chưa dương");
            reasons.add("đã phá cấu trúc 1h nhưng " + join(miss, ", "));
        }
        if (!Double.isNaN(btc4h) && btc4h > cfg.btcRise4h)
            warn.add(String.format(java.util.Locale.US, "BTC tăng %+.2f%% trong 4h – rủi ro short altcoin cao", btc4h));
        Map<String, Object> m = new LinkedHashMap<String, Object>();
        m.put("nhan", label);
        m.put("lyDo", reasons);
        m.put("canhBao", warn);
        return m;
    }

    static String fmtNum(double x) {
        return x == Math.rint(x) ? String.valueOf((long) x) : String.valueOf(x);
    }

    static String join(List<?> xs, String sep) {
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < xs.size(); i++) {
            if (i > 0) b.append(sep);
            b.append(xs.get(i));
        }
        return b.toString();
    }

    /** Đòn bẩy gợi ý: ký quỹ cô lập, giá thanh lý (~100/đòn bẩy %) xa hơn liqGap lần khoảng cắt lỗ. */
    public static int leverage(double slPct, Config cfg) {
        if (!(slPct > 0)) return 1;
        return Math.max(1, Math.min(cfg.maxLeverage, (int) (100 / (cfg.liqGap * slPct))));
    }

    /**
     * Dòng kết quả từ minScore điểm. Trạng thái "CÓ THỂ VÀO" hoặc "BỎ QUA" (kèm lý do) – giống quet6/scoring.py rows().
     * Sắp xếp: CÓ THỂ VÀO trước, rồi điểm giảm dần, rồi volume.
     */
    public static List<Map<String, Object>> rows(List<Map<String, Object>> analyses, Config cfg, double btc4h) {
        List<Map<String, Object>> out = new ArrayList<Map<String, Object>>();
        for (Map<String, Object> a : analyses) {
            Map<String, Object> hot = hotShort(a, cfg, btc4h);
            Map<String, Object> sides = Json.map(a.get("side"));
            for (String side : new String[]{"LONG", "SHORT"}) {
                Map<String, Object> s = Json.map(sides.get(side));
                int score = (int) Json.num(s.get("diem"));
                if (score < cfg.minScore) continue;
                Map<String, Object> r = new LinkedHashMap<String, Object>();
                r.put("coin", a.get("coin"));
                r.put("huong", side);
                r.put("diem", score);
                r.put("tieuChi", s.get("tieuChi"));
                r.put("keHoach", s.get("keHoach"));
                List<Object> warn = new ArrayList<Object>(), skip = new ArrayList<Object>();
                if (side.equals("SHORT") && !Double.isNaN(btc4h) && btc4h > cfg.btcRise4h)
                    warn.add(String.format(java.util.Locale.US, "BTC tăng %+.2f%%/4h", btc4h));
                Map<String, Object> pl = s.get("keHoach") == null ? null : Json.map(s.get("keHoach"));
                if (pl != null && pl.get("canGan") != null)
                    warn.add((side.equals("SHORT") ? "Hỗ trợ" : "Kháng cự") + " gần " + fp(d(pl, "canGan")) + " – trước TP1");
                double slp = pl == null ? Double.NaN : d(pl, "ruiRoPct");
                if (pl == null) skip.add("không lập được kế hoạch lệnh");
                else if (slp > cfg.slSkipPct)
                    skip.add(String.format(java.util.Locale.US, "SL quá xa %.1f%% giá (> %s%%)", slp, fmtNum(cfg.slSkipPct)));
                else if (slp > cfg.slFarWarnPct)
                    warn.add(String.format(java.util.Locale.US, "SL xa %.1f%% giá – coin biến động mạnh, khối lượng đã tự nhỏ lại", slp));
                double vol = d(a, "volume24h");
                if (!Double.isNaN(vol) && vol < cfg.volSkip)
                    skip.add(String.format(java.util.Locale.US, "volume quá thấp %.2fM USDT/24h – trượt giá có thể rất lớn", vol / 1e6));
                else if (!Double.isNaN(vol) && vol < cfg.lowVolWarn)
                    warn.add(String.format(java.util.Locale.US, "Volume thấp %.1fM USDT/24h – dễ trượt giá", vol / 1e6));
                if (hot != null && side.equals("SHORT")) {
                    if ("NGUY HIỂM - KHÔNG SHORT".equals(hot.get("nhan")))
                        skip.add("coin tăng nóng: " + join(Json.list(hot.get("lyDo")), "; "));
                    else warn.add("coin tăng nóng – " + hot.get("nhan"));
                }
                r.put("canhBao", warn);
                r.put("boQua", skip);
                r.put("trangThai", skip.isEmpty() ? "CÓ THỂ VÀO" : "BỎ QUA");
                if (pl != null) {
                    int lev = leverage(slp, cfg);
                    r.put("donBay", lev);
                    r.put("kyQuy", d(pl, "klUsdt") / lev);
                }
                r.put("a", a);
                out.add(r);
            }
        }
        Collections.sort(out, new Comparator<Map<String, Object>>() {
            @Override
            public int compare(Map<String, Object> x, Map<String, Object> y) {
                boolean ox = "CÓ THỂ VÀO".equals(x.get("trangThai")), oy = "CÓ THỂ VÀO".equals(y.get("trangThai"));
                if (ox != oy) return ox ? -1 : 1;
                int c = Double.compare(d(y, "diem"), d(x, "diem"));
                if (c != 0) return c;
                return Double.compare(d(Json.map(y.get("a")), "volume24h"), d(Json.map(x.get("a")), "volume24h"));
            }
        });
        return out;
    }

    /** Định dạng giá giống bản máy tính (quet6/report.py fp). */
    public static String fp(double x) {
        if (Double.isNaN(x)) return "–";
        double a = Math.abs(x);
        int dd = a >= 100 ? 2 : a >= 1 ? 4 : a >= 0.1 ? 5 : a >= 0.01 ? 6 : 8;
        java.text.DecimalFormatSymbols sym = new java.text.DecimalFormatSymbols(java.util.Locale.US);
        StringBuilder pat = new StringBuilder("#,##0.");
        for (int i = 0; i < dd; i++) pat.append('0');
        return new java.text.DecimalFormat(pat.toString(), sym).format(x);
    }
}
