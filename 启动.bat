@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
title ThreeKingdoms Launcher
python run.py boot
echo.
echo ==========================================
pause
