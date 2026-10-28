# -*- coding: utf-8 -*-
"""
起通道.py —— 由 启动.bat 调用：拉起 frida 注入服务，并等 62000 就绪。

只起 守护.py 一个：
    守护.py → 在 WMPFDebugger 里跑 node（npx tsx src/index.ts）→ frida 注入
    WeChatAppEx.exe → 开 CDP 端口 62000，并在微信重建容器后自动重新注入。

以前这里还会再起一个 客户端.py 做"下游保活"（连上 62000 不退出，免得小程序
因为下游没握手而断开）。现在不需要了：常驻服务（挂.py）本身就是一条永不重建的
CDP 长连接，天生负责保活。多起一个反而让 62000 上多一个客户端。
（客户端.py 在那个文件被删之后就一直是缺失状态，本脚本一启动就报错退出 —— 已修。）

为什么不用 bat 直接 start：
    bat 按系统代码页(936)解析，UTF-8 中文会乱码 → start 失败 → 窗口一闪就没。
    Python 通过 UTF-16 命令行传参，中文文件名不会丢。
"""
import os
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
新控制台 = 0x00000010          # CREATE_NEW_CONSOLE


def 端口活(port=62000, timeout=0.4):
    try:
        s = socket.create_connection(("127.0.0.1", port), timeout=timeout)
        s.close()
        return True
    except Exception:
        return False


def 起窗口():
    subprocess.Popen(["cmd", "/k", "python", "守护.py", "3"],
                     cwd=HERE, creationflags=新控制台)


def 主():
    print("=" * 56)
    print("  极品三国志 · 起调试通道")
    print("=" * 56)

    if not os.path.exists(os.path.join(HERE, "守护.py")):
        print("[错误] 目录里找不到 守护.py")
        print("       目录：%s" % HERE)
        return 1

    if 端口活():
        print("\n62000 已经通了 —— 通道在跑，不用再起。")
        print("如果游戏里点不动，多半是游戏没开：回微信打开小程序即可。")
        return 0

    print("\n1) 起注入服务（frida 注入微信浏览器进程，约 3~10 秒）")
    起窗口()

    print("2) 等 62000 端口起来（最多 40 秒）...")
    for i in range(80):
        if 端口活():
            print("\n✅ 62000 就绪 —— 现在回微信，打开「极品三国志」小程序")
            print("   注入窗口（三国-服务）出现 miniapp client connected 就是彻底通了")
            print("   那个窗口别关，关了通道就断")
            return 0
        if i and i % 10 == 0:
            print("   还在等…（%d 秒）切到「三国-服务」窗口能看到注入日志" % (i // 2))
        time.sleep(0.5)

    print("\n⚠ 40 秒了 62000 还没起来，切到「三国-服务」窗口看报错：")
    print("   · 找不到微信进程 → 微信没登录 / 没启动")
    print("   · frida 报错      → 微信是管理员权限而 python 不是（两者要一致）")
    print("   · 一直 scanning   → 该版本没有偏移缓存，第一次要扫几十秒，等着")
    return 1


if __name__ == "__main__":
    rc = 主()
    if sys.stdin and sys.stdin.isatty():
        try:
            input("\n按回车关闭本窗口...")
        except Exception:
            pass
    sys.exit(rc)
