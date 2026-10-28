@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 日常任务
python 代码\任务.py 日常
echo.
echo ----------------------------------------
echo 上面就是这一轮跑完的结果。
echo 有「✗」的行 = 那一步没做成，原因已经写在后面。
pause
