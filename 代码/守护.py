# -*- coding: utf-8 -*-
"""
WMPFDebugger 守护进程 —— 解决"容器重建导致 hook 失效"

背景：微信会重建 WeChatAppEx 浏览器主进程（父进程=Weixin.exe）。
      WMPFDebugger 只在启动时 attach 一次，进程一换 hook 就丢，
      表现为"游戏开了但 62000 没有任何 target"。

做法：每 3 秒对比「当前浏览器主进程 pid」与「服务实际 hook 的 pid」，
      不一致就重启服务重新注入。只重启我自己的 node 服务，
      不碰微信、不关游戏（符合左总纪律 4）。

用法：python 守护.py [检查间隔秒]
日志：记忆/hook守护.log
"""
import ctypes
import ctypes.wintypes
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time

TH32CS_SNAPPROCESS = 0x00000002
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value


class PROCESSENTRY32(ctypes.Structure):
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
HERE = os.path.dirname(os.path.abspath(__file__))


def _找注入器():
    """WMPFDebugger 在哪：先看同级，再看上一层。

    目录合并后本文件在 代码\\ 里，而 WMPFDebugger\\ 在项目根 —— 老代码只找同级，
    于是 CreateProcess 报 WinError 267（目录名称无效），通道根本起不来。
    """
    for 基 in (HERE, os.path.dirname(HERE)):
        p = os.path.join(基, "WMPFDebugger")
        if os.path.isdir(p):
            return p
    return os.path.join(HERE, "WMPFDebugger")      # 找不到就原样返回，让报错暴露出来


SVC_DIR = _找注入器()
LOG = os.path.join(HERE, "记忆", "hook守护.log")
READY_MARK = "you can now open any miniapps"


def 进程表():
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap == INVALID_HANDLE_VALUE or snap is None:
        return []
    pe = PROCESSENTRY32()
    pe.dwSize = ctypes.sizeof(PROCESSENTRY32)
    out = []
    ok = k32.Process32First(snap, ctypes.byref(pe))
    while ok:
        out.append((pe.th32ProcessID, pe.th32ParentProcessID,
                    pe.szExeFile.decode("gbk", "replace")))
        ok = k32.Process32Next(snap, ctypes.byref(pe))
    k32.CloseHandle(snap)
    return out


def 找浏览器进程():
    """WeChatAppEx.exe 且父进程是 Weixin.exe；多个时选子进程最多的那个"""
    procs = 进程表()
    weixin = {p for p, _, n in procs if n.lower() == "weixin.exe"}
    child_count = {}
    for p, pp, n in procs:
        if n.lower() == "wechatAppEx.exe".lower():
            child_count[pp] = child_count.get(pp, 0) + 1
    cands = []
    for p, pp, n in procs:
        if n.lower() == "wechatappex.exe" and pp in weixin:
            cands.append((p, child_count.get(p, 0)))
    if not cands:
        return None
    cands.sort(key=lambda x: -x[1])
    return cands[0][0]


def 游戏窗口在吗():
    """有没有一个标题正好是「极品三国志」的可见窗口。

    为什么要它：通道假活有两种情况 ——
      ① 游戏没开（eval 当然不通，重启没意义）
      ② 游戏开着但钩子失效（要重新注入）
    只有 ② 才该重启，所以先用窗口标题把 ① 排除掉。

    🔴 2026-11-10 18:5x 修真 bug（与 通道.py 同源）：
      窗口函数属于 **user32.dll**，这里原先挂在 k32（kernel32）上，
      每次 AttributeError 被 except 吞掉 → 永远返回 False。
      虽然当前主循环不再用标题做决策（11-02 那次已改成只看「通道假活」），
      但这个函数一旦被别处调用就会给出错误答案，必须修。
      备份 `守护.py.bak_20261110f`。
    """
    u32 = ctypes.windll.user32
    命中 = []

    @ctypes.WINFUNCTYPE(ctypes.wintypes.BOOL, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)
    def 回调(hwnd, _):
        try:
            if not u32.IsWindowVisible(hwnd):
                return True
            长 = u32.GetWindowTextLengthW(hwnd)
            if 长:
                buf = ctypes.create_unicode_buffer(长 + 1)
                u32.GetWindowTextW(hwnd, buf, 长 + 1)
                if buf.value == "极品三国志":
                    命中.append(hwnd)
        except Exception:
            pass
        return True

    try:
        u32.EnumWindows(回调, 0)
    except Exception:
        return False
    return bool(命中)


def 通道活(超时=1.2):
    """真发一条 Runtime.evaluate 问一句：能算出 1+1 才算活。"""
    try:
        import socket as _s
        import json as _j
        sock = _s.create_connection(("127.0.0.1", 62000), timeout=0.6)
        sock.close()
    except Exception:
        return False
    try:
        from ws import WS
        w = WS("127.0.0.1", 62000, "/", timeout=超时)
    except Exception:
        return False
    try:
        w._id += 1
        mid = w._id
        w.send_json({"id": mid, "method": "Runtime.evaluate",
                     "params": {"expression": "1+1", "returnByValue": True}})
        r = w.recv_json(want_id=mid, timeout=超时)
        return r.get("result", {}).get("result", {}).get("value") == 2
    except Exception:
        return False
    finally:
        try:
            w.close()
        except Exception:
            pass


class 服务:
    def __init__(self):
        self.proc = None
        self.hooked_pid = None
        self.injected = set()          # 本次服务注入过的所有 pid（多开小程序时不止一个）
        self.ready = False
        self.need_autodetect = False   # 缓存配置不存在时自动回退扫描
        self.t_start = 0
        self.logf = open(LOG, "a", encoding="utf-8")

    def 写(self, msg):
        line = "[%s] %s" % (time.strftime("%H:%M:%S"), msg)
        print(line, flush=True)
        self.logf.write(line + "\n")
        self.logf.flush()

    def 启动(self):
        self.停止(quiet=True)
        auto = ["--auto-detect"] if self.need_autodetect else []
        # 优先用 esbuild 打包好的单文件：node 启动 ~1s，远快于 npx tsx 的 40s
        # ★ 2026-10-28 20:04：打包版**不用 shell=True**。
        #   shell 模式下 proc.pid 是 cmd.exe，node 是它的子进程，
        #   poll() 盯错对象 → 守护以为"服务已退出"→ 无限重启 → 撞 EADDRINUSE 30 次。
        built = os.path.join(SVC_DIR, "build", "index.cjs")
        if os.path.exists(built):
            node = shutil.which("node") or "node"
            cmd = [node, "build/index.cjs"] + auto + ["--debug-frida"]
            方式 = "打包版node"
            self.写("启动服务（%s / %s）..." % (方式,
                     "扫描偏移" if self.need_autodetect else "缓存偏移"))
            self.t_start = time.time()
            self.proc = subprocess.Popen(
                cmd, cwd=SVC_DIR, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                errors="replace", bufsize=1)
        else:
            cmd = 'npx tsx src/index.ts%s --debug-frida' % (" --auto-detect" if self.need_autodetect else "")
            方式 = "tsx源码"
            self.写("启动服务（%s / %s）..." % (方式,
                     "扫描偏移" if self.need_autodetect else "缓存偏移"))
            self.t_start = time.time()
            self.proc = subprocess.Popen(
                cmd, cwd=SVC_DIR, shell=True, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                errors="replace", bufsize=1)
        self.hooked_pid = None
        self.injected = set()          # 本次服务注入过的所有 pid（多开小程序时不止一个）
        self.ready = False
        threading.Thread(target=self._读, daemon=True).start()

    def _读(self):
        proc = self.proc
        for line in proc.stdout:
            line = line.rstrip()
            if not line:
                continue
            self.logf.write("    | " + line + "\n")
            self.logf.flush()
            m = re.search(r"pid:\s*(\d+)", line)
            if m:
                self.hooked_pid = int(m.group(1))
                self.写("已注入 pid=%d" % self.hooked_pid)
            if "version config not found" in line:
                self.need_autodetect = True
                self.写("⚠ 没有该版本偏移缓存，下次启动回退自动扫描")
            if "detected hook offsets:" in line:
                self.写("提示：把上面这行 JSON 存成 "
                       "frida/config/win32/addresses.<版本>.json 可免扫描")
            if READY_MARK in line:
                self.ready = True
                self.写("服务就绪，可打开小程序（耗时 %.2fs）" % (time.time() - self.t_start))
            if "miniapp client connected" in line:
                self.写("★ 小程序已连上 9421")

    def 停止(self, quiet=False):
        if self.proc and self.proc.poll() is None:
            subprocess.run("taskkill /F /T /PID %d" % self.proc.pid,
                           shell=True, capture_output=True)
            if not quiet:
                self.写("服务已停止")
        self.proc = None

    def 活着(self):
        """服务活着 = 62000 在监听。

        ★ 2026-10-28 19:28 修：以前用 proc.poll() 判断，实测会误判 ——
          node 明明起来了（端口 18864 在监听），poll() 却说已退出，
          于是守护每 2 秒杀一次重启一次，日志刷了 30 条 EADDRINUSE。
          改成直接探端口：只要在监听就算活着，简单也不会骗人。
        """
        try:
            s = socket.create_connection(("127.0.0.1", 62000), timeout=0.4)
            s.close()
            return True
        except Exception:
            return False


def main():
    try:
        ctypes.windll.kernel32.SetConsoleTitleW("三国-服务")
    except Exception:
        pass
    gap = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
    svc = 服务()
    svc.写("守护启动，检查间隔 %.1fs" % gap)
    svc.启动()
    上次探 = [0.0]          # 通道体检的时间戳（节流，别每轮都探）
    连续无效 = [0]          # 连续几次"游戏开着但钩子不通"
    下次允许 = [0.0]        # 下次允许重新注入的时间（退避，别把连接反复掐断）
    while True:
        time.sleep(gap)
        target = 找浏览器进程()
        if target is None:
            if svc.活着():
                svc.写("微信浏览器进程不存在，等待 ...")
            continue
        if not svc.活着():
            svc.写("服务已退出，重启")
            svc.启动()
            continue
        # 只有"这个进程从没被注入过"才重启。以前比的是"最后注入的那个 pid"，
        # 多开小程序时会来回横跳 → 每 3 秒重启一次，把好的连接反复掐断。
        if svc.injected and target not in svc.injected:
            svc.写("⚠ 出现新的浏览器进程 %s（已注入 %s），重新注入"
                   % (target, sorted(svc.injected)))
            svc.启动()
            continue
        # ★ 2026-10-28 19:45 钩子失效 → 自动重新注入
        #   场景：游戏关掉再开，frida 脚本随容器销毁失效，但 node 进程还活着，
        #         表现是"62000 端口在、eval 不通"。此时游戏重开，
        #         创建容器的那一刻没人拦 → 钩子永远挂不上（今天卡了一整天的根源）。
        #   以前只能手动重启通道，而 tsx 启动要 40 秒，根本抢不过用户关/开游戏。
        #   现在有打包版（1 秒启动），所以每 2 秒体检一次，一发现假活立刻重新注入。
        if svc.ready and (time.time() - svc.t_start) > 4 and (time.time() - 上次探[0]) > 3.0:
            上次探[0] = time.time()
            # ★ 2026-11-02 12:3x 修：以前这里还要求 `游戏窗口在()` 为真（窗口标题必须正好是
            #   「极品三国志」）。实测小程序窗口的标题并不是这个字符串 → 判断恒为 False →
            #   钩子失效后守护一句话都不说、永不重注入，表现为「开了代码又开了游戏，就是没挂上」。
            #   现在只认「通道假活」（端口在、eval 不通）这唯一事实，窗口标题不再参与决策。
            if not 通道活():
                连续无效[0] += 1
                if time.time() < 下次允许[0]:
                    continue
                if 连续无效[0] <= 2:
                    svc.写("⚠ 通道假活（游戏开着但钩子不通）→ 重新注入 %d/2" % 连续无效[0])
                    svc.启动()
                    下次允许[0] = time.time() + 12
                else:
                    # 关键：小程序若在注入器之前就开着，重新注入救不回来，
                    # 只能关掉小程序重开。以前在这里无限重启，反而把刚连上的钩子掐断。
                    svc.写("⚠ 钩子挂不上（小程序开得比注入器早）。"
                           "请在微信里关掉「极品三国志」再打开一次 —— 只需这一次")
                    下次允许[0] = time.time() + 30
            else:
                连续无效[0] = 0


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("手动中断")
