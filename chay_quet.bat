@echo off
chcp 65001 >nul
title Quet 1 lan
cd /d "%~dp0"
call _setup.bat || exit /b 1
".venv\Scripts\python.exe" scanner.py 
echo.
pause
