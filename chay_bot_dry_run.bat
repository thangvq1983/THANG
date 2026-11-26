@echo off
chcp 65001 >nul
title Bot SHORT - MO PHONG (dry_run, khong dat lenh)
cd /d "%~dp0"
if exist "%~dp0..\python\python.exe" (set "PY=%~dp0..\python\python.exe") else (call _setup.bat || exit /b 1 & set "PY=.venv\Scripts\python.exe")
"%PY%" bot.py chay --che-do dry_run
echo.
pause
