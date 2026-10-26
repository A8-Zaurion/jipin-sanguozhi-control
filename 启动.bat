@echo off
chcp 65001 >nul
title 极品三国志 - 调试通道
cd /d "%~dp0WMPFDebugger"

echo ============================================================
echo    WMPFDebugger 调试通道
echo ============================================================
echo.
echo   启动后按顺序做：
echo     1. 等下面出现  "you can now open any miniapps"
echo     2. 回到微信，点游戏右上角 ···   →  重新进入小程序
echo     3. 看到  "miniapp client connected"  就是通了
echo.
echo   本窗口要保持开着，关掉就断线。
echo.
echo   注意：每次「重新进入小程序」微信都会重建进程，
echo         本服务也要重启一次，否则 hook 会丢。
echo ============================================================
echo.

npx tsx src/index.ts --auto-detect --debug-frida

echo.
echo 服务已退出。按任意键关闭...
pause >nul
