# -*- coding: utf-8 -*-
"""
极品三国志 · 抓屏工具（背景抓取，不需要窗口置前）

用法：
  python 抓屏.py info              打印窗口矩形与尺寸
  python 抓屏.py shot [文件名]      抓整窗 -> 截图/<文件名>，默认 ui_当前.png

说明：
  用 PrintWindow(hwnd, 2) 抓取，被遮挡也能抓，不打扰操作。
  窗口尺寸会随微信重进小程序变化，所以这里只抓整窗，
  具体 UI 区域由 config.json 的 ui_region 定义（尺寸变了要重测）。
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CFG_PATH = os.path.join(HERE, "config.json")
CFG = json.load(open(CFG_PATH, encoding="utf-8"))
TITLE_KW = CFG.get("window", {}).get("title", "极品三国志")

u = ctypes.windll.user32
g = ctypes.windll.gdi32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))   # 物理像素，必须


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG),
                ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]


def find_hwnd():
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def cb(hwnd, _):
        n = u.GetWindowTextLengthW(hwnd)
        if n:
            b = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(hwnd, b, n + 1)
            if TITLE_KW in b.value:
                found.append(hwnd)
        return True

    u.EnumWindows(cb, 0)
    return found[0] if found else None


def window_rect(hwnd):
    r = wt.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(r))
    return (r.left, r.top, r.right, r.bottom)


def grab_window(hwnd):
    d = BITMAPINFOHEADER
    left, top, right, bottom = window_rect(hwnd)
    W, H = right - left, bottom - top
    hdc = u.GetWindowDC(hwnd)
    mdc = g.CreateCompatibleDC(hdc)
    bmp = g.CreateCompatibleBitmap(hdc, W, H)
    g.SelectObject(mdc, bmp)
    u.PrintWindow(hwnd, mdc, 2)
    bi = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), W, -H, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(W * H * 4)
    g.GetDIBits(mdc, bmp, 0, H, buf, ctypes.byref(bi), 0)
    g.DeleteObject(bmp)
    g.DeleteDC(mdc)
    u.ReleaseDC(hwnd, hdc)
    return Image.frombuffer("RGBA", (W, H), buf, "raw", "BGRA", 0, 1).convert("RGB")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "info"
    hwnd = find_hwnd()
    if not hwnd:
        print("找不到游戏窗口（title 含 %r）。请先打开小程序。" % TITLE_KW)
        return 1

    if cmd == "info":
        l, t, r, b = window_rect(hwnd)
        print("hwnd   :", hwnd)
        print("窗口矩形:", (l, t, r, b))
        print("窗口尺寸:", r - l, "x", b - t)
        cdp = CFG.get("cdp", {}).get("viewport", {})
        print("CDP视口 :", cdp)
        return 0

    if cmd == "shot":
        name = sys.argv[2] if len(sys.argv) > 2 else "ui_当前.png"
        out_dir = os.path.join(HERE, "截图")
        os.makedirs(out_dir, exist_ok=True)
        out = os.path.join(out_dir, name)
        img = grab_window(hwnd)
        img.save(out)
        print("已保存:", out, img.size)
        return 0

    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
