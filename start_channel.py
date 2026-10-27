# -*- coding: utf-8 -*-
"""
起通道.py —— 一键把「服务(注入) + 客户端(下游)」两个窗口拉起来
由 启动通道.bat 调用。bat 里不含任何中文，彻底避开 cmd 的代码页坑。

为什么不用 bat 直接 start：
  bat 文件按系统代码页(936)解析，UTF-8 中文会变乱码 → start 失败 → 窗口一闪就没。
  Python 通过 UTF-16 命令行传参，中文文件名不会丢，所以这里用 Python 起进程。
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


def 起窗口(脚本, 参数):
    """cmd /k = 脚本挂了窗口也留着，报错能看见（列表传参，不拼字符串 → 不怕空格/中文）"""
    subprocess.Popen(["cmd", "/k", "python", 脚本, str(参数)],
                     cwd=HERE, creationflags=新控制台)
    print("  已开窗口：%s %s" % (脚本, 参数))


def 主():
    print("=" * 56)
    print("  极品三国志 · 一键起通道")
    print("=" * 56)

    for f in ("守护.py", "客户端.py"):
        if not os.path.exists(os.path.join(HERE, f)):
            print("[错误] 目录里找不到 %s" % f)
            print("       目录：%s" % HERE)
            return 1

    print("\n1) 起服务窗口（frida 注入，约 4 秒就绪）")
    起窗口("守护.py", 3)

    print("2) 起客户端窗口（下游常驻，不做微信会断开）")
    起窗口("客户端.py", 36000)

    print("\n等 62000 端口起来（最多 25 秒）...")
    for _ in range(50):
        if 端口活():
            print("\n✅ 62000 已就绪 —— 现在去打开游戏")
            print("   等服务窗口出现 miniapp client connected 就是通了")
            print("   这两个黑窗口都别关，关了通道就断")
            return 0
        time.sleep(0.5)

    print("\n⚠ 25 秒了 62000 还没起来 —— 切到「三国-服务」窗口看报错")
    print("   常见原因：frida 注入失败 / 微信没登录 / node 被杀了")
    return 1


if __name__ == "__main__":
    rc = 主()
    if sys.stdin and sys.stdin.isatty():
        try:
            input("\n按回车关闭本窗口...")
        except Exception:
            pass
    sys.exit(rc)
