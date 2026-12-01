@echo off
chcp 65001 >nul
title Thu thap du lieu thi truong
cd /d "%~dp0"
if exist "..\python\python.exe" ("..\python\python.exe" collect.py loop) else (python collect.py loop)
pause
