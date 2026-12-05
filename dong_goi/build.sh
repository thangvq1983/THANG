#!/usr/bin/env bash
# Dựng bộ cài Windows CoinNong_Setup_<VERSION>.exe và bản portable (.zip) từ Linux/WSL.
# Cần: python3 + pip, makensis (gói nsis), curl, unzip, zip, Pillow.   Dùng:  bash dong_goi/build.sh
set -euo pipefail

VERSION="${VERSION:-2.0.0}"
PYVER="${PYVER:-3.12.10}"                      # Python cho Windows lấy từ gói NuGet chính thức "python"
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$(cd "$HERE/.." && pwd)"
WORK="${WORK:-$HERE/build}"
DIST="$HERE/dist"
STAGE="$WORK/stage_cn"

echo "== Dựng Coin Nóng $VERSION (Python $PYVER) =="
mkdir -p "$WORK" "$DIST"
rm -rf "$STAGE"
mkdir -p "$STAGE/app" "$STAGE/python"

# 1) Python cho Windows 64-bit
NUPKG="$WORK/python.$PYVER.nupkg"
[ -f "$NUPKG" ] || curl -fsSL -o "$NUPKG" "https://api.nuget.org/v3-flatcontainer/python/$PYVER/python.$PYVER.nupkg"
rm -rf "$WORK/nupkg" && mkdir -p "$WORK/nupkg"
unzip -q "$NUPKG" -d "$WORK/nupkg"
cp -r "$WORK/nupkg/tools/." "$STAGE/python/"
rm -rf "$STAGE/python/include" "$STAGE/python/libs" "$STAGE/python/Lib/ensurepip" "$STAGE/python/Lib/venv" "$STAGE/python/Lib/test" \
       "$STAGE/python/Lib/idlelib" "$STAGE/python/Lib/tkinter" "$STAGE/python/tcl" "$STAGE/python/Lib/turtledemo"
find "$STAGE/python" -name "__pycache__" -type d -prune -exec rm -rf {} +

# 2) Thư viện (bản Windows)
PYMM="$(echo "$PYVER" | cut -d. -f1,2)"
python3 -m pip install -q --no-compile --target "$STAGE/python/Lib/site-packages" \
  --platform win_amd64 --python-version "$PYMM" --implementation cp --only-binary=:all: -r "$SRC/requirements.txt"
find "$STAGE/python/Lib/site-packages" -name "__pycache__" -type d -prune -exec rm -rf {} +

# 3) Mã nguồn
cp "$SRC"/*.py "$SRC/README.md" "$SRC/requirements.txt" "$SRC/icon.png" "$SRC/.env.example" "$STAGE/app/"
mkdir -p "$STAGE/app/coin_nong/tests" "$STAGE/app/giao_dien" "$STAGE/app/tests" "$STAGE/app/google"
cp "$SRC"/coin_nong/*.py "$SRC"/coin_nong/*.json "$SRC"/coin_nong/*.md "$STAGE/app/coin_nong/"
cp "$SRC"/coin_nong/tests/*.py "$SRC"/coin_nong/tests/*.json "$STAGE/app/coin_nong/tests/"
cp "$SRC"/giao_dien/*.py "$SRC/giao_dien/lwc.js" "$SRC/giao_dien/LICENSE_lightweight-charts.txt" "$STAGE/app/giao_dien/"
cp "$SRC"/tests/*.py "$STAGE/app/tests/"
cp "$SRC"/google/*.gs "$STAGE/app/google/"

# 4) Hướng dẫn HTML
python3 -m pip install -q --target "$WORK/buildtools" markdown >/dev/null
PYTHONPATH="$WORK/buildtools" python3 - "$SRC/README.md" "$STAGE/app/HUONG_DAN.html" <<'PY'
import sys, markdown
src, out = sys.argv[1], sys.argv[2]
body = markdown.markdown(open(src, encoding="utf-8").read(), extensions=["tables", "fenced_code"])
css = """body{font:15px/1.65 'Segoe UI',system-ui,sans-serif;max-width:900px;margin:30px auto;padding:0 18px;color:#eaecef;background:#0b0e11}
h1{font-size:28px;color:#f0b90b}h2{margin-top:32px;border-bottom:1px solid #262b33;padding-bottom:4px}table{border-collapse:collapse;width:100%;margin:10px 0}
th,td{border:1px solid #262b33;padding:6px 9px;text-align:left;vertical-align:top}th{background:#1b1f24}a{color:#f0b90b}
code,pre{background:#1b1f24;border-radius:6px}code{padding:1px 5px}pre{padding:10px;overflow:auto}blockquote{border-left:4px solid #f0b90b;margin:0;padding:4px 14px;background:#1b1f24}"""
open(out, "w", encoding="utf-8").write(f"<!doctype html><html lang=vi><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
                                       f"<title>Hướng dẫn – Coin Nóng</title><style>{css}</style><body>{body}</body></html>")
PY

# 5) Biểu tượng
python3 "$HERE/make_icon.py" "$STAGE/CoinNong.ico" >/dev/null

# 6) Bộ cài
makensis -V2 -DVERSION="$VERSION" -DSTAGE="$STAGE" -DOUTDIR="$DIST" "$HERE/installer.nsi"

# 7) Bản portable
PORT="$WORK/CoinNong_Portable"
rm -rf "$PORT" && mkdir -p "$PORT"
cp -r "$STAGE/python" "$STAGE/app" "$STAGE/CoinNong.ico" "$PORT/"
printf '@echo off\r\ncd /d "%%~dp0app"\r\nstart "" "..\\python\\pythonw.exe" "app.py"\r\n' > "$PORT/Mo Coin Nong.bat"
(cd "$WORK" && rm -f "$DIST/CoinNong_Portable_$VERSION.zip" && zip -qr "$DIST/CoinNong_Portable_$VERSION.zip" "CoinNong_Portable")
ls -la "$DIST"/CoinNong_*"$VERSION"*
echo "== Xong =="
