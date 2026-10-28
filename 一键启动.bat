@echo off
REM ============================================================
REM  One-click launcher: debug channel + resident service + live terminal.
REM  Keep pure ASCII: cmd parses .bat with OEM codepage.
REM ============================================================
chcp 65001 >nul
cd /d "%~dp0"
title 极品三国志 - 一键启动

echo.
echo   ==========================================
echo      极品三国志 - 一键启动
echo   ==========================================
echo.

echo   [1/3] 调试通道 ...
start "调试通道(别关)" cmd /k "cd /d %~dp0代码 && chcp 65001 >nul && python start_channel.py"

echo   [2/3] 常驻服务 ... (最小化)
start "常驻服务(别关)" /min cmd /k "cd /d %~dp0代码 && chcp 65001 >nul && python 挂.py"

echo   [3/3] 实时进度终端 ...
start "实时进度" cmd /k "cd /d %~dp0代码 && chcp 65001 >nul && python 终端.py"

echo.
echo   三个窗口都开好了：
echo     1) 调试通道(别关)   等它打印 connected
echo     2) 常驻服务(别关)   最小化在任务栏，会自己等通道
echo     3) 实时进度         看这个窗口
echo.
echo   接着：回微信进入小程序。连上后终端就开始滚动每一步。
echo.
pause
