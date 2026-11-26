@echo off
chcp 65001 >nul
title Bot SHORT - TESTNET (tien ao)
cd /d "%~dp0"
if exist "%~dp0..\python\python.exe" (set "PY=%~dp0..\python\python.exe") else (call _setup.bat || exit /b 1 & set "PY=.venv\Scripts\python.exe")
if not exist ".env" (echo [LOI] Chua co file .env. Chep .env.example thanh .env va dien BINANCE_TESTNET_API_KEY / SECRET. & pause & exit /b 1)
"%PY%" bot.py chay --che-do testnet
echo.
pause
