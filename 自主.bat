@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
title Auto Runner
python run.py 自主
echo.
echo ========================================
echo  Stopped. Check the lines above.
echo ========================================
pause
