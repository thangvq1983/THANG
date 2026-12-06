package vn.thang.coinnong.engine;

import java.util.*;
import static vn.thang.coinnong.engine.Json.*;

/** Bản Java của coin_nong/bat_dau.py: BÁO SỚM coin bắt đầu chạy mạnh (±10%/4h) – để theo dõi, không phải lệnh. */
public final class BatDau {
    static final long H = 3_600_000L;
    static final double NGUONG = 0.10, NGUONG_CHUOI = 0.05, VOL_MIN = 20e6;
    static final int GIO_HIEN = 3;
    private static Map<String, Object> KC;

    public static synchronized Map<String, Object> loadKiemChung() {
        if (KC == null) {
            try { KC = TaiNguyen.json("bat_dau_kiem_chung.json"); } catch (Exception e) { KC = new LinkedHashMap<>(); }
        }
        return KC;
    }

    public static Map<String, Object> suKien(List<K> k, Double gia) {
        int n = k.size();
        Integer lastU = null, lastD = null;
        int bi = -1, bd = 0;
        double br4 = 0, br24 = 0, bv = 0;
        for (int i = 24; i < n; i++) {
            if (k.get(i).t - k.get(i - 24).t != 24 * H || k.get(i - 4).c == 0 || k.get(i - 24).c == 0) continue;
            double r4 = k.get(i).c / k.get(i - 4).c - 1;
            int d = r4 >= NGUONG_CHUOI ? 1 : r4 <= -NGUONG_CHUOI ? -1 : 0;
            if (d == 0) continue;
            double r24 = k.get(i).c / k.get(i - 24).c - 1;
            if ((d == 1 && r24 >= 0.30) || (d == -1 && r24 <= -0.20)) continue;
            Integer last = d == 1 ? lastU : lastD;
            if (last != null && i - last <= 24) continue;
            if (d == 1) lastU = i; else lastD = i;
            double v24 = 0;
            for (int j = i - 23; j <= i; j++) v24 += k.get(j).qv;
            if (Math.abs(r4) >= NGUONG && v24 >= VOL_MIN && n - 1 - i < GIO_HIEN) { bi = i; bd = d; br4 = r4; br24 = r24; bv = v24; }
        }
        if (bi < 0) return null;
        double g = gia != null && gia != 0 ? gia : k.get(n - 1).c;
        return map("huong", bd == 1 ? "tang" : "giam", "r4", br4, "r24", br24, "vol24", bv, "gio", (double) (n - 1 - bi),
                "t", (double) (k.get(bi).t + H), "gia_luc_bao", k.get(bi).c, "so_voi_luc_bao", g / k.get(bi).c - 1);
    }
}
