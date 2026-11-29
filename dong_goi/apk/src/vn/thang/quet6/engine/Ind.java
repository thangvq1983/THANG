package vn.thang.quet6.engine;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.TreeSet;

/** Chỉ báo kỹ thuật – chép đúng logic quet6/indicators.py. NaN = "chưa đủ dữ liệu" (None bên Python). */
public final class Ind {
    private Ind() {
    }

    public static final class Candle {
        public final long t, closeT;
        public final double o, h, l, c, v;

        public Candle(long t, double o, double h, double l, double c, double v, long closeT) {
            this.t = t;
            this.o = o;
            this.h = h;
            this.l = l;
            this.c = c;
            this.v = v;
            this.closeT = closeT;
        }
    }

    /** Điểm swing: (vị trí, giá). */
    public static final class Pt {
        public final int i;
        public final double p;

        Pt(int i, double p) {
            this.i = i;
            this.p = p;
        }
    }

    public static double[] nanArr(int n) {
        double[] a = new double[n];
        for (int k = 0; k < n; k++) a[k] = Double.NaN;
        return a;
    }

    public static double last(double[] a) {
        return a.length == 0 ? Double.NaN : a[a.length - 1];
    }

    public static double[] closes(List<Candle> cs) {
        double[] a = new double[cs.size()];
        for (int k = 0; k < a.length; k++) a[k] = cs.get(k).c;
        return a;
    }

    /** EMA mồi bằng SMA n giá trị đầu (bỏ qua các ô NaN ở đầu chuỗi). */
    public static double[] ema(double[] vals, int n) {
        double[] out = nanArr(vals.length);
        int st = 0;
        while (st < vals.length && Double.isNaN(vals[st])) st++;
        if (vals.length - st < n) return out;
        double k = 2.0 / (n + 1);
        double e = 0;
        for (int j = st; j < st + n; j++) e += vals[j];
        e /= n;
        out[st + n - 1] = e;
        for (int j = st + n; j < vals.length; j++) {
            e = vals[j] * k + e * (1 - k);
            out[j] = e;
        }
        return out;
    }

    private static double rsiVal(double a, double b) {
        if (b == 0) return a > 0 ? 100.0 : 50.0;
        return 100 - 100 / (1 + a / b);
    }

    /** RSI kiểu Wilder. */
    public static double[] rsi(double[] c, int n) {
        double[] out = nanArr(c.length);
        if (c.length <= n) return out;
        double g = 0, l = 0;
        for (int j = 1; j <= n; j++) {
            double d = c[j] - c[j - 1];
            g += Math.max(d, 0);
            l += Math.max(-d, 0);
        }
        double ag = g / n, al = l / n;
        out[n] = rsiVal(ag, al);
        for (int j = n + 1; j < c.length; j++) {
            double d = c[j] - c[j - 1];
            ag = (ag * (n - 1) + Math.max(d, 0)) / n;
            al = (al * (n - 1) + Math.max(-d, 0)) / n;
            out[j] = rsiVal(ag, al);
        }
        return out;
    }

    /** MACD: trả về {macd, signal, histogram}. */
    public static double[][] macd(double[] c, int fast, int slow, int signal) {
        double[] ef = ema(c, fast), es = ema(c, slow);
        double[] m = nanArr(c.length);
        for (int j = 0; j < c.length; j++) {
            if (!Double.isNaN(ef[j]) && !Double.isNaN(es[j])) m[j] = ef[j] - es[j];
        }
        double[] sig = ema(m, signal);
        double[] h = nanArr(c.length);
        for (int j = 0; j < c.length; j++) {
            if (!Double.isNaN(m[j]) && !Double.isNaN(sig[j])) h[j] = m[j] - sig[j];
        }
        return new double[][]{m, sig, h};
    }

    /** ATR kiểu Wilder. */
    public static double[] atr(List<Candle> cs, int n) {
        double[] out = nanArr(cs.size());
        if (cs.size() <= n) return out;
        double[] tr = new double[cs.size()];
        tr[0] = cs.get(0).h - cs.get(0).l;
        for (int j = 1; j < cs.size(); j++) {
            Candle k = cs.get(j);
            double pc = cs.get(j - 1).c;
            tr[j] = Math.max(k.h - k.l, Math.max(Math.abs(k.h - pc), Math.abs(k.l - pc)));
        }
        double a = 0;
        for (int j = 1; j <= n; j++) a += tr[j];
        a /= n;
        out[n] = a;
        for (int j = n + 1; j < cs.size(); j++) {
            a = (a * (n - 1) + tr[j]) / n;
            out[j] = a;
        }
        return out;
    }

    /** Đỉnh/đáy swing: cao/thấp nhất trong k nến mỗi bên (đỉnh phải cao hơn hẳn k nến trước). */
    public static List<Pt>[] pivots(List<Candle> cs, int k) {
        List<Pt> hs = new ArrayList<Pt>(), ls = new ArrayList<Pt>();
        for (int i = k; i < cs.size() - k; i++) {
            double h = cs.get(i).h, l = cs.get(i).l;
            boolean isH = true, isL = true;
            for (int j = i - k; j <= i + k; j++) {
                if (cs.get(j).h > h) isH = false;
                if (cs.get(j).l < l) isL = false;
            }
            for (int j = i - k; j < i; j++) {
                if (!(cs.get(j).h < h)) isH = false;
                if (!(cs.get(j).l > l)) isL = false;
            }
            if (isH) hs.add(new Pt(i, h));
            if (isL) ls.add(new Pt(i, l));
        }
        @SuppressWarnings("unchecked")
        List<Pt>[] r = new List[]{hs, ls};
        return r;
    }

    public static final class Structure {
        public String trend = "di_ngang";
        public boolean lh, hl, hh, ll, breakUp, breakDown;
        public double lastHigh = Double.NaN, lastLow = Double.NaN;
    }

    /** Cấu trúc đỉnh-đáy và phá cấu trúc trong `recent` nến đã đóng gần nhất. */
    public static Structure structure(List<Candle> cs, int k, int recent) {
        List<Pt>[] p = pivots(cs, k);
        List<Pt> hs = p[0], ls = p[1];
        Structure r = new Structure();
        if (!hs.isEmpty()) r.lastHigh = hs.get(hs.size() - 1).p;
        if (!ls.isEmpty()) r.lastLow = ls.get(ls.size() - 1).p;
        if (hs.size() >= 2) {
            r.lh = hs.get(hs.size() - 1).p < hs.get(hs.size() - 2).p;
            r.hh = hs.get(hs.size() - 1).p > hs.get(hs.size() - 2).p;
        }
        if (ls.size() >= 2) {
            r.hl = ls.get(ls.size() - 1).p > ls.get(ls.size() - 2).p;
            r.ll = ls.get(ls.size() - 1).p < ls.get(ls.size() - 2).p;
        }
        if (r.hh && r.hl) r.trend = "tang";
        else if (r.lh && r.ll) r.trend = "giam";
        int n = cs.size();
        for (int j = Math.max(n - recent, 1); j < n; j++) {
            double c = cs.get(j).c, prev = cs.get(j - 1).c;
            Pt lh = null, ll = null;
            for (Pt q : hs) if (q.i < j) lh = q;
            for (Pt q : ls) if (q.i < j) ll = q;
            if (ll != null && c < ll.p && ll.p <= prev) r.breakDown = true;
            if (lh != null && c > lh.p && lh.p >= prev) r.breakUp = true;
        }
        return r;
    }

    /** Phân kỳ RSI: [0] = giảm (bearish), [1] = tăng (bullish). */
    public static boolean[] divergence(List<Candle> cs, double[] rsis, int k, int lookback) {
        int start = Math.max(0, cs.size() - lookback);
        List<Pt>[] p = pivots(cs, k);
        List<Pt> hs = new ArrayList<Pt>(), ls = new ArrayList<Pt>();
        for (Pt q : p[0]) if (q.i >= start && !Double.isNaN(rsis[q.i])) hs.add(q);
        for (Pt q : p[1]) if (q.i >= start && !Double.isNaN(rsis[q.i])) ls.add(q);
        boolean bear = false, bull = false;
        if (hs.size() >= 2) {
            Pt a = hs.get(hs.size() - 2), b = hs.get(hs.size() - 1);
            bear = b.p > a.p && rsis[b.i] < rsis[a.i];
        }
        if (ls.size() >= 2) {
            Pt a = ls.get(ls.size() - 2), b = ls.get(ls.size() - 1);
            bull = b.p < a.p && rsis[b.i] > rsis[a.i];
        }
        return new boolean[]{bear, bull};
    }

    /** Hỗ trợ (dưới giá, gần nhất trước) và kháng cự (trên giá, gần nhất trước) từ swing nhiều khung. */
    public static List<Double>[] levels(List<List<Candle>> sets, double price, int k) {
        TreeSet<Double> sup = new TreeSet<Double>(), res = new TreeSet<Double>();
        for (List<Candle> cs : sets) {
            List<Pt>[] p = pivots(cs, k);
            for (int s = 0; s < 2; s++) {
                for (Pt q : p[s]) {
                    if (q.p < price) sup.add(q.p);
                    else if (q.p > price) res.add(q.p);
                }
            }
        }
        List<Double> sl = new ArrayList<Double>(sup);
        Collections.reverse(sl);
        @SuppressWarnings("unchecked")
        List<Double>[] r = new List[]{sl, new ArrayList<Double>(res)};
        return r;
    }

    public static double pct(double a, double b) {
        if (Double.isNaN(a) || Double.isNaN(b) || b == 0) return Double.NaN;
        return (a / b - 1) * 100;
    }

    public static double volRatio(List<Candle> cs, int n) {
        if (cs.size() < n + 1) return Double.NaN;
        double s = 0;
        for (int j = cs.size() - n - 1; j < cs.size() - 1; j++) s += cs.get(j).v;
        double avg = s / n;
        return avg != 0 ? cs.get(cs.size() - 1).v / avg : Double.NaN;
    }

    /** Tóm tắt một khung. */
    public static final class Frame {
        public double price, ema20, ema50, ema200, rsi, macdHist, atr, volX;
        public double[] rsiList;
        public int n;
    }

    public static Frame frame(List<Candle> cs, Config cfg) {
        Frame f = new Frame();
        double[] c = closes(cs);
        f.n = cs.size();
        f.price = last(c);
        f.ema20 = last(ema(c, 20));
        f.ema50 = last(ema(c, 50));
        f.ema200 = last(ema(c, 200));
        f.rsiList = rsi(c, cfg.rsiN);
        f.rsi = last(f.rsiList);
        f.macdHist = last(macd(c, cfg.macdFast, cfg.macdSlow, cfg.macdSignal)[2]);
        f.atr = last(atr(cs, cfg.atrN));
        f.volX = volRatio(cs, cfg.volAvg);
        return f;
    }
}
