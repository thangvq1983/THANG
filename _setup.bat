@echo off
REM Tao moi truong Python rieng (.venv) va cai/cap nhat thu vien khi can
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Dang cai dat lan dau - chi can 1 lan...
  where py >nul 2>nul && (py -3 -m venv .venv) || (python -m venv .venv)
)
if not exist ".venv\Scripts\python.exe" (
  echo [LOI] Khong tim thay Python. Hay cai Python 3.10+ tu https://www.python.org/downloads/ va tick "Add python.exe to PATH".
  pause
  exit /b 1
)
fc /b requirements.txt ".venv\req_da_cai.txt" >nul 2>nul && goto :eof
echo Dang cai/cap nhat thu vien...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo [LOI] Cai thu vien that bai. Kiem tra ket noi mang roi chay lai.
  pause
  exit /b 1
)
copy /y requirements.txt ".venv\req_da_cai.txt" >nul
