@echo off
REM ============================================================
REM  One-click launcher for the game debug channel.
REM  This file is pure ASCII ON PURPOSE: cmd parses batch files
REM  using the OEM codepage (936), so non-ASCII text here gets
REM  mangled and "start" fails silently (window flashes and dies).
REM  All Chinese output is printed by start_channel.py.
REM ============================================================
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
  echo [ERROR] python not found in PATH. Try: python -V
  pause
  exit /b 1
)

python start_channel.py
echo.
pause
