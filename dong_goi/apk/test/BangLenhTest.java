import java.nio.file.*;
import java.util.*;
import vn.thang.coinnong.engine.*;

/** So khớp BangLenh (Java) với coin_nong/bang_lenh.py trên các ca do test/rec_bang_lenh.py tạo. */
public class BangLenhTest {
    public static void main(String[] a) throws Exception {
        List<Object> cases = Json.l(Json.parse(new String(Files.readAllBytes(Paths.get(a[0])), "UTF-8")));
        List<Object> out = new ArrayList<>();
        for (Object o : cases) {
            Map<String, Object> c = Json.m(o);
            Map<String, List<Object>> tin = new HashMap<>();
            for (Map.Entry<String, Object> e : Json.mm(c, "tin").entrySet()) tin.put(e.getKey(), Json.l(e.getValue()));
            Double now = Json.d(c, "now");
            out.add(BangLenh.tao(Json.mm(c, "d"), tin, Json.d(c, "von"), Json.d(c, "rr"), now == null ? null : now.longValue()));
        }
        Files.write(Paths.get(a[1]), Json.dump(out).getBytes("UTF-8"));
        System.out.println("ok " + out.size());
    }
}
