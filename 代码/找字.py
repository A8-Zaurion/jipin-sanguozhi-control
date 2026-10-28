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


# 坐标换算全交给 坐标.py（唯一权威）。本文件返回的一切坐标都是**舞台坐标**，
# 读到就能直接喂给 g.tap()，中间不做任何换算 —— 这是左总第三优先级的要求。
缩放 = 0.6422      # 只读镜像，方便排查时对比 坐标.快照()
缩放y = 0.6422
偏x = 0.0
偏y = 0.0


def 自标定(g):
    """开工前调一次：算好换算常量（存 坐标.py 全局），本文件只镜像一份供排查。"""
    global 缩放, 缩放y, 偏x, 偏y
    import 坐标
    坐标.标定(g)
    s = 坐标.快照()
    缩放, 缩放y = s["sx"], s["sy"]
    偏x, 偏y = s["ox"], s["oy"]
    try:
        g.视口 = 坐标.快照()["SW"], 坐标.快照()["SH"]     # 老代码还在读，给个舞台尺寸
    except Exception:
        pass
    return (缩放, 缩放y, 偏x, 偏y)


def 中心(h):
    """控件中心（**舞台坐标**，可直接 tap）—— 用包围盒，避免 pivot 导致的偏移"""
    x = (h.get("x", 0) + h.get("x2", h.get("x", 0))) / 2.0
    y = (h.get("y", 0) + h.get("y2", h.get("y", 0))) / 2.0
    return 转(x, y)


def 转(x, y):
    """【历史兼容】以前这里做舞台→CSS；现在坐标系统一成舞台，原样返回。

    留着是为了不打断旧脚本：如果谁还在调用它，结果仍然是能直接 tap 的坐标。
    """
    return (round(x, 1), round(y, 1))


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
    """控件中心是否在**舞台可见范围内**（地图类文字常给出屏幕外坐标，比如 x=-1）。

    以前拿截图视口判，等于又引入一套坐标；现在直接用舞台尺寸，零换算。
    """
    import 坐标
    SW, SH = 坐标.舞台()
    x, y = 中心(h)
    return (边距 <= x <= SW - 边距) and (边距 <= y <= SH - 边距)


def 看得见(g, 关键字, 轮=4, 步=90, 等秒=0.5):
    """找目标；不在视野就用"你最左/最右"把它拖进来（左总教的拖地图）。
    返回可见的命中列表（可能为空）。"""
    import time as _t
    import 坐标
    SW, SH = 坐标.舞台()
    mx, my = SW / 2.0, SH / 2.0
    for i in range(轮):
        h = [x for x in 找(g, 关键字, 上限=40) if 在视口(g, x)]
        if h:
            return h
        # 四个方向轮着拖，不只拖一个方向（舞台坐标，拖拽内部换一次）
        方向表 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        dx, dy = 方向表[i % 4]
        g.拖拽(mx - 160 * dx, my - 160 * dy, mx + 160 * dx, my + 160 * dy,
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


JS_指纹 = r"""
(function(){
  var L = window.frames[1].Laya;
  var h = 2166136261, n = 0, c = 0;
  function walk(nd, d){
    if (!nd || d > 40 || n > 20000) return;
    if (nd.visible === false || nd.alpha === 0) return;
    n++;
    var t = (typeof nd.text === "string" ? nd.text : "") + "|" +
            (typeof nd.label === "string" ? nd.label : "");
    var sk = ""; try { sk = nd.skin || ""; } catch(e){}
    if (t !== "|" || sk){
      c++;
      var s = t + "|" + sk;
      for (var i = 0; i < s.length; i++){ h ^= s.charCodeAt(i); h = (h * 16777619) >>> 0; }
    }
    var ch = nd._childs || nd.children;
    if (ch) for (var i = 0; i < ch.length; i++) walk(ch[i], d + 1);
  }
  walk(L.stage, 0);
  return JSON.stringify({h: h, n: n, c: c});
})
"""


def 文本快照(g):
    """当前界面上所有可见非空文字的集合 —— 当界面指纹用（5ms，比截图快 18 倍）。
    ⚠ 必须用大上限：默认只取前 20 个节点，排在前面的多是空文字控件，会漏掉真正的标签。"""
    return frozenset(x["text"] for x in 找(g, "", 上限=3000) if x["text"].strip())


def 指纹(g):
    """界面指纹（int）：text + label + skin 的哈希 + 节点数。约 15ms，零截图。

    这是"点击后校验"的地基：只要游戏的任何可见状态变了（面板出现、按钮消失、
    倒计时开始、红点消失），指纹就一定变。比逐字比对文本快也更敏感。
    返回 (哈希, 参与哈希的节点数)。
    """
    raw = g.eval(JS_指纹.strip() + "()")
    try:
        d = json.loads(raw)
        return (d.get("h"), d.get("c"))
    except Exception:
        return (raw, 0)


def 点(g, 关键字, 第几个=0, 等多久=5.0, 确认=True, **kw):
    """找到就点 —— 现在统一走 点字.点（含双层校验，失败不换坐标硬试）。

    ⚠ 旧版会在 (0,-18,+18,-32) 四个位置盲试，正是"无效点击"的来源，已删除。
    """
    import 点字
    if not 等(g, 关键字, 等多久):
        return False
    ok, _ = 点字.点(g, 关键字, 序号=第几个, 验证=确认, **kw)
    return ok


def 主():
    import 点字
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        if len(sys.argv) < 2:
            print(__doc__)
            return 1
        关键字 = sys.argv[1]
        要点击 = "--点" in sys.argv
        自标定(g)
        钮 = 找(g, 关键字)
        if not 钮:
            print("没找到含「%s」的控件" % 关键字)
            return 1
        for h in 钮:
            cx, cy = 转(h["x"] + h["w"] // 2, h["y"] + h["h"] // 2)
            print("  %-18s 舞台(%d,%d)" % (h["text"], cx, cy))
        if 要点击:
            ok, d = 点字.点(g, 关键字)
            print("点「%s」→ %s  %s" % (关键字, "✓生效" if ok else "✗未生效",
                                       d.get("原因", "")))
    finally:
        g.close()
    return 0


if __name__ == "__main__":
    sys.exit(主())
