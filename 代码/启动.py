# -*- coding: utf-8 -*-
"""
启动.py —— 一键启动的唯一入口（由第一层的 启动.bat 调用）。

它自己判断该开什么，不会重复开：
  1. 游戏通道（62000）不通  → 开调试通道窗口
  2. 常驻服务（62002）没跑  → 开常驻服务窗口（最小化）
  3. 实时进度终端           → 开一个终端窗口

所以「启动.bat」可以反复点，不会开出一堆重复窗口。
"""
import os
import socket
import subprocess
import sys
import time

本目录 = os.path.dirname(os.path.abspath(__file__))
项目目录 = os.path.dirname(本目录)


def 端口通(port, 超时=0.4):
    s = socket.socket()
    s.settimeout(超时)
    try:
        s.connect(("127.0.0.1", port))
        return True
    except Exception:
        return False
    finally:
        s.close()


def 开窗口(标题, 命令, 最小化=False):
    旗 = subprocess.CREATE_NEW_CONSOLE
    if 最小化:
        旗 |= getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen(命令, cwd=本目录, creationflags=旗)
    print("   已打开：%s" % 标题)


def 主():
    print()
    print("  ==========================================")
    print("      极品三国志 - 启动")
    print("  ==========================================")
    print()

    # 1) 游戏调试通道
    if 端口通(62000):
        print("  [1/3] 游戏通道已通（62000），跳过")
    else:
        print("  [1/3] 打开调试通道 …")
        开窗口("调试通道(别关)", ["cmd", "/k", "chcp 65001 >nul && python start_channel.py"])
        print("        等它打印 connected 后再回微信进入小程序")

    # 2) 常驻服务
    if 端口通(62002):
        print("  [2/3] 常驻服务已在跑（62002），跳过")
    else:
        print("  [2/3] 打开常驻服务 …（会最小化到任务栏）")
        开窗口("常驻服务(别关)", ["cmd", "/k", "chcp 65001 >nul && python 挂.py"], 最小化=True)

    # 3) 实时进度
    print("  [3/3] 打开实时进度终端 …")
    开窗口("实时进度", ["cmd", "/k", "chcp 65001 >nul && python 终端.py"])

    print()
    print("  完成。窗口说明：")
    print("    调试通道(别关)  - 连游戏，保持开着")
    print("    常驻服务(别关)  - 最小化在任务栏，别关")
    print("    实时进度        - 看这个窗口就行")
    print()
    print("  下一步：回微信，进入小程序（游戏）。")
    print("          连上后终端会自己开始滚动每一步。")
    print()


if __name__ == "__main__":
    主()
