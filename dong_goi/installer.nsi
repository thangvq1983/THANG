; Bộ cài Binance Futures Scanner (NSIS 3, Unicode)
; Dựng bằng dong_goi/build.sh – cần biến STAGE (thư mục đã chuẩn bị) và VERSION.
Unicode true
!include "MUI2.nsh"
!include "FileFunc.nsh"

!ifndef VERSION
  !define VERSION "1.25.0"
!endif
!define APPNAME "Binance Futures Scanner"
!define APPKEY  "BinanceScanner"
!define UNINSTKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPKEY}"

Name "${APPNAME}"
OutFile "${OUTDIR}\BinanceScanner_Setup_${VERSION}.exe"
InstallDir "$LOCALAPPDATA\${APPKEY}"
InstallDirRegKey HKCU "Software\${APPKEY}" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma
BrandingText "${APPNAME} ${VERSION}"
VIProductVersion "${VERSION}.0"
VIAddVersionKey /LANG=0 "ProductName" "${APPNAME}"
VIAddVersionKey /LANG=0 "FileDescription" "Bộ cài ${APPNAME}"
VIAddVersionKey /LANG=0 "FileVersion" "${VERSION}"
VIAddVersionKey /LANG=0 "ProductVersion" "${VERSION}"
VIAddVersionKey /LANG=0 "LegalCopyright" "Công cụ đọc dữ liệu công khai – không phải lời khuyên đầu tư"

!define MUI_ICON "${STAGE}\BinanceScanner.ico"
!define MUI_UNICON "${STAGE}\BinanceScanner.ico"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Cài đặt ${APPNAME} ${VERSION}"
!define MUI_WELCOMEPAGE_TEXT "Phần mềm quét Binance Futures (USDⓈ-M) tìm coin có dấu hiệu suy yếu (cân nhắc short) và coin có dấu hiệu sắp tăng mạnh (cân nhắc long), kèm kế hoạch vào lệnh.$\r$\n$\r$\nChỉ đọc dữ liệu công khai, KHÔNG cần API key, KHÔNG đặt lệnh.$\r$\n$\r$\nKhông cần quyền quản trị (admin). Đã kèm sẵn Python, không cần cài thêm gì.$\r$\n$\r$\nĐây là công cụ tham khảo, không phải lời khuyên đầu tư."
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION LaunchApp
!define MUI_FINISHPAGE_RUN_TEXT "Mở ${APPNAME} ngay"
!define MUI_FINISHPAGE_SHOWREADME "$INSTDIR\app\HUONG_DAN.html"
!define MUI_FINISHPAGE_SHOWREADME_TEXT "Xem hướng dẫn sử dụng"
!define MUI_FINISHPAGE_SHOWREADME_NOTCHECKED

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Vietnamese"

Function LaunchApp
  SetOutPath "$INSTDIR\app"
  Exec '"$INSTDIR\python\pythonw.exe" "$INSTDIR\app\app.py"'
FunctionEnd

; Tắt ứng dụng nếu đang chạy (để ghi đè được file)
!macro StopApp
  ; 1) nhờ ứng dụng tự thoát (cổng mặc định)
  nsExec::ExecToLog 'powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Invoke-WebRequest -UseBasicParsing -Method POST -TimeoutSec 3 -Uri http://127.0.0.1:8686/api/quit | Out-Null } catch {}"'
  Pop $0
  Sleep 1000
  ; 2) dừng mọi tiến trình Python chạy từ thư mục cài (phòng khi đổi cổng hoặc chạy trùng)
  nsExec::ExecToLog 'powershell -NoProfile -ExecutionPolicy Bypass -Command "$$d = [IO.Path]::GetFullPath(\"$INSTDIR\python\"); Get-CimInstance Win32_Process | Where-Object { $$_.ExecutablePath -and $$_.ExecutablePath.StartsWith($$d, [StringComparison]::OrdinalIgnoreCase) } | ForEach-Object { Stop-Process -Id $$_.ProcessId -Force -ErrorAction SilentlyContinue }"'
  Pop $0
  Sleep 800
!macroend

Section "Chương trình" SecMain
  SectionIn RO
  !insertmacro StopApp
  ; cập nhật (đã cài trước đó) thì KHÔNG bật lại "khởi động cùng Windows" nếu bạn đã tắt
  StrCpy $0 "moi"
  IfFileExists "$INSTDIR\app\app.py" 0 +2
    StrCpy $0 "capnhat"
  ; Python kèm theo: xóa bản cũ để không lẫn thư viện cũ
  RMDir /r "$INSTDIR\python"
  SetOutPath "$INSTDIR\python"
  File /r "${STAGE}\python\*.*"

  SetOutPath "$INSTDIR\app"
  RMDir /r "$INSTDIR\app\__pycache__"
  File "${STAGE}\app\*.py"
  File "${STAGE}\app\config_default.yaml"
  File "${STAGE}\app\README.md"
  File "${STAGE}\app\HUONG_DAN.html"
  File "${STAGE}\app\requirements.txt"
  File "${STAGE}\app\.env.example"
  File "${STAGE}\app\icon.png"
  SetOutPath "$INSTDIR\app\google"
  File "${STAGE}\app\google\*.gs"
  ; bộ quyết định Long/Short (longshort) – giữ nguyên longshort\config.yaml bạn đã sửa khi cập nhật
  SetOutPath "$INSTDIR\app\longshort"
  RMDir /r "$INSTDIR\app\longshort\__pycache__"
  File "${STAGE}\app\longshort\*.py"
  File /nonfatal "${STAGE}\app\longshort\hieu_chuan.json"
  File /nonfatal "${STAGE}\app\longshort\KET_QUA_BACKTEST.md"
  SetOverwrite off
  File "${STAGE}\app\longshort\config.yaml"
  SetOverwrite on
  SetOutPath "$INSTDIR\app\longshort\modules"
  RMDir /r "$INSTDIR\app\longshort\modules\__pycache__"
  File "${STAGE}\app\longshort\modules\*.py"
  SetOutPath "$INSTDIR\app\longshort\tests"
  File "${STAGE}\app\longshort\tests\*.py"
  ; module thu thập dữ liệu thị trường (collector) – giữ nguyên collector\config.yaml bạn đã sửa khi cập nhật
  SetOutPath "$INSTDIR\app\collector"
  RMDir /r "$INSTDIR\app\collector\__pycache__"
  File "${STAGE}\app\collector\*.py"
  File "${STAGE}\app\collector\README.md"
  File "${STAGE}\app\collector\config_mac_dinh.yaml"
  SetOverwrite off
  File "${STAGE}\app\collector\config.yaml"
  SetOverwrite on
  SetOutPath "$INSTDIR\app\collector\tests"
  File "${STAGE}\app\collector\tests\*.py"
  SetOutPath "$INSTDIR\app"
  File "${STAGE}\app\thu_thap_lien_tuc.bat"
  File "${STAGE}\app\thu_thap_mot_coin.bat"
  ; phân tích coin tăng nóng (coin_nong)
  SetOutPath "$INSTDIR\app\coin_nong"
  RMDir /r "$INSTDIR\app\coin_nong\__pycache__"
  File "${STAGE}\app\coin_nong\*.py"
  File "${STAGE}\app\coin_nong\*.json"
  File "${STAGE}\app\coin_nong\KET_QUA_NGHIEN_CUU.md"
  SetOutPath "$INSTDIR\app\coin_nong\tests"
  File "${STAGE}\app\coin_nong\tests\*.py"
  File "${STAGE}\app\coin_nong\tests\*.json"
  ; màn hình giao dịch (biểu đồ nến)
  SetOutPath "$INSTDIR\app\giao_dien"
  RMDir /r "$INSTDIR\app\giao_dien\__pycache__"
  File "${STAGE}\app\giao_dien\*.py"
  File "${STAGE}\app\giao_dien\lwc.js"
  File "${STAGE}\app\giao_dien\LICENSE_lightweight-charts.txt"
  ; bộ phân tích vàng (vang) – giữ nguyên vang\config.yaml bạn đã sửa khi cập nhật
  SetOutPath "$INSTDIR\app\vang"
  RMDir /r "$INSTDIR\app\vang\__pycache__"
  File "${STAGE}\app\vang\*.py"
  File "${STAGE}\app\vang\KET_QUA_KIEM_CHUNG.md"
  File "${STAGE}\app\vang\ket_qua_kiem_chung.json"
  File "${STAGE}\app\vang\ket_qua_chuyen_gia.json"
  File "${STAGE}\app\vang\config_mac_dinh.yaml"
  SetOverwrite off
  File "${STAGE}\app\vang\config.yaml"
  SetOverwrite on
  SetOutPath "$INSTDIR\app\vang\tests"
  File "${STAGE}\app\vang\tests\*.py"
  ; công cụ quét 6 tiêu chí (quet6) – giữ nguyên quet6\config.yaml bạn đã sửa khi cập nhật
  SetOutPath "$INSTDIR\app\quet6"
  RMDir /r "$INSTDIR\app\quet6\__pycache__"
  File "${STAGE}\app\quet6\*.py"
  File "${STAGE}\app\quet6\README.md"
  File "${STAGE}\app\quet6\requirements.txt"
  SetOverwrite off
  File "${STAGE}\app\quet6\config.yaml"
  SetOverwrite on
  SetOutPath "$INSTDIR\app\quet6\tests"
  File "${STAGE}\app\quet6\tests\*.py"
  SetOutPath "$INSTDIR\app"
  File "${STAGE}\app\quet6_mot_lan.bat"
  File "${STAGE}\app\quet6_lap_15_phut.bat"
  SetOutPath "$INSTDIR\app"
  ; bản 1.10 bỏ phần đặt lệnh: xoá file của bot từ bản cũ (không đụng .env / dữ liệu của bạn)
  Delete "$INSTDIR\app\bot.py"
  Delete "$INSTDIR\app\bot_core.py"
  Delete "$INSTDIR\app\bot_store.py"
  Delete "$INSTDIR\app\trader_client.py"
  Delete "$INSTDIR\app\STOP"
  Delete "$INSTDIR\app\chay_bot_*.bat"
  Delete "$INSTDIR\app\dung_khan_cap.bat"
  Delete "$INSTDIR\app\bao_cao_bot.bat"
  Delete "$INSTDIR\app\kiem_tra_tai_khoan.bat"
  ; file người dùng tự sửa: không ghi đè khi nâng cấp
  SetOverwrite off
  File "${STAGE}\app\lich_mo_khoa.csv"
  SetOverwrite on

  SetOutPath "$INSTDIR"
  File "${STAGE}\BinanceScanner.ico"

  ; Lối tắt
  SetOutPath "$INSTDIR\app"
  CreateShortcut "$DESKTOP\${APPNAME}.lnk" "$INSTDIR\python\pythonw.exe" '"$INSTDIR\app\app.py"' "$INSTDIR\BinanceScanner.ico" 0
  ; khởi động cùng Windows: chạy nền + bảng tín hiệu (tắt được bằng nút "Khởi động cùng Windows" trong phần mềm)
  StrCmp $0 "capnhat" +2 0
    CreateShortcut "$SMSTARTUP\${APPNAME}.lnk" "$INSTDIR\python\pythonw.exe" '"$INSTDIR\app\app.py" --khoi-dong' "$INSTDIR\BinanceScanner.ico" 0
  CreateDirectory "$SMPROGRAMS\${APPNAME}"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\${APPNAME}.lnk" "$INSTDIR\python\pythonw.exe" '"$INSTDIR\app\app.py"' "$INSTDIR\BinanceScanner.ico" 0
  CreateShortcut "$SMPROGRAMS\${APPNAME}\Hướng dẫn sử dụng.lnk" "$INSTDIR\app\HUONG_DAN.html"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\Thư mục kết quả.lnk" "$INSTDIR\app\ket_qua"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\Quét 6 tiêu chí (cửa sổ lệnh).lnk" "$INSTDIR\app\quet6_mot_lan.bat" "" "$INSTDIR\BinanceScanner.ico" 0
  CreateShortcut "$SMPROGRAMS\${APPNAME}\Gỡ cài đặt.lnk" "$INSTDIR\Uninstall.exe"
  CreateDirectory "$INSTDIR\app\ket_qua"

  ; Gỡ cài đặt (Settings > Apps)
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\${APPKEY}" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTKEY}" "DisplayName" "${APPNAME}"
  WriteRegStr HKCU "${UNINSTKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNINSTKEY}" "Publisher" "Binance Futures Scanner"
  WriteRegStr HKCU "${UNINSTKEY}" "DisplayIcon" "$INSTDIR\BinanceScanner.ico"
  WriteRegStr HKCU "${UNINSTKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${UNINSTKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINSTKEY}" "NoRepair" 1
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  WriteRegDWORD HKCU "${UNINSTKEY}" "EstimatedSize" "$0"
SectionEnd

Section "Uninstall"
  !insertmacro StopApp
  Delete "$DESKTOP\${APPNAME}.lnk"
  Delete "$SMSTARTUP\${APPNAME}.lnk"
  RMDir /r "$SMPROGRAMS\${APPNAME}"
  RMDir /r "$INSTDIR\python"
  RMDir /r "$INSTDIR\app\__pycache__"
  Delete "$INSTDIR\app\*.py"
  Delete "$INSTDIR\app\config_default.yaml"
  Delete "$INSTDIR\app\README.md"
  Delete "$INSTDIR\app\HUONG_DAN.html"
  Delete "$INSTDIR\app\requirements.txt"
  Delete "$INSTDIR\app\.env.example"
  RMDir /r "$INSTDIR\app\google"
  RMDir /r "$INSTDIR\app\longshort\__pycache__"
  RMDir /r "$INSTDIR\app\longshort\modules"
  RMDir /r "$INSTDIR\app\longshort\tests"
  Delete "$INSTDIR\app\longshort\*.py"
  Delete "$INSTDIR\app\longshort\hieu_chuan.json"
  Delete "$INSTDIR\app\longshort\KET_QUA_BACKTEST.md"
  RMDir /r "$INSTDIR\app\vang\__pycache__"
  RMDir /r "$INSTDIR\app\vang\tests"
  Delete "$INSTDIR\app\vang\*.py"
  Delete "$INSTDIR\app\vang\KET_QUA_KIEM_CHUNG.md"
  Delete "$INSTDIR\app\vang\ket_qua_kiem_chung.json"
  Delete "$INSTDIR\app\vang\ket_qua_chuyen_gia.json"
  Delete "$INSTDIR\app\vang\config_mac_dinh.yaml"
  Delete "$INSTDIR\app\collector\config_mac_dinh.yaml"
  RMDir /r "$INSTDIR\app\collector\__pycache__"
  RMDir /r "$INSTDIR\app\collector\tests"
  Delete "$INSTDIR\app\collector\*.py"
  Delete "$INSTDIR\app\collector\README.md"
  Delete "$INSTDIR\app\thu_thap_*.bat"
  RMDir /r "$INSTDIR\app\quet6\__pycache__"
  RMDir /r "$INSTDIR\app\quet6\tests"
  Delete "$INSTDIR\app\quet6\*.py"
  Delete "$INSTDIR\app\quet6\README.md"
  Delete "$INSTDIR\app\quet6\requirements.txt"
  Delete "$INSTDIR\app\quet6_*.bat"
  Delete "$INSTDIR\app\icon.png"
  Delete "$INSTDIR\app\chay_bot_*.bat"
  Delete "$INSTDIR\app\dung_khan_cap.bat"
  Delete "$INSTDIR\app\bao_cao_bot.bat"
  Delete "$INSTDIR\app\kiem_tra_tai_khoan.bat"
  Delete "$INSTDIR\BinanceScanner.ico"
  Delete "$INSTDIR\Uninstall.exe"
  DeleteRegKey HKCU "${UNINSTKEY}"
  DeleteRegKey HKCU "Software\${APPKEY}"
  MessageBox MB_YESNO|MB_ICONQUESTION "Xóa luôn dữ liệu của bạn?$\r$\n(lịch sử quét lich_su.db, thư mục kết quả, config.yaml, quet6\config.yaml, lich_mo_khoa.csv)$\r$\n$\r$\nChọn 'No' để giữ lại, dùng tiếp khi cài lại." /SD IDNO IDNO keep
    ; chỉ xóa đúng dữ liệu của phần mềm (không xóa đệ quy cả thư mục cài, phòng khi cài vào thư mục có file khác)
    RMDir /r "$INSTDIR\app\ket_qua"
    Delete "$INSTDIR\app\lich_su.db"
    Delete "$INSTDIR\app\lich_su.db-journal"
    Delete "$INSTDIR\app\config.yaml"
    Delete "$INSTDIR\app\lich_mo_khoa.csv"
    Delete "$INSTDIR\app\.env"
    Delete "$INSTDIR\app\STOP"
    Delete "$INSTDIR\app\da_bao.json"
    Delete "$INSTDIR\app\quet6\config.yaml"
    Delete "$INSTDIR\app\longshort\config.yaml"
    Delete "$INSTDIR\app\lich_su_longshort.db"
    RMDir /r "$INSTDIR\app\ket_qua_longshort"
    RMDir /r "$INSTDIR\app\quet6\ket_qua_6tieuchi"
    Delete "$INSTDIR\app\collector\config.yaml"
    Delete "$INSTDIR\app\vang\config.yaml"
    Delete "$INSTDIR\app\lich_su_vang.db"
    Delete "$INSTDIR\app\lich_su_tai_san_*.db"
    RMDir /r "$INSTDIR\app\ket_qua_vang"
    RMDir /r "$INSTDIR\app\du_lieu_thi_truong"
  keep:
    RMDir "$INSTDIR\app\collector"
    RMDir "$INSTDIR\app\vang"
    RMDir "$INSTDIR\app\longshort"
    RMDir "$INSTDIR\app\quet6"
    RMDir "$INSTDIR\app"
    RMDir "$INSTDIR"
SectionEnd
