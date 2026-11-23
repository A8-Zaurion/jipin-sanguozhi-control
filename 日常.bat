@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
title ThreeKingdoms Daily
rem  Only one entry: the AI calls exactly the same command (python run.py daily).
rem  Old five separate lines are gone -- step order lives in the daily_all module.
python run.py daily
echo.
echo ========================================
echo  Done. Ledger: python run.py log
echo ========================================
pause
