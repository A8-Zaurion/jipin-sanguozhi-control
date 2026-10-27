@echo off
chcp 65001 >nul
title 极品三国志 - 一键起通道
cd /d "%~dp0"

echo ============================================================
echo   一键起通道（两件事：守护注入 + 下游客户端）
echo ============================================================
echo.
echo   顺序：
echo     1. 本脚本会开两个窗口（服务 / 客户端），都别关
echo     2. 等服务窗口出现  "you can now open any miniapps"
echo     3. 然后去微信打开游戏（点桌面快捷方式或微信里的游戏入口）
echo     4. 服务窗口出现  "miniapp client connected" 就是通了
echo.
echo   通了之后回来跟我说一声，我跑 日常.py
echo ============================================================
echo.

start "三国-服务(守护)" cmd /k python 守护.py 3
timeout /t 2 >nul
start "三国-客户端" cmd /k python 客户端.py 36000

echo 两个窗口已启动。本窗口可以关掉。
timeout /t 5 >nul
