; Bộ cài Coin Nóng (NSIS 3, Unicode) – dựng bằng dong_goi/build.sh (cần STAGE, VERSION, OUTDIR)
Unicode true
!include "MUI2.nsh"
!include "FileFunc.nsh"

!ifndef VERSION
  !define VERSION "2.2.0"
!endif
!define APPNAME "Coin Nóng"
!define APPKEY  "CoinNong"
!define UNINSTKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPKEY}"
!define PORT "8687"

Name "${APPNAME}"
OutFile "${OUTDIR}\CoinNong_Setup_${VERSION}.exe"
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
VIAddVersionKey /LANG=0 "LegalCopyright" "Công cụ đọc dữ liệu công khai – không phải khuyến nghị đầu tư"

!define MUI_ICON "${STAGE}\CoinNong.ico"
!define MUI_UNICON "${STAGE}\CoinNong.ico"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Cài đặt ${APPNAME} ${VERSION}"
!define MUI_WELCOMEPAGE_TEXT "Theo dõi coin TĂNG NÓNG trên Binance Futures: sắp nóng, đang nóng, đã nóng, tin niêm yết / hủy niêm yết, OI và lực mua bán – kèm biểu đồ nến và số liệu kiểm chứng.$\r$\n$\r$\nChỉ đọc dữ liệu công khai, KHÔNG cần API key, KHÔNG đặt lệnh. Không cần quyền quản trị. Đã kèm sẵn Python.$\r$\n$\r$\nNếu máy có bản Binance Futures Scanner cũ, bộ cài sẽ tắt nó, bỏ tự khởi động của nó và chép sẵn cài đặt Telegram sang.$\r$\n$\r$\nĐây là công cụ tham khảo, không phải khuyến nghị đầu tư."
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

!macro StopApp
  nsExec::ExecToLog 'powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Invoke-WebRequest -UseBasicParsing -Method POST -TimeoutSec 3 -Uri http://127.0.0.1:${PORT}/api/thoat | Out-Null } catch {}"'
  Pop $0
  Sleep 800
  nsExec::ExecToLog 'powershell -NoProfile -ExecutionPolicy Bypass -Command "$$d = [IO.Path]::GetFullPath(\"$INSTDIR\python\"); Get-CimInstance Win32_Process | Where-Object { $$_.ExecutablePath -and $$_.ExecutablePath.StartsWith($$d, [StringComparison]::OrdinalIgnoreCase) } | ForEach-Object { Stop-Process -Id $$_.ProcessId -Force -ErrorAction SilentlyContinue }"'
  Pop $0
  Sleep 500
!macroend

Section "Chương trình" SecMain
  SectionIn RO
  !insertmacro StopApp
  ; bản cũ Binance Futures Scanner: tắt và bỏ tự khởi động (không xóa file – gỡ bằng Settings > Apps nếu muốn)
  nsExec::ExecToLog 'powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Invoke-WebRequest -UseBasicParsing -Method POST -TimeoutSec 3 -Uri http://127.0.0.1:8686/api/quit | Out-Null } catch {}"'
  Pop $0
  Delete "$SMSTARTUP\Binance Futures Scanner.lnk"
  Delete "$SMSTARTUP\Binance Futures Scanner (bảng tín hiệu).lnk"
  StrCpy $0 "moi"
  IfFileExists "$INSTDIR\app\app.py" 0 +2
    StrCpy $0 "capnhat"
  IfFileExists "$INSTDIR\app\cau_hinh.json" 0 +2
    StrCpy $0 "capnhat"

  RMDir /r "$INSTDIR\python"
  SetOutPath "$INSTDIR\python"
  File /r "${STAGE}\python\*.*"

  RMDir /r "$INSTDIR\app\coin_nong"
  RMDir /r "$INSTDIR\app\giao_dien"
  RMDir /r "$INSTDIR\app\tests"
  RMDir /r "$INSTDIR\app\__pycache__"
  Delete "$INSTDIR\app\*.py"
  SetOutPath "$INSTDIR\app"
  File /r "${STAGE}\app\*.*"

  ; chép cài đặt Telegram / Google Calendar từ bản cũ (nếu chưa có)
  IfFileExists "$INSTDIR\app\.env" +3 0
    IfFileExists "$LOCALAPPDATA\BinanceScanner\app\.env" 0 +2
      CopyFiles /SILENT "$LOCALAPPDATA\BinanceScanner\app\.env" "$INSTDIR\app\.env"

  SetOutPath "$INSTDIR"
  File "${STAGE}\CoinNong.ico"

  SetOutPath "$INSTDIR\app"
  CreateShortcut "$DESKTOP\${APPNAME}.lnk" "$INSTDIR\python\pythonw.exe" '"$INSTDIR\app\app.py"' "$INSTDIR\CoinNong.ico" 0
  StrCmp $0 "capnhat" +2 0
    CreateShortcut "$SMSTARTUP\Coin Nong.lnk" "$INSTDIR\python\pythonw.exe" '"$INSTDIR\app\app.py" --nen' "$INSTDIR\CoinNong.ico" 0
  CreateDirectory "$SMPROGRAMS\${APPNAME}"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\${APPNAME}.lnk" "$INSTDIR\python\pythonw.exe" '"$INSTDIR\app\app.py"' "$INSTDIR\CoinNong.ico" 0
  CreateShortcut "$SMPROGRAMS\${APPNAME}\Hướng dẫn sử dụng.lnk" "$INSTDIR\app\HUONG_DAN.html"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\Gỡ cài đặt.lnk" "$INSTDIR\Uninstall.exe"

  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\${APPKEY}" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTKEY}" "DisplayName" "${APPNAME}"
  WriteRegStr HKCU "${UNINSTKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNINSTKEY}" "Publisher" "Coin Nóng"
  WriteRegStr HKCU "${UNINSTKEY}" "DisplayIcon" "$INSTDIR\CoinNong.ico"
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
  Delete "$SMSTARTUP\Coin Nong.lnk"
  RMDir /r "$SMPROGRAMS\${APPNAME}"
  RMDir /r "$INSTDIR\python"
  RMDir /r "$INSTDIR\app\coin_nong"
  RMDir /r "$INSTDIR\app\giao_dien"
  RMDir /r "$INSTDIR\app\tests"
  RMDir /r "$INSTDIR\app\google"
  RMDir /r "$INSTDIR\app\__pycache__"
  Delete "$INSTDIR\app\*.py"
  Delete "$INSTDIR\app\README.md"
  Delete "$INSTDIR\app\HUONG_DAN.html"
  Delete "$INSTDIR\app\requirements.txt"
  Delete "$INSTDIR\app\.env.example"
  Delete "$INSTDIR\app\icon.png"
  Delete "$INSTDIR\CoinNong.ico"
  Delete "$INSTDIR\Uninstall.exe"
  DeleteRegKey HKCU "${UNINSTKEY}"
  DeleteRegKey HKCU "Software\${APPKEY}"
  MessageBox MB_YESNO|MB_ICONQUESTION "Xóa luôn cài đặt của bạn?$\r$\n(cau_hinh.json, .env chứa Telegram, thư mục du_lieu)$\r$\n$\r$\nChọn 'No' để giữ lại, dùng tiếp khi cài lại." /SD IDNO IDNO keep
    RMDir /r "$INSTDIR\app\du_lieu"
    Delete "$INSTDIR\app\cau_hinh.json"
    Delete "$INSTDIR\app\.env"
  keep:
  RMDir "$INSTDIR\app"
  RMDir "$INSTDIR"
SectionEnd
