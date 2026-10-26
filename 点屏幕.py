# -*- coding: utf-8 -*-
"""
原生 UI 点击工具（屏幕物理坐标）——只用于微信原生控件（标题栏 ···、菜单项）
游戏画面（canvas）用 三国.js tap（CDP touch），不要用这个。

用法: python 点屏幕.py <屏幕x> <屏幕y> [按住毫秒]
"""
import ctypes
import ctypes.wintypes as wt
import sys
import time


class MI(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD),
                ("dwFlags", wt.DWORD), ("time", wt.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]


class IN(ctypes.Structure):
    class U(ctypes.Union):
        _fields_ = [("mi", MI)]
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", U)]


u = ctypes.windll.user32
k = ctypes.windll.kernel32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))


def title(h):
    n = u.GetWindowTextLengthW(h)
    b = ctypes.create_unicode_buffer(n + 1)
    u.GetWindowTextW(h, b, n + 1)
    return b.value


def find_hwnd(kw="极品三国志"):
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def cb(h, _):
        if kw in title(h):
            found.append(h)
        return True

    u.EnumWindows(cb, 0)
    return found[0] if found else None


def force_foreground(hwnd, tries=3):
    for _ in range(tries):
        if u.GetForegroundWindow() == hwnd:
            return True
        fg = u.GetForegroundWindow()
        cur = k.GetCurrentThreadId()
        t1 = u.GetWindowThreadProcessId(fg, None)
        t2 = u.GetWindowThreadProcessId(hwnd, None)
        u.AttachThreadInput(cur, t1, True)
        u.AttachThreadInput(cur, t2, True)
        u.ShowWindow(hwnd, 9)
        u.BringWindowToTop(hwnd)
        u.SetForegroundWindow(hwnd)
        u.SetFocus(hwnd)
        u.AttachThreadInput(cur, t1, False)
        u.AttachThreadInput(cur, t2, False)
        time.sleep(0.15)
    return u.GetForegroundWindow() == hwnd


def send(flag):
    i = IN(type=0, mi=MI(0, 0, 0, flag, 0, None))
    u.SendInput(1, ctypes.byref(i), ctypes.sizeof(i))


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    x, y = int(sys.argv[1]), int(sys.argv[2])
    hold = int(sys.argv[3]) if len(sys.argv) > 3 else 80
    hwnd = find_hwnd()
    if not hwnd:
        print("找不到游戏窗口")
        return 1
    if not force_foreground(hwnd):
        print("置前失败，拒绝点击")
        return 1
    u.SetCursorPos(x, y)
    time.sleep(0.12)
    p = wt.POINT()
    u.GetCursorPos(ctypes.byref(p))
    if (p.x, p.y) != (x, y):
        print("光标定位失败")
        return 1
    send(0x0002)
    time.sleep(hold / 1000.0)
    send(0x0004)
    time.sleep(0.3)
    print("已点击屏幕(%d, %d)" % (x, y))
    return 0


if __name__ == "__main__":
    sys.exit(main())
