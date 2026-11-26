@echo off
chcp 65001 >nul
title Kiem tra tai khoan Binance cho Bot
cd /d "%~dp0"
if exist "%~dp0..\python\python.exe" (set "PY=%~dp0..\python\python.exe") else (call _setup.bat || exit /b 1 & set "PY=.venv\Scripts\python.exe")
set FLAG=
set /p XN="Neu config.yaml dang o mode: live (TIEN THAT), go TIENTHAT de xac nhan, nguoc lai bam Enter: "
if /i "%XN%"=="TIENTHAT" set FLAG=--xac-nhan-tien-that
"%PY%" bot.py kiem-tra %FLAG%
echo.
pause
