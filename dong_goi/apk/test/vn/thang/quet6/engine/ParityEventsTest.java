package vn.thang.quet6.engine;

import java.io.File;
import java.nio.file.Files;
import java.util.List;

/** In lịch FOMC (đọc từ trang Fed đã lưu) + NFP ước tính để so với vang/analysis.py. */
public final class ParityEventsTest {
    public static void main(String[] a) throws Exception {
        String html = new String(Files.readAllBytes(new File(a[0]).toPath()), "UTF-8");
        for (Expert.Event e : Expert.parseFomc(html)) System.out.println(e.t + "|" + e.name);
        for (Expert.Event e : Expert.nfpEstimates(Long.parseLong(a[1]), 3)) System.out.println(e.t + "|" + e.name);
    }
}
