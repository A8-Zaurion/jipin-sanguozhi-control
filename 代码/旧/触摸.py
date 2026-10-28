# -*- coding: utf-8 -*-
"""
Windows 原生触摸注入 v3（按 winuser.h 官方结构体，x64）
POINTER_INFO = 96 字节，POINTER_TOUCH_INFO = 144 字节。

用法:
    python 触摸.py --自检
    python 触摸.py <图像x> <图像y>            # 单击
    python 触摸.py <x1> <y1> <x2> <y2>        # 滑动（拖地图用）
"""
import ctypes
import sys
import time
from ctypes import wintypes

u = ctypes.WinDLL("user32", use_last_error=True)
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
E = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

PT_TOUCH = 2
FLAG_NEW = 0x00000001
FLAG_INRANGE = 0x00000002
FLAG_INCONTACT = 0x00000004
FLAG_DOWN = 0x00010000
FLAG_UPDATE = 0x00020000
FLAG_UP = 0x00040000
MASK_CONTACTAREA = 0x00000001
MASK_ORIENTATION = 0x00000002
MASK_PRESSURE = 0x00000004


class POINTER_INFO(ctypes.Structure):
    _fields_ = [
        ("pointerType", wintypes.DWORD),
        ("pointerId", wintypes.UINT),
        ("frameId", wintypes.UINT),
        ("pointerFlags", wintypes.DWORD),
        ("sourceDevice", wintypes.HANDLE),
        ("hwndTarget", wintypes.HWND),
        ("ptPixelLocation", wintypes.POINT),
        ("ptHimetricLocation", wintypes.POINT),
        ("ptPixelLocationRaw", wintypes.POINT),
        ("ptHimetricLocationRaw", wintypes.POINT),
        ("dwTime", wintypes.DWORD),
        ("historyCount", wintypes.UINT),
        ("InputData", ctypes.c_int32),
        ("dwKeyStates", wintypes.DWORD),
        ("PerformanceCount", ctypes.c_uint64),
        ("ButtonChangeType", wintypes.DWORD),
    ]


class POINTER_TOUCH_INFO(ctypes.Structure):
    _fields_ = [
        ("pointerInfo", POINTER_INFO),
        ("touchFlags", wintypes.DWORD),
        ("touchMask", wintypes.DWORD),
        ("rcContact", wintypes.RECT),
        ("rcContactRaw", wintypes.RECT),
        ("orientation", wintypes.UINT),
        ("pressure", wintypes.UINT),
    ]


print("[尺寸] POINTER_INFO=%d  POINTER_TOUCH_INFO=%d"
      % (ctypes.sizeof(POINTER_INFO), ctypes.sizeof(POINTER_TOUCH_INFO)))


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


def rect(h):
    r = wintypes.RECT()
    u.GetWindowRect(h, ctypes.byref(r))
    return r


def 初始化(n=1, mode=1):
    ctypes.set_last_error(0)
    ok = u.InitializeTouchInjection(n, mode)
    return bool(ok), ctypes.get_last_error()


def 注入_one(sx, sy, flags, pid=1, retry=3):
    ti = POINTER_TOUCH_INFO()
    ti.pointerInfo.pointerType = PT_TOUCH
    ti.pointerInfo.pointerId = pid
    ti.pointerInfo.pointerFlags = flags
    ti.pointerInfo.ptPixelLocation = wintypes.POINT(sx, sy)
    ti.pointerInfo.ptHimetricLocation = wintypes.POINT(0, 0)
    ti.pointerInfo.ptPixelLocationRaw = wintypes.POINT(sx, sy)
    ti.pointerInfo.ptHimetricLocationRaw = wintypes.POINT(0, 0)
    ti.touchFlags = 0
    ti.touchMask = MASK_CONTACTAREA | MASK_PRESSURE
    ti.rcContact = wintypes.RECT(sx - 3, sy - 3, sx + 3, sy + 3)
    ti.rcContactRaw = wintypes.RECT(sx - 3, sy - 3, sx + 3, sy + 3)
    ti.orientation = 0
    ti.pressure = 512
    for _ in range(retry):
        ctypes.set_last_error(0)
        ok = u.InjectTouchInput(1, ctypes.byref(ti))
        err = ctypes.get_last_error()
        if ok:
            return True, 0
        if err == 21:        # ERROR_NOT_READY：注入过快，等 1ms 重试
            time.sleep(0.002)
            continue
        return False, err
    return False, 21


def 单击(sx, sy, hold=0.06):
    ok1, e1 = 注入_one(sx, sy, FLAG_DOWN | FLAG_INRANGE | FLAG_INCONTACT)
    time.sleep(hold)
    if not ok1:
        return ok1, e1
    time.sleep(0.02)
    ok3, e3 = 注入_one(sx, sy, FLAG_UP | FLAG_INRANGE | FLAG_INCONTACT)
    return ok3, e3


def 滑动(sx1, sy1, sx2, sy2, steps=14):
    ok, e = 注入_one(sx1, sy1, FLAG_DOWN | FLAG_INRANGE | FLAG_INCONTACT)
    if not ok:
        return ok, e
    for i in range(1, steps + 1):
        x = int(sx1 + (sx2 - sx1) * i / steps)
        y = int(sy1 + (sy2 - sy1) * i / steps)
        注入_one(x, y, FLAG_UPDATE | FLAG_INRANGE | FLAG_INCONTACT)
        time.sleep(0.016)
    return 注入_one(sx2, sy2, FLAG_UP | FLAG_INRANGE | FLAG_INCONTACT)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    ok, err = 初始化()
    print("InitializeTouchInjection -> %s (err=%d)" % (ok, err))
    if not ok:
        return 1
    if sys.argv[1] == "--自检":
        r, e = 注入_one(200, 200, FLAG_DOWN | FLAG_INRANGE | FLAG_INCONTACT)
        print("自检注入 200,200 -> %s (err=%d)" % (r, e))
        if r:
            注入_one(200, 200, FLAG_UP | FLAG_INRANGE | FLAG_INCONTACT)
        return 0

    top = 找游戏窗口()
    if not top:
        print("找不到游戏窗口")
        return 1
    r = rect(top)
    if len(sys.argv) >= 5:
        x1, y1, x2, y2 = (int(v) for v in sys.argv[1:5])
        ok, e = 滑动(r.left + x1, r.top + y1, r.left + x2, r.top + y2)
        print("滑动 -> %s (err=%d) 屏幕(%d,%d)->(%d,%d)"
              % (ok, e, r.left + x1, r.top + y1, r.left + x2, r.top + y2))
    else:
        ix, iy = int(sys.argv[1]), int(sys.argv[2])
        ok, e = 单击(r.left + ix, r.top + iy)
        print("单击 屏幕(%d,%d) -> %s (err=%d)" % (r.left + ix, r.top + iy, ok, e))
    return 0


if __name__ == "__main__":
    sys.exit(main())
