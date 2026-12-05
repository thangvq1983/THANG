package vn.thang.coinnong.engine;

import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/du_bao.py (điểm "sắp biến động mạnh"). */
public final class DuBao {
    public static final int CAN = 721;

    public static Map<String, Object> loadModel() { return TaiNguyen.json("mo_hinh_sap_nong.json"); }

    public static boolean trongPhamVi(double tang24, Map<String, Object> M) {
        Map<String, Object> L = mm(M, "loc");
        double tu = L == null ? -0.10 : d0(L, "tang24_tu"), duoi = L == null ? 0.30 : d0(L, "tang24_duoi");
        return tu <= tang24 && tang24 < duoi;
    }

    static double clip(double x, double lo, double hi) { return x < lo ? lo : x > hi ? hi : x; }

    /** k: đúng CAN nến cuối. */
    public static double[] features(List<K> k, double btc24) {
        int n = k.size();
        if (n < CAN) return null;
        int i = n - 1;
        double c = k.get(i).c;
        double[] pre = new double[n + 1];
        for (int j = 0; j < n; j++) pre[j + 1] = pre[j] + k.get(j).qv;
        double v4 = pre[i + 1] - pre[i - 3], v24 = pre[i + 1] - pre[i - 23], v7 = pre[i + 1] - pre[i - 167];
        double v7_4 = pre[i - 4 + 1] - pre[i - 171];
        double tb4 = 0, tb24 = 0;
        for (int j = i - 3; j <= i; j++) tb4 += k.get(j).tb;
        for (int j = i - 23; j <= i; j++) tb24 += k.get(j).tb;
        double hi72 = -1e300, lo72 = 1e300, hi30 = -1e300, lo30 = 1e300;
        for (int j = i - 71; j <= i; j++) { hi72 = Math.max(hi72, k.get(j).h); lo72 = Math.min(lo72, k.get(j).l); }
        for (int j = i - 719; j <= i; j++) { hi30 = Math.max(hi30, k.get(j).h); lo30 = Math.min(lo30, k.get(j).l); }
        double a24 = 0, a168 = 0;
        for (int j = i - 167; j <= i; j++) {
            double pc = k.get(j - 1).c;
            K x = k.get(j);
            double tr = Math.max(x.h - x.l, Math.max(Math.abs(x.h - pc), Math.abs(x.l - pc)));
            a168 += tr;
            if (j >= i - 23) a24 += tr;
        }
        a24 /= 24; a168 /= 168;
        return new double[]{c / k.get(i - 24).c - 1, c / k.get(i - 4).c - 1, c / k.get(i - 168).c - 1,
                v4 / (v7_4 / 42 + 1e-9), v24 / (v7 / 7 + 1e-9), tb4 / (v4 + 1e-9), tb24 / (v24 + 1e-9),
                (hi72 - lo72) / c, c / hi30 - 1, c / lo30 - 1, a24 / (a168 + 1e-12), Math.log10(v24 + 1), btc24};
    }

    public static double score(double[] f, Map<String, Object> M) {
        double[] g = f.clone();
        for (int j : new int[]{3, 4, 10}) g[j] = Math.log(clip(g[j], 1e-3, 1e3));
        g[9] = Math.log1p(clip(g[9], -0.99, 50));
        g[7] = Math.log(clip(g[7], 1e-3, 10));
        for (int j : new int[]{0, 1, 2, 12}) g[j] = clip(g[j], -0.9, 3);
        List<Object> mu = ll(M, "mu"), sd = ll(M, "sd"), w = ll(M, "w");
        double[] z = new double[18];
        for (int j = 0; j < 13; j++) z[j] = (g[j] - d(mu.get(j))) / d(sd.get(j));
        int[] sq = {0, 1, 2, 7, 10};
        for (int j = 0; j < 5; j++) z[13 + j] = z[sq[j]] * z[sq[j]];
        double s = d(w.get(0));
        for (int j = 0; j < 18 && j + 1 < w.size(); j++) s += d(w.get(j + 1)) * z[j];
        return s;
    }

    public static Map<String, Object> calib(double sc, Map<String, Object> M) {
        List<Object> bins = ll(M, "bins");
        int idx = 0;
        for (int j = 0; j < bins.size(); j++) if (d0(m(bins.get(j)), "tu") <= sc) idx = j;   // bisect_right - 1
        Map<String, Object> b = m(bins.get(idx)), o = mm(b, "ngoai_mau"), tm = mm(b, "trong_mau"), goc = mm(mm(M, "goc"), "ngoai_mau");
        return map("phan_vi", b.get("phan_vi"), "tang30", o.get("tang30"), "giam20", o.get("giam20"), "tang10", o.get("tang10"),
                "giam10", o.get("giam10"), "r24_tv", o.get("r24_tv"), "r24_tb", o.get("r24_tb"), "n", o.get("n"),
                "trong_mau_tang30", tm.get("tang30"), "trong_mau_giam20", tm.get("giam20"),
                "goc_tang30", goc.get("ty_le_goc_tang30"), "goc_giam20", goc.get("ty_le_goc_giam20"));
    }
}
