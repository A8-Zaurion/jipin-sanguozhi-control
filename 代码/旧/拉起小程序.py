# -*- coding: utf-8 -*-
"""
拉起小程序.py —— 用窗口消息操作微信，搜索并打开指定小程序
（不依赖鼠标注入，SendInput 全系统失效，只能用 PostMessage）

用法: python 拉起小程序.py [小程序名]
"""
import ctypes
import sys
import time
from ctypes import wintypes

u = ctypes.WinDLL("user32", use_last_error=True)
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
E = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_CHAR = 0x0102
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
MK_LBUTTON = 1
VK_RETURN = 0x0D


def 找窗口(关键字="微信"):
    hit = []

    def cb(h, l):
        if u.IsWindowVisible(h):
            n = u.GetWindowTextLengthW(h)
            if n:
                b = ctypes.create_unicode_buffer(n + 1)
                u.GetWindowTextW(h, b, n + 1)
                cls = ctypes.create_unicode_buffer(256)
                u.GetClassNameW(h, cls, 256)
                if b.value == 关键字 and "Qt" in cls.value:
                    hit.append((h, b.value, cls.value))
        return True

    u.EnumWindows(E(cb), 0)
    return hit[0][0] if hit else None


def 置前(hwnd):
    if u.GetForegroundWindow() == hwnd:
        return True
    fg = u.GetForegroundWindow()
    cur = k32.GetCurrentThreadId()
    t1 = u.GetWindowThreadProcessId(fg, None)
    t2 = u.GetWindowThreadProcessId(hwnd, None)
    u.AttachThreadInput(cur, t1, True)
    u.AttachThreadInput(cur, t2, True)
    u.ShowWindow(hwnd, 9)
    u.BringWindowToTop(hwnd)
    u.SetForegroundWindow(hwnd)
    u.AttachThreadInput(cur, t1, False)
    u.AttachThreadInput(cur, t2, False)
    time.sleep(0.25)
    return u.GetForegroundWindow() == hwnd


def 消息点击(hwnd, lx, ly):
    lp = ((ly & 0xFFFF) << 16) | (lx & 0xFFFF)
    u.PostMessageW(hwnd, WM_MOUSEMOVE, 0, lp)
    u.PostMessageW(hwnd, WM_LBUTTONDOWN, MK_LBUTTON, lp)
    time.sleep(0.06)
    u.PostMessageW(hwnd, WM_LBUTTONUP, 0, lp)
    time.sleep(0.3)


def 输入文字(hwnd, 文字, 间隔=0.03):
    for ch in 文字:
        u.PostMessageW(hwnd, WM_CHAR, ord(ch), 1)
        time.sleep(间隔)


def 回车(hwnd):
    u.PostMessageW(hwnd, WM_KEYDOWN, VK_RETURN, 1)
    time.sleep(0.05)
    u.PostMessageW(hwnd, WM_KEYUP, VK_RETURN, 0xC0000001)
    time.sleep(0.3)


def 主(名字="极品三国志"):
    hwnd = 找窗口("微信")
    if not hwnd:
        print("找不到微信主窗口")
        return 1
    if not 置前(hwnd):
        print("⚠ 微信置前失败（继续尝试发消息）")
    r = wintypes.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(r))
    print("微信窗口 %dx%d @(%d,%d) hwnd=%s"
          % (r.right - r.left, r.bottom - r.top, r.left, r.top, hwnd))

    # 点搜索框（实测映射：lparam = (图x-13, 2*图y)，搜索框在图上约 (170,66)）
    消息点击(hwnd, 157, 132)
    输入文字(hwnd, 名字)
    print("已输入：%s" % 名字)
    time.sleep(1.2)
    回车(hwnd)
    time.sleep(2.0)

    from PIL import ImageGrab
    u2 = ctypes.WinDLL("user32")
    r2 = wintypes.RECT()
    u2.GetWindowRect(hwnd, ctypes.byref(r2))
    ImageGrab.grab(bbox=(r2.left, r2.top, r2.right, r2.bottom)).save("截图/微信搜索.jpg")
    print("已截图 截图/微信搜索.jpg")
    return 0


if __name__ == "__main__":
    sys.exit(主(sys.argv[1] if len(sys.argv) > 1 else "极品三国志"))
