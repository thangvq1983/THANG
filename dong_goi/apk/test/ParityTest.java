import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import vn.thang.coinnong.engine.*;

/** Chạy lõi Java trên đúng dữ liệu Binance mà bản Python đã ghi lại (test/rec.py), xuất kết quả để so sánh. */
public class ParityTest {
    static String sha1(String s) throws Exception {
        StringBuilder b = new StringBuilder();
        for (byte x : MessageDigest.getInstance("SHA-1").digest(s.getBytes("UTF-8"))) b.append(String.format("%02x", x));
        return b.toString();
    }
    public static void main(String[] a) throws Exception {
        String dir = a[0];
        Map<String, Object> py = Json.m(Json.parse(new String(Files.readAllBytes(Paths.get(dir, "_python.json")), "UTF-8")));
        long now = Json.d(py, "now").longValue();
        Binance cli = new Binance();
        cli.nguon = (path, params) -> {
            StringBuilder q = new StringBuilder();
            if (params != null) for (Map.Entry<String, Object> e : params.entrySet()) {
                if (q.length() > 0) q.append('&');
                q.append(e.getKey()).append('=').append(e.getValue());
            }
            String k = path + (q.length() > 0 ? "?" + q : "");
            try { return new String(Files.readAllBytes(Paths.get(dir, sha1(k) + ".json")), "UTF-8"); } catch (Exception e) { throw new IOException(k, e); }
        };
        SanKhac.nguon = (url, post) -> {
            String k = "SK|" + url + "|" + (post == null ? "" : post);
            String t;
            try { t = new String(Files.readAllBytes(Paths.get(dir, sha1(k) + ".json")), "UTF-8"); } catch (Exception e) { throw new IOException(k, e); }
            if (t.startsWith("{\"__loi__\"")) throw new IOException("HTTPError");
            return t;
        };
        ThiTruong tt = new ThiTruong(cli, 1000, 1);
        Map<String, Object> out = tt.update(now);
        Map<String, Object> res = new LinkedHashMap<>();
        Map<String, Object> o = new LinkedHashMap<>();
        for (String k : new String[]{"sap_nong", "dang_nong", "da_nong", "giam_sau", "btc24", "so_coin", "tat_ca", "tong_quan", "sap_niem_yet"}) o.put(k, out.get(k));
        res.put("out", o);
        Map<String, Object> ct = new LinkedHashMap<>();
        for (String s : Json.m(py.get("chi_tiet")).keySet()) {
            Map<String, Object> c = tt.chiTiet(s);
            c.put("ket_luan", KetLuan.ketLuan(Json.m(c.get("info")), Json.m(c.get("luc_mua_ban")), new ArrayList<>(), Json.d(c, "ema20_1h"), Json.d(c, "gia")));
            Map<String, Object> thp = Json.m(c.get("tong_hop"));
            c.put("quyet_dinh", TongHop.quyetDinh(Json.m(c.get("ket_luan")), thp == null ? null : Json.m(thp.get("phieu"))));
            ct.put(s, c);
        }
        res.put("chi_tiet", ct);
        Files.write(Paths.get(dir, "_java.json"), Json.dump(res).getBytes("UTF-8"));
        System.out.println("ok");
    }
}
