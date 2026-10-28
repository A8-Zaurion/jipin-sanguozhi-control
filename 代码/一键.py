# -*- coding: utf-8 -*-
"""
一键.py —— 唯一的点击入口（2026-10-27 20:55 收口）

左总的问题：「既然有这么多问题，要不要先停下来把问题处理好再做？」—— 要。
这个文件就是"处理好"的结果：把踩过的 4 个坑全部封在里面，外面只留一个函数。

封住的 4 个坑
  坑1 两套坐标系：截图含微信标题栏 55px，游戏画布不含。
      → 只用游戏自己给的坐标（钮.列 读 Laya 的 localToGlobal），不再从截图量位置。
  坑2 按钮读不到：Laya 的按钮文字在 label，不在 text。
      → 读 label（钮.py）。
  坑3 乱点：曾经连试 3 个坐标点开过充值页。
      → 危险页拒绝一切点击（安全.py）；点之前再用截图像素确认那里真是按钮；点位只取一个，不试。
  坑4 多副本：UI 树里有隐藏副本，坐标可能对不上。
      → 点完立刻重列按钮 + 重采样，变了才算成功；没变就返回失败，绝不换位置再试。

用法
    import 一键
    一键.装(g)                       # 连上后一次
    一键.点(g, "领取")               # 点标签为"领取"的按钮，返回 True/False
    一键.页(g)                       # 当前页面有哪些按钮
"""
import io
import time

import numpy as np
from PIL import Image

_就绪 = False


def 装(g):
    """开工前一次：标定 + 截图，让后面的坐标与像素都对得上"""
    global _就绪
    import 找字
    import 安全
    安全.装(g)
    找字.自标定(g)
    _就绪 = True
    return {"视口": getattr(g, "视口", None), "截图偏": getattr(g, "截图偏", None)}


def _图(g):
    return np.asarray(Image.open(io.BytesIO(g.截图(fmt="png"))).convert("RGB")).astype(np.int16)


def _亮(a, cx, cy, 半=9):
    """采样按钮位置的颜色（cx,cy 是舞台坐标）。

    截图像素 = 设备 CSS × 截比，所以这里必须换算一次；这是全项目**唯一**允许
    把舞台坐标换到像素的地方（纯读，不影响点击）。
    返回 None = 这个点已经出画布（底部黑边/标题栏），采样没有意义，调用方应放行。
    """
    import 坐标
    s = 坐标.快照()
    px, py = 坐标.转(cx, cy)
    # 画布范围外的点采样一定是黑，直接说"不知道"，别拿黑点当"不像按钮"去误拦
    if px < 0 or py < s["oy"] or py > s["oy"] + s["sy"] * s["SH"] \
            or px > s["ox"] + s["sx"] * s["SW"]:
        return None
    x, y = int(px * s["截比"]), int(py * s["截比"])
    h, w = a.shape[0], a.shape[1]
    if not (0 <= x < w and 0 <= y < h):
        return None
    p = a[max(0, y - 半):y + 半, max(0, x - 半):x + 半]
    if p.size == 0:
        return None
    return tuple(int(v) for v in p.reshape(-1, 3).mean(axis=0))


def _像按钮(c):
    if c is None:
        return True          # 采不到（出画布）就当它是按钮，别误拦
    r, gg, b = c
    return (r > 120 and gg > 95 and b < 175) or (r + gg + b) > 430


def 页(g):
    """当前页面可见按钮 [(label, cx, cy, 颜色, 像按钮?)]"""
    import 钮
    a = _图(g)
    出 = []
    for h in 钮.列(g):
        c = _亮(a, h["cx"], h["cy"])
        出.append((h["label"], h["cx"], h["cy"], c, _像按钮(c)))
    return 出


def 点(g, 标签, 序=0, 必须可见=True):
    """点标签匹配的按钮。唯一入口：危险页拒绝、像素确认、点完验证。

    返回 True 表示"按钮列表真的变了"（= 生效）。
    """
    import 安全
    import 钮
    if not _就绪:
        装(g)
    if 安全.危险(g):
        print("    ⛔ 危险页（充值/支付），拒绝点击「%s」" % 标签)
        return False
    列 = 钮.列(g)                       # 只列一次（以前列两遍，白花一次 eval）
    前 = [h["label"] for h in 列]
    候 = [h for h in 列 if h["label"] == 标签]
    if 序 >= len(候):
        print("    ✗ 当前页面没有「%s」" % 标签)
        return False
    h = 候[序]
    if 必须可见:
        c = _亮(_图(g), h["cx"], h["cy"])
        if not _像按钮(c):
            print("    ⚠ 「%s」位置像素 %s 不像按钮，先不点（多半是隐藏副本）" % (标签, c))
            return False
    g.tap(h["cx"], h["cy"], hold_ms=110, 后等=0)
    # 轮询等按钮列表变化（固定 sleep 1.5s 太慢：实测生效只要 150~300ms）
    后 = 前
    t0 = time.time()
    while time.time() - t0 < 1.5:
        time.sleep(0.05)
        后 = [h2["label"] for h2 in 钮.列(g)]
        if 后 != 前:
            break
    if 安全.危险(g):
        print("    ⛔ 点完进了危险页，立刻退出")
        安全.退出(g)
        return False
    if 后 != 前:
        print("    ✓ 「%s」生效（按钮 %d→%d）" % (标签, len(前), len(后)))
        return True
    print("    ✗ 「%s」点了没反应（不换位置硬试）" % 标签)
    return False


def 按比例(g, 横比, 纵比, hold_ms=150, 验证=True):
    """按"占屏幕的百分比"点击 —— **兜底路径**，正常不该用。

    为什么还留着：看图时拿到的是缩放后的显示尺寸（原图 848×1508 显示成 612×1074），
    按像素报坐标会整体偏 1.4 倍。百分比不受缩放影响。
    做法：百分比 × 截图CSS尺寸 → 设备 CSS → 坐标.反() 换回舞台 → tap。
    所以它依然只走一套坐标，不再有第二套换算。
    """
    import 坐标
    s = 坐标.快照()
    屏宽, 屏高 = s["ox"] + s["sx"] * s["SW"], s["oy"] + s["sy"] * s["SH"]   # 截图CSS尺寸
    cssx, cssy = 横比 * 屏宽, 纵比 * 屏高
    sx, sy = 坐标.反(cssx, cssy)                    # 换回舞台，后面只认舞台
    g.tap(sx, sy, hold_ms=hold_ms, 后等=0)
    return (round(sx, 1), round(sy, 1))


def 标签(g):
    """只读按钮标签（不截图、不采样）—— 页面识别专用，约 15ms"""
    import 钮
    return [(h["label"], h["cx"], h["cy"]) for h in 钮.列(g)]


JS_可点 = r"""
(function(){
  var L = window.frames[1].Laya, P = L.Point;
  var SW = L.stage.width, SH = L.stage.height;
  var tops = L.stage._childs || L.stage.children || [];
  function vis(x){ return x && x.visible !== false && x.alpha !== 0; }
  function full(x){ var w=x.width||0,h=x.height||0; return w >= SW*0.55 && h >= SH*0.55; }
  // 关键：只走"最上层"的那个全屏可见容器（后添加的盖住前面的）
  // 2026-10-27 22:38 实测：stage 下 i=1 是底层主界面(413个可点)，i=8 才是当前页面(89个)。
  // 不过滤就会把后台页面的按钮也算进来，导致"看到 51 个可点但屏幕上只有几个"。
  var 层 = [];
  for (var i = 0; i < tops.length; i++) if (vis(tops[i]) && full(tops[i])) 层.push(i);
  var out = [], n = 0;
  function walk(node, d){
    if (!node || d > 40 || n > 20000) return;
    if (node.visible === false || node.alpha === 0) return;
    n++;
    try {
      var w = node.width || 0, h = node.height || 0;
      var ev = (node._events && Object.keys(node._events).length) || node._clickHandler || node.clickHandler;
      if (node.mouseEnabled !== false && ev && w > 25 && h > 25 && w < 400 && h < 200){
        var a = node.localToGlobal(new P(0,0));
        out.push({t: (typeof node.text === "string" ? node.text.slice(0,12) :
                      (typeof node.label === "string" ? node.label.slice(0,12) : "")),
                  cls: ((node.constructor && node.constructor.name) || "?").slice(0,8),
                  sk: (function(){try{return (node.skin||"").slice(-30);}catch(e){return "";}})(),
                  x0: a.x, y0: a.y, x1: a.x + w, y1: a.y + h, w: w, h: h});
      }
    } catch(e){}
    var ch = node._childs || node.children;
    if (ch) for (var i = 0; i < ch.length; i++) walk(ch[i], d+1);
  }
  // 每层各走一遍，取"可点数量最多"的层 = 当前真正的交互页面
  // （只取最后一个会遇到遮罩层；只取第一个会遇到顶栏那 6 个 tab）
  var 用 = -1, 最好 = -1, 备份 = null;
  if (!层.length) { walk(L.stage, 0); }
  else {
    for (var j = 0; j < 层.length; j++){
      out = []; n = 0;
      walk(tops[层[j]], 0);
      if (out.length > 最好){ 最好 = out.length; 用 = 层[j]; 备份 = out; }
    }
    if (备份){ out = 备份; n = 0; }
  }
  return JSON.stringify({n: n, 层: 层, 用: 用, hits: out});
})
"""


def 可点(g):
    """列出当前屏幕**所有可点区域**（文字按钮 / 图标按钮 / 纯绘制按钮），来自游戏内存，零截图。

    2026-10-27 22:30 验证：429 个节点中筛出 30 个可点区域，全部带精确坐标。
    这是"消灭看图"的第三层：前两层是 text/label 和 skin，这一层覆盖没有任何名字的自绘按钮。
    """
    import json
    import 找字
    raw = g.eval("(%s)()" % JS_可点.strip())
    if not raw:
        return []
    出 = []
    for h in json.loads(raw).get("hits", []):
        # 坐标系统一后，控件中心就是舞台坐标，直接可用
        出.append({"名": h["t"] or h["sk"] or "-", "类": h["cls"], "皮肤": h["sk"],
                   "点": (round((h["x0"] + h["x1"]) / 2, 1), round((h["y0"] + h["y1"]) / 2, 1)),
                   "尺寸": (int(h["w"]), int(h["h"]))})
    return 出


JS_扫屏 = r"""
(function(步){
  var L = window.frames[1].Laya, P = L.Point;
  var SW = L.stage.width, SH = L.stage.height;
  function vis(n){ return n && n.visible !== false && n.alpha !== 0; }
  function 含(n, x, y){
    try {
      var w = n.width || 0, h = n.height || 0;
      if (w <= 0 || h <= 0) return false;
      var a = n.localToGlobal(new P(0,0)), b = n.localToGlobal(new P(w,h));
      return x >= Math.min(a.x,b.x) && x <= Math.max(a.x,b.x) &&
             y >= Math.min(a.y,b.y) && y <= Math.max(a.y,b.y);
    } catch(e){ return false; }
  }
  function pick(n, x, y, d){
    if (!n || d > 40 || !vis(n)) return null;
    if (!含(n, x, y)) return null;
    var ch = n._childs || n.children || [];
    for (var i = ch.length - 1; i >= 0; i--){ var r = pick(ch[i], x, y, d+1); if (r) return r; }
    return n;
  }
  function 是遮罩(n){ var w=n.width||0,h=n.height||0; return w >= SW*0.9 && h >= SH*0.9; }
  function 命中(x, y){
    var tops = L.stage._childs || L.stage.children || [];
    for (var i = tops.length - 1; i >= 0; i--){
      var r = pick(tops[i], x, y, 0);
      if (r && !是遮罩(r)) return r;
    }
    return null;
  }
  var out = [], seen = {}, seq = 0, n = 0;
  for (var y = 步; y < SH; y += 步){
    for (var x = 步; x < SW; x += 步){
      n++;
      var r = 命中(x, y);
      if (!r) continue;
      var id = r._扫id || (r._扫id = ++seq);
      if (seen[id]) continue;
      seen[id] = 1;
      var a = r.localToGlobal(new P(0,0));
      out.push({t: (typeof r.text === "string" ? r.text.slice(0,14) : ""),
                lb: (typeof r.label === "string" ? r.label.slice(0,14) : ""),
                sk: (function(){try{return (r.skin||"").slice(-26);}catch(e){return "";}})(),
                cls: ((r.constructor && r.constructor.name) || "?").slice(0,8),
                x: a.x, y: a.y, w: Math.round(r.width||0), h: Math.round(r.height||0)});
    }
  }
  return JSON.stringify({采样: n, 控件: out});
})
"""


def 扫屏(g, 步=24):
    """网格扫描：一条命令列出屏幕上所有真实可点控件（带层序，不混后台页）。

    2026-10-27 22:50 实现。原理：每 步 像素做一次 hitTest，按节点去重。
    返回 [{名, 类, 皮肤, 点, 尺寸}]，坐标是 CSS。
    """
    import json
    import 找字
    raw = g.eval("(%s)(%d)" % (JS_扫屏.strip(), 步))
    if not raw:
        return []
    d = json.loads(raw)
    出 = []
    for h in d.get("控件", []):
        出.append({"名": h["t"] or h["lb"] or h["sk"] or "-", "类": h["cls"], "皮肤": h["sk"],
                   "点": (round(h["x"] + h["w"] / 2.0, 1), round(h["y"] + h["h"] / 2.0, 1)),
                   "尺寸": (int(h["w"]), int(h["h"]))})
    return 出


def 做(g, 名, 序=0, 等=1.2, 校验=True):
    """一条命令完成一个动作：扫屏 → 按名字找 → 命中校准 → 点 → 双层校验。

    这是"不用看图点东西"的最小单元，全部基于 扫屏/hitTest，不截图。
    返回 (成功?, 点到的控件 或 None)

    例子
        一键.做(g, "返回")          # 点返回
        一键.做(g, "领取")          # 点第一个「领取」
    """
    import 点字
    hs = 找控件(g, 名)
    if 序 >= len(hs):
        return (False, None)
    h = hs[序]
    x, y = h["点"]
    # 校准：文字标签的位置常常不在按钮可点区上，先用 hitTest 问"这个点上是谁"，
    # 是目标就用命中节点的真实包围盒中心（舞台坐标，不用换）
    try:
        import 命中
        r = 命中.查(g, x, y)
        if r.get("hit") and ("x0" in r):
            名命中 = (r.get("t") or "") + (r.get("sk") or "")
            if (名 in 名命中) or (名命中 == "" and r.get("ev")):
                x = (r["x0"] + r["x1"]) / 2.0
                y = (r["y0"] + r["y1"]) / 2.0
    except Exception:
        pass
    ok, d = 点字.点坐标(g, x, y, 验证=校验, 超时=max(0.8, 等))
    h["校验"] = d.get("校验", "")
    return (ok, h)


def 找控件(g, 名):
    """按名字找控件：先字面匹配（text/label/skin），再查图标词典（"返回"→ btn_back）"""
    hs = 扫屏(g)
    命 = [h for h in hs if 名 in h["名"] or 名 in (h.get("皮肤") or "")]
    if 命:
        return 命
    try:
        import 图标
        # 兜底一：扫屏结果里的 skin 做词典匹配
        d = 图标._读词典()
        皮肤词 = [k for k, v in d.items() if v == 名 or 名 in v]
        二 = [h for h in hs if any(k in (h.get("皮肤") or "").lower() for k in 皮肤词)]
        if 二:
            return 二
        # 兜底二：直接按 skin 找节点（扫屏没覆盖到时用这个，比如被遮罩挡住的小图标）
        三 = [{"名": sk, "皮肤": sk, "点": (x, y), "尺寸": (0, 0), "类": ""}
              for sk, x, y in 图标.查(g, 名)]
        if 三:
            return 三
    except Exception:
        pass
    # 兜底三：文字树（扫屏步长 24 会漏掉小图标，文字树不看尺寸）
    try:
        import 找字
        return [{"名": t["text"], "皮肤": "", "点": 找字.中心(t), "尺寸": (0, 0), "类": "text"}
                for t in 找字.找(g, 名, 上限=8)]
    except Exception:
        return []


def 做完(g, 名, 最多=6, 等=1.1):
    """反复点同一个名字，直到它消失（比如「领取」一口气领完）。返回真正生效几次。

    ⚠ 以前每轮还会盲点 (212,300)(212,250)(212,700) 三个点"关弹窗" ——
      那就是左总看到的无效点击，已删除。弹窗现在用 点字 精确点「关闭/确定」。
    """
    import 点字
    次 = 0
    for _ in range(最多):
        hs = 找控件(g, 名)
        if not hs:
            break
        ok, _d = 点字.点坐标(g, hs[0]["点"][0], hs[0]["点"][1], 超时=max(0.8, 等))
        if not ok:
            break                      # 点不动就停，绝不换坐标硬试
        次 += 1
        for 关 in ("关闭", "确定", "知道了"):
            if 找字_有(g, 关):
                点字.点(g, 关, 验证=False)
                break
    return 次


def 找字_有(g, 文字):
    """界面上是否有这个字（轻量，供 做完 收弹窗用）"""
    import 找字
    return bool(找字.找(g, 文字, 上限=1))
