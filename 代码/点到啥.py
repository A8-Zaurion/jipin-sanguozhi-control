# -*- coding: utf-8 -*-
"""
点到啥.py —— 用一个舞台坐标反查"我实际点到了什么控件"

动机（2026-10-27 20:30）：明明按截图量的「领取」按钮位置点下去，界面毫无反应。
光猜没用，直接问游戏：这条坐标落在谁身上。

做法：游戏会把最近一次触摸的坐标记在 Laya.stage.mouseX/mouseY（舞台坐标）。
     拿这个坐标去遍历 UI 树，找出**包围盒包含它、且层级最深**的节点，打印文字/类型/尺寸。
     一次就能看出是点到了按钮、还是点到了背景、还是点到了别的行。

用法
  python 点到啥.py              # 反查最近一次点击落在哪
  python 点到啥.py 400 500      # 先点一下 截图CSS(400,500) 再反查（这是唯一允许用截图坐标的入口）
"""
import json
import sys

JS = r"""
(function(mx, my){
  var L = window.frames[1].Laya, P = L.Point;
  var hits = [];
  function walk(node, depth, path){
    if (!node || depth > 40) return;
    if (node.visible === false || node.alpha === 0) return;
    try {
      var w = node.width || 0, h = node.height || 0;
      if (w > 0 && h > 0){
        var a = node.localToGlobal(new P(0,0));
        var b = node.localToGlobal(new P(w,h));
        var x0 = Math.min(a.x,b.x), y0 = Math.min(a.y,b.y);
        var x1 = Math.max(a.x,b.x), y1 = Math.max(a.y,b.y);
        if (mx >= x0 && mx <= x1 && my >= y0 && my <= y1){
          hits.push({d: depth, t: (typeof node.text === "string" ? node.text.slice(0,20) : ""),
                     cls: (node.constructor && node.constructor.name) || "?",
                     w: Math.round(w), h: Math.round(h),
                     x0: Math.round(x0), y0: Math.round(y0),
                     box: !!(node._clickHandler || node.clickHandler || (node._events && Object.keys(node._events).length))});
        }
      }
    } catch(e){}
    var ch = node._childs || node.children;
    if (ch) for (var i = 0; i < ch.length; i++) walk(ch[i], depth+1, path + "/" + i);
  }
  walk(L.stage, 0, "");
  hits.sort(function(a,b){ return b.d - a.d; });
  var wt = hits.filter(function(h){return h.t;});
  return JSON.stringify({mx: mx, my: my, n: hits.length, texts: wt.slice(0,12), top: hits.slice(0, 8)});
})
"""


def 反查(g, mx=None, my=None):
    if mx is None:
        d = json.loads(g.eval("(function(){var s=window.frames[1].Laya.stage;"
                             "return JSON.stringify({mx:s.mouseX,my:s.mouseY});})()"))
        mx, my = d["mx"], d["my"]
    return json.loads(g.eval("(%s)(%s,%s)" % (JS.strip(), mx, my)))


def 主():
    import 连接
    import 找字
    import 安全
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        安全.装(g)
        找字.自标定(g)
        if len(sys.argv) >= 3:
            import 坐标
            cx, cy = int(sys.argv[1]), int(sys.argv[2])
            sx, sy = 坐标.反(cx, cy)      # 入参是截图CSS，先换回舞台
            g.tap(sx, sy, hold_ms=110, 后等=0.4)
            print("已点截图CSS(%d,%d) = 舞台(%.0f,%.0f)" % (cx, cy, sx, sy))
        d = 反查(g)
        print("最近触摸的舞台坐标 (%s, %s)，命中 %d 个节点" % (d["mx"], d["my"], d["n"]))
        if d.get("texts"):
            print("  该点命中的文字：")
            for h in d["texts"]:
                print("    深%d %-14s %4dx%-4d 于(%d,%d)" % (h["d"], h["t"], h["w"], h["h"], h["x0"], h["y0"]))
        for h in d["top"]:
            print("  深%d %-10s %4dx%-4d 于(%d,%d) text=%-18s 可点=%s"
                  % (h["d"], h["cls"][:10], h["w"], h["h"], h["x0"], h["y0"],
                     h["t"] or "-", h["box"]))
    finally:
        g.close()


if __name__ == "__main__":
    主()
