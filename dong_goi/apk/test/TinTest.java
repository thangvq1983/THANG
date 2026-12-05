import java.nio.file.*;
import java.util.*;
import vn.thang.coinnong.engine.*;

public class TinTest {
    public static void main(String[] a) throws Exception {
        Map<String, Object> P = Json.m(Json.parse(new String(Files.readAllBytes(Paths.get(a[0], "_tin.json")), "UTF-8")));
        long now = Json.d(P, "now").longValue();
        Map<String, Object> raw = Json.m(P.get("raw"));
        TinTuc T = new TinTuc(u -> raw.get(u.replaceAll(".*catalogId=(\\d+).*", "$1")));
        T.lay(now);
        java.lang.reflect.Field f = TinTuc.class.getDeclaredField("bai");
        f.setAccessible(true);
        @SuppressWarnings("unchecked") Map<String, Map<String, Object>> bai = (Map<String, Map<String, Object>>) f.get(T);
        for (Object o : Json.l(P.get("fake"))) {
            List<Object> x = Json.l(o);
            bai.put((String) x.get(0), Json.map("t", x.get(1), "title", x.get(2), "muc", x.get(3), "code", x.get(0)));
        }
        Set<String> perps = new HashSet<>(Arrays.asList("ACTUSDT", "BTWUSDT", "MOVEUSDT", "UAIUSDT", "GASUSDT", "OUSDT", "CKBUSDT", "1000PEPEUSDT", "1000BONKUSDT", "BTCUSDT"));
        Map<String, Double> gia = new HashMap<>();
        for (String s : perps) gia.put(s, 1.2345);
        List<Object> ev = T.suKien(perps, gia, 1000, 1, now);
        String pj = Json.dump(Json.map("ev", P.get("ev"), "tom_tat", P.get("tom_tat"))), jj = Json.dump(Json.map("ev", ev, "tom_tat", T.tomTat()));
        System.out.println(pj.equals(jj) ? "TIN GIỐNG HỆT (" + ev.size() + " sự kiện)" : "KHÁC\n" + pj + "\n" + jj);
        // nhãn kết luận theo tin
        for (Object e : ev) {
            Map<String, Object> r = Json.m(e);
            System.out.println(r.get("sym") + " " + r.get("trang_thai") + " -> " + KetLuan.nhanNgan(Json.map("danh_sach", "dang_nong"), Json.list(e)).get("nhan"));
        }
    }
}
