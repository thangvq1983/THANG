#!/usr/bin/env bash
# Dựng gói cho Android (Termux): dong_goi/dist/BinanceScanner_Android_<VERSION>.zip + cai_dat_android.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$(dirname "$HERE")"
VERSION="${VERSION:-1.25.0}"
OUT="$HERE/dist"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$OUT" "$STAGE/android"
cp "$SRC"/*.py "$SRC/config_default.yaml" "$SRC/README.md" "$SRC/requirements.txt" "$SRC/.env.example" \
   "$SRC/icon.png" "$STAGE/"
cp "$SRC"/android/*.sh "$STAGE/android/"
mkdir -p "$STAGE/google" && cp "$SRC"/google/*.gs "$STAGE/google/"
mkdir -p "$STAGE/longshort/modules" "$STAGE/longshort/tests"
cp "$SRC"/longshort/*.py "$STAGE/longshort/"
cp "$SRC"/longshort/modules/*.py "$STAGE/longshort/modules/"
cp "$SRC"/longshort/tests/*.py "$STAGE/longshort/tests/"
[ -f "$SRC/longshort/hieu_chuan.json" ] && cp "$SRC/longshort/hieu_chuan.json" "$STAGE/longshort/"
cp "$SRC/longshort/config.yaml" "$STAGE/longshort/config.mau.yaml"
mkdir -p "$STAGE/collector/tests"
cp "$SRC"/collector/*.py "$SRC/collector/README.md" "$STAGE/collector/"
cp "$SRC"/collector/tests/*.py "$STAGE/collector/tests/"
cp "$SRC/collector/config.yaml" "$STAGE/collector/config.mau.yaml"   # không ghi đè config.yaml bạn đã sửa
mkdir -p "$STAGE/coin_nong/tests"
cp "$SRC"/coin_nong/*.py "$SRC"/coin_nong/*.json "$SRC/coin_nong/KET_QUA_NGHIEN_CUU.md" "$STAGE/coin_nong/"
cp "$SRC"/coin_nong/tests/*.py "$SRC"/coin_nong/tests/*.json "$STAGE/coin_nong/tests/"
mkdir -p "$STAGE/giao_dien"
cp "$SRC"/giao_dien/*.py "$SRC/giao_dien/lwc.js" "$SRC/giao_dien/LICENSE_lightweight-charts.txt" "$STAGE/giao_dien/"
mkdir -p "$STAGE/vang/tests"
cp "$SRC"/vang/*.py "$SRC/vang/KET_QUA_KIEM_CHUNG.md" "$SRC/vang/ket_qua_kiem_chung.json" "$SRC/vang/ket_qua_chuyen_gia.json" "$STAGE/vang/"
cp "$SRC"/vang/tests/*.py "$STAGE/vang/tests/"
cp "$SRC/vang/config.yaml" "$STAGE/vang/config.mau.yaml"   # không ghi đè config.yaml bạn đã sửa
mkdir -p "$STAGE/quet6/tests"
cp "$SRC"/quet6/*.py "$SRC/quet6/README.md" "$SRC/quet6/requirements.txt" "$STAGE/quet6/"
cp "$SRC"/quet6/tests/*.py "$STAGE/quet6/tests/"
cp "$SRC/quet6/config.yaml" "$STAGE/quet6/config.mau.yaml"   # không ghi đè config.yaml bạn đã sửa
cp "$SRC/lich_mo_khoa.csv" "$STAGE/android/lich_mo_khoa.mau.csv"
rm -f "$OUT/BinanceScanner_Android_$VERSION.zip"
(cd "$STAGE" && zip -q -r -X "$OUT/BinanceScanner_Android_$VERSION.zip" .)
sed "s/^VER=\"\${BS_VER:-[0-9.]*}\"/VER=\"\${BS_VER:-$VERSION}\"/" "$SRC/android/cai_dat_android.sh" > "$OUT/cai_dat_android.sh"
echo "Đã tạo $OUT/BinanceScanner_Android_$VERSION.zip và $OUT/cai_dat_android.sh"
