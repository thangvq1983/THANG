@echo off
chcp 65001 >nul
title Bao cao Bot SHORT
cd /d "%~dp0"
if exist "%~dp0..\python\python.exe" (set "PY=%~dp0..\python\python.exe") else (call _setup.bat || exit /b 1 & set "PY=.venv\Scripts\python.exe")
"%PY%" bot.py bao-cao
echo.
pause
