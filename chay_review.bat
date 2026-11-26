@echo off
chcp 65001 >nul
title Kiem chung lich su tin hieu
cd /d "%~dp0"
call _setup.bat || exit /b 1
".venv\Scripts\python.exe" scanner.py review
echo.
pause
