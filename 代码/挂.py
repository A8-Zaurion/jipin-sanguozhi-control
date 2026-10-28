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

# ---------- 轻量页面指纹（只读 text/label，不截图，约 30ms） ----------
JS_指纹 = r"""
(function(){
  var L = window.frames[1].Laya, out = [], n = 0;
  function walk(nd, d){
    if (!nd || d > 40 || n > 20000) return;
    if (nd.visible === false || nd.alpha === 0) return;
    n++;
    if (typeof nd.text === "string" && nd.text) out.push(nd.text.slice(0, 20));
    else if (typeof nd.label === "string" && nd.label) out.push(nd.label.slice(0, 20));
    var ch = nd._childs || nd.children;
    if (ch) for (var i = 0; i < ch.length; i++) walk(ch[i], d + 1);
  }
  walk(L.stage, 0);
  return JSON.stringify(out);
})
"""


def _认页面(字集):
    """用文字组合判断当前在哪一屏（纯字符串匹配，几乎零成本）"""
    k = set(字集)

    def 含(*ws):
        return all(w in k for w in ws)

    def 有(w):
        return any(w in x for x in k)

    if 有("进入游戏"):
        return "登录页"
    if 有("升级铸币厂") or 有("升级农庄") or 有("升级官邸") or 有("有空闲的建筑队列"):
        return "建筑升级面板"
    if 有("任意铸币厂") or 有("任意农庄"):
        return "官邸升级面板"
    if 有("政务奖励") or 有("今日剩余次数"):
        return "政务页"
    if 有("章节奖励") or 有("章节任务"):
        return "章节任务面板"
    if 有("下一战") or 有("撤退"):
        return "战斗"
    if 有("剩余挑战次数") or 有("刷新对手"):
        return "群雄列表"
    if 有("演武场") and 有("探险"):
        return "征战页"
    if 有("已招募") or 有("未招募"):
        return "英雄列表"
    if 有("武力") and 有("智力") and 有("魅力") and 有("统御"):
        return "武将详情"
    if 有("爵位条件") or 有("官邸等级上限"):
        return "爵位页"
    if 有("爵位") and 有("幕府") and 有("史册"):
        return "建筑操作条"
    if 含("世界", "英雄", "征战", "仓库"):
        return "主界面"
    # 世界地图 / 封地主城 都靠"独有的地名或建筑名"判断
    if 有("马贼") or 有("匈奴斥候") or 有("官渡") or 有("邺城") or 有("邯郸") or 有("村落"):
        return "世界地图"
    if 有("官邸") or 有("农庄") or 有("铸币厂") or 有("锯木厂") or 有("步兵营") or 有("骑兵营"):
        return "封地主城"
    return "未知"


def 刷新状态():
    global 状态
    try:
        raw = g.eval(JS_指纹.strip() + "()")
        字集 = json.loads(raw) if raw else []
        状态 = {"页面": _认页面(字集), "更新于": time.time(), "字数": len(字集)}
    except Exception:
        pass
    return 状态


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


# ---------- 操作分发 ----------
def 执行(req):
    op = req.get("op")
    if op == "ping":
        return {"ok": True, "pid": id(g) % 100000}
    if op == "tap":
        前页 = 状态.get("页面", "?")
        查尺寸()
        # 收到的 x,y 是**舞台坐标**；g.tap 内部换算一次（坐标.转），这里不换
        g.tap(req["x"], req["y"], hold_ms=req.get("hold_ms", 100), 后等=req.get("后等", 0))
        if req.get("刷新", True):
            # tap 现在发完就走（不等回包），界面可能还没变，所以给一帧再读；
            # 还是旧页面就再等一次 —— 只读，不点，不会造成多余操作。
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
        raw = g.截图(fmt=req.get("fmt", "png"), quality=req.get("quality", 80))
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
    # 标定一次，换算常量存本进程全局：客户端点击只送舞台坐标，这里换一次就发出去
    try:
        import 坐标
        for i in range(12):
            try:
                # 前 8 次严格（拿不到截图就重试，避免标题栏未知导致整屏偏 78 像素）
                坐标.标定(g, 静默=(i > 0), 允许无截图=(i >= 8))
                break
            except Exception as e:
                print("[挂] 等游戏画面就绪再标定…第 %d 次 (%s)" % (i + 1, str(e)[:70]),
                      flush=True)
                time.sleep(2)
    except Exception as e:
        print("[挂] ⚠ 标定失败（%s），点击会按 1:1 发送" % e, flush=True)
    刷新状态()
    print("[挂] 当前页面：%s" % 状态["页面"], flush=True)

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # 防双开：Windows 上 SO_REUSEADDR 会让两个进程同时监听同一端口，
    # 客户端就会随机连到旧进程（旧代码、旧状态），排查起来极难。
    # 所以启动前先探一下端口，有人监听就自己退出。
    探 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    探.settimeout(0.4)
    try:
        探.connect(("127.0.0.1", 端口))
        探.close()
        print("[挂] 端口 %d 已有服务在跑，本进程退出（避免双开）" % 端口, flush=True)
        return
    except Exception:
        探.close()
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
