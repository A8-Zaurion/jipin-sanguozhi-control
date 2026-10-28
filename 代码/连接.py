# -*- coding: utf-8 -*-
"""
CDP 连接器 —— 双通道自适应

通道A：微信小程序 WMPF  ws://127.0.0.1:62000  （裸 CDP 代理，无 HTTP 发现，直连后走 Target.*）
通道B：Chrome 网页       ws://127.0.0.1:9222   （有 /json/list 发现）

左总定的操作纪律（2026-10-27）：
1. 启动器由外部 bat 负责，本脚本只连，不启不停不关任何进程/浏览器
2. 连上先枚举全部 target + 所有 iframe，游戏在内嵌 iframe，不操作外层
3. 识别失败/抓不到 → 重新枚举、切 frame，重试 2 次；不许要求重开浏览器
4. 结束只断开 CDP 连接，不关 Chrome、不关游戏标签、不杀微信进程
5. 连续 3 次失败 → 抛 DegradeError，上层降级 Computer Use 兜底
"""
import json
import time
import base64
import socket
import urllib.request

from ws import WS

HOST = "127.0.0.1"
PORT_WMPF = 62000     # 微信小程序（裸 CDP 代理）
PORT_CHROME = 9222    # Chrome（有 /json 发现）
CANDIDATE_PORTS = [PORT_WMPF, PORT_CHROME]

GAME_URL_KEY = ("sgz", "sanguo", "san", "game", "laya", "cocos", "jp")

_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class DegradeError(Exception):
    """连续 3 次失败，上层应降级 Computer Use"""


# ============ 禁点区（像素实测，2026-10-27 17:1x 复核） ============
# 地图底部「国家 xxx：…」聊天滚动条。**位置不固定**：实测同一账号两种状态下差 35 个 CSS 像素
#   无弹窗（今天主城）：CSS 679~699
#   有弹窗（旧图 标记后.jpg）：CSS 645~665  ← 之前误当成唯一值记成了 600~640
# 所以正式做法是运行期用 刷怪.找聊天条() 检测红色「国家」标签来定位；
# 下面这个常量只是检测失败时的兜底（区间取两者并集，避开任务条 646 以上、底栏 712 以下）。
聊天条禁区 = [(648, 702)]


def 落禁区(y, 区间表):
    for y0, y1 in 区间表 or ():
        if y0 <= y <= y1:
            return (y0, y1)
    return None


def 端口活着(port, timeout=1.0):
    try:
        s = socket.create_connection((HOST, port), timeout=timeout)
        s.close()
        return True
    except Exception:
        return False


def _http_json(port, path, timeout=3.0):
    """强制绕过系统代理（HTTP_PROXY 会把 127.0.0.1 请求转出去返回 502）"""
    req = urllib.request.Request("http://%s:%d%s" % (HOST, port, path))
    return json.loads(_NO_PROXY_OPENER.open(req, timeout=timeout)
                      .read().decode("utf-8", "replace"))


class Game:
    # ===== 归一化坐标（左总 2026-10-27 16:48：窗口一变坐标就全废，改成按比例走）=====
    # 所有脚本里写的 (x, y) 都是「基准视口」下的 CSS 坐标；真实点击按当前视口等比例缩放。
    # 基准 = 2026-10-27 实测的 816×1476 物理 / 408×738 CSS。窗口怎么变都不再重标。
    基准 = (408.0, 738.0)

    def __init__(self, port=None, verbose=True):
        self.v = verbose
        self.port = port
        self.ws = None
        self.session = None
        self.target = None
        self.frame_id = None
        self.fail_count = 0
        # 禁点区：[(y0,y1), ...]，命中即丢弃点击（不入游戏）。
        # 默认空，谁需要谁设（刷怪.py 扫图时设 聊天条禁区），避免误杀面板里的绿「领取」。
        self.禁点区 = []
        self.拦截数 = 0
        self.拦截记录 = []
        self.视口 = None          # 最近一次截图得到的 CSS 尺寸 (w, h)
        self.归一 = True          # 关掉就按原始坐标点（排查用）

    def 换算(self, x, y):
        """基准坐标 → 当前视口坐标"""
        if not self.归一 or not self.视口:
            return x, y
        sx = self.视口[0] / self.基准[0]
        sy = self.视口[1] / self.基准[1]
        return x * sx, y * sy


    def log(self, *a):
        if self.v:
            print("[连接]", *a)

    def _过禁区(self, x, y, 允许禁区=False):
        """返回 True=可以点；False=已在本地丢弃（并计数）"""
        if 允许禁区 or not self.禁点区:
            return True
        段 = 落禁区(y, self.禁点区)
        if 段 is None:
            return True
        self.拦截数 += 1
        self.拦截记录.append((int(x), int(y), 段))
        if len(self.拦截记录) <= 20:
            print("[连接] ⛔ 拦截点击 (%d,%d) —— 落在禁点区 y %d~%d"
                  % (x, y, 段[0], 段[1]), flush=True)
        return False

    # ---------------- 通道探测 ----------------
    def 探测通道(self):
        for p in ([self.port] if self.port else CANDIDATE_PORTS):
            if not 端口活着(p):
                continue
            if p == PORT_CHROME:
                try:
                    _http_json(p, "/json/version")
                    return p, "chrome"
                except Exception:
                    continue
            return p, "wmpf"
        raise ConnectionError(
            "62000 和 9222 都不通：WMPFDebugger 服务没起，或 Chrome 没带调试端口")

    # ---------------- 枚举 ----------------
    def _ws_to(self, port, path="/"):
        return WS(HOST, port, path, timeout=10.0)

    def 枚举目标(self):
        """规则2：枚举全部 target；9222 走 /json/list，62000 走 Target.getTargets"""
        if self.port == PORT_CHROME:
            try:
                return _http_json(self.port, "/json/list")
            except Exception:
                pass
        w = self._ws_to(self.port)
        try:
            r = w.call("Target.getTargets", timeout=6.0)
            infos = r.get("result", {}).get("targetInfos", [])
            return [{"type": t.get("type"), "url": t.get("url", ""),
                     "title": t.get("title", ""), "id": t.get("targetId"),
                     "webSocketDebuggerUrl": None} for t in infos]
        finally:
            w.close()

    def 页面frame树(self, target_id):
        """对某个 target attach 后拉 frame 树（含同进程内嵌 iframe）"""
        w = self._ws_to(self.port)
        try:
            r = w.call("Target.attachToTarget",
                       {"targetId": target_id, "flatten": True}, timeout=6.0)
            sid = r["result"]["sessionId"]

            def call(method, params=None):
                w._id += 1
                mid = w._id
                w.send_json({"id": mid, "method": method,
                             "params": params or {}, "sessionId": sid})
                return w.recv_json(want_id=mid, timeout=6.0)

            call("Page.enable")
            resp = call("Page.getFrameTree")
            tree = resp.get("result", {}).get("frameTree", {})
            frames = []

            def walk(node, parent):
                f = node.get("frame", {})
                frames.append({"frameId": f.get("frameId"), "url": f.get("url", ""),
                               "name": f.get("name", ""), "parent": parent})
                for c in node.get("childFrames", []) or []:
                    walk(c, f.get("frameId"))

            if tree:
                walk(tree, None)
            return sid, frames
        finally:
            w.close()

    def 枚举全部(self):
        targets = self.枚举目标()
        out = {"targets": targets, "frames": []}
        for t in targets:
            if t.get("type") not in ("page", "webview", "other"):
                continue
            try:
                _, frames = self.页面frame树(t["id"])
                out["frames"].extend(frames)
            except Exception as e:
                self.log("拉 frame 树失败 %s: %s" % (t.get("url", "")[:50], e))
        return out

    # ---------------- 连接 ----------------
    def connect(self, retries=2):
        last = None
        for i in range(1 + retries):
            try:
                return self._connect_once()
            except Exception as e:
                last = e
                self.log("连接失败(第%d次): %s → 重新枚举重试" % (i + 1, e))
                time.sleep(0.6)
        self.fail_count += 1
        if self.fail_count >= 3:
            raise DegradeError("连续 %d 次失败：%s（降级 Computer Use）"
                               % (self.fail_count, last))
        raise ConnectionError("连接失败: %s" % last)

    def _connect_once(self):
        if not self.port:
            self.port, kind = self.探测通道()
            self.log("通道: %s (port %d)" % (kind, self.port))

        # WMPF 62000 是裸管道：无需 Target.attachToTarget，命令直接发（不带 sessionId）
        if self.port == PORT_WMPF:
            self.ws = self._ws_to(self.port)
            self.session = None
            self.target = {"id": "miniapp", "url": "wechat-miniapp", "type": "page"}
            # 握手：DevTools 打开时先发这几条
            for m in ("Runtime.enable", "Page.enable", "Log.enable"):
                try:
                    self._call(m, timeout=6.0)
                except Exception as e:
                    self.log("握手 %s 失败: %s" % (m, e))
            self.fail_count = 0
            self.log("已连接 WMPF 直连模式（无 session）")
            return self

        targets = self.枚举目标()
        if not targets:
            raise ConnectionError("端口通但无 target（小程序/游戏没加载？）")
        pages = [t for t in targets if t.get("type") in ("page", "webview")]
        if not pages:
            raise ConnectionError("无 page target: %s"
                                  % [t.get("type") for t in targets])
        pick = None
        for t in pages:
            if any(k in (t.get("url") or "").lower() for k in GAME_URL_KEY):
                pick = t
                break
        self.target = pick or pages[0]
        self.ws = self._ws_to(self.port)
        self.ws.call("Page.enable")
        self.ws.call("Runtime.enable")
        r = self.ws.call("Target.attachToTarget",
                         {"targetId": self.target["id"], "flatten": True})
        self.session = r["result"]["sessionId"]
        self.fail_count = 0
        self.log("已连接 target=%s session=%s"
                 % ((self.target.get("url") or "")[:60], self.session[:10]))
        return self

    # ---------------- 调用 ----------------
    def _call(self, method, params=None, timeout=10.0):
        if not self.ws:
            raise ConnectionError("未连接")
        self.ws._id += 1
        mid = self.ws._id
        msg = {"id": mid, "method": method, "params": params or {}}
        if self.session:
            msg["sessionId"] = self.session
        self.ws.send_json(msg)
        return self.ws.recv_json(want_id=mid, timeout=timeout)

    def eval(self, expr, retries=2):
        last = None
        for i in range(1 + retries):
            try:
                r = self._call("Runtime.evaluate",
                               {"expression": expr, "returnByValue": True,
                                "awaitPromise": True})
                if "result" in r:
                    self.fail_count = 0
                    return r["result"].get("result", {}).get("value")
                last = r.get("error")
                self.log("eval 失败(第%d次): %s" % (i + 1, last))
            except Exception as e:
                last = e
                self.log("eval 异常(第%d次): %s" % (i + 1, e))
            try:
                self.close(quiet=True)
            except Exception:
                pass
            time.sleep(0.5)
            self.connect(retries=1)
        self.fail_count += 1
        if self.fail_count >= 3:
            raise DegradeError("eval 连续失败 3 次（降级 Computer Use）")
        raise RuntimeError("eval 失败: %s" % last)

    def tap(self, x, y, hold_ms=80, 后等=0.2, 允许禁区=False):
        """Laya 只认 touch，不认 mouse（已实测）。后等=0 时由调用方自己测反应时间"""
        if not self._过禁区(x, y, 允许禁区):      # 禁区带是按基准坐标量的，先判再换算
            return False
        x, y = self.换算(x, y)
        x, y = int(x), int(y)                     # numpy int64 不能进 json
        self._call("Input.dispatchTouchEvent",
                   {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
        time.sleep(hold_ms / 1000.0)
        self._call("Input.dispatchTouchEvent",
                   {"type": "touchEnd", "touchPoints": []})
        if 后等:
            time.sleep(后等)


    def 连点(self, 点列, hold_ms=28, 间隔_ms=70, 允许禁区=False):
        """流水连点：不等单条响应（帧直灌 TCP），只在收尾统一 drain。
        比 tap() 省掉每次往返的读延迟。点列 = [(x,y), ...] 或 [(x,y,间隔ms), ...]
        返回实际发出的点击数（被禁点区丢弃的不算）。"""
        if not self.ws:
            raise ConnectionError("未连接")
        点列 = [it for it in 点列 if self._过禁区(it[0], it[1], 允许禁区)]
        点列 = [(int(self.换算(it[0], it[1])[0]), int(self.换算(it[0], it[1])[1]))
                + tuple(it[2:]) for it in 点列]
        if not 点列:
            return 0
        ws = self.ws
        ids = []
        for item in 点列:
            if len(item) == 3:
                x, y, gap = item
            else:
                x, y = item
                gap = 间隔_ms
            ws._id += 1
            m1 = {"id": ws._id,
                  "method": "Input.dispatchTouchEvent",
                  "params": {"type": "touchStart",
                             "touchPoints": [{"x": x, "y": y}]}}
            if self.session:
                m1["sessionId"] = self.session
            ws.send_json(m1)
            ids.append(ws._id)
            time.sleep(hold_ms / 1000.0)
            ws._id += 1
            m2 = {"id": ws._id,
                  "method": "Input.dispatchTouchEvent",
                  "params": {"type": "touchEnd", "touchPoints": []}}
            if self.session:
                m2["sessionId"] = self.session
            ws.send_json(m2)
            ids.append(ws._id)
            time.sleep(gap / 1000.0)
        # 收尾：把响应读干净（不阻塞太久）
        try:
            want = set(ids)
            got = 0
            deadline = time.time() + 2.0
            while got < len(want) and time.time() < deadline:
                r = ws.recv_json(want_id=None, timeout=0.3)
                if r is None:
                    break
                if r.get("id") in want:
                    got += 1
        except Exception:
            pass
        return len(点列)

    def 拖拽(self, x1, y1, x2, y2, 步数=12, 每步=0.016, 后等=0.0):
        """地图拖拽：touchStart → 多点 touchMove → touchEnd"""
        x1, y1 = self.换算(x1, y1)
        x2, y2 = self.换算(x2, y2)
        self._call("Input.dispatchTouchEvent",
                   {"type": "touchStart", "touchPoints": [{"x": x1, "y": y1}]})
        for i in range(1, 步数 + 1):
            x = x1 + (x2 - x1) * i / 步数
            y = y1 + (y2 - y1) * i / 步数
            self._call("Input.dispatchTouchEvent",
                       {"type": "touchMove",
                        "touchPoints": [{"x": int(x), "y": int(y)}]})
            time.sleep(每步)
        self._call("Input.dispatchTouchEvent",
                   {"type": "touchEnd", "touchPoints": []})
        if 后等:
            time.sleep(后等)

    def 截图(self, retries=2, fmt="png", quality=None, clip=None, scale=None):
        """
        fmt: "png" | "jpeg"
        clip: (x, y, w, h) CSS 坐标，只截这块（快很多）
        scale: 缩放系数，0.5 = 半分辨率
        """
        params = {"format": fmt}
        if fmt == "jpeg":
            params["quality"] = quality if quality is not None else 60
        if clip:
            params["clip"] = {"x": clip[0], "y": clip[1],
                              "width": clip[2], "height": clip[3], "scale": 1}
        if scale is not None:
            params["clip"] = params.get("clip") or {
                "x": 0, "y": 0,
                "width": 384, "height": 714, "scale": 1}
            params["clip"]["scale"] = scale
        last = None
        for i in range(1 + retries):
            try:
                r = self._call("Page.captureScreenshot", params)
                if "result" in r:
                    self.fail_count = 0
                    raw = base64.b64decode(r["result"]["data"])
                    try:
                        from PIL import Image as _Im
                        import io as _io
                        with _Im.open(_io.BytesIO(raw)) as _im:
                            self.视口 = (_im.size[0] / 2.0, _im.size[1] / 2.0)
                    except Exception:
                        pass
                    return raw
                last = r.get("error")
            except Exception as e:
                last = e
            self.log("截图失败(第%d次): %s" % (i + 1, last))
            try:
                self.close(quiet=True)
            except Exception:
                pass
            self.connect(retries=1)
        self.fail_count += 1
        if self.fail_count >= 3:
            raise DegradeError("截图连续失败 3 次（降级 Computer Use）")
        raise RuntimeError("截图失败: %s" % last)

    def close(self, quiet=False):
        """规则4：只断 WebSocket，绝不 Target.close / Browser.close / 杀进程"""
        try:
            if self.ws:
                self.ws.close()
        finally:
            self.ws = None
            self.session = None
            if not quiet:
                self.log("已断开 CDP（微信/Chrome 和游戏界面保持原样）")


if __name__ == "__main__":
    g = Game()
    try:
        port, kind = g.探测通道()
        print("✅ 通道可用: %s  port=%d" % (kind, port))
        g.port = port
        data = g.枚举全部()
        print("\n=== targets (%d) ===" % len(data["targets"]))
        for t in data["targets"]:
            print("  [%s] %s | %s" % (t.get("type"), (t.get("title") or "")[:30],
                                      (t.get("url") or "")[:80]))
        print("\n=== frames (%d) ===" % len(data["frames"]))
        for f in data["frames"]:
            print("  %s %s" % ("顶层" if f["parent"] is None else "  └",
                               (f["url"] or "")[:95]))
    except Exception as e:
        print("❌ %s" % e)
        raise SystemExit(1)
