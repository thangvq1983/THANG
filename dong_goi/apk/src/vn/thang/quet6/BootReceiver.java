package vn.thang.quet6;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** Bật lại quét tự động sau khi khởi động lại máy hoặc cập nhật ứng dụng (nếu bạn đã bật "Tự động"). */
public class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent i) {
        if (ScanService.autoOn(c)) {
            try {
                c.startService(new Intent(c, ScanService.class).setAction(ScanService.ACT_SCAN));
            } catch (Exception e) {
                ScanService.schedule(c);
            }
        }
    }
}
