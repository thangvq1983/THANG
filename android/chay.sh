#!/data/data/com.termux/files/usr/bin/bash
# Mở Binance Scanner trên Android: chạy máy chủ nội bộ (nếu chưa chạy) rồi mở trình duyệt.
cd "$(dirname "$0")/.." || exit 1
mkdir -p ket_qua
# giữ CPU chạy khi tắt màn hình (để quét tự động và báo tín hiệu không bị Android dừng)
command -v termux-wake-lock >/dev/null && termux-wake-lock
# Python mở trình duyệt bằng lệnh trong biến BROWSER
export BROWSER="termux-open-url"
if curl -s -m 2 -o /dev/null -H "Host: 127.0.0.1:8686" http://127.0.0.1:8686/api/status; then
  echo "Binance Scanner đang chạy – mở lại trang."
  termux-open-url http://127.0.0.1:8686/ 2>/dev/null || echo "Mở trình duyệt: http://127.0.0.1:8686"
  exit 0
fi
nohup python app.py >> ket_qua/app_console.log 2>&1 &
echo "Đang khởi động Binance Scanner (PID $!)... trình duyệt sẽ tự mở."
echo "Nếu không tự mở: vào trình duyệt, gõ http://127.0.0.1:8686"
echo "Có thể đóng cửa sổ Termux – phần mềm vẫn chạy nền (thông báo Termux hiện trên thanh trạng thái)."
