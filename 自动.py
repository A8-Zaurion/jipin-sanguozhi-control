# -*- coding: utf-8 -*-
"""
自动.py —— 单进程执行器：抓图 / 界面识别 / 点击 全在一个进程内完成

为什么要它：以前每次操作都要启动一次 python 或 node（各 ~1 秒），
一轮 20 步就要 40 秒。现在一次启动，之后每步只有 40-80ms。

用法：
    python 自动.py "tap 172 687; sleep 0.8; id; tap 201 258; sleep 1; id"

命令（用 ; 分隔）：
    id                 识别当前界面
    tap X Y            点击（CSS 坐标）
    tapv X Y           点击 → 等 0.2s → 识别（一步到位）
    drag X1 Y1 X2 Y2   拖拽
    sleep 秒
    shot 文件名        存一张截图到 截图/
    info               窗口尺寸 / 视口

输出：每步一行，最后一行是耗时汇总。加 --json 输出纯 JSON。
"""
import sys, os, json, time, ctypes, ctypes.wintypes as wt
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

import ws as WS             # 本地 WebSocket（无第三方依赖）
import 界面 as UI           # 界面指纹

CFG = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
TITLE_KW = CFG.get("window", {}).get("title", "极品三国志")
CDP_PORT = int(CFG.get("cdp", {}).get("port", 62000))
CLICK_WAIT = float(CFG.get("input", {}).get("wait_after_click", 0.2))

u = ctypes.windll.user32
g = ctypes.windll.gdi32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG),
                ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]


class Auto:
    def __init__(self):
        self.hwnd = self.find_hwnd()
        if not self.hwnd:
            raise SystemExit("找不到游戏窗口（标题含 %r）" % TITLE_KW)
        self.ws = WS.WS(port=CDP_PORT)
        self.fp = UI.load_fp()
        self._img = None          # 缓存的画面（tap/move 后失效）
        self.stats = []           # 每步耗时

    # ---------- 窗口 ----------
    def find_hwnd(self):
        found = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
        def cb(h, _):
            n = u.GetWindowTextLengthW(h)
            if n:
                b = ctypes.create_unicode_buffer(n + 1)
                u.GetWindowTextW(h, b, n + 1)
                if TITLE_KW in b.value:
                    found.append(h)
            return True

        u.EnumWindows(cb, 0)
        return found[0] if found else None

    def rect(self):
        r = wt.RECT()
        u.GetWindowRect(self.hwnd, ctypes.byref(r))
        return r.left, r.top, r.right, r.bottom

    # ---------- 抓图 ----------
    def grab(self, force=False):
        if self._img is not None and not force:
            return self._img
        l, t, r, b = self.rect()
        W, H = r - l, b - t
        if W < 100 or H < 100:
            if u.IsIconic(self.hwnd):
                u.ShowWindow(self.hwnd, 9)
                time.sleep(0.5)
                l, t, r, b = self.rect()
                W, H = r - l, b - t
        hdc = u.GetWindowDC(self.hwnd)
        mdc = g.CreateCompatibleDC(hdc)
        bmp = g.CreateCompatibleBitmap(hdc, W, H)
        g.SelectObject(mdc, bmp)
        u.PrintWindow(self.hwnd, mdc, 2)
        bi = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), W, -H, 1, 32, 0, 0, 0, 0, 0, 0)
        buf = ctypes.create_string_buffer(W * H * 4)
        g.GetDIBits(mdc, bmp, 0, H, buf, ctypes.byref(bi), 0)
        g.DeleteObject(bmp)
        g.DeleteDC(mdc)
        u.ReleaseDC(self.hwnd, hdc)
        self._img = Image.frombuffer("RGBA", (W, H), buf, "raw", "BGRA", 0, 1).convert("RGB")
        return self._img

    # ---------- 识别 ----------
    def identify(self):
        """只算 3 个锚点区域，不用全图"""
        img = self.grab(force=True)
        # 全图平均亮度：判断有没有半透明遮罩（弹窗打开时明显变暗）
        self.bright = float(np.asarray(img.convert("L"), dtype=np.float32).mean())
        sig = UI.signature(img)
        if not self.fp:
            return "?", 0.0
        best, bd = None, 1e9
        for name, samples in self.fp.items():
            d = min(float(np.linalg.norm(sig - np.array(s, dtype=np.float32))) for s in samples)
            if d < bd:
                bd, best = d, name
        # 距离太大 = 没见过的界面：存图留档，但仍返回最近名字（不中断流程）
        if bd > UI.UNKNOWN_DIST:
            p = os.path.join(ROOT, "截图", "未知_" + time.strftime("%H%M%S") + ".png")
            try:
                img.save(p)
            except Exception:
                pass
            best = best + "?"
        return best, bd

    # ---------- 输入 ----------
    def tap(self, x, y, hold_ms=80):
        self.ws.call("Input.dispatchTouchEvent", {
            "type": "touchStart",
            "touchPoints": [{"x": int(x), "y": int(y), "id": 1, "radiusX": 2, "radiusY": 2, "force": 1}],
        })
        time.sleep(hold_ms / 1000.0)
        self.ws.call("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        self._img = None

    def drag(self, x1, y1, x2, y2, steps=12, hold_ms=60):
        self.ws.call("Input.dispatchTouchEvent", {
            "type": "touchStart",
            "touchPoints": [{"x": int(x1), "y": int(y1), "id": 1, "radiusX": 2, "radiusY": 2, "force": 1}],
        })
        time.sleep(hold_ms / 1000.0)
        for i in range(1, steps + 1):
            x = x1 + (x2 - x1) * i / steps
            y = y1 + (y2 - y1) * i / steps
            self.ws.call("Input.dispatchTouchEvent", {
                "type": "touchMove",
                "touchPoints": [{"x": int(x), "y": int(y), "id": 1, "radiusX": 2, "radiusY": 2, "force": 1}],
            })
            time.sleep(0.01)
        self.ws.call("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        self._img = None

    def wait_for(self, names, timeout=3.0, poll=0.03):
        """轮询识别，直到命中目标界面（比死等 sleep 快得多）。
        names 可以是 'A' 或 'A|B' 多选一。返回 (界面, 距离, 耗时秒)"""
        targets = [n.strip() for n in names.split("|") if n.strip()]
        t0 = time.time()
        last = ("?", 0.0)
        while time.time() - t0 < timeout:
            ui, d = self.identify()
            last = (ui, d)
            base = ui.rstrip("?")
            if base in targets:
                return ui, d, time.time() - t0
            time.sleep(poll)
        return last[0], last[1], time.time() - t0

    # ---------- 脚本执行 ----------
    def run(self, script, as_json=False):
        t_all = time.time()
        out = []
        for raw in script.split(";"):
            cmd = raw.strip()
            if not cmd:
                continue
            parts = cmd.split()
            op = parts[0].lower()
            t0 = time.time()
            rec = {"op": op}
            try:
                if op == "id":
                    ui, d = self.identify()
                    rec.update(ui=ui, dist=round(d, 2), bright=round(getattr(self, "bright", 0), 1))
                elif op == "tap":
                    self.tap(float(parts[1]), float(parts[2]))
                    rec["at"] = [parts[1], parts[2]]
                    time.sleep(CLICK_WAIT)
                elif op == "tapv":
                    self.tap(float(parts[1]), float(parts[2]))
                    rec["at"] = [parts[1], parts[2]]
                    time.sleep(CLICK_WAIT)
                    ui, d = self.identify()
                    rec.update(ui=ui, dist=round(d, 2), bright=round(getattr(self, "bright", 0), 1))
                elif op == "tapw":
                    # tap + 等目标界面出现（替代 sleep，快很多）
                    self.tap(float(parts[1]), float(parts[2]))
                    rec["at"] = [parts[1], parts[2]]
                    ui, d, el = self.wait_for(parts[3], timeout=float(parts[4]) if len(parts) > 4 else 3.0)
                    rec.update(ui=ui, dist=round(d, 2), bright=round(getattr(self, "bright", 0), 1), wait=round(el, 2))
                elif op == "wait":
                    ui, d, el = self.wait_for(parts[1], timeout=float(parts[2]) if len(parts) > 2 else 3.0)
                    rec.update(ui=ui, dist=round(d, 2), bright=round(getattr(self, "bright", 0), 1), wait=round(el, 2))
                elif op == "drag":
                    self.drag(*[float(p) for p in parts[1:5]])
                    self._img = None
                elif op == "sleep":
                    time.sleep(float(parts[1]))
                    rec["s"] = parts[1]
                elif op == "shot":
                    name = parts[1] if len(parts) > 1 else "auto.png"
                    p = os.path.join(ROOT, "截图", name)
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    self.grab(force=True).save(p)
                    rec["file"] = name
                elif op == "info":
                    l, t, r, b = self.rect()
                    rec.update(w=r - l, h=b - t, hwnd=self.hwnd)
                else:
                    rec["skip"] = cmd
            except Exception as e:
                rec["err"] = "%s: %s" % (type(e).__name__, e)
            rec["ms"] = int((time.time() - t0) * 1000)
            self.stats.append(rec)
            out.append(rec)
            if not as_json:
                s = " ".join("%s=%s" % (k, v) for k, v in rec.items() if k not in ("op", "ms"))
                print("[%4dms] %-6s %s" % (rec["ms"], op, s))
        total = int((time.time() - t_all) * 1000)
        self.log(script, out, total)
        if as_json:
            print(json.dumps({"steps": out, "total_ms": total}, ensure_ascii=False))
        else:
            print("--- 合计 %dms / %d 步 ---" % (total, len(out)))
        return out

    def log(self, script, steps, total):
        """写一条 JSONL 复盘日志（供 复盘.py 统计）"""
        try:
            p = os.path.join(ROOT, "记忆", "操作日志.jsonl")
            os.makedirs(os.path.dirname(p), exist_ok=True)
            rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "script": script,
                   "total_ms": total, "steps": steps}
            with open(p, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        except Exception:
            pass

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


def main():
    args = [a for a in sys.argv[1:] if a != "--json"]
    as_json = "--json" in sys.argv
    script = " ".join(args) if args else "info; id"
    a = Auto()
    try:
        a.run(script, as_json=as_json)
    finally:
        a.close()


if __name__ == "__main__":
    main()
