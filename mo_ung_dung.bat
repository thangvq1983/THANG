@echo off
REM Mo ung dung Binance Scanner (giao dien trinh duyet, khong hien cua so den)
cd /d "%~dp0"
call _setup.bat || exit /b 1
start "" ".venv\Scripts\pythonw.exe" app.py
