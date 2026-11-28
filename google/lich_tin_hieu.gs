/**
 * Binance Futures Scanner -> Google Calendar
 * Dán toàn bộ đoạn này vào https://script.google.com (Dự án mới), rồi Deploy → New deployment → Web app:
 *   Execute as: Me (chính bạn)  ·  Who has access: Anyone
 * Chép "Web app URL" (dạng https://script.google.com/macros/s/.../exec) vào phần mềm (nút Thông báo → Google Calendar).
 * Script chỉ TẠO sự kiện trên lịch của bạn khi nhận đúng MA_BI_MAT; không đọc/xoá gì khác.
 */
const MA_BI_MAT = '__MA_BI_MAT__';   // phần mềm điền sẵn – phải trùng với mã đã lưu trong phần mềm

function doPost(e) {
  try {
    const d = JSON.parse(e.postData.contents);
    if (!d || d.token !== MA_BI_MAT) return out_({ ok: false, error: 'Sai mã bí mật' });
    const start = new Date(Number(d.start_ms) || Date.now() + 2 * 60000);
    const end = new Date(start.getTime() + (Number(d.minutes) || 30) * 60000);
    const cal = CalendarApp.getDefaultCalendar();
    const ev = cal.createEvent(String(d.title || 'Tín hiệu').slice(0, 200), start, end,
                               { description: String(d.description || '').slice(0, 4000) });
    ev.removeAllReminders();
    ev.addPopupReminder(Number(d.remind_min) || 1);       // nhắc trên điện thoại / máy tính
    if (d.side === 'SHORT') ev.setColor(CalendarApp.EventColor.RED);
    else if (d.side === 'LONG') ev.setColor(CalendarApp.EventColor.GREEN);
    return out_({ ok: true, id: ev.getId() });
  } catch (err) {
    return out_({ ok: false, error: String(err) });
  }
}

function doGet() {
  return out_({ ok: true, msg: 'Binance Scanner – Google Calendar đang hoạt động' });
}

function out_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
