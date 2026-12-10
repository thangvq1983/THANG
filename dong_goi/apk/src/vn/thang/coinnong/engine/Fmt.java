package vn.thang.coinnong.engine;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/** Định dạng số giống f-string của Python. */
public final class Fmt {
    private Fmt() {}
    private static final java.util.regex.Pattern SO = java.util.regex.Pattern.compile("%([+,]*)\\.(\\d+)f");

    /** Như String.format(Locale.US) nhưng %.Nf / %+.Nf / %,.Nf làm tròn GIỐNG PYTHON (theo giá trị nhị phân thật). */
    public static String f(String fmt, Object... a) {
        java.util.regex.Matcher mt = SO.matcher(fmt);
        if (!mt.find()) return String.format(Locale.US, fmt, a);
        // thay từng %…f bằng chuỗi đã làm tròn kiểu Python; các mã khác (%d, %s, %%) để String.format xử lý
        StringBuilder out = new StringBuilder();
        List<Object> rest = new ArrayList<>();
        int ai = 0, i = 0;
        java.util.regex.Matcher all = java.util.regex.Pattern.compile("%(%|[+,]*\\.\\d+f|[-+,0-9.]*[a-zA-Z])").matcher(fmt);
        while (all.find()) {
            out.append(fmt, i, all.start());
            String tok = all.group();
            java.util.regex.Matcher sm = SO.matcher(tok);
            if (tok.equals("%%")) out.append("%%");
            else if (sm.matches() && a[ai] instanceof Number) {
                double x = ((Number) a[ai++]).doubleValue();
                String r = fix(x, Integer.parseInt(sm.group(2)));
                if (sm.group(1).contains(",") && !Double.isNaN(x) && !Double.isInfinite(x)) r = phay(r);
                if (sm.group(1).contains("+") && !r.startsWith("-")) r = "+" + r;
                out.append(r.replace("%", "%%"));
            } else { out.append(tok); rest.add(a[ai++]); }
            i = all.end();
        }
        out.append(fmt.substring(i));
        return String.format(Locale.US, out.toString(), rest.toArray());
    }

    private static String phay(String r) {
        boolean am = r.startsWith("-");
        String t = am ? r.substring(1) : r;
        int dot = t.indexOf('.');
        String nguyen = dot < 0 ? t : t.substring(0, dot), le = dot < 0 ? "" : t.substring(dot);
        StringBuilder b = new StringBuilder();
        for (int k = 0; k < nguyen.length(); k++) { if (k > 0 && (nguyen.length() - k) % 3 == 0) b.append(','); b.append(nguyen.charAt(k)); }
        return (am ? "-" : "") + b + le;
    }

    /** {x:.Nf} làm tròn đúng như Python (theo giá trị nhị phân thật, không theo chuỗi thập phân); nan/inf như Python. */
    public static String fix(double x, int d) {
        if (Double.isNaN(x)) return "nan";
        if (Double.isInfinite(x)) return x > 0 ? "inf" : "-inf";
        String r = new BigDecimal(x).setScale(d, java.math.RoundingMode.HALF_EVEN).toPlainString();
        if (x < 0 || (x == 0 && 1 / x < 0)) { if (!r.startsWith("-")) r = "-" + r; }   // Python giữ dấu: -0.001 → "-0.00"
        return r;
    }
    /** {x:+.Nf}% của (x*100), None -> "–" */
    public static String pct(Double x, int d) { return x == null ? "–" : f("%+." + d + "f%%", x * 100); }
    /** {x:,.0f} */
    public static String comma0(double x) { return f("%,.0f", x); }
    /** {x:.6g} (bỏ số 0 thừa như Python). */
    /** Giờ Việt Nam (UTC+7) bất kể múi giờ của máy. */
    public static String gioVN(String mau, long ms) {
        java.text.SimpleDateFormat f = new java.text.SimpleDateFormat(mau, java.util.Locale.US);
        f.setTimeZone(java.util.TimeZone.getTimeZone("GMT+07:00"));
        return f.format(new java.util.Date(ms));
    }

    public static String g6(double x) { return g(x, 6); }

    /** {x:.8g} */
    public static String g8(double x) { return g(x, 8); }

    static String g(double x, int p) {
        if (x == 0) return "0";
        if (Double.isNaN(x) || Double.isInfinite(x)) return String.valueOf(x);
        BigDecimal b = new BigDecimal(x).round(new java.math.MathContext(p));
        int exp = b.precision() - b.scale() - 1;
        if (exp < -4 || exp >= p) {
            String m = new BigDecimal(b.unscaledValue(), b.precision() - 1).stripTrailingZeros().toPlainString();
            return m + (exp < 0 ? "e-" : "e+") + (Math.abs(exp) < 10 ? "0" : "") + Math.abs(exp);
        }
        String r = b.stripTrailingZeros().toPlainString();
        return r;
    }
}
