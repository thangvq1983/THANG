package vn.thang.coinnong;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.view.Window;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import vn.thang.coinnong.engine.Core;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.net.HttpURLConnection;
import java.net.URL;

/** Giao diện: WebView mở máy chủ nội bộ của dịch vụ nền – cùng giao diện với bản máy tính. */
public class MainActivity extends Activity {
    static volatile MainActivity hienTai;
    WebView web;
    final Handler h = new Handler();
    String symCho = null;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        hienTai = this;
        Window w = getWindow();
        w.setStatusBarColor(Color.parseColor("#181a20"));
        w.setNavigationBarColor(Color.parseColor("#181a20"));
        CoinService.taoKenh(this);   // Android 13: tạo kênh để hệ thống hỏi quyền thông báo
        CoinService.batDau(this);
        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#0b0e11"));
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setCacheMode(WebSettings.LOAD_NO_CACHE);
        s.setSupportMultipleWindows(false);
        s.setTextZoom(100);
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, String url) {
                Uri u = Uri.parse(url);
                if ("127.0.0.1".equals(u.getHost()) || "localhost".equals(u.getHost())) return false;
                try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception ignored) {}   // Binance, tin sàn: mở trình duyệt
                return true;
            }

            @Override
            public void onReceivedError(WebView v, int code, String desc, String failingUrl) {
                h.postDelayed(new Runnable() { public void run() { moKhiSanSang(); } }, 1500);
            }
        });
        web.loadDataWithBaseURL(null, "<html><body style='background:#0b0e11;color:#eaecef;font-family:sans-serif;display:flex;align-items:center;justify-content:center;height:90vh'>"
                + "<div style='text-align:center'><div style='font-size:42px'>⚡</div>Coin Nóng đang khởi động…</div></body></html>", "text/html", "UTF-8", null);
        setContentView(web);
        symCho = getIntent().getStringExtra("sym");
        moKhiSanSang();
    }

    /** Chờ máy chủ nội bộ sẵn sàng rồi mở giao diện. */
    void moKhiSanSang() {
        new Thread(new Runnable() { public void run() {
            for (int i = 0; i < 120; i++) {
                int p = CoinService.port;
                if (p > 0 && ok(p)) {
                    String sym = symCho;
                    symCho = null;
                    final String url = "http://127.0.0.1:" + p + "/" + (sym != null && sym.matches("[\\p{L}\\p{N}]{2,30}") ? "?s=" + enc(sym) : "") + (CoinService.khoa != null ? "#k=" + CoinService.khoa : "");
                    runOnUiThread(new Runnable() { public void run() { web.loadUrl(url); } });
                    return;
                }
                if (CoinService.loiKhoiDong != null) {
                    final String m = CoinService.loiKhoiDong;
                    runOnUiThread(new Runnable() { public void run() { web.loadDataWithBaseURL(null, "<p style='color:#f6465d;padding:20px'>" + m + "</p>", "text/html", "UTF-8", null); } });
                    return;
                }
                try { Thread.sleep(250); } catch (InterruptedException e) { return; }
            }
        } }).start();
    }

    static boolean ok(int port) {
        try {
            HttpURLConnection c = (HttpURLConnection) new URL("http://127.0.0.1:" + port + "/api/status").openConnection();
            c.setConnectTimeout(800);
            c.setReadTimeout(1500);
            boolean r = c.getResponseCode() == 200;
            c.disconnect();
            return r;
        } catch (Exception e) {
            return false;
        }
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        String sym = i.getStringExtra("sym");
        if (sym != null) { symCho = sym; moKhiSanSang(); }
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (web != null) { web.onResume(); web.resumeTimers(); }
        if (CoinService.core == null || CoinService.hienTai == null) CoinService.batDau(this);
        else { Core c = CoinService.core; if (c != null && !c.tuDong() && c.tuoiDuLieuMs() > 5 * 60_000L) c.lamMoi(); }   // quay lại app: dữ liệu cũ thì tự cập nhật
    }

    @Override
    protected void onPause() {
        if (web != null) { web.onPause(); web.pauseTimers(); }   // ẩn ứng dụng: dừng mọi bộ hẹn giờ của trang
        super.onPause();
    }

    @Override
    public void onBackPressed() {
        CoinService s = CoinService.hienTai;
        if (s != null && CoinService.chayNen(this)) { moveTaskToBack(true); return; }   // đang bật chạy nền: chỉ ẩn
        if (s != null) s.dungHan(); else finishAndRemoveTask();                           // thủ công: thoát hẳn, không chạy ẩn
    }

    @Override
    protected void onDestroy() {
        if (hienTai == this) hienTai = null;
        if (web != null) web.destroy();
        super.onDestroy();
    }
    static String enc(String x) { try { return java.net.URLEncoder.encode(x, "UTF-8"); } catch (Exception e) { return x; } }
}
