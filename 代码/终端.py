# -*- coding: utf-8 -*-
"""
终端.py —— 实时进度终端（左总 2026-10-28 09:14 要求）。

开一个窗口跑它，就能实时看到每一步：
    09:14:03  点舞台(52,607)  [封地主城]  ⇒ 政务页
    09:14:06  找任务入口 → 打开政务
    09:14:09  点舞台(283,518)  [政务页]

窗口标题会实时显示「当前页面 · 步数 · 运行时长」，一眼就知道跑到哪了。
AI 那边只管干活，不用再反复汇报进度。

用法
    python 终端.py          # 从当前开始看（不刷历史）
    python 终端.py 全        # 从头把历史也打出来
"""
import json
import os
import socket
import sys
import time

端口 = 62002

颜色 = {
    "灰": "\033[90m",
    "白": "\033[97m",
    "绿": "\033[92m",
    "黄": "\033[93m",
    "青": "\033[96m",
    "红": "\033[91m",
    "粗": "\033[1m",
    "清": "\033[0m",
}


def 请求(d):
    s = socket.create_connection(("127.0.0.1", 端口), timeout=5)
    try:
        s.sendall((json.dumps(d, ensure_ascii=False) + "\n").encode())
        buf = b""
        while b"\n" not in buf:
            x = s.recv(65536)
            if not x:
                break
            buf += x
    finally:
        s.close()
    return json.loads(buf.split(b"\n", 1)[0].decode("utf-8"))


def 设标题(文本):
    try:
        import ctypes
        ctypes.windll.kernel32.SetConsoleTitleW(文本)
    except Exception:
        pass


def 打行(x, 上页):
    页 = x.get("页") or "?"
    文 = x.get("文本", "")
    变 = 上页 and 上页 != 页
    色 = 颜色["绿"] if 变 else 颜色["白"]
    标记 = "▶" if 变 else "·"
    print("%s%s %s %s%s%s%s"
          % (颜色["灰"], x.get("t", ""), 标记,
             "" if 变 else 颜色["灰"],
             色, 文,
             颜色["清"]), flush=True)


def 主():
    os.system("")          # 让 Windows 控制台识别 ANSI 颜色
    try:
        首 = 请求({"op": "日志", "after": 0})
    except Exception:
        print("常驻进程没在运行。先开一个窗口跑： python 挂.py")
        return

    从头 = len(sys.argv) > 1 and sys.argv[1] in ("全", "all", "--all")
    历史 = 首["日志"] if 从头 else []

    print("%s══ 实时进度 ══  常驻进程已连上（%s）%s" % (颜色["青"], 首["当前"], 颜色["清"]))
    print("%s每一步都会自动打印；页面切换用绿色 ▶ 标出。Ctrl+C 退出。%s\n"
          % (颜色["灰"], 颜色["清"]))
    游标 = 0 if 从头 else 首["下一"]
    上页 = None
    for x in 历史:
        打行(x, 上页)
        上页 = x.get("页")
        游标 = max(游标, x["id"])

    起 = time.time()
    步 = len(历史)
    上次标题 = 0
    断 = 0
    while True:
        try:
            r = 请求({"op": "日志", "after": 游标})
            断 = 0
        except Exception:
            断 += 1
            if 断 == 1:
                print("%s[终端] 常驻进程断开了，等它恢复…（10 秒后放弃）%s" % (颜色["黄"], 颜色["清"]))
            if 断 >= 20:
                print("%s[终端] 放弃。请先 python 挂.py%s" % (颜色["红"], 颜色["清"]))
                return
            time.sleep(0.5)
            continue

        for x in r["日志"]:
            打行(x, 上页)
            上页 = x.get("页")
            步 += 1
            游标 = max(游标, x["id"])

        if time.time() - 上次标题 > 1.5:
            now = int(time.time() - 起)
            设标题("极品三国志 · %s · %d 步 · %02d:%02d"
                   % (r.get("当前", "?"), 步, now // 60, now % 60))
            上次标题 = time.time()

        time.sleep(0.25)


if __name__ == "__main__":
    try:
        主()
    except KeyboardInterrupt:
        print("\n[终端] 已退出")
