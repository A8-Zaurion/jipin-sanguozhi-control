@echo off
chcp 65001 >nul
cd /d "%~dp0代码"
title 极品三国志 - 实时进度
python 终端.py
echo.
echo 终端已停止。按任意键关闭...
pause >nul
