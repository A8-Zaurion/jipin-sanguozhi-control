# -*- coding: utf-8 -*-
"""
adb玩法.py —— 通过 adb 操作手机/模拟器上的游戏

为什么用它：`adb shell input tap` 是 Android 系统级触摸，游戏分辨不出，
没有 frida hook、没有容器重建，重启随时可用。

用法：
    python adb玩法.py check                      # 检查设备/分辨率
    python adb玩法.py shot 名字.png               # 截图到 截图/
    python adb玩法.py tap 540 1200               # 点击（手机坐标）
    python adb玩法.py drag 800 900 200 900       # 拖拽（默认 300ms）
    python adb玩法.py swipe 800 900 200 900 500  # 指定时长
    python adb玩法.py text 你好                   # 输入文字（英文/数字更稳）
    python adb玩法.py key back                   # 返回键
    python adb玩法.py script "tap 540 1200; sleep 1; shot a.png"

坐标系：直接用手机屏幕像素（`wm size` 报的），不需要换算。
"""
import os, sys, time, subprocess, json

ROOT = os.path.dirname(os.path.abspath(__file__))
ADB = r"C:\Users\44924\AppData\Local\Android\Sdk\platform-tools\adb.exe"
SHOT_DIR = os.path.join(ROOT, "截图")


def run(args, timeout=20):
    r = subprocess.run([ADB] + args, capture_output=True, timeout=timeout)
    return r.returncode, r.stdout, r.stderr


def devices():
    code, out, err = run(["devices"])
    lines = out.decode("utf-8", "replace").splitlines()[1:]
    return [l.split("\t")[0] for l in lines if "\tdevice" in l]


def check():
    d = devices()
    print("设备列表:", d if d else "（无，请连手机并开 USB 调试）")
    if not d:
        return None
    code, out, _ = run(["shell", "wm", "size"])
    txt = out.decode("utf-8", "replace").strip()
    print("分辨率:", txt)
    code, out, _ = run(["shell", "wm", "density"])
    print("密度:", out.decode("utf-8", "replace").strip())
    # 当前前台包名
    code, out, _ = run(["shell", "dumpsys", "window", "|", "grep", "mCurrentFocus"])
    print("前台:", out.decode("utf-8", "replace").strip()[:120])
    return d[0]


def shot(name="手机_当前.png"):
    os.makedirs(SHOT_DIR, exist_ok=True)
    p = os.path.join(SHOT_DIR, name)
    with open(p, "wb") as f:
        r = subprocess.run([ADB, "exec-out", "screencap", "-p"], stdout=f, timeout=30)
    print("已保存:", p)
    return p


def tap(x, y):
    run(["shell", "input", "tap", str(int(x)), str(int(y))])


def drag(x1, y1, x2, y2, ms=300):
    run(["shell", "input", "swipe", str(int(x1)), str(int(y1)),
         str(int(x2)), str(int(y2)), str(int(ms))])


def key(name):
    run(["shell", "input", "keyevent", name])


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        check()
    elif cmd == "devices":
        print(devices())
    elif cmd == "shot":
        shot(sys.argv[2] if len(sys.argv) > 2 else "手机_当前.png")
    elif cmd == "tap":
        tap(sys.argv[2], sys.argv[3])
        print("已点击", sys.argv[2], sys.argv[3])
    elif cmd == "drag":
        drag(*[float(v) for v in sys.argv[2:6]])
        print("已拖拽")
    elif cmd == "swipe":
        drag(*[float(v) for v in sys.argv[2:7]])
        print("已滑动")
    elif cmd == "key":
        key(sys.argv[2])
        print("已按键", sys.argv[2])
    elif cmd == "script":
        for part in sys.argv[2].split(";"):
            s = part.strip()
            if not s:
                continue
            p = s.split()
            op = p[0]
            if op == "tap":
                tap(p[1], p[2]); time.sleep(0.25)
            elif op == "drag":
                drag(*[float(v) for v in p[1:5]]); time.sleep(0.4)
            elif op == "sleep":
                time.sleep(float(p[1]))
            elif op == "shot":
                shot(p[1])
            elif op == "key":
                key(p[1])
            print("  ✓", s)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
