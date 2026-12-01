package vn.thang.quet6;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.ConnectivityManager;
import android.net.NetworkInfo;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import vn.thang.quet6.engine.Config;
import vn.thang.quet6.engine.Json;
import vn.thang.quet6.engine.Scanner;

/**
 * Quét nền: chạy một lượt quét khi được gọi (nút "Quét ngay" hoặc hẹn giờ AlarmManager),
 * lưu kết quả, báo thông báo khi có coin đạt điểm cao. Khi bật "Tự động" thì chạy dạng dịch vụ tiền cảnh
 * (có thông báo cố định) để Android không tắt giữa chừng.
 */
public class ScanService extends Service {
    public static final String ACT_SCAN = "vn.thang.quet6.SCAN";
    public static final String ACT_STOP = "vn.thang.quet6.STOP";
    static final String CH_SIGNAL = "tin_hieu";
    static final String CH_RUN = "dang_chay";
    static final int ID_RUN = 1;

    // trạng thái chung cho giao diện (cùng tiến trình)
    static volatile boolean busy = false;
    static volatile String progress = "";
    static volatile String lastError = null;
    static volatile long nextAt = 0;
    private static Scanner scanner;   // giữ lại giữa các lượt để dùng bộ nhớ đệm nến khung lớn
    private static String scannerKey;

    static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("quet6", MODE_PRIVATE);
    }

    static Config config(Context c) {
        String s = prefs(c).getString("settings", null);
        try {
            return Config.fromMap(s == null ? null : Json.map(Json.parse(s)));
        } catch (RuntimeException e) {
            return new Config();
        }
    }

    static boolean autoOn(Context c) {
        return prefs(c).getBoolean("auto", false);
    }

    static File cacheFile(Context c) {
        return new File(c.getFilesDir(), "nen.bin");
    }

    static File resultFile(Context c) {
        return new File(c.getFilesDir(), "ket_qua.json");
    }

    static String readResult(Context c) {
        File f = resultFile(c);
        if (!f.exists()) return null;
        try {
            FileInputStream in = new FileInputStream(f);
            byte[] b = new byte[(int) f.length()];
            int off = 0, n;
            while (off < b.length && (n = in.read(b, off, b.length - off)) > 0) off += n;
            in.close();
            return new String(b, 0, off, "UTF-8");
        } catch (IOException e) {
            return null;
        }
    }

    // ------------------------------------------------------------------ kênh thông báo (Android 8+, gọi qua reflection)
    static void ensureChannels(Context c) {
        if (Build.VERSION.SDK_INT < 26) return;
        try {
            NotificationManager nm = (NotificationManager) c.getSystemService(NOTIFICATION_SERVICE);
            Class<?> ch = Class.forName("android.app.NotificationChannel");
            Object sig = ch.getConstructor(String.class, CharSequence.class, int.class)
                    .newInstance(CH_SIGNAL, "Tín hiệu 6 tiêu chí", 4 /* IMPORTANCE_HIGH */);
            ch.getMethod("enableVibration", boolean.class).invoke(sig, true);
            Object run = ch.getConstructor(String.class, CharSequence.class, int.class)
                    .newInstance(CH_RUN, "Đang theo dõi (chạy nền)", 2 /* IMPORTANCE_LOW */);
            NotificationManager.class.getMethod("createNotificationChannel", ch).invoke(nm, sig);
            NotificationManager.class.getMethod("createNotificationChannel", ch).invoke(nm, run);
        } catch (Exception ignored) {
        }
    }

    static Notification.Builder builder(Context c, String channel) {
        Notification.Builder b = null;
        if (Build.VERSION.SDK_INT >= 26) {
            try {
                b = Notification.Builder.class.getConstructor(Context.class, String.class).newInstance(c, channel);
            } catch (Exception ignored) {
            }
        }
        if (b == null) b = new Notification.Builder(c);
        return b.setSmallIcon(R.drawable.ic_stat);
    }

    static PendingIntent openApp(Context c, String coin) {
        Intent i = new Intent(c, MainActivity.class);
        i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        if (coin != null) i.putExtra("coin", coin);
        return PendingIntent.getActivity(c, coin == null ? 0 : coin.hashCode(), i, PendingIntent.FLAG_UPDATE_CURRENT);
    }

    private Notification runNotification(String text) {
        return builder(this, CH_RUN).setContentTitle("Đang theo dõi 6 tiêu chí").setContentText(text)
                .setOngoing(true).setContentIntent(openApp(this, null)).build();
    }

    // ------------------------------------------------------------------ hẹn giờ
    static void schedule(Context c) {
        AlarmManager am = (AlarmManager) c.getSystemService(ALARM_SERVICE);
        Intent i = new Intent(c, ScanService.class).setAction(ACT_SCAN);
        PendingIntent pi = PendingIntent.getService(c, 1, i, PendingIntent.FLAG_UPDATE_CURRENT);
        if (!autoOn(c)) {
            am.cancel(pi);
            nextAt = 0;
            return;
        }
        long at = System.currentTimeMillis() + config(c).intervalMin * 60000L;
        nextAt = at;
        am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);   // chạy cả khi máy đang ngủ (Doze)
    }

    static void setAuto(Context c, boolean on) {
        prefs(c).edit().putBoolean("auto", on).apply();
        Intent i = new Intent(c, ScanService.class).setAction(on ? ACT_SCAN : ACT_STOP);
        c.startService(i);
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        String act = intent == null ? ACT_SCAN : intent.getAction();
        if (ACT_STOP.equals(act)) {
            schedule(this);
            stopForeground(true);
            if (!busy) stopSelf();
            return START_NOT_STICKY;
        }
        ensureChannels(this);
        if (autoOn(this)) startForeground(ID_RUN, runNotification("Đang quét…"));
        if (!busy) {
            busy = true;
            new Thread(new Runnable() {
                @Override
                public void run() {
                    doScan();
                }
            }, "quet6").start();
        }
        return autoOn(this) ? START_STICKY : START_NOT_STICKY;
    }

    private boolean wifiOk(Config cfg) {
        if (!cfg.wifiOnly) return true;
        ConnectivityManager cm = (ConnectivityManager) getSystemService(CONNECTIVITY_SERVICE);
        NetworkInfo ni = cm.getActiveNetworkInfo();
        return ni != null && ni.isConnected() && ni.getType() == ConnectivityManager.TYPE_WIFI;
    }

    private void doScan() {
        PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
        PowerManager.WakeLock wl = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "quet6:scan");
        wl.acquire(30 * 60 * 1000L);
        try {
            Config cfg = config(this);
            if (!wifiOk(cfg)) {
                lastError = "Bỏ qua lượt quét: đang dùng dữ liệu di động (đã bật \"chỉ quét khi có Wi-Fi\")";
                return;
            }
            String key = Json.write(cfg.toMap());
            synchronized (ScanService.class) {
                if (scanner == null || !key.equals(scannerKey)) {
                    scanner = new Scanner(cfg);
                    scanner.loadCache(cacheFile(this));   // dữ liệu nến đã tải ở các lượt trước
                    scannerKey = key;
                }
            }
            progress = "Đang quét…";
            Map<String, Object> res = scanner.scan(new Scanner.Progress() {
                @Override
                public void on(String m) {
                    progress = m;
                }
            });
            String text = Json.write(res);
            File tmp = new File(getFilesDir(), "ket_qua.tmp");
            FileOutputStream out = new FileOutputStream(tmp);
            out.write(text.getBytes("UTF-8"));
            out.close();
            if (!tmp.renameTo(resultFile(this))) throw new IOException("Không lưu được kết quả");
            lastError = null;
            try {
                scanner.saveCache(cacheFile(this));
            } catch (IOException e) {
                cacheFile(this).delete();
            }
            notifySignals(res, cfg);
            runExpert(cfg);
        } catch (Exception e) {
            lastError = "Lượt quét lỗi: " + e.getMessage();
        } finally {
            busy = false;
            progress = "";
            schedule(this);
            if (autoOn(this)) {
                String t = nextAt > 0 ? "Lượt sau lúc " + new SimpleDateFormat("HH:mm", Locale.US).format(new Date(nextAt)) : "";
                if (lastError != null) t = "Lỗi – thử lại " + t.toLowerCase(Locale.ROOT);
                ((NotificationManager) getSystemService(NOTIFICATION_SERVICE)).notify(ID_RUN, runNotification(t));
            } else {
                stopSelf();
            }
            if (wl.isHeld()) wl.release();
        }
    }

    static File expertFile(Context c) {
        return new File(c.getFilesDir(), "chuyen_gia.json");
    }

    static String readExpert(Context c) {
        File f = expertFile(c);
        if (!f.exists()) return null;
        try {
            FileInputStream in = new FileInputStream(f);
            java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
            byte[] buf = new byte[16384];
            int n;
            while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
            in.close();
            return new String(bo.toByteArray(), "UTF-8");
        } catch (IOException e) {
            return null;
        }
    }

    /** Chuyên gia thường trực: Vàng, BTC, ETH, BNB, SOL (logic khớp 100% bản máy tính). Lỗi không làm hỏng lượt quét. */
    private void runExpert(Config cfg) {
        try {
            progress = "Chuyên gia đang phân tích Vàng, BTC, ETH, BNB, SOL…";
            Map<String, Object> stats = null;
            try {
                java.io.InputStream in = getAssets().open("chuyen_gia_kiem_chung.json");
                java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
                byte[] buf = new byte[8192];
                int n;
                while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
                in.close();
                stats = Json.map(Json.map(Json.parse(new String(bo.toByteArray(), "UTF-8"))).get("tai_san"));
            } catch (IOException ignored) {
            }
            Map<String, Object> ex = vn.thang.quet6.engine.Expert.runAll(scanner, cfg, stats);
            File tmp = new File(getFilesDir(), "chuyen_gia.tmp");
            FileOutputStream out = new FileOutputStream(tmp);
            out.write(Json.write(ex).getBytes("UTF-8"));
            out.close();
            if (!tmp.renameTo(expertFile(this))) throw new IOException("Không lưu được nhận định chuyên gia");
            notifyExpert(ex);
        } catch (Exception e) {
            lastError = "Chuyên gia lỗi: " + e.getMessage();
        }
    }

    /** Báo khi một tài sản chuyển sang CÓ THỂ VÀO (mỗi tài sản + hướng báo lại sau 8 giờ). */
    private void notifyExpert(Map<String, Object> ex) {
        SharedPreferences p = prefs(this);
        Map<String, Object> seen;
        try {
            seen = Json.map(Json.parse(p.getString("cg_da_bao", "{}")));
        } catch (RuntimeException e) {
            seen = Json.map(null);
        }
        long now = System.currentTimeMillis();
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        for (Object o : Json.list(ex.get("rows"))) {
            Map<String, Object> r = Json.map(o);
            if (!"CÓ THỂ VÀO".equals(r.get("trang_thai")) || r.get("ke_hoach") == null) continue;
            String sym = String.valueOf(r.get("sym")), side = String.valueOf(r.get("huong"));
            double last = Json.num(seen.get(sym + "|" + side));
            if (!Double.isNaN(last) && now - last < 8 * 3600000L) continue;
            Map<String, Object> pl = Json.map(r.get("ke_hoach"));
            String title = "🧠 CHUYÊN GIA: " + side + " " + r.get("ten") + " (tin cậy " + r.get("do_tin_cay") + ")";
            String body = String.format(Locale.US, "Vào %s · SL %s · TP %s · %s", fp(Json.num(pl.get("vao"))), fp(Json.num(pl.get("sl"))),
                    fp(Json.num(pl.get("tp"))), String.valueOf(r.get("ket_luan")));
            Notification n = builder(this, CH_SIGNAL).setContentTitle(title).setContentText(body)
                    .setStyle(new Notification.BigTextStyle().bigText(body + "\nTham khảo – không phải khuyến nghị đầu tư."))
                    .setAutoCancel(true).setDefaults(Notification.DEFAULT_ALL).setPriority(Notification.PRIORITY_HIGH)
                    .setContentIntent(openApp(this, "@chuyengia")).build();
            nm.notify(k(sym, "CG" + side), n);
            seen.put(sym + "|" + side, (double) now);
        }
        p.edit().putString("cg_da_bao", Json.write(seen)).apply();
    }

    /** Báo các coin đạt từ notifyScore điểm; mỗi coin + hướng chỉ báo lại sau notifyRepeatHours giờ. */
    private void notifySignals(Map<String, Object> res, Config cfg) {
        SharedPreferences p = prefs(this);
        Map<String, Object> seen;
        try {
            seen = Json.map(Json.parse(p.getString("da_bao", "{}")));
        } catch (RuntimeException e) {
            seen = Json.map(null);
        }
        long now = System.currentTimeMillis();
        List<Map<String, Object>> fresh = new ArrayList<Map<String, Object>>();
        for (Object o : Json.list(res.get("rows"))) {
            Map<String, Object> r = Json.map(o);
            if (Json.num(r.get("diem")) < cfg.notifyScore || !"CÓ THỂ VÀO".equals(r.get("trangThai"))) continue;
            String k = r.get("coin") + "|" + r.get("huong");
            double last = Json.num(seen.get(k));
            if (!Double.isNaN(last) && now - last < cfg.notifyRepeatHours * 3600000) continue;
            fresh.add(r);
        }
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        for (Map<String, Object> r : fresh) {
            String coin = String.valueOf(r.get("coin"));
            String side = String.valueOf(r.get("huong"));
            Map<String, Object> pl = Json.map(r.get("keHoach"));
            String title = ("LONG".equals(side) ? "▲ LONG " : "▼ SHORT ") + coin.replace("USDT", "") + " – "
                    + (int) Json.num(r.get("diem")) + "/6 tiêu chí";
            String body = r.get("keHoach") == null ? "Mở ứng dụng để xem chi tiết"
                    : String.format(Locale.US, "Vào %s · SL %s · TP1 %s · TP2 %s · đòn bẩy ≤ %dx", fp(Json.num(pl.get("vao"))),
                    fp(Json.num(pl.get("sl"))), fp(Json.num(pl.get("tp1"))), fp(Json.num(pl.get("tp2"))),
                    (int) Json.num(r.get("donBay")));
            List<Object> warn = Json.list(r.get("canhBao"));
            if (!warn.isEmpty()) body += " · ⚠ " + warn.get(0);
            Notification n = builder(this, CH_SIGNAL).setContentTitle(title).setContentText(body)
                    .setStyle(new Notification.BigTextStyle().bigText(body + "\nTham khảo – không phải khuyến nghị đầu tư."))
                    .setAutoCancel(true).setDefaults(Notification.DEFAULT_ALL).setPriority(Notification.PRIORITY_HIGH)
                    .setContentIntent(openApp(this, coin)).build();
            nm.notify(k(coin, side), n);
            seen.put(coin + "|" + side, (double) now);
        }
        Map<String, Object> keep = Json.map(null);
        for (Map.Entry<String, Object> e : seen.entrySet()) {
            if (now - Json.num(e.getValue()) < 7 * 86400000L) keep.put(e.getKey(), e.getValue());
        }
        p.edit().putString("da_bao", Json.write(keep)).apply();
    }

    private static int k(String coin, String side) {
        return 1000 + Math.abs((coin + side).hashCode() % 100000);
    }

    static String fp(double x) {
        if (Double.isNaN(x)) return "–";
        double a = Math.abs(x);
        int d = a >= 100 ? 2 : a >= 1 ? 4 : a >= 0.1 ? 5 : a >= 0.01 ? 6 : 8;
        return String.format(Locale.US, "%." + d + "f", x);
    }
}
