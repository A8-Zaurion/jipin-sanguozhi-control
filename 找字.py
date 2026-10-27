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
    try {
      var p = node.localToGlobal(new P(0,0));
      return [Math.round(p.x), Math.round(p.y)];
    } catch(e){ return null; }
  }
  function walk(node, depth){
    if (!node || depth > 60 || n > 20000) return;
    n++;
    var t = node.text;
    if (typeof t === "string" && t.indexOf(kw) >= 0 && node.visible !== false){
      var p = pos(node);
      if (p) out.push({text: t.slice(0,24), x: p[0], y: p[1],
                       w: Math.round(node.width||0), h: Math.round(node.height||0)});
    }
    var ch = node._childs || node.children || null;
    if (ch) for (var i = 0; i < ch.length; i++) walk(ch[i], depth+1);
  }
  try {
    walk(L.stage, 0);
  } catch(e){ return JSON.stringify({err: String(e)}); }
  return JSON.stringify({n: n, hits: out.slice(0, 20)});
})
"""


# 舞台设计尺寸 640×1089.73 → 画布 407×693（等比 0.6359）；画布在页面里顶部偏移 44（小程序标题栏）
缩放 = 0.6359
顶偏 = 44.5


def 转(x, y):
    """Laya 舞台坐标 → 可点击的页面 CSS 坐标"""
    return int(round(x * 缩放)), int(round(顶偏 + y * 缩放))


def 找(g, 关键字):
    js = "(%s)(%s)" % (JS.strip(), json.dumps(关键字, ensure_ascii=False))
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
