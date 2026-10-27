# -*- coding: utf-8 -*-
"""查地图层坐标：打印某个文字节点的祖先链（x/y/scale），看地图层到底怎么变换的。"""
import json
import sys

import 连接

JS = r"""
(function(kw){
  var L = window.frames[1].Laya;
  var found = null;
  function walk(n, d){
    if (!n || d > 60 || found) return;
    if (typeof n.text === "string" && n.text.indexOf(kw) >= 0) { found = n; return; }
    var ch = n._childs || n.children;
    if (ch) for (var i = 0; i < ch.length; i++) { walk(ch[i], d+1); if (found) return; }
  }
  walk(L.stage, 0);
  if (!found) return JSON.stringify({err:"not found"});
  var out = [], n = found, g = 0;
  while (n && g < 8){
    var p = null;
    try { var q = n.localToGlobal(new L.Point(0,0)); p = [Math.round(q.x), Math.round(q.y)]; } catch(e){}
    out.push({
      i: g, type: (n.constructor && n.constructor.name) || "?",
      x: Math.round(n.x || 0), y: Math.round(n.y || 0),
      sx: +(n.scaleX === undefined ? 1 : n.scaleX).toFixed(3),
      sy: +(n.scaleY === undefined ? 1 : n.scaleY).toFixed(3),
      w: Math.round(n.width || 0), h: Math.round(n.height || 0),
      global: p
    });
    n = n.parent; g++;
  }
  return JSON.stringify({chain: out});
})
"""

g = 连接.Game(verbose=False)
g.port = 62000
g.connect()
try:
    import 找字
    找字.自标定(g)
    kw = sys.argv[1] if len(sys.argv) > 1 else "邺城北"
    d = json.loads(g.eval("(%s)(%s)" % (JS.strip(), json.dumps(kw, ensure_ascii=False))))
    if d.get("err"):
        print("未找到", kw)
    else:
        print("== %s 祖先链（舞台 → 上）==" % kw)
        for c in d["chain"]:
            print("  L%d %-18s local(%4d,%4d) scale(%.3f,%.3f) size %dx%d  → global %s"
                  % (c["i"], c["type"][:18], c["x"], c["y"], c["sx"], c["sy"],
                     c["w"], c["h"], c["global"]))
finally:
    g.close()
