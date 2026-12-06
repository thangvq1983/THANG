package vn.thang.coinnong.engine;

import java.math.BigDecimal;
import java.util.Locale;

/** Định dạng số giống f-string của Python. */
public final class Fmt {
    private Fmt() {}
    public static String f(String fmt, Object... a) { return String.format(Locale.US, fmt, a); }
    /** {x:.Nf} làm tròn đúng như Python (theo giá trị nhị phân thật, không theo chuỗi thập phân). */
    public static String fix(double x, int d) { return new BigDecimal(x).setScale(d, java.math.RoundingMode.HALF_EVEN).toPlainString(); }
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

    public static String g6(double x) {
        if (x == 0) return "0";
        if (Double.isNaN(x) || Double.isInfinite(x)) return String.valueOf(x);
        BigDecimal b = new BigDecimal(x).round(new java.math.MathContext(6));
        int exp = b.precision() - b.scale() - 1;
        if (exp < -4 || exp >= 6) {
            String m = new BigDecimal(b.unscaledValue(), b.precision() - 1).stripTrailingZeros().toPlainString();
            return m + (exp < 0 ? "e-" : "e+") + (Math.abs(exp) < 10 ? "0" : "") + Math.abs(exp);
        }
        String r = b.stripTrailingZeros().toPlainString();
        return r;
    }
}
