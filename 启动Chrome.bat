@echo off
chcp 65001 >nul
setlocal
title 极品三国志 - Chrome 调试通道 9222

REM ============================================================
REM   双击本文件 = 启动带 CDP 调试端口的 Chrome
REM   关闭本窗口不影响 Chrome，Chrome 起起来后本窗口可关
REM ============================================================

REM --- 可改区 ---------------------------------------------------
REM 游戏网页地址：填一次就行，之后浏览器会记住（--restore-last-session）
set "GAME_URL="
REM 窗口大小 / 位置（逻辑像素，2xx% 缩放下按 CSS 像素算）
set "WIN_SIZE=560,940"
set "WIN_POS=120,20"
REM -------------------------------------------------------------

set "CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" (
    echo [X] 找不到 chrome.exe，请手动改本文件里的 CHROME 路径
    pause
    exit /b 1
)

REM 独立配置目录：Chrome 136+ 用默认配置目录时调试端口会被忽略，必须独立
set "PROFILE=%~dp0Chrome调试配置"
if not exist "%PROFILE%" mkdir "%PROFILE%"

echo ============================================================
echo   调试端口 : 9222
echo   配置目录 : %PROFILE%
echo   游戏地址 : %GAME_URL%
echo ============================================================
echo.

start "" "%CHROME%" ^
 --remote-debugging-port=9222 ^
 --remote-allow-origins=* ^
 --user-data-dir="%PROFILE%" ^
 --no-first-run ^
 --no-default-browser-check ^
 --restore-last-session ^
 --window-size=%WIN_SIZE% ^
 --window-position=%WIN_POS% ^
 %GAME_URL%

echo 等待 9222 端口就绪 ...
set /a n=0
:wait
set /a n+=1
curl -s --noproxy "*" --max-time 1 http://127.0.0.1:9222/json/version >nul 2>&1
if not errorlevel 1 goto ok
if %n% geq 20 goto fail
timeout /t 1 >nul
goto wait

:ok
echo.
echo [OK] 9222 已就绪。等游戏画面加载完，跟我说【开了】。
echo      自检：浏览器打开 http://127.0.0.1:9222/json/version 能看到 JSON
goto end

:fail
echo.
echo [!] 9222 没起来，常见原因：
echo     1) 这个配置目录已有一个 Chrome 在跑（没带调试参数）→
echo        把那个 Chrome 窗口全关掉，再双击本 bat
echo     2) 杀软/代理拦了本地端口
echo     3) 参数被覆盖：检查本文件 CHROME 路径是否是真正的 chrome.exe

:end
echo.
echo 注意：Chrome 和游戏标签不用关，下一轮 AI 直接热连接。
pause
