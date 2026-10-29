# -*- coding: utf-8 -*-
"""
状态.py —— 一眼看清"到底连上没有"（左总 2026-10-28 17:42 的抱怨）

左总原话：「连了小程序，感觉没连上一样，没有什么反馈，而且写的字我也认不到」
—— 以前启动完就是一串文字流水，看不出"通没通"。这个文件只干一件事：给结论。

用法
    python 状态.py

输出示例
    通道 62000    ● 活      （游戏有回包，可以操作）
    通道 62000    ○ 死      （端口在，但游戏不理人 → 说明钩子没挂上）
    通道 62000    ✗ 没起    （调试通道窗口没开）

    游戏进程      WeChatAppEx pid 22584 · 窗口「极品三国志」
    当前页面      封地主城
    结论          ✓ 可以干活

三种死法（都会直接写出来，不让你猜）
    ✗ 没起       → 双击 启动.bat
    ○ 假活       → 先关掉游戏 → 双击 启动.bat → 等提示 → 再开游戏
    ● 活但认不到 → 游戏还在加载，等两秒再跑一次
"""
import socket
import time


def 探通道(超时=1.5):
    """返回 (状态, 说明)。状态：'活' / '假活' / '没起'"""
    s = socket.socket()
    s.settimeout(0.5)
    try:
        s.connect(("127.0.0.1", 62000))
    except Exception:
        return ("没起", "62000 端口没开 —— 调试通道没起来")
    finally:
        s.close()
    try:
        from ws import WS
        w = WS("127.0.0.1", 62000, "/", timeout=超时)
    except Exception as e:
        return ("假活", "端口在但握手失败：%s" % e)
    try:
        w._id += 1
        mid = w._id
        w.send_json({"id": mid, "method": "Runtime.evaluate",
                     "params": {"expression": "1+1", "returnByValue": True}})
        r = w.recv_json(want_id=mid, timeout=超时)
        if r.get("result", {}).get("result", {}).get("value") == 2:
            return ("活", "游戏有回包")
        return ("假活", "回包里没有结果：%s" % str(r)[:60])
    except Exception:
        return ("假活", "命令无回包 —— 端口在，钩子没挂上")
    finally:
        try:
            w.close()
        except Exception:
            pass


def 找游戏():
    try:
        import ctypes
        from ctypes import wintypes

        class PE32(ctypes.Structure):
            _fields_ = [("dwSize", ctypes.c_ulong), ("cntUsage", ctypes.c_ulong),
                        ("th32ProcessID", ctypes.c_ulong),
                        ("th32DefaultHeapID", ctypes.c_void_p),
                        ("th32ModuleID", ctypes.c_ulong),
                        ("cntThreads", ctypes.c_ulong),
                        ("th32ParentProcessID", ctypes.c_ulong),
                        ("pcPriClassBase", ctypes.c_long), ("dwFlags", ctypes.c_ulong),
                        ("szExeFile", ctypes.c_char * 260)]
        k32 = ctypes.windll.kernel32
        snap = k32.CreateToolhelp32Snapshot(2, 0)
        pe = PE32()
        pe.dwSize = ctypes.sizeof(PE32)
        pids = []
        ok = k32.Process32First(snap, ctypes.byref(pe))
        while ok:
            if pe.szExeFile.decode("gbk", "replace").lower() == "wechatappex.exe":
                pids.append(pe.th32ProcessID)
            ok = k32.Process32Next(snap, ctypes.byref(pe))
        k32.CloseHandle(snap)
        return pids
    except Exception:
        return []


def 主():
    print()
    print("  " + "=" * 50)
    print("      极品三国志 · 状态")
    print("  " + "=" * 50)
    print()

    状, 说明 = 探通道()
    符 = {"活": "●", "假活": "○", "没起": "✗"}[状]
    print("  通道 62000    %s %-4s  %s" % (符, 状, 说明))

    进程 = 找游戏()
    print("  游戏进程      %s" % (("%d 个 WeChatAppEx：%s" % (len(进程), 进程))
                                  if 进程 else "没找到 WeChatAppEx（微信没开？）"))

    页 = "没读到"
    if 状 == "活":
        try:
            from ws import WS
            import 认屏
            g = __import__("连接").Game(verbose=False)
            g.port = 62000
            g.connect()
            页 = 认屏.认(g)
            try:
                g.close()
            except Exception:
                pass
        except Exception as e:
            页 = "读失败：%s" % str(e)[:40]
    print("  当前页面      %s" % 页)
    print()

    if 状 == "活":
        print("  结论          ✓ 可以干活，直接跑 自主.py / 招式.py")
    elif 状 == "假活":
        print("  结论          ○ 端口在、钩子没挂上（最常见）")
        print()
        print("  怎么修（三句话）")
        print("    1. 微信里把游戏彻底关掉")
        print("    2. 双击 启动.bat，等它打印「现在可以打开游戏」")
        print("    3. 再打开游戏 —— 顺序反了钩子就挂不上，这是微信的机制")
    else:
        print("  结论          ✗ 调试通道没起")
        print()
        print("  怎么修（一句话）")
        print("    双击 启动.bat")
    print()
    print("  " + "=" * 50)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(主())
