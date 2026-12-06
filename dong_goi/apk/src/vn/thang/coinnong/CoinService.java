package vn.thang.coinnong;

import android.app.AlarmManager;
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
import android.os.SystemClock;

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
    static final String CH_TIN = "tin_coin", CH_TIN_IM = "tin_coin_im", CH_CHAY = "dang_chay";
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

    static void batDau(Context c) { batDau(c, false); }

    /** tuNen=true (khi bật máy): Android 8+ phải dùng startForegroundService, nếu không sẽ bị chặn. */
    static void batDau(Context c, boolean tuNen) {
        Intent i = new Intent(c, CoinService.class);
        if (tuNen && Build.VERSION.SDK_INT >= 26) {
            try { Context.class.getMethod("startForegroundService", Intent.class).invoke(c, i); return; } catch (Exception ignored) {}
        }
        c.startService(i);
    }

    static volatile String khoa = null;

    // ------------------------------------------------------------------ kênh thông báo (Android 8+, gọi qua reflection)
    static void taoKenh(Context c) {
        if (Build.VERSION.SDK_INT < 26) return;
        try {
            NotificationManager nm = (NotificationManager) c.getSystemService(NOTIFICATION_SERVICE);
            Class<?> ch = Class.forName("android.app.NotificationChannel");
            Object tin = ch.getConstructor(String.class, CharSequence.class, int.class).newInstance(CH_TIN, "Tin coin nóng / giảm sâu / tin sàn", 4);
            ch.getMethod("enableVibration", boolean.class).invoke(tin, true);
            Object im = ch.getConstructor(String.class, CharSequence.class, int.class).newInstance(CH_TIN_IM, "Tin coin (không âm thanh)", 4);
            ch.getMethod("setSound", Uri.class, Class.forName("android.media.AudioAttributes")).invoke(im, null, null);
            Object chay = ch.getConstructor(String.class, CharSequence.class, int.class).newInstance(CH_CHAY, "Đang chạy nền", 2);
            NotificationManager.class.getMethod("createNotificationChannel", ch).invoke(nm, tin);
            NotificationManager.class.getMethod("createNotificationChannel", ch).invoke(nm, chay);
            NotificationManager.class.getMethod("createNotificationChannel", ch).invoke(nm, im);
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

    static PendingIntent moApp(Context c, String sym) { return moApp(c, sym, 0); }

    /** reqCode khác nhau cho mỗi thông báo (dùng id thông báo): bấm thông báo cũ luôn mở đúng coin của nó. */
    static PendingIntent moApp(Context c, String sym, int reqCode) {
        Intent i = new Intent(c, MainActivity.class);
        i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        if (sym != null && !sym.isEmpty()) i.putExtra("sym", sym);
        return PendingIntent.getActivity(c, reqCode, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    /** Người dùng có tắt thông báo của ứng dụng không (Android 7+; gọi qua reflection vì bộ dựng dùng API 23). */
    static boolean thongBaoDangBat(Context c) {
        try {
            NotificationManager nm = (NotificationManager) c.getSystemService(NOTIFICATION_SERVICE);
            return (Boolean) NotificationManager.class.getMethod("areNotificationsEnabled").invoke(nm);
        } catch (Exception e) { return true; }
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
        // khoá phiên có TRƯỚC khi mở cổng: giao diện luôn nhận được khoá, và không có lúc nào máy chủ nhận lệnh không cần khoá
        java.security.SecureRandom sr = new java.security.SecureRandom();
        String k = Long.toHexString(sr.nextLong()) + Long.toHexString(sr.nextLong());
        khoa = k;
        int p0 = (int) Json.d0(c.CFG.c, "port");
        MayChu m = null;
        int pm = 0;
        for (int p = p0; p < p0 + 10; p++) {
            MayChu x = new MayChu(c, p);
            x.khoa = k;
            try { x.batDau(); m = x; pm = p; break; } catch (IOException ignored) {}
        }
        if (m == null) {
            loiKhoiDong = "Không mở được cổng nội bộ " + p0 + "–" + (p0 + 9);
            return;
        }
        mayChu = m;
        core = c;
        c.batDau();
        port = pm;                       // đặt cuối cùng: giao diện chỉ mở khi đã có khoá + lõi
    }

    static final String TICK = "vn.thang.coinnong.TICK";

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (core == null) khoiDongNen();
        if (intent != null && TICK.equals(intent.getAction()) && nen) {
            wl.acquire(4 * 60_000L);         // giữ máy thức tối đa 4 phút cho một lượt cập nhật + đọc tin, rồi tự nhả
            Core c = core;
            if (c != null) c.lamMoi();
            datBaoThuc();
        }
        return nen ? START_STICKY : START_NOT_STICKY;
    }

    /** Hẹn đánh thức máy cho lượt sau (thay cho giữ máy thức liên tục – đỡ hao pin). */
    void datBaoThuc() {
        AlarmManager am = (AlarmManager) getSystemService(ALARM_SERVICE);
        PendingIntent pi = PendingIntent.getService(this, 7, new Intent(this, CoinService.class).setAction(TICK),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        if (!nen) { am.cancel(pi); return; }
        long phut = 3;
        Core c = core;
        if (c != null) phut = (long) Math.max(3, Json.d0(c.CFG.c, "cap_nhat_phut"));
        am.setAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP, SystemClock.elapsedRealtime() + phut * 60_000L, pi);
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
            wl.acquire(4 * 60_000L);
        } else {
            stopForeground(true);
            if (wl.isHeld()) wl.release();
        }
        datBaoThuc();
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
        final CoinService s0;
        NenTangAndroid(CoinService s) { this.s0 = s; }

        /** Luôn dùng dịch vụ ĐANG sống (hệ thống có thể huỷ dịch vụ cũ và tạo dịch vụ mới trong cùng tiến trình). */
        CoinService sv() { CoinService h = hienTai; return h != null ? h : s0; }

        public String ten() { return "android"; }

        public void thongBao(String tieuDe, List<Object> dong, String sym, boolean amThanh) {
            if (!thongBaoDangBat(sv()))
                throw new IllegalStateException("Thông báo của Coin Nóng đang bị TẮT – bật lại trong Cài đặt điện thoại → Ứng dụng → Coin Nóng → Thông báo");
            int id = 1000 + ((tieuDe + sym).hashCode() & 0xfffff);
            StringBuilder b = new StringBuilder();
            for (Object x : dong) { if (b.length() > 0) b.append('\n'); b.append(x); }
            String body = b.toString();
            Notification.Builder nb = builder(sv(), amThanh ? CH_TIN : CH_TIN_IM).setContentTitle(tieuDe).setContentText(dong.isEmpty() ? "" : String.valueOf(dong.get(0)))
                    .setStyle(new Notification.BigTextStyle().bigText(body + "\nTham khảo – không phải khuyến nghị đầu tư."))
                    .setAutoCancel(true).setPriority(Notification.PRIORITY_HIGH).setContentIntent(moApp(sv(), sym, id));
            nb.setDefaults(amThanh ? Notification.DEFAULT_ALL : Notification.DEFAULT_LIGHTS);
            ((NotificationManager) sv().getSystemService(NOTIFICATION_SERVICE)).notify(id, nb.build());
        }

        public boolean khoiDong() { return prefs(sv()).getBoolean("khoi_dong", true); }

        public String datKhoiDong(boolean bat) {
            prefs(sv()).edit().putBoolean("khoi_dong", bat).apply();
            return bat ? "Đã bật: Coin Nóng tự chạy nền sau khi khởi động lại điện thoại (Xiaomi/Redmi: cần bật thêm \"Tự khởi chạy\")."
                    : "Đã tắt tự chạy khi bật máy.";
        }

        public void thoat() { sv().dungHan(); }

        public String moCaiDatPin() {
            try {
                Intent i = new Intent("android.settings.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS", Uri.parse("package:" + sv().getPackageName()));
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                sv().startActivity(i);
            } catch (Exception e) {
                Intent i = new Intent("android.settings.APPLICATION_DETAILS_SETTINGS", Uri.parse("package:" + sv().getPackageName()));
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                sv().startActivity(i);
            }
            return "Chọn \"Cho phép\". Trên Xiaomi/Redmi còn cần: Cài đặt → Ứng dụng → Coin Nóng → Tiết kiệm pin: Không hạn chế, và bật Tự khởi chạy.";
        }

        public void trangThai(String msg) { sv().capNhatTrangThai(msg); }

        public void doiCheDo(boolean bat) { sv().doiCheDo(bat); }
    }
}
