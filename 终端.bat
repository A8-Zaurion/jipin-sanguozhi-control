@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 极品三国志 - 实时进度
python 终端.py
if errorlevel 1 pause
