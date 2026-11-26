@echo off
chcp 65001 >nul
title Theo doi lien tuc moi 15 phut (Ctrl+C de dung)
cd /d "%~dp0"
call _setup.bat || exit /b 1
".venv\Scripts\python.exe" scanner.py --watch
echo.
pause
