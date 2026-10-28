@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
title Daily Tasks
python run.py 日常
echo.
echo ========================================
echo  Done. Rows marked [x] failed - reason is printed after them.
echo ========================================
pause
