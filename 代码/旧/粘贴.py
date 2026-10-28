# -*- coding: utf-8 -*-
"""
粘贴文字到当前焦点输入框（剪贴板 + Ctrl+V）
用于微信原生输入弹窗（CDP 的 insertText 对原生控件无效）

用法: python 粘贴.py "xs6666"
"""
import ctypes
import subprocess
import sys
import time

u = ctypes.windll.user32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))

VK_CONTROL = 0x11
VK_V = 0x56
KEYEVENTF_KEYUP = 0x0002


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    text = sys.argv[1]
    # 写剪贴板（用 clip 命令，避免处理 Win32 剪贴板 API）
    p = subprocess.run("clip", input=text.encode("utf-16le"), shell=True)
    if p.returncode != 0:
        print("写剪贴板失败")
        return 1
    time.sleep(0.2)

    u.keybd_event(VK_CONTROL, 0, 0, 0)
    time.sleep(0.05)
    u.keybd_event(VK_V, 0, 0, 0)
    time.sleep(0.05)
    u.keybd_event(VK_V, 0, KEYEVENTF_KEYUP, 0)
    time.sleep(0.05)
    u.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)
    time.sleep(0.3)
    print("已粘贴:", text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
