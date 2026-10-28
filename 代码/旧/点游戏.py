# -*- coding: utf-8 -*-
"""
游戏窗口 PostMessage 点击测试（不依赖 CDP / frida）
思路：给 Chrome_RenderWidgetHostHWND 直接发 WM_LBUTTONDOWN/UP，
      Chromium 会把它转成 Web 鼠标事件；有些引擎会映射成 touch。

用法: python 点游戏.py <图像x> <图像y> [按住毫秒]
图像坐标 = 从游戏窗口左上角开始截图得到的坐标（与 截图/游戏_当前.png 同一坐标系）
"""
import ctypes
import sys
import time
from ctypes import wintypes

u = ctypes.windll.user32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
E = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
MK_LBUTTON = 0x0001


def 找游戏窗口():
    hit = []

    def cb(h, l):
        if u.IsWindowVisible(h):
            n = u.GetWindowTextLengthW(h)
            if n:
                b = ctypes.create_unicode_buffer(n + 1)
                u.GetWindowTextW(h, b, n + 1)
                if "三国" in b.value:
                    hit.append(h)
        return True

    u.EnumWindows(E(cb), 0)
    return hit[0] if hit else None


def 找渲染窗口(top):
    found = []

    def cb(h, l):
        cls = ctypes.create_unicode_buffer(256)
        u.GetClassNameW(h, cls, 256)
        if cls.value == "Chrome_RenderWidgetHostHWND":
            found.append(h)
        return True

    u.EnumChildWindows(top, E(cb), 0)
    return found[0] if found else top


def rect(h):
    r = wintypes.RECT()
    u.GetWindowRect(h, ctypes.byref(r))
    return r


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    ix, iy = int(sys.argv[1]), int(sys.argv[2])
    hold = int(sys.argv[3]) if len(sys.argv) > 3 else 80

    top = 找游戏窗口()
    if not top:
        print("找不到游戏窗口")
        return 1
    rend = 找渲染窗口(top)
    rt = rect(top)
    rr = rect(rend)
    # 图像坐标 -> 屏幕坐标 -> 渲染窗口客户坐标
    sx, sy = rt.left + ix, rt.top + iy
    cx, cy = sx - rr.left, sy - rr.top
    print("顶层 %s %dx%d @(%d,%d) | 渲染 %s %dx%d @(%d,%d) | 图像(%d,%d) -> 客户(%d,%d)"
          % (top, rt.right - rt.left, rt.bottom - rt.top, rt.left, rt.top,
             rend, rr.right - rr.left, rr.bottom - rr.top, rr.left, rr.top,
             ix, iy, cx, cy))

    lp = ((cy & 0xFFFF) << 16) | (cx & 0xFFFF)
    u.PostMessageW(rend, WM_MOUSEMOVE, 0, lp)
    time.sleep(0.05)
    u.PostMessageW(rend, WM_LBUTTONDOWN, MK_LBUTTON, lp)
    time.sleep(hold / 1000.0)
    u.PostMessageW(rend, WM_LBUTTONUP, 0, lp)
    time.sleep(0.35)
    print("已发送点击")
    return 0


if __name__ == "__main__":
    sys.exit(main())
