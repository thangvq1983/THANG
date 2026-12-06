package vn.thang.coinnong;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** Bật máy / cập nhật ứng dụng: chạy lại dịch vụ nền nếu người dùng bật "Tự chạy khi bật máy". */
public class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent intent) {
        String a = intent == null ? null : intent.getAction();
        if (!Intent.ACTION_BOOT_COMPLETED.equals(a) && !Intent.ACTION_MY_PACKAGE_REPLACED.equals(a)) return;   // chỉ nhận tin của hệ thống
        // chỉ khi người dùng bật "Chạy nền" (mặc định tắt để không hao pin, không tốn dữ liệu)
        try {
            if (CoinService.chayNen(c) && CoinService.prefs(c).getBoolean("khoi_dong", true)) CoinService.batDau(c, true);
        } catch (Exception ignored) {          // Xiaomi/Redmi chặn chạy nền: bỏ qua, không làm sập ứng dụng
        }
    }
}
