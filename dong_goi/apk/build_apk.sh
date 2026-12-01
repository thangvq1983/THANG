#!/usr/bin/env bash
# Dựng file APK "Binance 6 tiêu chí" cho Android (không cần Android Studio).
# Cần (Ubuntu/Debian): sudo apt-get install aapt dalvik-exchange android-sdk-platform-23 apksigner zipalign openjdk-17-jdk-headless
# Khoá ký: biến KEYSTORE (mặc định ~/.quet6/quet6.jks – tự tạo nếu chưa có). GIỮ file này để các bản sau cài đè được.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
VERSION="${VERSION:-1.3.0}"
CODE="${VERSION_CODE:-5}"
OUT="${OUT:-$HERE/../dist}"
ANDROID_JAR="${ANDROID_JAR:-/usr/lib/android-sdk/platforms/android-23/android.jar}"
KEYSTORE="${KEYSTORE:-$HOME/.quet6/quet6.jks}"
KS_PASS="${KS_PASS:-quet6-android}"
W="$(mktemp -d)"
trap 'rm -rf "$W"' EXIT
mkdir -p "$W/gen" "$W/obj" "$W/dex" "$OUT"

sed -e "s/android:versionCode=\"[0-9]*\"/android:versionCode=\"$CODE\"/" \
    -e "s/android:versionName=\"[^\"]*\"/android:versionName=\"$VERSION\"/" "$HERE/AndroidManifest.xml" > "$W/AndroidManifest.xml"
sed -i "s/m.put(\"version\", \"[^\"]*\")/m.put(\"version\", \"$VERSION\")/" "$HERE/src/vn/thang/quet6/MainActivity.java"

echo "[1/5] Tài nguyên (aapt)"
aapt package -f -m -J "$W/gen" -M "$W/AndroidManifest.xml" -S "$HERE/res" -I "$ANDROID_JAR"
echo "[2/5] Biên dịch Java"
find "$HERE/src" "$W/gen" -name '*.java' > "$W/srcs.txt"
rm -rf "$W/obj" "$W/dex" && mkdir -p "$W/obj" "$W/dex"          # không dùng lại .class cũ
if ! javac -encoding UTF-8 -source 8 -target 8 -Xlint:-options -bootclasspath "$ANDROID_JAR" -classpath "$ANDROID_JAR" \
  -d "$W/obj" @"$W/srcs.txt" 2> "$W/javac.log"; then
  grep -v "Picked up" "$W/javac.log"; echo "LỖI BIÊN DỊCH – dừng"; exit 1
fi
for c in MainActivity ScanService engine/Scanner engine/Scoring engine/Expert; do
  test -f "$W/obj/vn/thang/quet6/$c.class" || { echo "Thiếu $c.class – dừng"; exit 1; }
done
echo "[3/5] Chuyển sang mã Android (dex)"
dalvik-exchange --dex --min-sdk-version=24 --output="$W/dex/classes.dex" "$W/obj"
echo "[4/5] Đóng gói"
# kết quả kiểm chứng của Chuyên gia (vang/ket_qua_chuyen_gia.json) -> assets
[ -f "$HERE/../../vang/ket_qua_chuyen_gia.json" ] && cp "$HERE/../../vang/ket_qua_chuyen_gia.json" "$HERE/assets/chuyen_gia_kiem_chung.json"
aapt package -f -M "$W/AndroidManifest.xml" -S "$HERE/res" -A "$HERE/assets" -I "$ANDROID_JAR" -F "$W/app.unsigned.apk"
(cd "$W/dex" && aapt add "$W/app.unsigned.apk" classes.dex >/dev/null)
zipalign -f -p 4 "$W/app.unsigned.apk" "$W/app.aligned.apk"
echo "[5/5] Ký"
if [ ! -f "$KEYSTORE" ]; then
  mkdir -p "$(dirname "$KEYSTORE")"
  keytool -genkeypair -keystore "$KEYSTORE" -storepass "$KS_PASS" -keypass "$KS_PASS" -alias quet6 -keyalg RSA \
    -keysize 2048 -validity 10000 -dname "CN=Binance 6 tieu chi, O=Ca nhan, C=VN" 2>&1 | grep -v "Picked up" || true
fi
APK="$OUT/Binance6TieuChi_${VERSION}.apk"
apksigner sign --ks "$KEYSTORE" --ks-pass "pass:$KS_PASS" --ks-key-alias quet6 --v1-signing-enabled true \
  --v2-signing-enabled true --out "$APK" "$W/app.aligned.apk" 2>&1 | grep -v "Picked up" || true
apksigner verify -v "$APK" 2>&1 | grep -E "Verifies|v1|v2" | grep -v "Picked up" | head -4
echo "Đã tạo $APK ($(du -h "$APK" | cut -f1))"
