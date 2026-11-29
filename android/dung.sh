#!/data/data/com.termux/files/usr/bin/bash
# Tắt Binance Scanner trên Android (phần mềm không đặt lệnh nên tắt lúc nào cũng an toàn).
curl -s -m 3 -X POST -H "Host: 127.0.0.1:8686" -H "Content-Type: application/json" --data '{}' \
  http://127.0.0.1:8686/api/quit >/dev/null && echo "Đã tắt Binance Scanner." || echo "Binance Scanner không chạy."
command -v termux-wake-unlock >/dev/null && termux-wake-unlock
