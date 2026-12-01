#!/data/data/com.termux/files/usr/bin/bash
# =====================================================================================
#  Cài / cập nhật Binance Futures Scanner trên điện thoại Android (chạy trong Termux).
#  Dùng: trong Termux gõ
#     curl -L -o cai.sh https://github.com/thangvq1983/THANG/raw/ban-cai/ban_cai/cai_dat_android.sh && bash cai.sh
#  Cập nhật bản mới: chạy lại đúng lệnh trên (giữ nguyên cấu hình, khoá API, lịch sử).
# =====================================================================================
set -e
VER="${BS_VER:-1.20.0}"
URL="${BS_URL:-https://github.com/thangvq1983/THANG/raw/ban-cai/ban_cai/BinanceScanner_Android_${VER}.zip}"
DEST="${BS_DEST:-$HOME/BinanceScanner}"
TMP="${TMPDIR:-/tmp}"

echo "==================================================="
echo " Cài Binance Futures Scanner $VER cho Android"
echo "==================================================="
if [ -z "$PREFIX" ] || [ "${PREFIX#*com.termux}" = "$PREFIX" ]; then
  echo "Lưu ý: không thấy Termux – script này dành cho ứng dụng Termux trên Android."
fi

if [ -z "$BS_SKIP_PKG" ]; then
  echo "[1/4] Cài Python và công cụ (lần đầu mất vài phút)..."
  yes | pkg update -y -o Dpkg::Options::="--force-confnew" >/dev/null 2>&1 || pkg update -y
  # từ 2023 pip tách thành gói python-pip; bản Termux cũ thì pip nằm sẵn trong python
  pkg install -y -o Dpkg::Options::="--force-confnew" python python-pip curl unzip \
    || pkg install -y -o Dpkg::Options::="--force-confnew" python curl unzip
  # lệnh termux-notification (thông báo khi có tín hiệu) – cần thêm ứng dụng Termux:API cài từ F-Droid
  pkg install -y -o Dpkg::Options::="--force-confnew" termux-api \
    || echo "Lưu ý: chưa cài được termux-api – phần mềm vẫn chạy nhưng không hiện thông báo trên điện thoại."
  echo "[2/4] Cài thư viện Python..."
  pip install --disable-pip-version-check requests pyyaml rich websocket-client
else
  echo "[1-2/4] Bỏ qua cài gói (BS_SKIP_PKG)."
fi

echo "[3/4] Tải phần mềm..."
mkdir -p "$DEST"
# cập nhật: tắt bản cũ đang chạy, để lúc mở lại chạy đúng bản mới
if [ -f "$DEST/android/dung.sh" ]; then bash "$DEST/android/dung.sh" >/dev/null 2>&1 || true; sleep 1; fi
curl -fL --retry 3 -o "$TMP/bs_android.zip" "$URL"
# zip không chứa config.yaml, .env, lich_su.db, ket_qua/ -> cập nhật không làm mất dữ liệu của bạn
unzip -o -q "$TMP/bs_android.zip" -d "$DEST"
rm -f "$TMP/bs_android.zip"
chmod +x "$DEST"/android/*.sh
# bản 1.10 bỏ phần đặt lệnh: xoá file bot của bản cũ
rm -f "$DEST/bot.py" "$DEST/bot_core.py" "$DEST/bot_store.py" "$DEST/trader_client.py" "$DEST/STOP"
mkdir -p "$DEST/ket_qua"
# công cụ quét 6 tiêu chí: cấu hình mẫu chỉ chép khi chưa có
[ -f "$DEST/quet6/config.yaml" ] || cp "$DEST/quet6/config.mau.yaml" "$DEST/quet6/config.yaml"
[ -f "$DEST/longshort/config.yaml" ] || cp "$DEST/longshort/config.mau.yaml" "$DEST/longshort/config.yaml"
[ -f "$DEST/collector/config.yaml" ] || cp "$DEST/collector/config.mau.yaml" "$DEST/collector/config.yaml"
[ -f "$DEST/vang/config.yaml" ] || cp "$DEST/vang/config.mau.yaml" "$DEST/vang/config.yaml"
# lịch mở khóa là file bạn tự sửa: chỉ tạo khi chưa có
[ -f "$DEST/lich_mo_khoa.csv" ] || cp "$DEST/android/lich_mo_khoa.mau.csv" "$DEST/lich_mo_khoa.csv"

echo "[4/4] Tạo lối tắt..."
mkdir -p "$HOME/.shortcuts"
printf '#!/data/data/com.termux/files/usr/bin/bash\nbash "%s/android/chay.sh"\n' "$DEST" > "$HOME/.shortcuts/Binance Scanner"
printf '#!/data/data/com.termux/files/usr/bin/bash\nbash "%s/android/dung.sh"\n' "$DEST" > "$HOME/.shortcuts/Tat Binance Scanner"
chmod +x "$HOME/.shortcuts/"*
touch "$HOME/.bashrc"
grep -q "alias bs=" "$HOME/.bashrc" || {
  echo "alias bs='bash \"$DEST/android/chay.sh\"'" >> "$HOME/.bashrc"
  echo "alias bs-tat='bash \"$DEST/android/dung.sh\"'" >> "$HOME/.bashrc"
}

echo ""
echo "XONG! Cách mở phần mềm:"
echo "  - Trong Termux gõ:  bs        (tắt: bs-tat)"
echo "  - Hoặc thêm widget 'Termux:Widget' ra màn hình chính rồi chạm 'Binance Scanner'."
echo "  - Trình duyệt mở trang http://127.0.0.1:8686 – có thể 'Thêm vào màn hình chính'."
echo ""
if [ -z "$BS_NO_START" ]; then
  bash "$DEST/android/chay.sh"
fi
