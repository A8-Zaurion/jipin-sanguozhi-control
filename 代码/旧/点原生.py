# -*- coding: utf-8 -*-
"""
通用原生点击器（屏幕物理坐标）——用于微信/浏览器等原生窗口控件
游戏 canvas 请用 CDP touch，不要用本工具。

用法:
    python 点原生.py <x> <y> [按住毫秒] [窗口标题关键字...]
    不给标题关键字时，直接按当前光标位置点（不置前）
"""
import ctypes
import ctypes.wintypes as wt
import sys
import time

u = ctypes.windll.user32
k = ctypes.windll.kernel32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))


class MI(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD),
                ("dwFlags", wt.DWORD), ("time", wt.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]


class IN(ctypes.Structure):
    class U(ctypes.Union):
        _fields_ = [("mi", MI)]
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", U)]


def title(h):
    n = u.GetWindowTextLengthW(h)
    b = ctypes.create_unicode_buffer(n + 1)
    u.GetWindowTextW(h, b, n + 1)
    return b.value


def find_hwnd(kw):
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
    kw = sys.argv[4] if len(sys.argv) > 4 else None

    if kw:
        hwnd = find_hwnd(kw)
        if not hwnd:
            print("找不到窗口: %s" % kw)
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
    send(0x0002)                      # 左键按下
    time.sleep(hold / 1000.0)
    send(0x0004)                      # 左键抬起
    time.sleep(0.3)
    print("已点击 (%d, %d)" % (x, y))
    return 0


if __name__ == "__main__":
    sys.exit(main())
