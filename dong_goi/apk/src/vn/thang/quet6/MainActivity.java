package vn.thang.quet6;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.PowerManager;
import android.provider.Settings;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.util.LinkedHashMap;
import java.util.Map;

import vn.thang.quet6.engine.Config;
import vn.thang.quet6.engine.Json;

/** Màn hình chính: trang HTML trong assets/ + cầu nối JavaScript (window.App) để quét, đọc kết quả, cài đặt. */
public class MainActivity extends Activity {
    private WebView web;
    private String pendingCoin;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        ScanService.ensureChannels(this);   // Android 13: tạo kênh để hệ thống hỏi quyền thông báo
        if (Build.VERSION.SDK_INT >= 33) {
            try {
                requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 1);
            } catch (Exception ignored) {
            }
        }
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, String url) {
                if (url.startsWith("file:///android_asset/")) return false;
                open(url);   // liên kết ngoài: mở bằng trình duyệt / ứng dụng Binance
                return true;
            }
        });
        web.setWebChromeClient(new WebChromeClient());
        web.addJavascriptInterface(new Bridge(), "App");
        web.loadUrl("file:///android_asset/index.html");
        setContentView(web);
        pendingCoin = getIntent().getStringExtra("coin");
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        String c = i.getStringExtra("coin");
        if (c != null) web.evaluateJavascript("window.goCoin&&goCoin(" + Json.write(c) + ")", null);
    }

    @Override
    public void onBackPressed() {
        web.evaluateJavascript("window.back&&back()", new android.webkit.ValueCallback<String>() {
            @Override
            public void onReceiveValue(String v) {
                if (!"true".equals(v)) MainActivity.super.onBackPressed();
            }
        });
    }

    private void open(String url) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
        } catch (Exception ignored) {
        }
    }

    /** Các hàm trang HTML gọi được (chỉ trang trong assets của chính ứng dụng được tải). */
    class Bridge {
        @JavascriptInterface
        public String state() {
            Map<String, Object> m = new LinkedHashMap<String, Object>();
            m.put("busy", ScanService.busy);
            m.put("progress", ScanService.progress);
            m.put("error", ScanService.lastError);
            m.put("auto", ScanService.autoOn(MainActivity.this));
            m.put("nextAt", ScanService.nextAt);
            m.put("settings", ScanService.config(MainActivity.this).toMap());
            m.put("battery", batteryOk());
            m.put("version", "1.3.0");
            return Json.write(m);
        }

        @JavascriptInterface
        public String result() {
            return ScanService.readResult(MainActivity.this);
        }

        @JavascriptInterface
        public String expert() {
            return ScanService.readExpert(MainActivity.this);
        }

        @JavascriptInterface
        public String pendingCoin() {
            String c = pendingCoin;
            pendingCoin = null;
            return c;
        }

        @JavascriptInterface
        public void scanNow() {
            startService(new Intent(MainActivity.this, ScanService.class).setAction(ScanService.ACT_SCAN));
        }

        @JavascriptInterface
        public void setAuto(boolean on) {
            ScanService.setAuto(MainActivity.this, on);
        }

        @JavascriptInterface
        public String saveSettings(String json) {
            try {
                Config c = Config.fromMap(Json.map(Json.parse(json)));
                ScanService.prefs(MainActivity.this).edit().putString("settings", Json.write(c.toMap())).apply();
                if (ScanService.autoOn(MainActivity.this) && !ScanService.busy) ScanService.schedule(MainActivity.this);
                return "Đã lưu. Giá trị ngoài khoảng cho phép được giữ mặc định.";
            } catch (RuntimeException e) {
                return "Lỗi: " + e.getMessage();
            }
        }

        @JavascriptInterface
        public void copy(String text) {
            if (text == null || text.length() > 5000) return;
            final String t = text;
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    android.content.ClipboardManager cm = (android.content.ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
                    cm.setPrimaryClip(android.content.ClipData.newPlainText("Phiếu lệnh", t));
                    android.widget.Toast.makeText(MainActivity.this, "Đã sao chép phiếu lệnh", android.widget.Toast.LENGTH_SHORT).show();
                }
            });
        }

        @JavascriptInterface
        public void openBinance(String sym) {
            if (sym == null || !sym.matches("[A-Z0-9]{2,30}")) return;
            open("https://www.binance.com/vi/futures/" + sym);
        }

        @JavascriptInterface
        public void openBattery() {
            try {
                Intent i = new Intent("android.settings.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS",
                        Uri.parse("package:" + getPackageName()));
                startActivity(i);
            } catch (Exception e) {
                openAppSettings();
            }
        }

        @JavascriptInterface
        public void openNotifications() {
            try {
                Intent i = new Intent("android.settings.APP_NOTIFICATION_SETTINGS");
                i.putExtra("android.provider.extra.APP_PACKAGE", getPackageName());
                startActivity(i);
            } catch (Exception e) {
                openAppSettings();
            }
        }

        @JavascriptInterface
        public void openAutostart() {
            // Xiaomi / Redmi (MIUI, HyperOS): trang "Tự khởi động"
            try {
                Intent i = new Intent();
                i.setClassName("com.miui.securitycenter", "com.miui.permcenter.autostart.AutoStartManagementActivity");
                startActivity(i);
            } catch (Exception e) {
                openAppSettings();
            }
        }

        @JavascriptInterface
        public void openAppSettings() {
            try {
                startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName())));
            } catch (Exception ignored) {
            }
        }
    }

    private boolean batteryOk() {
        PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
        return pm.isIgnoringBatteryOptimizations(getPackageName());
    }
}
