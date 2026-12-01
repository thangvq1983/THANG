@echo off
chcp 65001 >nul
cd /d "%~dp0"
set /p SYM=Nhap ten coin (vd SOLUSDT): 
if exist "..\python\python.exe" ("..\python\python.exe" collect.py --symbol %SYM%) else (python collect.py --symbol %SYM%)
pause
