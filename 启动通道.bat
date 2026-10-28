@echo off
REM ============================================================
REM  One-click launcher for the game debug channel.
REM  This file is pure ASCII ON PURPOSE: cmd parses batch files
REM  using the OEM codepage, so non-ASCII text gets mangled and
REM  "start" fails silently (window flashes and dies).
REM ============================================================
chcp 65001 >nul
cd /d "%~dp0代码"

where python >nul 2>&1
if errorlevel 1 (
  echo [ERROR] python not found in PATH. Try: python -V
  pause
  exit /b 1
)

python start_channel.py
echo.
pause
