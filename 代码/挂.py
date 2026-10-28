# -*- coding: utf-8 -*-
"""
挂.py —— 常驻服务端：CDP 连接只建一次，全程不断开。

为什么要有它（2026-10-28 09:05 左总指出瓶颈）：
  以前每条命令都是「连接 → 操作 1~2 下 → 断开」，游戏里开着的面板一断开就丢，
  于是每步都要从头重走路径（开铸币厂面板今天走了 3 遍），98% 时间耗在重复定位上。

改成：
  本进程一直挂着 CDP 连接 + 一个本地 socket 服务（127.0.0.1:62002）。
  客户端（服.py）每次只发一条命令过来，毫秒级往返，**游戏侧连接永不重建**。
  面板开着就接着操作，不用重走路径。

同时维护页面状态机：
  每次 tap 之后自动用轻量指纹（读全部 text/label，约 30ms）更新 状态，
  客户端可以直接问「现在在哪一屏」，下一个动作基于它继续。

启动
  python 挂.py         # 前台运行（占住窗口）
停止
  python 挂.py 停
"""
import json
import socket
import sys
import threading
import time
import traceback

端口 = 62002
游戏端口 = 62000

g = None
锁 = threading.Lock()
状态 = {"页面": "未知", "更新于": 0, "字数": 0}
尺寸检查 = [0.0]      # 上次检查窗口尺寸的时间（节流用）

# ---------- 实时日志流（给 终端.py 看的） ----------
日志 = []
日志锁 = threading.Lock()
日志序 = [0]


def 写日志(文本, 页=None):
    with 日志锁:
        日志序[0] += 1
        日志.append({"id": 日志序[0],
                     "t": time.strftime("%H:%M:%S"),
                     "文本": 文本,
                     "页": 页 if 页 is not None else 状态.get("页面", "?")})
        if len(日志) > 1000:
            del 日志[:-800]
    return 日志序[0]

# ---------- 轻量页面指纹（规则在 认屏.py 里，只此一份） ----------
def 刷新状态():
    global 状态
    try:
        import 认屏
        字集 = 认屏.字面(g)
        状态 = {"页面": 认屏.认集(字集), "更新于": time.time(), "字数": len(字集)}
    except Exception:
        pass
    return 状态


# ---------- 操作分发 ----------
def 查尺寸(强制=False):
    """定期抽查窗口尺寸：左总拖一下窗口，坐标就全废了（以前只能重开服务）。

    10 秒最多查一次，一次 eval 约 10ms，代价可以忽略；变了就重标并写日志。
    """
    import 坐标
    if not 强制 and time.time() - 尺寸检查[0] < 10:
        return False
    尺寸检查[0] = time.time()
    try:
        if not 坐标.尺寸变了(g):
            return False
        print("[挂] 窗口尺寸变了，重新标定坐标…", flush=True)
        写日志("窗口尺寸变了 → 重新标定坐标")
        坐标.标定(g, 静默=False)
        写日志("坐标已重标 ×%.4f 偏(%.1f,%.1f)"
              % (坐标.快照()["sx"], 坐标.快照()["ox"], 坐标.快照()["oy"]))
        return True
    except Exception as e:
        print("[挂] 重标失败：%s" % e, flush=True)
        return False


def 执行(req):
    op = req.get("op")
    if op == "ping":
        return {"ok": True, "pid": id(g) % 100000}
    if op == "tap":
        前页 = 状态.get("页面", "?")
        查尺寸()
        # 收到的 x,y 是**舞台坐标**；g.tap 内部换算一次（坐标.转），这里不换
        g.tap(req["x"], req["y"], hold_ms=req.get("hold_ms", 100), 后等=req.get("后等", 0))
        # 默认**不**刷新页面状态：这里的 0.12+0.25=0.37 秒是纯等待，
        # 每次点击都白付一遍（实测把 75ms 的点击拖到 447ms）。
        # 需要页面状态的人自己调 op=状态（点字 的校验本来就走指纹，不依赖它）。
        if req.get("刷新", False):
            旧 = 状态.get("页面")
            time.sleep(0.12)
            刷新状态()
            if 状态.get("页面") == 旧 and 旧 not in ("未知", None):
                time.sleep(0.25)
                刷新状态()
        后页 = 状态.get("页面", "?")
        变 = "" if 前页 == 后页 else "  ⇒ %s" % 后页
        写日志("点舞台(%d,%d)  [%s]%s" % (req["x"], req["y"], 前页, 变))
        return {"ok": True, "状态": 状态}
    if op == "几何":
        import 坐标
        if not 坐标.就绪():
            坐标.标定(g)
        return {"ok": True, "几何": 坐标.快照()}
    if op == "重标":
        import 坐标
        坐标.标定(g, 静默=False)
        尺寸检查[0] = time.time()
        return {"ok": True, "几何": 坐标.快照()}
    if op == "写日志":
        n = 写日志(req.get("文本", ""))
        return {"ok": True, "id": n}
    if op == "日志":
        after = int(req.get("after", 0))
        with 日志锁:
            新 = [x for x in 日志 if x["id"] > after]
            尾 = 日志序[0]
        return {"ok": True, "日志": 新, "下一": 尾,
                "当前": 状态.get("页面", "?")}
    if op == "eval":
        return {"ok": True, "ret": g.eval(req["js"])}
    if op == "截图":
        import base64
        raw = g.截图(fmt=req.get("fmt", "png"), quality=req.get("quality", 80),
                     clip=tuple(req["clip"]) if req.get("clip") else None)
        return {"ok": True, "ret": base64.b64encode(raw).decode()}
    if op == "call":
        return {"ok": True, "ret": g._call(req["method"], req.get("params") or {})}
    if op == "拖拽":
        g.拖拽(req["x1"], req["y1"], req["x2"], req["y2"],
               步数=req.get("步数", 10), 每步=req.get("每步", 0.03), 后等=req.get("后等", 1.0))
        return {"ok": True}
    if op == "set":
        # 【已废弃】坐标系统一后 视口/基准 不再参与换算，仅为老客户端兼容保留。
        for k in ("视口", "基准"):
            if k in req:
                v = req[k]
                setattr(g, k, tuple(v) if isinstance(v, list) else v)
        return {"ok": True,
                "视口": list(g.视口) if getattr(g, "视口", None) else None,
                "基准": list(g.基准) if getattr(g, "基准", None) else None}
    if op == "状态":
        查尺寸()
        s = 刷新状态()
        return {"ok": True, "状态": s,
                "视口": list(g.视口) if getattr(g, "视口", None) else None,
                "基准": list(g.基准) if getattr(g, "基准", None) else None}
    if op == "刷新状态":
        return {"ok": True, "状态": 刷新状态()}
    if op == "退出":
        # 只 break 连接是不够的：主循环还在 accept，进程不会退（今天就是这样堆积了多个实例）
        import os
        threading.Timer(0.2, lambda: os._exit(0)).start()
        return {"ok": True, "bye": True}
    return {"ok": False, "err": "未知 op: %s" % op}


def 服务客户端(conn):
    try:
        buf = b""
        while True:
            data = conn.recv(65536)
            if not data:
                break
            buf += data
            if b"\n" not in buf:
                continue
            行, buf = buf.split(b"\n", 1)
            try:
                req = json.loads(行.decode("utf-8"))
            except Exception as e:
                conn.sendall((json.dumps({"ok": False, "err": "json: %s" % e}) + "\n").encode())
                continue
            try:
                with 锁:
                    resp = 执行(req)
            except Exception as e:
                resp = {"ok": False, "err": "%s | %s" % (e, traceback.format_exc()[-400:])}
            conn.sendall((json.dumps(resp, ensure_ascii=False) + "\n").encode())
            if req.get("op") == "退出":
                break
    except Exception:
        pass
    finally:
        try:
            conn.close()
        except Exception:
            pass


def 主():
    global g
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 游戏端口
    # 通道可能还没就绪（调试通道要几十秒），所以重试而不是直接崩
    for i in range(60):
        try:
            g.connect()
            break
        except Exception as e:
            print("[挂] 等游戏通道就绪… 第 %d 次 (%s)" % (i + 1, str(e)[:60]), flush=True)
            time.sleep(3)
    else:
        print("[挂] 连不上 62000。请先跑 启动通道.bat，等游戏进去后再启动本服务。", flush=True)
        return
    print("[挂] CDP 已连接（端口 %d），此连接全程保持" % 游戏端口, flush=True)
    # 标定不再放在启动路径上：标定要截一张图，游戏端无响应时会卡住，
    # 结果就是"CDP 连上了但 62002 永远起不来"（实测卡 27 秒以上）。
    # 认屏不依赖坐标，所以先让服务可用；坐标等到第一次点击时由
    # 连接._确保标定() 自动完成（那里有异常处理和重试）。
    # 不在启动路径上读页面：游戏切到后台/微信最小化时 eval 会一直等，
    # 结果就是"CDP 连上了但 62002 起不来"。状态等客户端来问时再读。

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # 防双开：Windows 上 SO_REUSEADDR 会让两个进程同时监听同一端口，
    # 客户端就会随机连到旧进程（旧代码、旧状态），排查起来极难。
    # 所以启动前先探一下端口，有人监听就自己退出。
    def _端口被占():
        探 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        探.settimeout(0.6)
        try:
            探.connect(("127.0.0.1", 端口))
            return True
        except Exception:
            return False
        finally:
            探.close()

    def _杀占端口的进程():
        """只杀确实在 LISTEN 我们端口的那个 pid，不碰别的 python 进程。"""
        try:
            import subprocess
            out = subprocess.run(["netstat", "-ano"], capture_output=True,
                                 text=True, errors="replace").stdout
            for 行 in out.splitlines():
                if (":%d" % 端口) in 行 and "LISTENING" in 行:
                    pid = 行.split()[-1]
                    subprocess.run(["taskkill", "/F", "/PID", pid],
                                   capture_output=True, text=True, errors="replace")
                    print("[挂] 已清理僵死进程 pid=%s" % pid, flush=True)
            time.sleep(0.6)
        except Exception as e:
            print("[挂] ⚠ 清理僵死进程失败：%s" % e, flush=True)

    # ⚠ 光"能连上"不代表服务活着：CDP 卡住时旧进程会一直占着端口不回包，
    # 新进程看到"端口通"就退出 → 表现就是"服务在跑，但什么都连不上"（实测反复踩）。
    # 所以必须真的 ping 一次要到回包，才算有活着的服务。
    def 端口有活服务():
        探 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        探.settimeout(1.5)
        try:
            探.connect(("127.0.0.1", 端口))
            探.sendall(json.dumps({"op": "ping"}).encode() + b"\n")
            数据 = 探.recv(4096)
            return bool(数据) and b"ok" in 数据
        except Exception:
            return False
        finally:
            探.close()

    if 端口有活服务():
        print("[挂] 端口 %d 已有活服务在跑（ping 有回应），本进程退出" % 端口, flush=True)
        return

    # 端口被占但不应答 = 僵死进程，必须清掉才能接管
    if _端口被占():
        print("[挂] 端口 %d 被僵死进程占用（ping 无回应），清理后接管" % 端口, flush=True)
        _杀占端口的进程()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 端口))
    srv.listen(8)
    print("[挂] 命令服务就绪 127.0.0.1:%d  （python 挂.py 停 可关闭）" % 端口, flush=True)
    while True:
        conn, _ = srv.accept()
        threading.Thread(target=服务客户端, args=(conn,), daemon=True).start()


def 停():
    try:
        s = socket.create_connection(("127.0.0.1", 端口), timeout=2)
        s.sendall((json.dumps({"op": "退出"}) + "\n").encode())
        print(s.recv(200).decode().strip())
        s.close()
    except Exception as e:
        print("停止失败（可能没在运行）：%s" % e)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "停":
        停()
    else:
        主()
