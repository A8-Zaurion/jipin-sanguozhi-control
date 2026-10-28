# -*- coding: utf-8 -*-
"""
Unicode 键盘输入（SendInput + KEYEVENTF_UNICODE）——可打中文
用法: python 打字.py "极品三国志" [每个字符间隔毫秒]
"""
import ctypes
import ctypes.wintypes as wt
import sys
import time

u = ctypes.windll.user32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))

KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_KEYUP = 0x0002
INPUT_KEYBOARD = 1


class KI(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]


class IN(ctypes.Structure):
    class U(ctypes.Union):
        _fields_ = [("ki", KI)]
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", U)]


def _send(scan, flags):
    ki = KI(wVk=0, wScan=scan, dwFlags=flags, time=0, dwExtraInfo=None)
    inp = IN(type=INPUT_KEYBOARD, u=IN.U(ki=ki))
    u.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


def type_text(text, gap=0.03):
    for ch in text:
        code = ord(ch)
        # 代理对（超出 BMP）拆成两个 UTF-16 单元
        if code > 0xFFFF:
            code -= 0x10000
            units = [0xD800 + (code >> 10), 0xDC00 + (code & 0x3FF)]
        else:
            units = [code]
        for cu in units:
            _send(cu, KEYEVENTF_UNICODE)
            _send(cu, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP)
        time.sleep(gap)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    txt = sys.argv[1]
    gap = int(sys.argv[2]) / 1000.0 if len(sys.argv) > 2 else 0.03
    type_text(txt, gap)
    print("已输入: %s" % txt)
