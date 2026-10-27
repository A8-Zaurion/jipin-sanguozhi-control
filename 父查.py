# -*- coding: utf-8 -*-
"""
父查.py —— 只读：从一个文字节点往上爬，找出"真正挂了点击事件的那个容器"。

为什么要它（2026-10-27 23:10）：
  任务面板的「前往」文字节点 ev=False，点文字中心游戏没反应。
  说明响应者不是文字，而是它的祖先容器。
  所以在点之前必须先问清楚：哪个祖先有事件、它的 rect 是什么。
  ——这是纯读取，不发任何触摸。
"""
import json
import sys

JS = r"""
(function(kw, idx){
  var L = window.frames[1].Laya, P = L.Point;
  var hits = [];
  function walk(n, d){
    if (!n || d > 40) return;
    if (n.visible === false || n.alpha === 0) return;
    if (typeof n.text === "string" && n.text === kw){
      var a = n.localToGlobal(new P(0,0));
      hits.push({n: n, gx: a.x, gy: a.y, w: n.width||0, h: n.height||0});
    }
    var ch = n._childs || n.children;
    if (ch) for (var i = 0; i < ch.length; i++) walk(ch[i], d+1);
  }
  walk(L.stage, 0);
  hits.sort(function(a,b){ return a.gy - b.gy; });
  if (!hits.length) return JSON.stringify({err: "没有任何节点文字等于 " + kw});
  if (idx >= hits.length) idx = 0;
  var h = hits[idx];
  var out = {total: hits.length, idx: idx,
             self: {x: Math.round(h.gx), y: Math.round(h.gy),
                    w: Math.round(h.w), h: Math.round(h.h)}};
  var 链 = [], p = h.n.parent;
  for (var k = 0; k < 5 && p; k++){
    var e = false;
    try { e = !!((p._events && Object.keys(p._events).length) || p.clickHandler); } catch(x){}
    var a2 = p.localToGlobal(new P(0,0));
    链.push({k: k, cls: ((p.constructor && p.constructor.name) || "?").slice(0,10),
             ev: e, x: Math.round(a2.x), y: Math.round(a2.y),
             w: Math.round(p.width||0), h: Math.round(p.height||0)});
    p = p.parent;
  }
  out.链 = 链;
  return JSON.stringify(out);
})
"""


def 查(g, kw, idx=0):
    raw = g.eval("(%s)(%s,%d)" % (JS.strip(), json.dumps(kw, ensure_ascii=False), idx))
    if not raw:
        return {"err": "eval 返回空"}
    return json.loads(raw)


if __name__ == "__main__":
    import 连接
    import 找字
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        找字.自标定(g)
        kw = sys.argv[1] if len(sys.argv) > 1 else "前往"
        idx = int(sys.argv[2]) if len(sys.argv) > 2 else 0
        d = 查(g, kw, idx)
        if d.get("err"):
            print(d)
        else:
            print("「%s」共 %d 个，取第 %d 个，自身 %s" % (kw, d["total"], d["idx"], d["self"]))
            for x in d["链"]:
                print("  父%d %-10s ev=%-5s 舞台(%4d,%4d) %4dx%-4d"
                      % (x["k"], x["cls"], x["ev"], x["x"], x["y"], x["w"], x["h"]))
    finally:
        g.close()
