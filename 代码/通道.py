# -*- coding: utf-8 -*-
"""
通道.py —— 调试通道 / 常驻服务的「状态判定 + 拉起」（给 启动.py 用）

为什么单独一个文件：
    启动流程里最要命的是「分不清状态」。以前 启动.py 只会问"62000 端口通不通"，
    于是两种完全不同的情况被当成一种处理：

        A) 通道正常，只是你还没打开小程序       ← 该等，不能动
        B) 通道死了（frida 掉了 / 进程僵死）    ← 该重启

    以前把 A 当 B：杀通道 → 重新注入 → 你刚打开的钩子又没了 → 又得关掉小程序重开。
    这就是"每次都要修一遍"的真正原因。

现在的判据（三条，缺一不可推断）：
    · 62000 在听 + 9421 在听        → 注入器活着
    · Target.getTargets 有回包      → 小程序真的连上了（钩子生效）
    · 有回包但没有游戏页 target     → 连上了别的页，等游戏页
"""
import ctypes
import ctypes.wintypes
import json
import os
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
项目根 = os.path.dirname(HERE)

端口_CDP = 62000        # 注入器对外的 CDP 代理
端口_注入 = 9421        # 小程序连上来的口
端口_服务 = 62002       # 常驻服务

游戏标题 = "极品三国志"


# ---------------- 基础探测 ----------------
def 端口在听(port, 超时=0.35):
    s = socket.socket()
    s.settimeout(超时)
    try:
        s.connect(("127.0.0.1", port))
        return True
    except Exception:
        return False
    finally:
        s.close()


def 进程表():
    """[(pid, ppid, exe名)]，纯 ctypes，比 powershell 快一个数量级"""
    TH32CS_SNAPPROCESS = 0x00000002
    INVALID = ctypes.c_void_p(-1).value

    class PE32(ctypes.Structure):
        _fields_ = [
            ("dwSize", ctypes.c_ulong), ("cntUsage", ctypes.c_ulong),
            ("th32ProcessID", ctypes.c_ulong),
            ("th32DefaultHeapID", ctypes.c_void_p),
            ("th32ModuleID", ctypes.c_ulong), ("cntThreads", ctypes.c_ulong),
            ("th32ParentProcessID", ctypes.c_ulong),
            ("pcPriClassBase", ctypes.c_long), ("dwFlags", ctypes.c_ulong),
            ("szExeFile", ctypes.c_char * 260),
        ]

    k32 = ctypes.windll.kernel32
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap == INVALID or snap is None:
        return []
    pe = PE32()
    pe.dwSize = ctypes.sizeof(PE32)
    out = []
    ok = k32.Process32First(snap, ctypes.byref(pe))
    while ok:
        out.append((pe.th32ProcessID, pe.th32ParentProcessID,
                    pe.szExeFile.decode("gbk", "replace")))
        ok = k32.Process32Next(snap, ctypes.byref(pe))
    k32.CloseHandle(snap)
    return out


def 微信在跑():
    return any(n.lower() == "weixin.exe" for _, _, n in 进程表())


def 游戏窗口在():
    """有没有一个标题正好是「极品三国志」的可见窗口。

    用来区分两种"等不到"：
      · 窗口都没有 → 你还没开游戏，该等
      · 窗口在但连不上 → 钩子失效了，只能关掉小程序重开（提示你一次）
    """
    # ★ 2026-11-10 18:0x 修真 bug：窗口函数属于 **user32.dll**，原代码挂在
    #   kernel32 上调（IsWindowVisible / GetWindowTextLengthW / GetWindowTextW /
    #   EnumWindows），每次都抛 AttributeError，又被 except 吞掉 → 永远返回 False。
    #   后果：启动.py ③ 步「窗口开着但钩子没挂上，请关掉小程序重开」这条提示
    #   永远不会触发；上一轮也据此误判成「可见窗口里没有小游戏」。
    u32 = ctypes.windll.user32
    命中 = []

    @ctypes.WINFUNCTYPE(ctypes.wintypes.BOOL, ctypes.wintypes.HWND,
                       ctypes.wintypes.LPARAM)
    def 回调(hwnd, _):
        try:
            if not u32.IsWindowVisible(hwnd):
                return True
            长 = u32.GetWindowTextLengthW(hwnd)
            if 长:
                buf = ctypes.create_unicode_buffer(长 + 1)
                u32.GetWindowTextW(hwnd, buf, 长 + 1)
                if buf.value == 游戏标题:
                    命中.append(hwnd)
        except Exception:
            pass
        return True

    try:
        u32.EnumWindows(回调, 0)
    except Exception:
        return False
    return bool(命中)


def 取目标(超时=2.0):
    """问注入器要 target 列表。返回 (状态, 目标列表)

    状态：
      ok      有回包（列表可能是空的）
      无应答   端口在听，但 CDP 没有任何回包 → 小程序还没连上（正常等待中）
      连不上   CDP 端口本身不通 → 注入器没跑
    """
    if not 端口在听(端口_CDP):
        return ("连不上", [])
    try:
        import ws as _ws
        w = _ws.WS("127.0.0.1", 端口_CDP, "/", timeout=超时)
    except Exception:
        return ("无应答", [])
    try:
        w._id += 1
        mid = w._id
        w.send_json({"id": mid, "method": "Target.getTargets"})
        r = w.recv_json(want_id=mid, timeout=超时)
        if not r:
            return ("无应答", [])
        ts = (r.get("result") or {}).get("targetInfos") or []
        return ("ok", ts)
    except Exception:
        return ("无应答", [])
    finally:
        try:
            w.close()
        except Exception:
            pass


def 游戏页(目标):
    """从 target 列表里挑出游戏页（appid 是这个小程序的），没有就返回 None。
    不写死 appid：只要是 page 类型、url 里带 game 或 appid 就认。"""
    for t in 目标:
        if (t.get("type") or "") != "page":
            continue
        url = (t.get("url") or "").lower()
        if "game" in url or "appid" in url or "wxe2a030b8bd941cd0" in url:
            return t
    for t in 目标:
        if (t.get("type") or "") == "page":
            return t
    return None


# ---------------- 拉起 ----------------
def 起注入器(等就绪=70, 说=print):
    """开一个独立窗口跑 守护.py（它再拉 node/frida）。

    为什么开窗口而不后台跑：注入失败（找不到微信 / frida 报错 / 要扫偏移）
    只会在那个窗口里说话，藏起来就没法查。窗口标题是「三国-服务」。
    """
    if 端口在听(端口_CDP):
        说("      注入器已在跑（62000 在听），不重复启动")
        return True
    cmd = ["cmd", "/k", "chcp 65001>nul && python run.py guard"]
    try:
        subprocess.Popen(cmd, cwd=项目根, creationflags=subprocess.CREATE_NEW_CONSOLE)
    except Exception as e:
        说("      ✗ 起不来：%s" % e)
        return False
    t0 = time.time()
    while time.time() - t0 < 等就绪:
        if 端口在听(端口_CDP):
            说("      ✓ 62000 就绪（%.1fs）" % (time.time() - t0))
            return True
        if int(time.time() - t0) % 5 == 0:
            说("      …等 62000（%.0fs）" % (time.time() - t0))
        time.sleep(0.5)
    说("      ✗ %.0fs 了 62000 还没起来 —— 看「三国-服务」窗口里的报错" % 等就绪)
    return False


def 端口PID(port):
    try:
        out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=8).stdout
    except Exception:
        return set()
    pids = set()
    for line in out.splitlines():
        if "LISTENING" in line and (":%d " % port) in line:
            段 = line.split()
            if 段 and 段[-1].isdigit():
                pids.add(段[-1])
    return pids


def 杀注入器(说=print):
    """把注入器（node + 守护.py）全杀掉。只在确认它已经僵死时才调用。"""
    n = 0
    for pid in 端口PID(端口_CDP) | 端口PID(端口_注入):
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", pid],
                           capture_output=True, timeout=10)
            n += 1
        except Exception:
            pass
    ps = ("Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match '守护.py|run.py guard' } | "
          "ForEach-Object { $_.ProcessId }")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                             capture_output=True, text=True, timeout=20).stdout
        for x in out.splitlines():
            x = x.strip()
            if x.isdigit():
                subprocess.run(["taskkill", "/F", "/T", "/PID", x],
                               capture_output=True, timeout=10)
                n += 1
    except Exception:
        pass
    time.sleep(1.0)
    return n


def 服务活着(超时=2.5):
    """62002 真的有活服务 = 发 ping 要回包（光端口通不算，僵死进程也占端口）"""
    try:
        s = socket.create_connection(("127.0.0.1", 端口_服务), timeout=超时)
        s.sendall(json.dumps({"op": "ping"}).encode() + b"\n")
        d = s.recv(4096)
        return bool(d) and b"ok" in d
    except Exception:
        return False
    finally:
        try:
            s.close()
        except Exception:
            pass


def 起常驻服务(等就绪=60, 说=print):
    if 服务活着():
        说("      常驻服务已在跑且正常，跳过")
        return True
    # 端口被占但 ping 不应答 = 僵死进程，必须清掉才能接管
    if 端口在听(端口_服务):
        说("      62002 被僵死进程占着（ping 无回应），清理后接管")
        for pid in 端口PID(端口_服务):
            try:
                subprocess.run(["taskkill", "/F", "/PID", pid],
                               capture_output=True, timeout=8)
            except Exception:
                pass
        time.sleep(1.0)
    # ★ 2026-11-11 09:1x 左总发来一张 cmd 黑窗口截图「就这种」⇒
    #   旧写法用 CREATE_NEW_CONSOLE，**每起一次服务就弹一个黑窗口**，
    #   一天调几十次就在屏幕上堆几十个 cmd，看着像"老跳东西出来"。
    #   现在改静默启动（CREATE_NO_WINDOW）+ 输出重定向到日志，
    #   既不弹窗，出问题也能翻 记忆/常驻服务.log。
    日志 = os.path.join(项目根, "记忆", "常驻服务.log")
    try:
        os.makedirs(os.path.dirname(日志), exist_ok=True)
        _out = open(日志, "ab", buffering=0)
    except Exception:
        _out = subprocess.DEVNULL
    # ★ 2026-11-11 10:2x 再修一层：光 CREATE_NO_WINDOW 不够 ——
    #   子进程仍在调用者的进程树/作业里，**父命令一退出服务就被一起回收**，
    #   于是每次跑脚本都要重新起一遍（这就是「服务老是没在运行」的根因）。
    #   现在加 DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_BREAKAWAY_FROM_JOB，
    #   服务彻底脱离父进程：一次起好，后面所有脚本直接连，不用每次重建。
    _flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    _flags |= getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
    _flags |= getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
    _flags |= getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0x01000000)
    try:
        subprocess.Popen([sys.executable, "run.py", "serve"],
                         cwd=项目根, stdin=subprocess.DEVNULL,
                         stdout=_out, stderr=_out, close_fds=True,
                         creationflags=_flags)
    except Exception:
        # BREAKAWAY 在某些作业配置下会被拒（Access denied），退回安全组合再试一次
        try:
            subprocess.Popen([sys.executable, "run.py", "serve"],
                             cwd=项目根, stdin=subprocess.DEVNULL,
                             stdout=_out, stderr=_out,
                             creationflags=getattr(subprocess, "DETACHED_PROCESS", 0x00000008))
        except Exception as e:
            说("      ✗ 起不来：%s" % e)
            return False
    t0 = time.time()
    while time.time() - t0 < 等就绪:
        if 服务活着():
            说("      ✓ 62002 就绪（%.1fs）" % (time.time() - t0))
            return True
        time.sleep(0.6)
    说("      ✗ %.0fs 了常驻服务没起来（它要连到游戏，游戏没连上就起不来）" % 等就绪)
    return False
