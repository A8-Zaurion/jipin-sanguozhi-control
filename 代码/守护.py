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
import os
import re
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


class 服务:
    def __init__(self):
        self.proc = None
        self.hooked_pid = None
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
        auto = " --auto-detect" if self.need_autodetect else ""
        # 优先用 esbuild 打包好的单文件：node 启动 0.46s，远快于 npx tsx 的 3.2s
        built = os.path.join(SVC_DIR, "build", "index.cjs")
        if os.path.exists(built):
            cmd = 'node build/index.cjs%s --debug-frida' % auto
            方式 = "打包版node"
        else:
            cmd = 'npx tsx src/index.ts%s --debug-frida' % auto
            方式 = "tsx源码"
        self.写("启动服务（%s / %s）..." % (方式,
                 "扫描偏移" if self.need_autodetect else "缓存偏移"))
        self.t_start = time.time()
        self.proc = subprocess.Popen(
            cmd, cwd=SVC_DIR, shell=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, encoding="utf-8",
            errors="replace", bufsize=1)
        self.hooked_pid = None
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
        return self.proc is not None and self.proc.poll() is None


def main():
    try:
        ctypes.windll.kernel32.SetConsoleTitleW("三国-服务")
    except Exception:
        pass
    gap = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
    svc = 服务()
    svc.写("守护启动，检查间隔 %.1fs" % gap)
    svc.启动()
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
        if svc.hooked_pid and svc.hooked_pid != target:
            svc.写("⚠ 浏览器进程变了 %s → %s，重新注入"
                   % (svc.hooked_pid, target))
            svc.启动()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("手动中断")
