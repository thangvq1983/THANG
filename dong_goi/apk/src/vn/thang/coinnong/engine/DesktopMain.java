package vn.thang.coinnong.engine;

import java.io.File;
import java.util.List;

/** Chạy lõi trên máy tính (kiểm thử): java -Dcoinnong.assets=<assets> vn.thang.coinnong.engine.DesktopMain <thư mục dữ liệu> [port] */
public final class DesktopMain {
    public static void main(String[] a) throws Exception {
        File dir = new File(a.length > 0 ? a[0] : "du_lieu_java");
        Core core = new Core(dir, new Core.NenTang() {
            public String ten() { return System.getProperty("coinnong.nen_tang", "desktop"); }
            public void thongBao(String t, List<Object> d, String sym, boolean am) { System.out.println("THÔNG BÁO: " + t + " | " + d); }
            public boolean khoiDong() { return false; }
            public String datKhoiDong(boolean b) { return "Không hỗ trợ trên máy tính"; }
            public void thoat() { System.exit(0); }
            public String moCaiDatPin() { return "Không áp dụng"; }
            public void trangThai(String m) { System.out.println(m); }
            public void doiCheDo(boolean b) { System.out.println("chạy nền: " + b); }
        });
        int port = a.length > 1 ? Integer.parseInt(a[1]) : (int) Json.d0(core.CFG.c, "port");
        new MayChu(core, port).batDau();
        core.batDau();
        System.out.println("Coin Nóng (Java) tại http://127.0.0.1:" + port + "/");
        Thread.currentThread().join();
    }
}
