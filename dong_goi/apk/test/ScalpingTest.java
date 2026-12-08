import java.nio.file.*;
import java.util.*;
import vn.thang.coinnong.engine.*;

/** So khớp Scalping (Java) với coin_nong/scalping.py trên các ca do test/rec_scalping.py tạo. */
public class ScalpingTest {
    public static void main(String[] a) throws Exception {
        List<Object> cases = Json.l(Json.parse(new String(Files.readAllBytes(Paths.get(a[0])), "UTF-8")));
        List<Object> out = new ArrayList<>();
        for (Object o : cases) { Map<String, Object> c = Json.m(o); out.add(Scalping.tinh(Json.mm(c, "raw"), Json.mm(c, "cfg"))); }
        Files.write(Paths.get(a[1]), Json.dump(out).getBytes("UTF-8"));
        System.out.println("ok " + out.size());
    }
}
