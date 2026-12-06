import java.nio.file.*;
import java.util.*;
import vn.thang.coinnong.engine.*;

/** So khớp TinHieuShort (Java) với coin_nong/tin_hieu_short.py trên các ca ngẫu nhiên do test/rec_tin_hieu.py tạo. */
public class TinHieuTest {
    public static void main(String[] a) throws Exception {
        List<Object> cases = Json.l(Json.parse(new String(Files.readAllBytes(Paths.get(a[0])), "UTF-8")));
        List<Object> out = new ArrayList<>();
        for (Object o : cases) {
            Map<String, Object> c = Json.m(o);
            List<K> k = new ArrayList<>();
            for (Object x : Json.ll(c, "k")) {
                Map<String, Object> b = Json.m(x);
                k.add(new K(Json.d(b, "t").longValue(), Json.d(b, "o"), Json.d(b, "h"), Json.d(b, "l"), Json.d(b, "c"), Json.d(b, "qv"), 0));
            }
            Map<String, Object> r = TinHieuShort.danhGia(k, Json.d(c, "i0").intValue(), Json.d(c, "f"), Json.d(c, "g"));
            out.add(Json.map("th", r, "kh", TinHieuShort.keHoach(r, Json.d(c, "gia"), 1000, 0.5)));
        }
        Files.write(Paths.get(a[1]), Json.dump(out).getBytes("UTF-8"));
        System.out.println("ok " + out.size());
    }
}
