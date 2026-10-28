# -*- coding: utf-8 -*-
"""
服.py —— 常驻服务的客户端：接口与 连接.Game 完全一致，所以老模块一行都不用改。

用法
    import 服
    g = 服.接()          # 拿到代理对象（不新建 CDP 连接，只用本地 socket）
    g.tap(150, 300)      # 走常驻进程
    g.视口                # 从常驻进程同步过来的
    服.状态()             # 直接问"现在在哪一屏"

为什么快：
    每条命令只做一次 127.0.0.1 往返（约 1~2ms），
    CDP 连接、游戏页面、开着的面板全都留在常驻进程里，不会被重建。
"""
import base64
import json
import socket

端口 = 62002


class 连不上(Exception):
    pass


class 代理:
    """把调用转发给常驻进程；对外暴露和 连接.Game 一样的接口。"""

    def __init__(self, port=端口):
        self._端口 = port
        self._视口 = None
        self._基准 = None
        self._s = None          # 复用的长连接（以前每次请求都新建 socket，白花 7ms）
        self._buf = b""
        # 确认常驻进程活着
        try:
            self._发({"op": "ping"})
        except Exception as e:
            self.断()
            raise 连不上(
                "常驻进程没在运行（%s）。\n先开一个窗口跑：python 挂.py" % e)

    # ---------- 底层 ----------
    def 断(self):
        try:
            if self._s:
                self._s.close()
        except Exception:
            pass
        self._s = None
        self._buf = b""

    def _连(self):
        if self._s is None:
            self._s = socket.create_connection(("127.0.0.1", self._端口), timeout=30)
            self._s.settimeout(30)
            self._buf = b""
        return self._s

    def _发(self, req):
        """一个请求一行、一个响应一行。连接复用；断了自动重连一次。"""
        数据 = (json.dumps(req, ensure_ascii=False) + "\n").encode()
        最后 = None
        for 试 in range(2):
            try:
                s = self._连()
                s.sendall(数据)
                while b"\n" not in self._buf:
                    d = s.recv(65536)
                    if not d:
                        raise 连不上("常驻进程关了连接")
                    self._buf += d
                行, self._buf = self._buf.split(b"\n", 1)
                r = json.loads(行.decode("utf-8"))
                if "视口" in r and r["视口"]:
                    self._视口 = tuple(r["视口"])
                if "基准" in r and r["基准"]:
                    self._基准 = tuple(r["基准"])
                if not r.get("ok"):
                    raise RuntimeError(r.get("err", "未知错误"))
                return r
            except RuntimeError:
                raise                      # 服务端返回的业务错误，不要重试
            except Exception as e:
                最后 = e
                self.断()
        raise 连不上("常驻进程无响应：%s" % 最后)

    # ---------- 与 Game 一致的方法 ----------
    def tap(self, x, y, hold_ms=100, 后等=0, 校验=False):
        """(x, y) 是**舞台坐标**，换算在常驻进程里做一次。"""
        self._发({"op": "tap", "x": round(float(x), 2), "y": round(float(y), 2),
                  "hold_ms": int(hold_ms), "后等": float(后等), "刷新": False})
        return True

    def 几何(self):
        """问常驻进程要换算常量 —— 客户端绝不自己算，保证两边一套系数"""
        return self._发({"op": "几何"}).get("几何")

    def eval(self, js):
        return self._发({"op": "eval", "js": js}).get("ret")

    def _call(self, method, params=None):
        return self._发({"op": "call", "method": method, "params": params or {}}).get("ret")

    def 截图(self, fmt="png", quality=80, clip=None, **kw):
        """clip=(x,y,w,h) 只截这块（设备 CSS 坐标）。以前不支持 clip，
        传进来会被 **kw 吃掉不报错，导致"截了但图是空的"。"""
        req = {"op": "截图", "fmt": fmt, "quality": quality}
        if clip:
            req["clip"] = list(clip)
        r = self._发(req)
        return base64.b64decode(r["ret"])

    def 拖拽(self, x1, y1, x2, y2, 步数=10, 每步=0.03, 后等=1.0):
        self._发({"op": "拖拽", "x1": round(float(x1), 2), "y1": round(float(y1), 2),
                  "x2": round(float(x2), 2), "y2": round(float(y2), 2), "步数": int(步数),
                  "每步": float(每步), "后等": float(后等)})
        return True

    def close(self):
        """只关这条本地 socket；常驻进程里的 CDP 连接和游戏面板都留着，下次接着用。"""
        self.断()
        return None

    def 重标(self):
        """窗口尺寸/缩放变了以后强制重标坐标（正常不用管，挂会每 10 秒自查）"""
        return self._发({"op": "重标"}).get("几何")

    def 状态(self):
        """问常驻进程当前在哪一屏（它每次点击后都自动更新）"""
        return self._发({"op": "状态"}).get("状态")

    def 日志(self, 文本):
        """往实时终端里写一行（终端.py 会滚动显示）"""
        return self._发({"op": "写日志", "文本": 文本})

    # ---------- 属性同步 ----------
    @property
    def 视口(self):
        if self._视口 is None:
            self.状态()
        return self._视口

    @视口.setter
    def 视口(self, v):
        self._视口 = tuple(v) if v else None
        self._发({"op": "set", "视口": list(self._视口)})

    @property
    def 基准(self):
        return self._基准

    @基准.setter
    def 基准(self, v):
        self._基准 = tuple(v) if v else None
        self._发({"op": "set", "基准": list(self._基准)})


def 接(port=端口):
    return 代理(port)


def 状态():
    """问常驻进程：现在在哪一屏（它每次点击后都会自动更新）"""
    s = socket.create_connection(("127.0.0.1", 端口), timeout=10)
    try:
        s.sendall((json.dumps({"op": "状态"}) + "\n").encode())
        buf = b""
        while b"\n" not in buf:
            d = s.recv(65536)
            if not d:
                break
            buf += d
    finally:
        s.close()
    r = json.loads(buf.split(b"\n", 1)[0].decode("utf-8"))
    if not r.get("ok"):
        raise RuntimeError(r.get("err"))
    return r["状态"]


# 兼容旧代码：有些模块写 from 连接 import Game
Game = 代理
