# -*- coding: utf-8 -*-
"""
CDP 连接器（Chrome 通道，按左总 2026-10-27 五条规则实现）

规则：
1. Chrome 由外部 bat 启动，本脚本只连 ws://127.0.0.1:9222，绝不打开/关闭 Chrome
2. 连上后枚举全部 target + 所有 iframe（游戏在内嵌 iframe，不操作外层）
3. 识别失败/抓不到 → 重新枚举 iframe、切 frame，重试 2 次；不让用户重开浏览器
4. 任务结束只断开 CDP 连接，不关 Chrome 和游戏标签（热启动保留）
5. CDP 连续 3 次失败 → 抛 DegradeError，上层自动降级 Computer Use 截图模拟鼠标

用法：
    python 连接.py            # 诊断：打印所有 target 和 iframe
    在其他脚本里：from 连接 import Game
"""
import json
import time
import base64
import urllib.request

from ws import WS

HOST = "127.0.0.1"
PORT = 9222
GAME_URL_KEY = ("sgz", "san", "game", "laya", "cocos", "jp")  # 命中其一优先选为游戏 frame


class DegradeError(Exception):
    """CDP 连续失败 3 次，上层应降级到 Computer Use"""


_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _http_json(path, timeout=3.0):
    """强制绕过系统代理（环境变量 HTTP_PROXY 会把 127.0.0.1 请求转出去，返回 502）"""
    req = urllib.request.Request("http://%s:%d%s" % (HOST, PORT, path))
    return json.loads(_NO_PROXY_OPENER.open(req, timeout=timeout)
                      .read().decode("utf-8", "replace"))


def 枚举目标():
    """规则2：返回全部 target 列表（含 type=iframe 的 OOPIF）"""
    return _http_json("/json/list")


class Game:
    def __init__(self, verbose=True):
        self.v = verbose
        self.ws = None          # 当前挂的 target WebSocket
        self.target = None      # 当前 target 信息
        self.session = None     # Target.attachToTarget 的 sessionId
        self.frame_id = None    # 当前操作的 frame
        self.fail_count = 0     # 规则5：连续失败计数

    def log(self, *a):
        if self.v:
            print("[连接]", *a)

    # ---------------- 枚举 ----------------
    def 页面frame树(self, target_ws):
        """对某个 page target 枚举全部 frame（含同进程内嵌 iframe）"""
        tree = target_ws.call("Page.getFrameTree")["frameTree"]
        frames = []

        def walk(node, parent):
            f = node["frame"]
            frames.append({
                "frameId": f["frameId"],
                "url": f.get("url", ""),
                "name": f.get("name", ""),
                "parent": parent,
            })
            for c in node.get("childFrames", []):
                walk(c, f["frameId"])

        walk(tree, None)
        return frames

    def 枚举全部(self):
        """规则2：枚举所有 target（page/iframe）+ 每个 page 的 frame 树"""
        targets = 枚举目标()
        result = {"targets": targets, "frames": []}
        for t in targets:
            if t.get("type") not in ("page", "webview"):
                continue
            try:
                w = self._open_ws(t)
                result["frames"].extend(self.页面frame树(w))
                # 只断 WebSocket，不关页面（规则4）
                w.close()
            except Exception as e:
                self.log("枚举 frame 失败 %s: %s" % (t.get("url", "")[:60], e))
        return result

    def 选游戏frame(self):
        """从枚举结果里挑出游戏 iframe"""
        data = self.枚举全部()
        # 优先独立 iframe target（OOPIF）
        for t in data["targets"]:
            if t.get("type") == "iframe":
                return {"kind": "ooptarget", "target": t}
        # 其次 page 里 url 命中关键词、且不是顶层(有 parent)的 frame
        best = None
        for f in data["frames"]:
            if f["parent"] is None:
                continue
            url = f["url"].lower()
            if any(k in url for k in GAME_URL_KEY):
                return {"kind": "inproc", "frame": f, "page_targets": [
                    t for t in data["targets"] if t.get("type") == "page"]}
        return None

    # ---------------- 连接 ----------------
    def _open_ws(self, target):
        url = target["webSocketDebuggerUrl"]
        assert url.startswith("ws://%s:%d/" % (HOST, PORT)), url
        path = url.split(":%d" % PORT, 1)[1]
        return WS(HOST, PORT, path, timeout=8.0)

    def connect(self, retries=2):
        """规则3：失败重新枚举、重试 retries 次"""
        last_err = None
        for attempt in range(1 + retries):
            try:
                return self._connect_once()
            except Exception as e:
                last_err = e
                self.log("连接失败(第%d次): %s，重新枚举重试..." % (attempt + 1, e))
                time.sleep(0.5)
        self.fail_count += 1
        if self.fail_count >= 3:
            raise DegradeError("CDP 连续 %d 次失败：%s（规则5：降级 Computer Use）"
                               % (self.fail_count, last_err))
        raise ConnectionError("连接失败: %s" % last_err)

    def _connect_once(self):
        targets = 枚举目标()
        if not targets:
            raise ConnectionError("9222 在线但无 target（游戏标签可能没开）")
        pick = self.选游戏frame()

        if pick is None:
            # 没找到内嵌 iframe，先挂第一个 page（可能游戏直接就是顶层）
            pages = [t for t in targets if t.get("type") == "page"]
            if not pages:
                raise ConnectionError("只有非 page target: %s" %
                                      [t.get("type") for t in targets])
            self.target = pages[0]
            self.log("未识别出游戏 iframe，挂顶层 page:", self.target["url"][:80])
        elif pick["kind"] == "ooptarget":
            self.target = pick["target"]
            self.log("挂 OOPIF iframe target:", self.target["url"][:80])
        else:
            # 同进程 iframe：先 attach 到宿主 page，再用 frameId 定位
            self.target = pick["page_targets"][0]
            self.frame_id = pick["frame"]["frameId"]
            self.log("挂宿主 page:", self.target["url"][:60],
                     "frame:", pick["frame"]["url"][:60])

        self.ws = self._open_ws(self.target)
        self.ws.call("Page.enable")
        self.ws.call("Runtime.enable")
        # attach 出 sessionId，后面所有调用带 sessionId
        r = self.ws.call("Target.attachToTarget",
                         {"targetId": self.target["id"], "flatten": True})
        self.session = r["result"]["sessionId"]
        self.fail_count = 0
        self.log("已连接，sessionId=%s" % self.session[:12])
        return self

    # ---------------- 操作 ----------------
    def _call(self, method, params=None, timeout=8.0):
        if not self.ws:
            raise ConnectionError("未连接")
        msg = {"id": 0, "method": method, "params": params or {}}
        if self.session:
            msg["sessionId"] = self.session
        # 手写 ws.call 不带 sessionId，这里手动收发
        self.ws._id += 1
        msg["id"] = self.ws._id
        self.ws.send_json(msg)
        return self.ws.recv_json(want_id=msg["id"], timeout=timeout)

    def eval(self, expr, retries=2):
        """规则3：执行失败自动重新枚举/重连，重试 2 次"""
        for attempt in range(1 + retries):
            r = self._call("Runtime.evaluate",
                           {"expression": expr, "returnByValue": True,
                            "awaitPromise": True})
            if "result" in r:
                self.fail_count = 0
                return r["result"].get("result", {}).get("value")
            err = r.get("error", {})
            self.log("eval 失败(第%d次): %s，重新枚举重连..."
                     % (attempt + 1, err.get("message")))
            try:
                self.close(quiet=True)
            except Exception:
                pass
            time.sleep(0.5)
            self.connect(retries=1)
        self.fail_count += 1
        if self.fail_count >= 3:
            raise DegradeError("eval 连续失败 3 次（规则5：降级 Computer Use）")
        raise RuntimeError("eval 重试后仍失败")

    def tap(self, x, y, hold_ms=80):
        """规则沿用：Laya 只认 touch 不认 mouse"""
        self._call("Input.dispatchTouchEvent",
                   {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
        time.sleep(hold_ms / 1000.0)
        self._call("Input.dispatchTouchEvent",
                   {"type": "touchEnd", "touchPoints": []})
        time.sleep(0.2)  # 左总要求：点击后等 0.2s

    def 截图(self, retries=2):
        """返回 PNG bytes"""
        for attempt in range(1 + retries):
            r = self._call("Page.captureScreenshot", {"format": "png"})
            if "result" in r:
                self.fail_count = 0
                return base64.b64decode(r["result"]["data"])
            self.log("截图失败(第%d次): %s" % (attempt + 1, r.get("error")))
            try:
                self.close(quiet=True)
            except Exception:
                pass
            self.connect(retries=1)
        self.fail_count += 1
        if self.fail_count >= 3:
            raise DegradeError("截图连续失败 3 次（规则5：降级 Computer Use）")
        raise RuntimeError("截图重试后仍失败")

    # ---------------- 断开（规则4：只断连接，绝不关页面） ----------------
    def close(self, quiet=False):
        try:
            if self.ws:
                self.ws.close()  # 只关 WebSocket，不调 Target.closeTarget / Browser.close
        finally:
            self.ws = None
            self.session = None
            if not quiet:
                self.log("已断开 CDP 连接（Chrome 和游戏标签保持不动，供热启动）")


if __name__ == "__main__":
    try:
        targets = 枚举目标()
    except Exception as e:
        print("❌ 9222 连不上：%s" % e)
        print("   Chrome 未启动或未带 --remote-debugging-port=9222，请用 bat 启动（我不会代开）")
        raise SystemExit(1)

    print("=== 全部 target（%d 个）===" % len(targets))
    for t in targets:
        print("  [%s] %s" % (t.get("type"), t.get("url", "")[:100]))
        if t.get("title"):
            print("        title: %s" % t["title"][:60])

    g = Game()
    data = g.枚举全部()
    print("\n=== 所有 page 的 frame 树 ===")
    for f in data["frames"]:
        tag = "顶层" if f["parent"] is None else "  └ 内嵌"
        print("  %s %s" % (tag, f["url"][:100]))
    g.close()
