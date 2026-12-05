package vn.thang.coinnong;

import android.app.Notification;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;

import java.io.IOException;
import java.util.List;

import vn.thang.coinnong.engine.Core;
import vn.thang.coinnong.engine.Json;
import vn.thang.coinnong.engine.MayChu;
import vn.thang.coinnong.engine.TaiNguyen;

/**
 * Dịch vụ chạy nền (tiền cảnh, có thông báo cố định): giữ lõi Coin Nóng + máy chủ nội bộ 127.0.0.1 sống
 * để vẫn báo tin khi đóng ứng dụng / tắt màn hình. Giao diện (MainActivity) chỉ là WebView mở máy chủ này.
 */
public class CoinService extends Service {
    static final String CH_TIN = "tin_coin", CH_CHAY = "dang_chay";
    static final int ID_CHAY = 1;

    static volatile Core core;
    static volatile MayChu mayChu;
    static volatile int port = 0;
    static volatile String loiKhoiDong = null;
    static volatile CoinService hienTai;
    private volatile boolean nen = false;
    private PowerManager.WakeLock wl;
    private long lanCuoiCapNhat = 0;

    static SharedPreferences prefs(Context c) { return c.getSharedPreferences("coin_nong", MODE_PRIVATE); }

    static void batDau(Context c) {
        Intent i = new Intent(c, CoinService.class);
        c.startService(i);   // targetSdk 24: được phép; dịch vụ tự chuyển sang tiền cảnh
    }

    // ------------------------------------------------------------------ kênh thông báo (Android 8+, gọi qua reflection)
    static void taoKenh(Context c) {
        if (Build.VERSION.SDK_INT < 26) return;
        try {
            NotificationManager nm = (NotificationManager) c.getSystemService(NOTIFICATION_SERVICE);
            Class<?> ch = Class.forName("android.app.NotificationChannel");
            Object tin = ch.getConstructor(String.class, CharSequence.class, int.class).newInstance(CH_TIN, "Tin coin nóng / giảm sâu / tin sàn", 4);
            ch.getMethod("enableVibration", boolean.class).invoke(tin, true);
            Object chay = ch.getConstructor(String.class, CharSequence.class, int.class).newInstance(CH_CHAY, "Đang chạy nền", 2);
            NotificationManager.class.getMethod("createNotificationChannel", ch).invoke(nm, tin);
            NotificationManager.class.getMethod("createNotificationChannel", ch).invoke(nm, chay);
        } catch (Exception ignored) {
        }
    }

    static Notification.Builder builder(Context c, String kenh) {
        Notification.Builder b = null;
        if (Build.VERSION.SDK_INT >= 26) {
            try { b = Notification.Builder.class.getConstructor(Context.class, String.class).newInstance(c, kenh); } catch (Exception ignored) {}
        }
        if (b == null) b = new Notification.Builder(c);
        return b.setSmallIcon(R.drawable.ic_stat).setColor(0xFFF0B90B);
    }

    static PendingIntent moApp(Context c, String sym) {
        Intent i = new Intent(c, MainActivity.class);
        i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        if (sym != null && !sym.isEmpty()) i.putExtra("sym", sym);
        return PendingIntent.getActivity(c, sym == null ? 0 : sym.hashCode() & 0xffff, i, PendingIntent.FLAG_UPDATE_CURRENT);
    }

    private Notification thongBaoChay(String text) {
        return builder(this, CH_CHAY).setContentTitle("Coin Nóng đang theo dõi").setContentText(text)
                .setOngoing(true).setPriority(Notification.PRIORITY_LOW).setContentIntent(moApp(this, null)).build();
    }

    @Override
    public IBinder onBind(Intent intent) { return null; }

    @Override
    public void onCreate() {
        super.onCreate();
        hienTai = this;
        taoKenh(this);
        PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
        wl = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "coinnong:chay");
        wl.setReferenceCounted(false);
        doiCheDo(chayNen(this));
        khoiDongNen();
    }

    /** Mở cổng + tạo lõi ngoài luồng giao diện (Android cấm thao tác mạng trên luồng chính). */
    private void khoiDongNen() {
        new Thread(new Runnable() { public void run() { khoiDongLoi(); } }, "khoi-dong").start();
    }

    private synchronized void khoiDongLoi() {
        if (core != null) return;
        final Context app = getApplicationContext();
        TaiNguyen.doc = new TaiNguyen.Doc() { public java.io.InputStream mo(String ten) throws IOException { return app.getAssets().open(ten); } };
        Core c = new Core(getFilesDir(), new NenTangAndroid(this));
        int p0 = (int) Json.d0(c.CFG.c, "port");
        MayChu m = null;
        for (int p = p0; p < p0 + 10; p++) {
            MayChu x = new MayChu(c, p);
            try { x.batDau(); m = x; port = p; break; } catch (IOException ignored) {}
        }
        if (m == null) {
            loiKhoiDong = "Không mở được cổng nội bộ " + p0 + "–" + (p0 + 9);
            return;
        }
        mayChu = m;
        core = c;
        c.batDau();
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (core == null) khoiDongNen();
        return nen ? START_STICKY : START_NOT_STICKY;
    }

    @Override
    public void onDestroy() {
        if (hienTai == this) hienTai = null;
        if (wl != null && wl.isHeld()) wl.release();
        super.onDestroy();
    }

    /** Chế độ chạy nền (người dùng tự bật): đọc thẳng từ cau_hinh.json. Mặc định TẮT – không chạy ẩn, không hao pin. */
    static boolean chayNen(Context c) {
        try { return Json.b(new vn.thang.coinnong.engine.CauHinh(c.getFilesDir()).c, "chay_nen"); } catch (Exception e) { return false; }
    }

    /** Bật: dịch vụ tiền cảnh + giữ máy thức để cập nhật và báo tin cả khi tắt màn hình. Tắt: chỉ chạy khi đang mở ứng dụng. */
    synchronized void doiCheDo(boolean bat) {
        nen = bat;
        if (bat) {
            startForeground(ID_CHAY, thongBaoChay("Đang theo dõi…"));
            wl.acquire();
        } else {
            stopForeground(true);
            if (wl.isHeld()) wl.release();
        }
    }

    void capNhatTrangThai(String msg) {
        if (!nen) return;
        long now = System.currentTimeMillis();
        if (now - lanCuoiCapNhat < 20_000) return;
        lanCuoiCapNhat = now;
        ((NotificationManager) getSystemService(NOTIFICATION_SERVICE)).notify(ID_CHAY, thongBaoChay(msg));
    }

    void dungHan() {
        Core c = core;
        if (c != null) c.dung();
        MayChu m = mayChu;
        if (m != null) m.dung();
        core = null;
        mayChu = null;
        stopForeground(true);
        stopSelf();
        final MainActivity a = MainActivity.hienTai;
        if (a != null) a.runOnUiThread(new Runnable() { public void run() { a.finishAndRemoveTask(); } });
        new Thread(new Runnable() { public void run() {
            try { Thread.sleep(800); } catch (InterruptedException ignored) {}
            android.os.Process.killProcess(android.os.Process.myPid());
        } }).start();
    }

    /** Phần riêng Android của lõi: thông báo, tự chạy khi bật máy, thoát, cài đặt pin. */
    static final class NenTangAndroid implements Core.NenTang {
        final CoinService s;
        NenTangAndroid(CoinService s) { this.s = s; }

        public String ten() { return "android"; }

        public void thongBao(String tieuDe, List<Object> dong, String sym, boolean amThanh) {
            StringBuilder b = new StringBuilder();
            for (Object x : dong) { if (b.length() > 0) b.append('\n'); b.append(x); }
            String body = b.toString();
            Notification.Builder nb = builder(s, CH_TIN).setContentTitle(tieuDe).setContentText(dong.isEmpty() ? "" : String.valueOf(dong.get(0)))
                    .setStyle(new Notification.BigTextStyle().bigText(body + "\nTham khảo – không phải khuyến nghị đầu tư."))
                    .setAutoCancel(true).setPriority(Notification.PRIORITY_HIGH).setContentIntent(moApp(s, sym));
            nb.setDefaults(amThanh ? Notification.DEFAULT_ALL : Notification.DEFAULT_LIGHTS);
            ((NotificationManager) s.getSystemService(NOTIFICATION_SERVICE)).notify(1000 + ((tieuDe + sym).hashCode() & 0xfffff), nb.build());
        }

        public boolean khoiDong() { return prefs(s).getBoolean("khoi_dong", true); }

        public String datKhoiDong(boolean bat) {
            prefs(s).edit().putBoolean("khoi_dong", bat).apply();
            return bat ? "Đã bật: Coin Nóng tự chạy nền sau khi khởi động lại điện thoại (Xiaomi/Redmi: cần bật thêm \"Tự khởi chạy\")."
                    : "Đã tắt tự chạy khi bật máy.";
        }

        public void thoat() { s.dungHan(); }

        public String moCaiDatPin() {
            try {
                Intent i = new Intent("android.settings.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS", Uri.parse("package:" + s.getPackageName()));
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                s.startActivity(i);
            } catch (Exception e) {
                Intent i = new Intent("android.settings.APPLICATION_DETAILS_SETTINGS", Uri.parse("package:" + s.getPackageName()));
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                s.startActivity(i);
            }
            return "Chọn \"Cho phép\". Trên Xiaomi/Redmi còn cần: Cài đặt → Ứng dụng → Coin Nóng → Tiết kiệm pin: Không hạn chế, và bật Tự khởi chạy.";
        }

        public void trangThai(String msg) { s.capNhatTrangThai(msg); }

        public void doiCheDo(boolean bat) { s.doiCheDo(bat); }
    }
}
