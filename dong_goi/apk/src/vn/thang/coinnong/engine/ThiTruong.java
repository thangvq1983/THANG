package vn.thang.coinnong.engine;

import java.io.*;
import java.text.SimpleDateFormat;
import java.util.*;
import java.util.concurrent.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/thi_truong.py: nến 1h toàn thị trường + 4 danh sách sắp/đang/đã nóng, giảm sâu. */
public final class ThiTruong {
    static final long H = 3_600_000L;
    static final int LUONG = 6, GIU = 760;
    static final Set<String> LOAI = new HashSet<>(Arrays.asList("XAUUSDT", "XAGUSDT", "PAXGUSDT", "XAUTUSDT", "USDCUSDT", "FDUSDUSDT", "BTCDOMUSDT"));

    final Binance cli;
    public final Map<String, List<K>> k = new ConcurrentHashMap<>();
    public volatile Map<String, Double> onboard = new LinkedHashMap<>();
    public volatile List<Map<String, Object>> sapNy = new ArrayList<>();   // coin sắp niêm yết (PENDING_TRADING)   // giá trị null nếu Binance không có ngày niêm yết
    public volatile Map<String, Map<String, Object>> tick = new HashMap<>(), prem = new HashMap<>();
    final Map<String, Object> stats = PhanTich.loadStats(), model = DuBao.loadModel(), gs = GiamSau.loadKiemChung();
    public volatile double von, rr;
    public volatile Map<String, Object> out = null;
    public volatile String msg = "Chưa chạy";
    Long loadedHour = null;
    final Map<String, Object[]> kc = new HashMap<>();
    public final LucMuaBan lmb;
    final Map<String, Double[]> lucNong = new ConcurrentHashMap<>();   // sym|t_nong -> {funding, glob} tại lúc nóng
    public final SanKhac sk = new SanKhac();
    final Map<String, Object[]> oiNhe = new ConcurrentHashMap<>();     // sym -> {thời điểm ms, OI 4h/24h + long/short}
    public volatile boolean sanKhacBat = true, oiTatCaBat = true;
    public volatile int oiMoiLuot = 40;
    volatile Map<String, List<Double>> mau = new HashMap<>();
    volatile Map<String, Object> tongQuan = new LinkedHashMap<>();

    public ThiTruong(Binance cli, double von, double rr) { this.cli = cli; this.von = von; this.rr = rr; this.lmb = new LucMuaBan(cli); }

    static List<K> parse(List<Object> raw, long nowMs) {
        List<K> out = new ArrayList<>(raw.size());
        for (Object o : raw) {
            List<Object> x = l(o);
            if (d(x.get(6)).longValue() < nowMs)
                out.add(new K(d(x.get(0)).longValue(), d(x.get(1)), d(x.get(2)), d(x.get(3)), d(x.get(4)), d(x.get(7)), d(x.get(10))));
        }
        return out;
    }

    /** Lần tăng nóng gần nhất nếu nằm trong `gio` giờ qua – đúng định nghĩa kiểm chứng (cách lần trước > 72 giờ, coin niêm yết ≥ 7 ngày). */
    static Integer suKienGan(List<K> k, int gio, Double onboard) {
        int n = k.size();
        Integer last = null;
        for (int i = 24; i < n; i++)
            if (k.get(i).c >= 1.3 * k.get(i - 24).c && k.get(i).t - k.get(i - 24).t == 24 * H && (last == null || i - last > 72)) {
                if (onboard != null && onboard > 0 && k.get(i).t + H - onboard < 7 * 24 * H) continue;
                last = i;
            }
        return last != null && last >= n - gio ? last : null;
    }

    static Object[] gayCauTruc(List<K> k, int i0) {
        int pk = i0;
        for (int j = i0 + 1; j < k.size(); j++) {
            if (k.get(j).h > k.get(pk).h) pk = j;
            else if (k.get(j).c < k.get(pk).l) return new Object[]{true, pk};
        }
        return new Object[]{false, pk};
    }

    void universe() {
        Map<String, Object> info = cli.exchangeInfo();
        Map<String, Double> ob = new LinkedHashMap<>();
        List<Map<String, Object>> sap = new ArrayList<>();
        for (Object o : ll(info, "symbols")) {
            Map<String, Object> s = m(o);
            String sym = s(s, "symbol");
            String ut = s(s, "underlyingType");
            // Tự cập nhật coin mới mỗi giờ từ Binance; bỏ hợp đồng chỉ số (BTCDOM, ALL…) và cổ phiếu/hàng hóa TradFi.
            if (!"PERPETUAL".equals(s(s, "contractType")) || !"USDT".equals(s(s, "quoteAsset")) || !(ut == null || "COIN".equals(ut)) || LOAI.contains(sym)) continue;
            if ("TRADING".equals(s(s, "status"))) ob.put(sym, d(s, "onboardDate"));
            else if ("PENDING_TRADING".equals(s(s, "status")) && d0(s, "onboardDate") > System.currentTimeMillis() - 24 * H) sap.add(map("sym", sym, "t", d(s, "onboardDate")));
        }
        Collections.sort(sap, new Comparator<Map<String, Object>>() { public int compare(Map<String, Object> a, Map<String, Object> b) { return Double.compare(d0(a, "t"), d0(b, "t")); } });
        onboard = ob;
        sapNy = sap;
    }

    List<K> motCoin(String s, long hour, long nowMs) {
        List<K> kk = k.get(s);
        List<K> r;
        if (kk != null && !kk.isEmpty() && hour * H - kk.get(kk.size() - 1).t <= 600 * H) {   // có nến cũ trong máy: chỉ tải phần còn thiếu (≤ 602 nến)
            long last = kk.get(kk.size() - 1).t;
            if (hour * H - last == H) return kk;                 // đã có nến 1h vừa đóng (mở lại trong cùng giờ): không cần tải
            List<K> nw = parse(cli.klines(s, "1h", (int) ((hour * H - last) / H) + 2), nowMs);
            r = new ArrayList<>(kk);
            for (K x : nw) if (x.t > last) r.add(x);
        } else r = parse(cli.klines(s, "1h", GIU + 1), nowMs);
        return r.size() > GIU ? new ArrayList<>(r.subList(r.size() - GIU, r.size())) : r;
    }

    void klines(final long nowMs) throws Exception {
        final long hour = nowMs / H;
        if (loadedHour != null && loadedHour == hour) return;
        List<String> syms = new ArrayList<>(onboard.keySet());
        Collections.sort(syms);
        ExecutorService ex = Executors.newFixedThreadPool(LUONG);
        CompletionService<Object[]> cs = new ExecutorCompletionService<>(ex);
        int ok = 0, lienTiep = 0;
        try {
            for (final String s : syms) cs.submit(new Callable<Object[]>() { public Object[] call() { return new Object[]{s, motCoin(s, hour, nowMs)}; } });
            for (int n = 0; n < syms.size(); n++) {
                Future<Object[]> f = cs.take();
                try {
                    Object[] r = f.get();
                    @SuppressWarnings("unchecked") List<K> v = (List<K>) r[1];
                    k.put((String) r[0], v);
                    ok++;
                    lienTiep = 0;
                } catch (ExecutionException e) {
                    lienTiep++;
                    if (lienTiep >= 15) throw new RuntimeException("Mất kết nối Binance khi tải nến 1h – sẽ thử lại");
                }
                if (n % 25 == 0) msg = "Đang tải nến 1h " + n + "/" + syms.size() + " coin…";
            }
        } finally {
            ex.shutdownNow();
        }
        k.keySet().retainAll(onboard.keySet());
        if (ok >= 0.9 * syms.size()) loadedHour = hour;
    }

    public Map<String, Object> update() throws Exception { return update(System.currentTimeMillis()); }

    public Map<String, Object> update(long nowMs) throws Exception {
        if (onboard.isEmpty() || loadedHour == null || nowMs / H != loadedHour) universe();
        klines(nowMs);
        Map<String, Map<String, Object>> t = new HashMap<>(), p = new HashMap<>();
        for (Object o : cli.ticker24h()) { Map<String, Object> x = m(o); if (onboard.containsKey(s(x, "symbol"))) t.put(s(x, "symbol"), x); }
        for (Object o : cli.premiumIndexAll()) { Map<String, Object> x = m(o); p.put(s(x, "symbol"), x); }
        tick = t; prem = p;
        layFundingChot(nowMs);
        Map<String, Object> o = compute(nowMs);
        if (out == null) out = o;                          // lần đầu hiện ngay; các lượt sau chỉ thay khi đã gắn đủ tín hiệu
        Map<String, Object> o2 = new LinkedHashMap<>(o);
        for (String lst : new String[]{"dang_nong", "da_nong"}) {
            List<Object> c = new ArrayList<>();
            for (Object r : ll(o, lst)) c.add(new LinkedHashMap<>(m(r)));
            o2.put(lst, c);
        }
        ganOi(o2);
        ganTinHieu(o2);
        ganTongHop(o2, nowMs);
        out = o2;
        msg = "Cập nhật " + Fmt.gioVN("HH:mm:ss", System.currentTimeMillis()) + " · " + k.size() + " coin";
        return o2;
    }

    void ganOi(Map<String, Object> o) {
        for (String lst : new String[]{"dang_nong", "da_nong"}) for (Object x : ll(o, lst)) {
            Map<String, Object> r = m(x);
            Map<String, Object> ct;
            try { ct = lmb.lay(s(r, "sym"), d(r, "vol24")); } catch (Exception e) { ct = null; }
            r.put("oi", ct);
            if (ct != null && lst.equals("dang_nong")) r.put("oi_nhom", LucMuaBan.xepNhom(ct, lmb.K));
        }
    }

    void layOiNhe(List<Object> rows, final long nowMs) {
        List<String> can = new ArrayList<>();
        for (Object x : rows) {
            String sy = s(m(x), "sym");
            Object[] h = oiNhe.get(sy);
            if (nowMs - (h == null ? 0L : (Long) h[0]) > 1_800_000L) can.add(sy);
            if (can.size() >= oiMoiLuot) break;
        }
        if (can.isEmpty()) return;
        ExecutorService ex = Executors.newFixedThreadPool(4);
        try {
            Map<String, Future<Map<String, Object>>> fut = new LinkedHashMap<>();
            for (final String sy : can) fut.put(sy, ex.submit(new Callable<Map<String, Object>>() { public Map<String, Object> call() { return lmb.layNhe(sy); } }));
            for (Map.Entry<String, Future<Map<String, Object>>> e : fut.entrySet()) {
                try { oiNhe.put(e.getKey(), new Object[]{nowMs, e.getValue().get(120, TimeUnit.SECONDS)}); }
                catch (Exception x) { oiNhe.put(e.getKey(), new Object[]{nowMs - 1_500_000L, null}); }
            }
        } finally { ex.shutdownNow(); }
    }

    void ganTongHop(Map<String, Object> o, long nowMs) {
        List<Object> rows = ll(o, "tat_ca");
        if (rows == null) rows = new ArrayList<>();
        if (oiTatCaBat) { try { layOiNhe(rows, nowMs); } catch (Exception ignored) { } }
        Map<String, Map<String, Map<String, Object>>> san = new LinkedHashMap<>();
        if (sanKhacBat) { try { san = sk.lay(nowMs); } catch (Exception e) { san = sk.data; } }
        Map<String, Map<String, Object>> nong = new HashMap<>();
        for (String lst : new String[]{"dang_nong", "da_nong"}) for (Object x : ll(o, lst)) {
            Map<String, Object> r = m(x);
            if (m(r.get("oi")) != null) nong.put(s(r, "sym"), m(r.get("oi")));
        }
        List<Map<String, Object>> moi = new ArrayList<>();
        int coOi = 0;
        for (Object x : rows) {
            Map<String, Object> r = new LinkedHashMap<>(m(x));
            String sy = s(r, "sym");
            Map<String, Object> oo = nong.get(sy);
            if (oo == null) { Object[] h = oiNhe.get(sy); oo = h == null ? null : m(h[1]); }
            if (oo != null) {
                r.put("oi", map("oi4", oo.get("oi4"), "oi24", oo.get("oi24"), "glob", oo.get("glob"), "oi_usdt", oo.get("oi_usdt")));
                coOi++;
            }
            if (!san.isEmpty()) {
                String kh = SanKhac.khoaBinance(sy);
                Map<String, Object> t = SanKhac.tongHopCoin(kh, san, null);
                if (d0(t, "so_san") > 0)
                    r.put("sk", map("so_san", t.get("so_san"), "funding_tb", t.get("funding_tb"), "duong", t.get("funding_duong"), "am", t.get("funding_am"),
                            "oi_tong", t.get("oi_tong"), "oi4", sk.oiDoi(kh, 4, nowMs), "oi24", sk.oiDoi(kh, 24, nowMs)));
            }
            moi.add(r);
        }
        Map<String, Object> tq = SanKhac.thiTruongChung(moi, san, sk.fng, sk.cg);
        Map<String, Object> st = new LinkedHashMap<>();
        if (sanKhacBat) st.putAll(sk.trangThai); else for (String ten : SanKhac.SAN) st.put(ten, "tắt");
        tq.put("trang_thai_san", st);
        tq.put("oi_da_co", (double) coOi);
        Map<String, List<Double>> mu = TongHop.mauXepHang(moi);
        for (Map<String, Object> r : moi) {
            Map<String, Object> p = TongHop.phieu(r, mu, tq);
            r.put("ph", map("diem", p.get("diem"), "nghieng", p.get("nghieng")));
            Map<String, Object> dh = TongHop.dauHieu(r, mu);
            if (dh != null && d0(dh, "so") > 0) r.put("dh", map("so", dh.get("so"), "ma", dh.get("ma")));
        }
        o.put("tat_ca", new ArrayList<Object>(moi));
        o.put("tong_quan", tq);
        mau = mu; tongQuan = tq;
    }

    /** Mọi chỉ số của một coin: Binance (nến, funding, OI), các sàn khác, thị trường chung, phiếu. */
    public Map<String, Object> tongHopCoin(String s, Map<String, Object> lmbr) {
        Map<String, Object> o = out;
        Map<String, Object> r = null;
        if (o != null && ll(o, "tat_ca") != null) for (Object x : ll(o, "tat_ca")) if (s.equals(s(m(x), "sym"))) { r = new LinkedHashMap<>(m(x)); break; }
        if (r == null) return null;
        Map<String, Object> ct = lmbr == null ? null : mm(lmbr, "chi_so");
        if (ct != null) r.put("oi", map("oi4", ct.get("oi4"), "oi24", ct.get("oi24"), "glob", ct.get("glob"), "oi_usdt", ct.get("oi_usdt")));
        Map<String, Object> bn = map("gia", r.get("gia"), "pct24", r.get("pct24"), "vol24", r.get("vol24"), "funding", r.get("funding"),
                "oi", mm(r, "oi") == null ? null : mm(r, "oi").get("oi_usdt"));
        String kh = SanKhac.khoaBinance(s);
        Double tOut = o == null ? null : d(o, "time");
        long now = tOut == null || tOut == 0 ? System.currentTimeMillis() : tOut.longValue();
        Map<String, Object> san = SanKhac.tongHopCoin(kh, sanKhacBat ? sk.data : new LinkedHashMap<String, Map<String, Map<String, Object>>>(), bn);
        san.put("oi4_san_khac", sk.oiDoi(kh, 4, now));
        san.put("oi24_san_khac", sk.oiDoi(kh, 24, now));
        Map<String, Object> dh = TongHop.dauHieu(r, mau);
        if (dh != null) dh.put("thong_ke", d0(dh, "so") >= 2 ? TongHop.thongKeDauHieu((int) d0(dh, "so")) : null);
        return map("coin", r, "san", san, "phieu", TongHop.phieu(r, mau, tongQuan), "tong_quan", tongQuan, "dau_hieu", dh);
    }

    Double[] soLieuLucNong(String s, long tNong) {
        String key = s + "|" + tNong;
        Double[] v = lucNong.get(key);
        if (v != null) return v;
        List<Object> fr = cli.fundingRate(s, 100);
        List<Object> g = cli.globalLongShortLuc(s, tNong + H);
        v = new Double[]{fr == null || fr.isEmpty() ? null : TinHieuShort.giaTriLuc(fr, tNong, "fundingRate", -1),
                TinHieuShort.giaTriLuc(g, tNong + H, "longShortRatio", 20 * 60_000L)};
        if (lucNong.size() > 500) lucNong.clear();
        lucNong.put(key, v);
        return v;
    }

    void ganTinHieu(Map<String, Object> o) {
        for (String lst : new String[]{"dang_nong", "da_nong"}) for (Object x : ll(o, lst)) {
            Map<String, Object> r = m(x);
            List<K> kk = k.get(s(r, "sym"));
            Integer i0 = kk == null ? null : suKienGan(kk, 72, onboard.get(s(r, "sym")));
            if (i0 == null) { r.put("tin_hieu_short", null); continue; }
            try {
                Double[] v = soLieuLucNong(s(r, "sym"), kk.get(i0).t);
                r.put("tin_hieu_short", TinHieuShort.danhGia(kk, i0, v[0], v[1], d(r, "gia")));
            } catch (Exception e) {
                r.put("tin_hieu_short", map("trang_thai", "LOI", "nhan", "Không lấy được số liệu lúc nóng: " + e.getClass().getSimpleName(), "ly_do", list()));
            }
        }
    }

    public Map<String, Object> lucMuaBan(String s, Double vol24, boolean soSanh) {
        Map<String, Object> ct;
        try { ct = lmb.lay(s, vol24); } catch (Exception e) { return map("loi", "Không lấy được OI: " + e.getClass().getSimpleName()); }
        if (ct == null) return map("loi", "Binance chưa có dữ liệu OI cho coin này");
        return map("chi_so", ct, "nhan_dinh", LucMuaBan.nhanDinh(ct), "nhom", soSanh ? LucMuaBan.xepNhom(ct, lmb.K) : null, "mo_ta", lmb.K.get("mo_ta"));
    }

    double price(String s) {
        Map<String, Object> t = tick.get(s);
        Double p = t == null ? null : d(t, "lastPrice");
        if (p != null) return p;
        List<K> kk = k.get(s);
        return kk.get(kk.size() - 1).c;
    }

    volatile Map<String, double[]> fchot = new HashMap<>();   // sym -> {thời điểm, funding kỳ gần nhất ĐÃ CHỐT}
    volatile long fchotT = 0;

    /** Funding ĐÃ CHỐT gần nhất của mọi coin (kiểm chứng dùng số này). Làm mới mỗi 5 phút. */
    void layFundingChot(long now) {
        if (now - fchotT < 5 * 60_000L) return;
        try {
            Map<String, double[]> moi = new HashMap<>();
            long[][] w = {{now - 9 * H, now - 4 * H}, {now - 4 * H + 1, now}};
            for (long[] ab : w) {
                List<Object> rs = cli.fundingRateAll(ab[0], ab[1]);
                if (rs != null) for (Object o : rs) {
                    Map<String, Object> r = m(o);
                    String sy = s(r, "symbol");
                    Double tt = d(r, "fundingTime"), fr = d(r, "fundingRate");
                    if (sy == null || tt == null) continue;
                    double[] cu = moi.get(sy);
                    if (cu == null || tt >= cu[0]) moi.put(sy, new double[]{tt, fr == null ? 0 : fr});
                }
            }
            if (!moi.isEmpty()) { fchot = moi; fchotT = now; }
        } catch (Exception e) { fchotT = now - 4 * 60_000L; }
    }

    double fundingDuKien(String s) { Double f = d(prem.get(s), "lastFundingRate"); return f == null ? 0.0 : f; }

    /** Funding kỳ gần nhất ĐÃ CHỐT (giống kiểm chứng); thiếu thì dùng funding dự kiến. */
    double funding(String s) { double[] x = fchot.get(s); return x != null ? x[1] : fundingDuKien(s); }

    Map<String, Object> row(String s) {
        Map<String, Object> t = tick.get(s);
        if (t == null) t = new HashMap<>();
        List<K> kk = k.get(s);
        return map("sym", s, "gia", (kk != null && !kk.isEmpty()) || !t.isEmpty() ? price(s) : null, "pct24", d0(t, "priceChangePercent"),
                "vol24", d0(t, "quoteVolume"), "funding", funding(s), "funding_du_kien", fundingDuKien(s));
    }

    public Map<String, Object> compute(long nowMs) {
        List<K> btc = k.containsKey("BTCUSDT") ? k.get("BTCUSDT") : Collections.<K>emptyList();
        double btc24 = btc.size() >= 25 ? btc.get(btc.size() - 1).c / btc.get(btc.size() - 25).c - 1 : 0.0;
        Map<Long, Integer> btcMap = new HashMap<>();
        for (int j = 0; j < btc.size(); j++) btcMap.put(btc.get(j).t, j);
        List<Map<String, Object>> sap = new ArrayList<>(), dang = new ArrayList<>(), da = new ArrayList<>(), giam = new ArrayList<>(), all = new ArrayList<>();
        List<String> syms = new ArrayList<>(k.keySet());
        Collections.sort(syms);
        for (String s : syms) {
            List<K> kk = k.get(s);
            if (kk == null || kk.isEmpty()) continue;
            Map<String, Object> row = row(s);
            Map<String, Object> full = new LinkedHashMap<>(row);
            Map<String, Object> cs = TongHop.chiSo(kk);
            if (cs != null) for (String key : new String[]{"r4", "r24", "r7", "xe20", "taker", "vsurge", "pos30", "atrp"}) full.put(key, cs.get(key));
            full.put("bd", BatDau.suKien(kk, d(row, "gia")));   // báo sớm: coin bắt đầu chạy mạnh (±10%/4h)
            full.put("ny", onboard.get(s));                       // thời điểm niêm yết hợp đồng (ms)
            all.add(full);                                        // coin mới niêm yết (<30 nến) vẫn hiện ở Toàn thị trường
            if (kk.size() < 30) continue;
            Double price = d(row, "gia");
            Map<String, Object> f = PhanTich.features(kk, d0(row, "funding"), onboard.get(s), nowMs, price);
            if (f == null) continue;
            Integer i0 = suKienGan(kk, 72, onboard.get(s));
            Integer ig = GiamSau.suKienGiam(kk, 72);
            if (ig != null) {
                Integer bj = btcMap.get(kk.get(ig).t);
                double b24 = bj != null && bj >= 24 ? btc.get(bj).c / btc.get(bj - 24).c - 1 : btc24;
                giam.add(GiamSau.danhGia(kk, ig, row, b24, gs, von, rr, nowMs));
            }
            if (d0(f, "tang24") >= PhanTich.NGUONG && d0(f, "cach_dinh24") > -0.15) {
                Map<String, Object> a = PhanTich.analyze(s, f, stats, von, rr);
                a.putAll(row);
                dang.add(a);
            } else if (i0 != null) {
                da.add(daNong(s, kk, i0, row));
            } else if (ig == null && kk.size() >= DuBao.CAN && DuBao.trongPhamVi(d0(f, "tang24"), model)) {
                double[] ff = DuBao.features(kk.subList(kk.size() - DuBao.CAN, kk.size()), btc24);
                double sc = DuBao.score(ff, model);
                Map<String, Object> dt = map("tang24", ff[0], "tang4h", ff[1], "tang7d", ff[2], "vol4x", ff[3], "vol24x", ff[4], "mua_chu_dong4h", ff[5],
                        "bien_do72h", ff[7], "cach_dinh30d", ff[8], "atr_x", ff[10], "vol24_usdt", Math.pow(10, ff[11]) - 1);
                List<Object> cb = new ArrayList<>();
                if (d0(dt, "vol24_usdt") < PhanTich.THANH_KHOAN_THAP) cb.add("Volume 24h < 20 triệu USDT: thanh khoản mỏng, trượt giá lớn");
                sap.add(with(row, "diem", sc, "xs", DuBao.calib(sc, model), "dac_trung", dt, "canh_bao", cb));
            }
        }
        Collections.sort(sap, new Comparator<Map<String, Object>>() { public int compare(Map<String, Object> a, Map<String, Object> b) { return Double.compare(d0(b, "diem"), d0(a, "diem")); } });
        Collections.sort(dang, new Comparator<Map<String, Object>>() { public int compare(Map<String, Object> a, Map<String, Object> b) { return Double.compare(d0(mm(b, "dac_trung"), "tang24"), d0(mm(a, "dac_trung"), "tang24")); } });
        Collections.sort(da, new Comparator<Map<String, Object>>() { public int compare(Map<String, Object> a, Map<String, Object> b) { return Double.compare(d0(a, "gio_tu_su_kien"), d0(b, "gio_tu_su_kien")); } });
        GiamSau.chiaRuiRo(giam, 1.0);
        Collections.sort(giam, new Comparator<Map<String, Object>>() { public int compare(Map<String, Object> a, Map<String, Object> b) {
            int c = Boolean.compare(!Json.b(a, "trong_cua_so"), !Json.b(b, "trong_cua_so"));
            if (c != 0) return c;
            c = Double.compare(d0(a, "gio_tu_su_kien"), d0(b, "gio_tu_su_kien"));
            return c != 0 ? c : Double.compare(d0(a, "giam_luc_phat_hien"), d0(b, "giam_luc_phat_hien"));
        } });
        Collections.sort(all, new Comparator<Map<String, Object>>() { public int compare(Map<String, Object> a, Map<String, Object> b) { return Double.compare(d0(b, "vol24"), d0(a, "vol24")); } });
        List<Object> bins = new ArrayList<>();
        for (Object o : ll(model, "bins")) { Map<String, Object> b = m(o); Map<String, Object> x = map("phan_vi", b.get("phan_vi")); x.putAll(mm(b, "ngoai_mau")); bins.add(x); }
        return map("time", (double) nowMs, "sap_nong", new ArrayList<Object>(sap.subList(0, Math.min(40, sap.size()))), "dang_nong", new ArrayList<Object>(dang),
                "da_nong", new ArrayList<Object>(da), "giam_sau", new ArrayList<Object>(giam), "tat_ca", new ArrayList<Object>(all), "btc24", btc24, "so_coin", (double) k.size(), "sap_niem_yet", new ArrayList<Object>(sapNy),
                "mo_hinh", map("goc", model.get("goc"), "bins", bins),
                "tong_ket", map("so_su_kien", stats.get("so_su_kien"), "so_coin", stats.get("so_coin"), "giai_doan", stats.get("giai_doan"),
                        "dinh_nghia", stats.get("dinh_nghia"), "chien_luoc", stats.get("chien_luoc"), "chi_phi", stats.get("chi_phi")));
    }

    Map<String, Object> daNong(String s, List<K> kk, int i0, Map<String, Object> row) {
        Double fn = null;                                  // nhóm lịch sử theo funding LÚC NÓNG (như kiểm chứng)
        try { fn = soLieuLucNong(s, kk.get(i0).t)[0]; } catch (Exception ignored) {}
        Map<String, Object> f0 = PhanTich.features(kk.subList(0, i0 + 1), fn == null ? d0(row, "funding") : fn, onboard.get(s), kk.get(i0).t + H, null);
        Object[] lk = PhanTich.lookup(stats, f0);
        Map<String, Object> cell = m(lk[1]);
        Object[] gc = gayCauTruc(kk, i0);
        double price = d0(row, "gia"), peak = -1e300;
        for (int j = i0; j < kk.size(); j++) peak = Math.max(peak, kk.get(j).h);
        double e = kk.get(i0).c;
        List<Object> mt = ll(cell, "max_tang_72");
        List<Object> cb = new ArrayList<>();
        if (d0(row, "funding") >= PhanTich.FUNDING_CAO) cb.add(Fmt.f("Funding %.3f%% ≥ 0,05%%: lịch sử short lỗ trung bình", d0(row, "funding") * 100));
        if (d0(row, "vol24") < PhanTich.THANH_KHOAN_THAP) cb.add("Volume 24h < 20 triệu USDT: thanh khoản mỏng");
        return with(row, "gio_tu_su_kien", (double) (kk.size() - 1 - i0), "tang_luc_nong", f0.get("tang24"), "gia_luc_nong", e, "dinh_sau_nong", peak,
                "cach_dinh", price / peak - 1, "so_voi_luc_nong", price / e - 1, "gay_cau_truc", gc[0], "nhom", lk[0], "so_mau", cell.get("n"),
                "lich_su", map("giam_72h", cell.get("giam_r72"), "trungvi_72h", cell.get("trungvi_r72"), "giam_7d", cell.get("giam_r168"),
                        "trungvi_7d", cell.get("trungvi_r168"), "tang_them_20", PhanTich.probGe(mt == null ? new ArrayList<>() : mt, 0.20),
                        "tang_them_50", PhanTich.probGe(mt == null ? new ArrayList<>() : mt, 0.50)),
                "canh_bao", cb);
    }

    public Map<String, Object> chiTiet(String s) {
        Map<String, Object> o = out == null ? new HashMap<>() : out;
        List<K> kk = k.get(s);
        Map<String, Object> info = null;
        for (String lst : new String[]{"sap_nong", "dang_nong", "da_nong", "giam_sau"}) {
            List<Object> L = ll(o, lst);
            if (L != null) for (Object x : L)   // coin vừa nóng vừa từng giảm sâu: giảm sâu chỉ ưu tiên khi còn trong cửa sổ long hồi
                if (s.equals(s(m(x), "sym")) && (!lst.equals("giam_sau") || info == null || Json.b(m(x), "trong_cua_so"))) info = with(m(x), "danh_sach", lst);
        }
        if (kk == null || kk.size() < 30) return map("sym", s, "info", info, "ke_hoach", null);
        double price = price(s), at = PhanTich.atrLast(kk, 14);
        double hi24 = -1e300, lo24 = 1e300;
        for (int j = kk.size() - 24; j < kk.size(); j++) { hi24 = Math.max(hi24, kk.get(j).h); lo24 = Math.min(lo24, kk.get(j).l); }
        boolean nong = info != null && ("dang_nong".equals(s(info, "danh_sach")) || "da_nong".equals(s(info, "danh_sach")));
        Map<String, Object> plans = new LinkedHashMap<>();
        Object[][] sides = {{"LONG", price - 2 * at}, {"SHORT", (nong ? Math.max(hi24, price) : price) + 2 * at}};
        for (Object[] sd : sides) {
            String side = (String) sd[0];
            double sl = (Double) sd[1], risk = Math.abs(price - sl);
            if (risk <= 0 || sl <= 0) continue;
            int dd = side.equals("LONG") ? 1 : -1;
            double pct = risk / price;
            Double[] tp = new Double[3];
            double[] rs = {1.5, 2, 3};
            for (int j = 0; j < 3; j++) { double v = price + dd * rs[j] * risk; tp[j] = v > 0 ? v : null; }
            plans.put(side, map("vao", price, "sl", sl, "sl_pct", pct * 100, "tp1", tp[0], "tp2", tp[1], "tp3", tp[2], "qua_xa", pct > 0.25,
                    "gia_tri_lenh", von * rr / 100 / (pct + 0.003), "rui_ro_usdt", von * rr / 100,
                    "don_bay_toi_da", (double) Math.max(1, Math.min(20, (int) (1 / (2 * (pct + 0.003) + 0.01))))));
        }
        Map<String, Object> st = mm(mm(o, "tong_ket"), "chien_luoc");
        Map<String, Object> scd = mm(mm(st, "Short khi cạn đà (gãy cấu trúc 1h)"), "TP2.0");
        Object tm = scd == null ? null : mm(scd, "trong_mau") == null ? null : mm(scd, "trong_mau").get("tbR");
        Object nm = scd == null ? null : mm(scd, "ngoai_mau") == null ? null : mm(scd, "ngoai_mau").get("tbR");
        Map<String, Object> kiem = map(
                "LONG", map("ten", "Long coin trong top 'sắp nóng' (vào ngay hoặc chờ phá đỉnh 24h), cắt lỗ 2 ATR(1h)",
                        "trong_mau", "−0,06 đến −0,13R/lệnh", "ngoai_mau", "−0,04 đến −0,12R/lệnh"),
                "SHORT", map("ten", "Short khi cạn đà (gãy cấu trúc 1h) sau tăng nóng",
                        "trong_mau", pyStr(tm) + "R/lệnh", "ngoai_mau", pyStr(nm) + "R/lệnh"));
        Map<String, Object> t = tick.get(s);
        double qv = d0(t, "quoteVolume");
        Map<String, Object> lmbr = lucMuaBan(s, qv != 0 ? qv : null, info != null && "dang_nong".equals(s(info, "danh_sach")));
        double[] cl = new double[kk.size()];
        for (int j = 0; j < cl.length; j++) cl[j] = kk.get(j).c;
        double[] e20 = PhanTich.ema(cl, 20);
        Map<String, Object> th = tongHopCoin(s, lmbr);
        return map("tong_hop", th, "sym", s, "info", info, "gia", price, "atr1h", at, "ema20_1h", e20[e20.length - 1], "luc_mua_ban", lmbr, "dinh24", hi24, "day24", lo24,
                "funding", funding(s), "ke_hoach", plans, "kiem_chung", kiem, "von", von, "rui_ro_pct", rr);
    }

    static String pyStr(Object o) {
        if (o == null) return "–";
        Double x = d(o);
        if (x != null) return x == Math.rint(x) && !(o instanceof Double && String.valueOf(o).contains(".")) ? String.valueOf(x) : String.valueOf(x);
        return o.toString();
    }

    static final Set<String> TF = new HashSet<>(Arrays.asList("1m", "5m", "15m", "1h", "4h", "1d", "1w"));

    public List<Object> nen(String s, String tf, int limit) {
        tf = TF.contains(tf) ? tf : "1h";
        limit = Math.max(2, Math.min(1000, limit));
        String key = s + "|" + tf + "|" + limit;
        Object[] hit;
        synchronized (kc) { hit = kc.get(key); }
        if (hit != null && System.currentTimeMillis() - (Long) hit[0] < 10_000) return l(hit[1]);
        List<Object> data = new ArrayList<>();
        for (Object o : cli.klines(s, tf, limit)) {
            List<Object> x = l(o);
            data.add(new double[]{d(x.get(0)), d(x.get(1)), d(x.get(2)), d(x.get(3)), d(x.get(4)), d(x.get(7))});
        }
        synchronized (kc) {
            if (kc.size() > 200) kc.clear();
            kc.put(key, new Object[]{System.currentTimeMillis(), data});
        }
        return data;
    }

    // ------------------------------------------------------------------ bộ đệm nến trên máy (mở lại không phải tải lại ~50 MB)
    Long savedHour = null;

    public void luuBoDem(File f) {
        Long h = loadedHour;
        if (h == null || h.equals(savedHour)) return;
        File tmp = new File(f.getPath() + ".tmp");
        try (DataOutputStream o = new DataOutputStream(new BufferedOutputStream(new FileOutputStream(tmp), 1 << 16))) {
            o.writeInt(0x434E4B31);
            Map<String, List<K>> snap = new HashMap<>(k);
            o.writeInt(snap.size());
            for (Map.Entry<String, List<K>> e : snap.entrySet()) {
                o.writeUTF(e.getKey());
                List<K> v = e.getValue();
                o.writeInt(v.size());
                for (K x : v) { o.writeLong(x.t); o.writeDouble(x.o); o.writeDouble(x.h); o.writeDouble(x.l); o.writeDouble(x.c); o.writeDouble(x.qv); o.writeDouble(x.tb); }
            }
        } catch (IOException e) { tmp.delete(); return; }
        if (tmp.renameTo(f)) savedHour = h; else tmp.delete();
    }

    public void napBoDem(File f) {
        if (!f.exists() || System.currentTimeMillis() - f.lastModified() > 600 * H) return;
        try (DataInputStream in = new DataInputStream(new BufferedInputStream(new FileInputStream(f), 1 << 16))) {
            if (in.readInt() != 0x434E4B31) return;
            int n = in.readInt();
            for (int i = 0; i < n; i++) {
                String s = in.readUTF();
                int m = in.readInt();
                List<K> v = new ArrayList<>(m + 8);
                for (int j = 0; j < m; j++) v.add(new K(in.readLong(), in.readDouble(), in.readDouble(), in.readDouble(), in.readDouble(), in.readDouble(), in.readDouble()));
                k.put(s, v);
            }
        } catch (IOException | RuntimeException e) { k.clear(); }
    }
}
