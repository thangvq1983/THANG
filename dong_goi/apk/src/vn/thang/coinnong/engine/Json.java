package vn.thang.coinnong.engine;

import java.util.*;

/** JSON tối giản: object -> LinkedHashMap, array -> ArrayList, số -> Double, chuỗi, Boolean, null. */
public final class Json {
    private final String s;
    private int i;

    private Json(String s) { this.s = s; }

    public static Object parse(String s) {
        Json p = new Json(s);
        p.ws();
        Object v = p.val();
        p.ws();
        if (p.i != s.length()) throw new IllegalArgumentException("JSON thừa ký tự tại " + p.i);
        return v;
    }

    private void ws() { while (i < s.length() && s.charAt(i) <= ' ') i++; }

    private Object val() {
        if (i >= s.length()) throw new IllegalArgumentException("JSON cụt");
        char c = s.charAt(i);
        if (c == '{') {
            i++;
            Map<String, Object> m = new LinkedHashMap<>();
            ws();
            if (s.charAt(i) == '}') { i++; return m; }
            while (true) {
                ws();
                String k = str();
                ws();
                if (s.charAt(i++) != ':') throw new IllegalArgumentException("Thiếu ':'");
                ws();
                m.put(k, val());
                ws();
                char d = s.charAt(i++);
                if (d == '}') return m;
                if (d != ',') throw new IllegalArgumentException("Thiếu ','");
            }
        }
        if (c == '[') {
            i++;
            List<Object> a = new ArrayList<>();
            ws();
            if (s.charAt(i) == ']') { i++; return a; }
            while (true) {
                ws();
                a.add(val());
                ws();
                char d = s.charAt(i++);
                if (d == ']') return a;
                if (d != ',') throw new IllegalArgumentException("Thiếu ','");
            }
        }
        if (c == '"') return str();
        if (s.startsWith("true", i)) { i += 4; return Boolean.TRUE; }
        if (s.startsWith("false", i)) { i += 5; return Boolean.FALSE; }
        if (s.startsWith("null", i)) { i += 4; return null; }
        if (s.startsWith("NaN", i)) { i += 3; return null; }
        int st = i;
        while (i < s.length() && "+-0123456789.eE".indexOf(s.charAt(i)) >= 0) i++;
        if (st == i) throw new IllegalArgumentException("Ký tự lạ tại " + i);
        return Double.parseDouble(s.substring(st, i));
    }

    private String str() {
        if (s.charAt(i) != '"') throw new IllegalArgumentException("Cần chuỗi tại " + i);
        i++;
        StringBuilder b = null;
        int st = i;
        while (true) {
            char c = s.charAt(i);
            if (c == '"') {
                String r = b == null ? s.substring(st, i) : b.append(s, st, i).toString();
                i++;
                return r;
            }
            if (c == '\\') {
                if (b == null) b = new StringBuilder();
                b.append(s, st, i);
                char e = s.charAt(i + 1);
                i += 2;
                switch (e) {
                    case 'n': b.append('\n'); break;
                    case 't': b.append('\t'); break;
                    case 'r': b.append('\r'); break;
                    case 'b': b.append('\b'); break;
                    case 'f': b.append('\f'); break;
                    case 'u': b.append((char) Integer.parseInt(s.substring(i, i + 4), 16)); i += 4; break;
                    default: b.append(e);
                }
                st = i;
            } else i++;
        }
    }

    // ------------------------------------------------------------ ghi
    public static String dump(Object o) {
        StringBuilder b = new StringBuilder(4096);
        write(b, o);
        return b.toString();
    }

    @SuppressWarnings("unchecked")
    static void write(StringBuilder b, Object o) {
        if (o == null) b.append("null");
        else if (o instanceof String) q(b, (String) o);
        else if (o instanceof Boolean) b.append(o.toString());
        else if (o instanceof Double || o instanceof Float) {
            double d = ((Number) o).doubleValue();
            if (Double.isNaN(d) || Double.isInfinite(d)) b.append("null");
            else if (d == Math.rint(d) && Math.abs(d) < 1e15) b.append((long) d);
            else b.append(d);
        } else if (o instanceof Number) b.append(o.toString());
        else if (o instanceof Map) {
            b.append('{');
            boolean f = true;
            for (Map.Entry<String, Object> e : ((Map<String, Object>) o).entrySet()) {
                if (!f) b.append(',');
                f = false;
                q(b, e.getKey());
                b.append(':');
                write(b, e.getValue());
            }
            b.append('}');
        } else if (o instanceof Collection) {
            b.append('[');
            boolean f = true;
            for (Object x : (Collection<Object>) o) {
                if (!f) b.append(',');
                f = false;
                write(b, x);
            }
            b.append(']');
        } else if (o instanceof double[]) {
            b.append('[');
            double[] a = (double[]) o;
            for (int j = 0; j < a.length; j++) { if (j > 0) b.append(','); write(b, a[j]); }
            b.append(']');
        } else if (o instanceof Object[]) {
            write(b, Arrays.asList((Object[]) o));
        } else q(b, o.toString());
    }

    static void q(StringBuilder b, String s) {
        b.append('"');
        for (int j = 0; j < s.length(); j++) {
            char c = s.charAt(j);
            switch (c) {
                case '"': b.append("\\\""); break;
                case '\\': b.append("\\\\"); break;
                case '\n': b.append("\\n"); break;
                case '\r': b.append("\\r"); break;
                case '\t': b.append("\\t"); break;
                default:
                    if (c < 0x20 || c == 0x2028 || c == 0x2029) b.append(String.format("\\u%04x", (int) c));
                    else b.append(c);
            }
        }
        b.append('"');
    }

    // ------------------------------------------------------------ tiện ích kiểu Python dict
    @SuppressWarnings("unchecked")
    public static Map<String, Object> m(Object o) { return o instanceof Map ? (Map<String, Object>) o : null; }
    @SuppressWarnings("unchecked")
    public static List<Object> l(Object o) { return o instanceof List ? (List<Object>) o : null; }
    public static Map<String, Object> mm(Map<String, Object> o, String k) { return o == null ? null : m(o.get(k)); }
    public static List<Object> ll(Map<String, Object> o, String k) { return o == null ? null : l(o.get(k)); }

    /** Số (hoặc chuỗi số kiểu Binance) -> Double, sai -> null. */
    public static Double d(Object o) {
        if (o instanceof Number) return ((Number) o).doubleValue();
        if (o instanceof String) { try { return Double.parseDouble((String) o); } catch (NumberFormatException e) { return null; } }
        return null;
    }
    public static Double d(Map<String, Object> o, String k) { return o == null ? null : d(o.get(k)); }
    public static double d0(Map<String, Object> o, String k) { Double x = d(o, k); return x == null ? 0.0 : x; }
    public static String s(Map<String, Object> o, String k) { Object x = o == null ? null : o.get(k); return x == null ? null : x.toString(); }
    public static boolean b(Map<String, Object> o, String k) {
        Object x = o == null ? null : o.get(k);
        if (x == null) return false;
        if (x instanceof Boolean) return (Boolean) x;
        if (x instanceof Number) return ((Number) x).doubleValue() != 0;
        if (x instanceof String) return !((String) x).isEmpty();
        if (x instanceof Collection) return !((Collection<?>) x).isEmpty();
        if (x instanceof Map) return !((Map<?, ?>) x).isEmpty();
        return true;
    }

    /** Tạo map từ cặp khoá/giá trị: map("a", 1, "b", 2). */
    public static Map<String, Object> map(Object... kv) {
        Map<String, Object> r = new LinkedHashMap<>();
        for (int j = 0; j + 1 < kv.length; j += 2) r.put((String) kv[j], kv[j + 1]);
        return r;
    }
    /** dict(a, **kv) của Python: bản sao nông + cập nhật. */
    public static Map<String, Object> with(Map<String, Object> a, Object... kv) {
        Map<String, Object> r = a == null ? new LinkedHashMap<>() : new LinkedHashMap<>(a);
        for (int j = 0; j + 1 < kv.length; j += 2) r.put((String) kv[j], kv[j + 1]);
        return r;
    }
    public static List<Object> list(Object... a) { return new ArrayList<>(Arrays.asList(a)); }
    public static String get(Map<String, String> m, String k, String def) { String v = m.get(k); return v == null ? def : v; }
    public static String join(String sep, List<String> a) {
        StringBuilder b = new StringBuilder();
        for (String x : a) { if (b.length() > 0) b.append(sep); b.append(x); }
        return b.toString();
    }
}
