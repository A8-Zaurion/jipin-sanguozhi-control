# -*- coding: utf-8 -*-
"""
找字.py —— 直接问游戏「某个按钮在哪」（左总 17:09 抱怨"不知道点哪里"的根治方案）

原理：游戏跑在内嵌 iframe（window.frames[1]）里，Laya 引擎对象可直接访问。
      遍历它的显示树，按文字找控件，返回控件在舞台上的坐标 = 点击坐标（1:1，不用换算）。

为什么这是根治：以前靠截图像素猜坐标，窗口一变/相机一动全废；现在坐标是游戏自己给的。

用法
  python 找字.py 挑战            # 列出所有含"挑战"的控件及坐标
  python 找字.py 领取 --点       # 找到就点第一个
"""
import json
import sys

import 连接

# 在 frames[1] 里跑：遍历显示树，收集文字匹配的控件
JS = r"""
(function(kw){
  var L = window.frames[1].Laya;
  if (!L) return JSON.stringify({err:"no Laya"});
  var out = [], n = 0;
  var P = (L.Point || function(){});
  function pos(node){
    // 用包围盒两个角点求中心：Laya 文字节点常带中心锚点(pivot)，
    // 直接 localToGlobal(0,0) 可能已经是中心，再加 w/2 就会偏出去（左总反馈点错位置的真因）
    try {
      var w = node.width || 0, h = node.height || 0;
      var a = node.localToGlobal(new P(0,0));
      if (!w && !h) return [Math.round(a.x), Math.round(a.y)];
      var b = node.localToGlobal(new P(w,h));
      return [Math.round(a.x), Math.round(a.y), Math.round(b.x), Math.round(b.y)];
    } catch(e){ return null; }
  }
  function walk(node, depth){
    if (!node || depth > 60 || n > 20000) return;
    // 整棵子树不可见 → 直接剪掉。这是关键：游戏把不用的页面留在场景里（只设 visible=false），
    // 以前会把隐藏页的文字（地图标签、任务面板、底栏）一起读出来，导致"点到了看不见的按钮"。
    if (node.visible === false || node.alpha === 0) return;
    n++;
    var t = node.text;
    if (typeof t === "string" && t.indexOf(kw) >= 0){
      var p = pos(node);
      if (p) out.push({text: t.slice(0,24),
                       x: Math.min(p[0], p[2] !== undefined ? p[2] : p[0]),
                       y: Math.min(p[1], p[3] !== undefined ? p[3] : p[1]),
                       x2: Math.max(p[0], p[2] !== undefined ? p[2] : p[0]),
                       y2: Math.max(p[1], p[3] !== undefined ? p[3] : p[1]),
                       w: Math.round(node.width||0), h: Math.round(node.height||0)});
    }
    var ch = node._childs || node.children || null;
    if (ch) for (var i = 0; i < ch.length; i++) walk(ch[i], depth+1);
  }
  try {
    walk(L.stage, 0);
  } catch(e){ return JSON.stringify({err: String(e)}); }
  return JSON.stringify({n: n, hits: out.slice(0, LIMIT)});
})
"""


# 换算系数不再写死：用 标定.取几何() 从画布实测（scaleMode=showall，等比，画布铺满页面）
缩放 = 0.6422
缩放y = 0.6422
偏x = 0.0
偏y = 0.0


def 自标定(g):
    """每次开工前调一次：从当前画布/舞台实际尺寸算出换算系数。窗口怎么变都准。"""
    global 缩放, 缩放y, 偏x, 偏y
    import 标定
    d = 标定.取几何(g)
    sx, sy, ox, oy = 标定.算(d)
    缩放, 缩放y, 偏x, 偏y = sx, sy, ox, oy
    cr = d["canvasRect"]
    g.视口 = (cr["w"], cr["h"])          # 视口过滤要用，标定时顺手设上
    # 关键：find 返回的已经是"当前页 CSS 坐标"，必须让 tap 不再二次缩放
    g.基准 = (cr["w"], cr["h"])
    # 标题栏偏移：截图含顶部微信标题栏，触摸坐标按截图算（2026-10-27 20:15 实测确认）
    #   点 (24,18) 命中了截图 (24,18) 的微信侧栏图标 → 触摸坐标 = 截图CSS坐标
    #   所以 Laya 坐标 → 可点坐标 必须再加"截图高 − 画布高"
    try:
        import io as _io
        from PIL import Image as _Im
        with _Im.open(_io.BytesIO(g.截图(fmt="jpeg", quality=30))) as _im:
            截高 = _im.size[1] / 2.0
        偏y = 截高 - cr["h"]
        # 触摸坐标 = 截图CSS坐标（innerHeight 实测 754 = 截图CSS高）。
        # 所以基准和视口都设为浏览器视口尺寸 → 换算恒为 1，绝不二次缩放。
        try:
            vw = float(g.eval("window.innerWidth"))
            vh = float(g.eval("window.innerHeight"))
        except Exception:
            vw, vh = cr["w"], 截高
        g.视口 = (vw, vh)
        g.基准 = (vw, vh)
        return (sx, sy, ox, 偏y)
    except Exception:
        return (sx, sy, ox, oy)
    return (sx, sy, ox, oy)


def 中心(h):
    """控件中心（舞台坐标）—— 用包围盒，避免 pivot 导致的偏移"""
    x = (h.get("x", 0) + h.get("x2", h.get("x", 0))) / 2.0
    y = (h.get("y", 0) + h.get("y2", h.get("y", 0))) / 2.0
    return 转(x, y)


def 转(x, y):
    """Laya 舞台坐标 → 可点击的页面 CSS 坐标"""
    return int(round(偏x + x * 缩放)), int(round(偏y + y * 缩放y))


def 找(g, 关键字, 上限=20):
    js = "(%s)(%s)" % (JS.strip().replace("LIMIT", str(上限)),
                       json.dumps(关键字, ensure_ascii=False))
    raw = g.eval(js)
    if not raw:
        return []
    try:
        d = json.loads(raw)
    except Exception:
        return []
    if d.get("err"):
        print("JS 报错:", d["err"])
        return []
    return d.get("hits", [])


def 在视口(g, h, 边距=2):
    """控件是否在可见区域内（地图类文字常给出屏幕外坐标，比如 x=-1）"""
    if not g.视口:
        return True
    x, y = 转(h["x"] + h["w"] // 2, h["y"] + h["h"] // 2)
    return (边距 <= x <= g.视口[0] - 边距) and (边距 <= y <= g.视口[1] - 边距)


def 看得见(g, 关键字, 轮=4, 步=90, 等秒=0.5):
    """找目标；不在视野就用"你最左/最右"把它拖进来（左总教的拖地图）。
    返回可见的命中列表（可能为空）。"""
    import time as _t
    for i in range(轮):
        h = [x for x in 找(g, 关键字, 上限=40) if 在视口(g, x)]
        if h:
            return h
        # 四个方向轮着拖，不只拖一个方向
        方向表 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        dx, dy = 方向表[i % 4]
        g.拖拽(204 - 100 * dx, 400 - 100 * dy, 204 + 100 * dx, 400 + 100 * dy,
               步数=10, 后等=等秒)
        _t.sleep(0.15)
    return []


def 等(g, 关键字, 超时=5.0, 间隔=0.03):
    """轮询直到出现含关键字的控件。替代固定 sleep：界面一变就往下走，快 10 倍以上。"""
    import time as _t
    起 = _t.time()
    while _t.time() - 起 < 超时:
        h = 找(g, 关键字)
        if h:
            return h
        _t.sleep(间隔)
    return []


def 文本快照(g):
    """当前界面上所有可见非空文字的集合 —— 当界面指纹用（5ms，比截图快 18 倍）。
    ⚠ 必须用大上限：默认只取前 20 个节点，排在前面的多是空文字控件，会漏掉真正的标签。"""
    return frozenset(x["text"] for x in 找(g, "", 上限=3000) if x["text"].strip())


def 点(g, 关键字, 第几个=0, 等多久=5.0, 确认=True, 位移=(0, -18, 18, -32)):
    """找到就点，返回 True/False。点的是控件中心（按钮类控件中心就是可点区域）。"""
    h = 等(g, 关键字, 等多久)
    if not h or 第几个 >= len(h):
        return False
    t = h[第几个]
    x, y = 转(t["x"] + t["w"] // 2, t["y"] + t["h"] // 2)
    if not 确认:
        g.tap(x, y, hold_ms=60, 后等=0)
        return (x, y)
    # 文字标签可能挂在图标下方，点标签本身不一定触发 → 依次试 原位/上移/下移，直到界面文字变化
    旧 = 文本快照(g)
    for dy in 位移:
        g.tap(x, y + dy, hold_ms=70, 后等=0)
        for _ in range(12):                     # 最多等约 0.4 秒
            if 文本快照(g) != 旧:
                return (x, y + dy)
    return False


def 主():
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        if len(sys.argv) < 2:
            print(__doc__)
            return 1
        关键字 = sys.argv[1]
        点 = "--点" in sys.argv
        钮 = 找(g, 关键字)
        if not 钮:
            print("没找到含「%s」的控件" % 关键字)
            return 1
        for h in 钮:
            cx, cy = 转(h["x"] + h["w"] // 2, h["y"] + h["h"] // 2)
            print("  %-18s 点击 (%d,%d)" % (h["text"], cx, cy))
        if 点:
            h = 钮[0]
            x, y = 转(h["x"] + h["w"] // 2, h["y"] + h["h"] // 2)
            g.tap(x, y, hold_ms=150, 后等=2.0)
            print("已点「%s」(%d,%d)" % (h["text"], x, y))
    finally:
        g.close()
    return 0


if __name__ == "__main__":
    sys.exit(主())
