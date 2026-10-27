# -*- coding: utf-8 -*-
"""
图.py —— 读图片节点的 skin（资源名），用来识别"纯图案按钮"

2026-10-27 21:17 左总问："有些本来就是图案，你意思是某些图案你不知道怎么点？"
答：不是点不到，是 UI 树里只有 label 的按钮能报名字；纯图标的只给一块区域，
    我不知道它是什么，只能靠看图猜 —— 这就是最后一块硬骨头。

但 Laya 的图片节点带 skin 属性（图片资源路径）。名字通常自带含义
（btn_upgrade / icon_build / main_city），读它就能把"图案"变成"有名字的按钮"。

用法
  python 图.py            # 列出当前可见的所有图片节点（skin + 位置）
  python 图.py upgrade    # 只看 skin 里含 upgrade 的
"""
import json
import sys

JS = r"""
(function(kw){
  var L = window.frames[1].Laya, P = L.Point;
  var out = [], n = 0;
  function walk(node, d){
    if (!node || d > 40 || n > 20000) return;
    if (node.visible === false || node.alpha === 0) return;
    n++;
    var sk = null;
    try { sk = node.skin; } catch(e){}
    if (typeof sk === "string" && sk && (kw === "" || sk.toLowerCase().indexOf(kw) >= 0)){
      try {
        var w = node.width || 0, h = node.height || 0;
        if (w > 8 && h > 8){
          var a = node.localToGlobal(new P(0, 0));
          out.push({sk: sk.slice(-46),
                    cls: ((node.constructor && node.constructor.name) || "?").slice(0, 10),
                    x0: Math.round(a.x), y0: Math.round(a.y),
                    x1: Math.round(a.x + w), y1: Math.round(a.y + h),
                    w: Math.round(w), h: Math.round(h)});
        }
      } catch(e){}
    }
    var ch = node._childs || node.children;
    if (ch) for (var i = 0; i < ch.length; i++) walk(ch[i], d + 1);
  }
  walk(L.stage, 0);
  return JSON.stringify({n: n, hits: out.slice(0, 60)});
})
"""


def 列(g, kw=""):
    raw = g.eval("(%s)(%s)" % (JS.strip(), json.dumps(kw, ensure_ascii=False)))
    if not raw:
        return []
    return json.loads(raw).get("hits", [])


def 点(g, kw, 序=0):
    """按 skin 关键词点图片按钮（用节点自己的中心）"""
    import 找字
    hs = 列(g, kw)
    if 序 >= len(hs):
        return False
    h = hs[序]
    x, y = 找字.转((h["x0"] + h["x1"]) / 2.0, (h["y0"] + h["y1"]) / 2.0)
    g.tap(x, y, hold_ms=140, 后等=0)
    return (x, y, h["sk"])


def 主():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        kw = (sys.argv[1] if len(sys.argv) > 1 else "").lower()
        hs = 列(g, kw)
        print("图片节点 %d 个（skin 含「%s」）" % (len(hs), kw or "任意"))
        for h in hs[:24]:
            print("  %-46s %-10s 舞台(%4d,%4d)-(%4d,%4d) %3dx%-3d"
                  % (h["sk"], h["cls"], h["x0"], h["y0"], h["x1"], h["y1"], h["w"], h["h"]))
    finally:
        g.close()


if __name__ == "__main__":
    主()
