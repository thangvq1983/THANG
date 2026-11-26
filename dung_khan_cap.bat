@echo off
chcp 65001 >nul
title DUNG KHAN CAP - Bot SHORT
cd /d "%~dp0"
if exist "%~dp0..\python\python.exe" (set "PY=%~dp0..\python\python.exe") else (call _setup.bat || exit /b 1 & set "PY=.venv\Scripts\python.exe")
type nul > STOP
echo Da tao file STOP: bot NGUNG VAO LENH MOI.
echo.
echo Ban co muon DONG TAT CA vi the va HUY moi lenh cho khong?
echo   - Go  DONG  de dong theo che do trong config.yaml (dry_run / testnet)
echo   - Go  TIENTHAT  de dong tren tai khoan THAT (khi config ghi mode: live)
echo   - Bam Enter de chi dung vao lenh moi
set /p CHON="Lua chon: "
if /i "%CHON%"=="DONG" "%PY%" bot.py dong-tat-ca
if /i "%CHON%"=="TIENTHAT" "%PY%" bot.py dong-tat-ca --xac-nhan-tien-that
echo.
echo Muon bot vao lenh tro lai: xoa file STOP trong thu muc nay.
pause
