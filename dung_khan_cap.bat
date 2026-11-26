@echo off
chcp 65001 >nul
title DUNG KHAN CAP - Bot SHORT
cd /d "%~dp0"
if exist "%~dp0..\python\python.exe" (set "PY=%~dp0..\python\python.exe") else (call _setup.bat || exit /b 1 & set "PY=.venv\Scripts\python.exe")
type nul > STOP
echo Da tao file STOP: bot NGUNG VAO LENH MOI (van canh SL/TP).
echo.
echo   1 = Chi dung vao lenh moi (khong dong gi)
echo   2 = Dong cac lenh DO BOT MO va huy lenh cho cua bot (KHONG dung lenh ban tu mo tay)
echo   3 = Dong MOI vi the trong tai khoan Futures, KE CA LENH TAY cua ban
set /p CHON="Chon 1 / 2 / 3: "
if not "%CHON%"=="2" if not "%CHON%"=="3" goto xong
set FLAG=
set /p XN="Neu config.yaml dang o mode: live (TIEN THAT), go TIENTHAT de xac nhan, nguoc lai bam Enter: "
if /i "%XN%"=="TIENTHAT" set FLAG=--xac-nhan-tien-that
if "%CHON%"=="2" "%PY%" bot.py dong-tat-ca %FLAG%
if "%CHON%"=="3" "%PY%" bot.py dong-tat-ca --ca-lenh-tay %FLAG%
:xong
echo.
echo Muon bot vao lenh tro lai: xoa file STOP trong thu muc nay (hoac bam nut trong ung dung).
pause
