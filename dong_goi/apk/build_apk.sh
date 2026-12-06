#!/usr/bin/env bash
# Dựng file APK "Coin Nóng" cho Android (không cần Android Studio / Gradle).
# Cần (Ubuntu/Debian): sudo apt-get install aapt dalvik-exchange android-sdk-platform-23 apksigner zipalign openjdk-17-jdk-headless python3
# Khoá ký: biến KEYSTORE (mặc định ~/.quet6/quet6.jks – tự tạo nếu chưa có). GIỮ file này để các bản sau cài đè được.
# Dùng:  bash dong_goi/apk/build_apk.sh      -> dong_goi/dist/CoinNong_<VERSION>.apk
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$(cd "$HERE/../.." && pwd)"
VERSION="${VERSION:-2.3.1}"
CODE="${VERSION_CODE:-231}"
OUT="${OUT:-$HERE/../dist}"
ANDROID_JAR="${ANDROID_JAR:-/usr/lib/android-sdk/platforms/android-23/android.jar}"
KEYSTORE="${KEYSTORE:-$HOME/.quet6/quet6.jks}"
KS_PASS="${KS_PASS:-quet6-android}"
W="$(mktemp -d)"
trap 'rm -rf "$W"' EXIT
mkdir -p "$W/gen" "$W/obj" "$W/dex" "$W/assets" "$OUT"

sed -e "s/android:versionCode=\"[0-9]*\"/android:versionCode=\"$CODE\"/" \
    -e "s/android:versionName=\"[^\"]*\"/android:versionName=\"$VERSION\"/" "$HERE/AndroidManifest.xml" > "$W/AndroidManifest.xml"
grep -q "PHIEN_BAN = \"$VERSION\"" "$HERE/src/vn/thang/coinnong/engine/Core.java" || { echo "Core.PHIEN_BAN khác $VERSION – dừng"; exit 1; }

echo "[1/6] Giao diện + dữ liệu kiểm chứng -> assets"
(cd "$SRC" && python3 -c "import sys; sys.path.insert(0, '.'); from giao_dien.san import PAGE; open(sys.argv[1], 'w', encoding='utf-8').write(PAGE)" "$W/assets/index.html")
cp "$SRC/giao_dien/lwc.js" "$SRC/icon.png" "$W/assets/"
for f in thong_ke mo_hinh_sap_nong oi_kiem_chung giam_sau_kiem_chung ket_luan_kiem_chung tin_tuc_kiem_chung; do cp "$SRC/coin_nong/$f.json" "$W/assets/"; done

echo "[2/6] Tài nguyên (aapt)"
aapt package -f -m -J "$W/gen" -M "$W/AndroidManifest.xml" -S "$HERE/res" -I "$ANDROID_JAR"
echo "[3/6] Biên dịch Java"
find "$HERE/src" "$W/gen" -name '*.java' > "$W/srcs.txt"
if ! javac -encoding UTF-8 -source 8 -target 8 -Xlint:-options -bootclasspath "$ANDROID_JAR" -classpath "$ANDROID_JAR" \
  -d "$W/obj" @"$W/srcs.txt" 2> "$W/javac.log"; then
  grep -v "Picked up" "$W/javac.log"; echo "LỖI BIÊN DỊCH – dừng"; exit 1
fi
for c in MainActivity CoinService BootReceiver engine/Core engine/MayChu engine/ThiTruong engine/KetLuan engine/GiamSau; do
  test -f "$W/obj/vn/thang/coinnong/$c.class" || { echo "Thiếu $c.class – dừng"; exit 1; }
done
echo "[4/6] Chuyển sang mã Android (dex)"
dalvik-exchange --dex --min-sdk-version=24 --output="$W/dex/classes.dex" "$W/obj"
echo "[5/6] Đóng gói"
aapt package -f -M "$W/AndroidManifest.xml" -S "$HERE/res" -A "$W/assets" -0 json -I "$ANDROID_JAR" -F "$W/app.unsigned.apk"
(cd "$W/dex" && aapt add "$W/app.unsigned.apk" classes.dex >/dev/null)
zipalign -f -p 4 "$W/app.unsigned.apk" "$W/app.aligned.apk"
echo "[6/6] Ký"
if [ ! -f "$KEYSTORE" ]; then
  mkdir -p "$(dirname "$KEYSTORE")"
  keytool -genkeypair -keystore "$KEYSTORE" -storepass "$KS_PASS" -keypass "$KS_PASS" -alias quet6 -keyalg RSA \
    -keysize 2048 -validity 10000 -dname "CN=Coin Nong, O=Ca nhan, C=VN" 2>&1 | grep -v "Picked up" || true
fi
APK="$OUT/CoinNong_${VERSION}.apk"
apksigner sign --ks "$KEYSTORE" --ks-pass "pass:$KS_PASS" --ks-key-alias quet6 --v1-signing-enabled true \
  --v2-signing-enabled true --out "$APK" "$W/app.aligned.apk" 2>&1 | grep -v "Picked up" || true
apksigner verify -v "$APK" 2>&1 | grep -E "Verifies|v1|v2" | grep -v "Picked up" | head -4
echo "Đã tạo $APK ($(du -h "$APK" | cut -f1))"
