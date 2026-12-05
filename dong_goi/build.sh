#!/usr/bin/env bash
# Dựng bộ cài Windows (BinanceScanner_Setup_<VERSION>.exe) và bản portable (.zip) từ Linux hoặc WSL.
# Cần: python3 + pip, makensis (gói nsis), curl, unzip, zip, Pillow (python3 -m pip install pillow).
# Cách dùng:  bash dong_goi/build.sh            -> kết quả trong dong_goi/dist/
set -euo pipefail

VERSION="${VERSION:-1.26.0}"
PYVER="${PYVER:-3.12.10}"                      # Python cho Windows lấy từ gói NuGet chính thức "python"
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$(cd "$HERE/.." && pwd)"
WORK="${WORK:-$HERE/build}"
DIST="$HERE/dist"
STAGE="$WORK/stage"

echo "== Dựng Binance Futures Scanner $VERSION (Python $PYVER) =="
mkdir -p "$WORK" "$DIST"
rm -rf "$STAGE"
mkdir -p "$STAGE/app" "$STAGE/python"

# 1) Python cho Windows (bản đầy đủ, 64-bit) từ NuGet
NUPKG="$WORK/python.$PYVER.nupkg"
if [ ! -f "$NUPKG" ]; then
  curl -fsSL -o "$NUPKG" "https://api.nuget.org/v3-flatcontainer/python/$PYVER/python.$PYVER.nupkg"
fi
rm -rf "$WORK/nupkg" && mkdir -p "$WORK/nupkg"
unzip -q "$NUPKG" -d "$WORK/nupkg"
cp -r "$WORK/nupkg/tools/." "$STAGE/python/"
# bỏ phần không cần khi chạy
rm -rf "$STAGE/python/include" "$STAGE/python/libs" "$STAGE/python/Lib/ensurepip" "$STAGE/python/Lib/venv"
find "$STAGE/python" -name "__pycache__" -type d -prune -exec rm -rf {} +

# 2) Thư viện (bản Windows) cài thẳng vào site-packages của Python kèm theo
PYMM="$(echo "$PYVER" | cut -d. -f1,2)"
python3 -m pip install -q --no-compile --target "$STAGE/python/Lib/site-packages" \
  --platform win_amd64 --python-version "$PYMM" --implementation cp --only-binary=:all: \
  -r "$SRC/requirements.txt"
find "$STAGE/python/Lib/site-packages" -name "__pycache__" -type d -prune -exec rm -rf {} +

# 3) Mã nguồn ứng dụng
cp "$SRC"/*.py "$SRC/config_default.yaml" "$SRC/lich_mo_khoa.csv" "$SRC/README.md" "$SRC/requirements.txt" "$STAGE/app/"
cp "$SRC/icon.png" "$STAGE/app/"
mkdir -p "$STAGE/app/google" && cp "$SRC"/google/*.gs "$STAGE/app/google/"
cp "$SRC/.env.example" "$STAGE/app/"
# bộ quyết định Long/Short
mkdir -p "$STAGE/app/longshort/modules" "$STAGE/app/longshort/tests"
cp "$SRC"/longshort/*.py "$SRC/longshort/config.yaml" "$STAGE/app/longshort/"
[ -f "$SRC/longshort/hieu_chuan.json" ] && cp "$SRC/longshort/hieu_chuan.json" "$STAGE/app/longshort/"
[ -f "$SRC/longshort/KET_QUA_BACKTEST.md" ] && cp "$SRC/longshort/KET_QUA_BACKTEST.md" "$STAGE/app/longshort/"
cp "$SRC"/longshort/modules/*.py "$STAGE/app/longshort/modules/"
cp "$SRC"/longshort/tests/*.py "$STAGE/app/longshort/tests/"
# module thu thập dữ liệu thị trường (collector) – app tự chạy nền
mkdir -p "$STAGE/app/collector/tests"
cp "$SRC"/collector/*.py "$SRC/collector/config.yaml" "$SRC/collector/README.md" "$STAGE/app/collector/"
cp "$SRC"/collector/tests/*.py "$STAGE/app/collector/tests/"
cp "$SRC/collector/config.yaml" "$STAGE/app/collector/config_mac_dinh.yaml"     # mặc định mới – ghi đè mỗi lần cập nhật
cp "$SRC/thu_thap_lien_tuc.bat" "$SRC/thu_thap_mot_coin.bat" "$STAGE/app/"
# phân tích coin tăng nóng (coin_nong) – thống kê 4.325 lần tăng nóng
mkdir -p "$STAGE/app/coin_nong/tests"
cp "$SRC"/coin_nong/*.py "$SRC"/coin_nong/*.json "$SRC/coin_nong/KET_QUA_NGHIEN_CUU.md" "$STAGE/app/coin_nong/"
cp "$SRC"/coin_nong/tests/*.py "$SRC"/coin_nong/tests/*.json "$STAGE/app/coin_nong/tests/"
# màn hình giao dịch (biểu đồ nến)
mkdir -p "$STAGE/app/giao_dien"
cp "$SRC"/giao_dien/*.py "$SRC/giao_dien/lwc.js" "$SRC/giao_dien/LICENSE_lightweight-charts.txt" "$STAGE/app/giao_dien/"
# bộ phân tích vàng (vang)
mkdir -p "$STAGE/app/vang/tests"
cp "$SRC"/vang/*.py "$SRC/vang/config.yaml" "$SRC/vang/KET_QUA_KIEM_CHUNG.md" "$SRC/vang/ket_qua_kiem_chung.json" "$SRC/vang/ket_qua_chuyen_gia.json" "$STAGE/app/vang/"
cp "$SRC"/vang/tests/*.py "$STAGE/app/vang/tests/"
cp "$SRC/vang/config.yaml" "$STAGE/app/vang/config_mac_dinh.yaml"
# công cụ quét 6 tiêu chí
mkdir -p "$STAGE/app/quet6/tests"
cp "$SRC"/quet6/*.py "$SRC/quet6/config.yaml" "$SRC/quet6/README.md" "$SRC/quet6/requirements.txt" "$STAGE/app/quet6/"
cp "$SRC"/quet6/tests/*.py "$STAGE/app/quet6/tests/"
printf '@echo off\r\nchcp 65001 >nul\r\ntitle Quet 6 tieu chi\r\ncd /d "%%~dp0quet6"\r\n"..\\..\\python\\python.exe" main.py %%*\r\npause\r\n' > "$STAGE/app/quet6_mot_lan.bat"
printf '@echo off\r\nchcp 65001 >nul\r\ntitle Quet 6 tieu chi - lap 15 phut\r\ncd /d "%%~dp0quet6"\r\n"..\\..\\python\\python.exe" main.py --loop 15\r\npause\r\n' > "$STAGE/app/quet6_lap_15_phut.bat"

# 4) Hướng dẫn dạng HTML (mở được bằng trình duyệt)
python3 -m pip install -q --target "$WORK/buildtools" markdown >/dev/null
PYTHONPATH="$WORK/buildtools" python3 - "$SRC/README.md" "$STAGE/app/HUONG_DAN.html" <<'PY'
import sys, markdown
src, out = sys.argv[1], sys.argv[2]
body = markdown.markdown(open(src, encoding="utf-8").read(), extensions=["tables", "fenced_code"])
css = """body{font:15px/1.6 'Segoe UI',system-ui,sans-serif;max-width:900px;margin:30px auto;padding:0 16px;color:#17191c;background:#fff}
h1{font-size:26px}h2{margin-top:32px;border-bottom:1px solid #e3e6ea;padding-bottom:4px}table{border-collapse:collapse;width:100%;margin:10px 0}
th,td{border:1px solid #e3e6ea;padding:6px 9px;text-align:left;vertical-align:top}th{background:#f4f5f7}
code,pre{background:#f4f5f7;border-radius:6px}code{padding:1px 5px}pre{padding:10px;overflow:auto}blockquote{border-left:4px solid #e0a100;margin:0;padding:4px 14px;background:#fff8e6}
@media (prefers-color-scheme:dark){body{background:#111316;color:#e9ebee}th,code,pre{background:#22262b}th,td{border-color:#2c3036}blockquote{background:#3a2c12}}"""
open(out, "w", encoding="utf-8").write(f"<!doctype html><html lang=vi><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
                                       f"<title>Hướng dẫn – Binance Futures Scanner</title><style>{css}</style><body>{body}</body></html>")
PY

# 5) Biểu tượng
PYTHONPATH="${PYTHONPATH:-}" python3 "$HERE/make_icon.py" "$STAGE/BinanceScanner.ico" >/dev/null

# 6) Bộ cài
makensis -V2 -DVERSION="$VERSION" -DSTAGE="$STAGE" -DOUTDIR="$DIST" "$HERE/installer.nsi"

# 7) Bản portable (giải nén là chạy, không cần cài)
PORT="$WORK/BinanceScanner_Portable"
rm -rf "$PORT" && mkdir -p "$PORT"
cp -r "$STAGE/python" "$STAGE/app" "$STAGE/BinanceScanner.ico" "$PORT/"
printf '@echo off\r\ncd /d "%%~dp0app"\r\nstart "" "..\\python\\pythonw.exe" "app.py"\r\n' > "$PORT/Mo Binance Scanner.bat"
printf '@echo off\r\nchcp 65001 >nul\r\ncd /d "%%~dp0app"\r\n"..\\python\\python.exe" scanner.py %%*\r\npause\r\n' > "$PORT/Quet bang dong lenh.bat"
(cd "$WORK" && rm -f "$DIST/BinanceScanner_Portable_$VERSION.zip" && zip -qr "$DIST/BinanceScanner_Portable_$VERSION.zip" "BinanceScanner_Portable")

ls -la "$DIST"
echo "== Xong =="
