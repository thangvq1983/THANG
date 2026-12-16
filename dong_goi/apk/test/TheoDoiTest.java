import java.nio.file.*;
import java.util.*;
import vn.thang.coinnong.engine.*;

/** So khớp TheoDoi (Java) với coin_nong/theo_doi.py trên các ca do test/rec_theo_doi.py tạo. */
public class TheoDoiTest {
    public static void main(String[] a) throws Exception {
        List<Object> cases = Json.l(Json.parse(new String(Files.readAllBytes(Paths.get(a[0])), "UTF-8")));
        List<Object> out = new ArrayList<>();
        for (Object o : cases) {
            Map<String, Object> c = Json.m(o);
            List<Object> nk = new ArrayList<>();
            for (Object x : Json.l(c.get("nk"))) nk.add(new LinkedHashMap<>(Json.m(x)));
            long t0 = Json.d(c, "t0").longValue(), now = Json.d(c, "now").longValue();
            int moi = TheoDoi.ghi(nk, Json.l(c.get("rows")), t0);
            List<Object> ch = new ArrayList<>();
            for (Object x : nk) if (Json.m(x).get("kq") == null) ch.add(TheoDoi.cham(Json.m(x), Json.l(c.get("k")), now));
            List<Object> can = new ArrayList<Object>(TheoDoi.canCham(nk, now, 6));
            List<Object> all = new ArrayList<>(nk);
            for (Object x : ch) if (x != null) all.add(x);
            out.add(Json.map("moi", moi, "nk", nk, "cham", ch, "can", can, "tk", TheoDoi.thongKe(all)));
        }
        Files.write(Paths.get(a[1]), Json.dump(out).getBytes("UTF-8"));
        System.out.println("ok " + out.size());
    }
}
