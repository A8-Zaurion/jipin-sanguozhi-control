# -*- coding: utf-8 -*-
"""
层诊断.py —— 看 stage 每个顶层各自是什么，以及在某个点上真正命中谁。

用途：扫屏/命中 结果不对时，先跑这个，看清"到底是哪一层在挡"。
"""
import json
import sys

JS = r"""
(function(sx, sy){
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
  function 统计(n, d){
    if (!n || d > 40) return [0, 0, 0];
    var all = 1, clk = 0, zero = 0;
    try {
      if ((n._events && Object.keys(n._events).length) || n.clickHandler) clk = 1;
      if ((n.width||0) <= 0 && (n.height||0) <= 0) zero = 1;
    } catch(e){}
    var ch = n._childs || n.children;
    if (ch) for (var i = 0; i < ch.length; i++){
      var s = 统计(ch[i], d+1);
      all += s[0]; clk += s[1]; zero += s[2];
    }
    return [all, clk, zero];
  }
  var tops = L.stage._childs || L.stage.children || [];
  var out = [];
  for (var i = 0; i < tops.length; i++){
    var t = tops[i];
    if (!vis(t)) { out.push({i:i, cls:"(隐藏)"}); continue; }
    var s = 统计(t, 0);
    var r = pick(t, sx, sy, 0);
    out.push({i:i,
      cls: ((t.constructor && t.constructor.name) || "?"),
      w: Math.round(t.width||0), h: Math.round(t.height||0),
      n: s[0], clk: s[1], 零尺寸: s[2],
      hit: r ? {cls: ((r.constructor && r.constructor.name) || "?"),
                t: (typeof r.text === "string" ? r.text.slice(0,12) : ""),
                lb: (typeof r.label === "string" ? r.label.slice(0,12) : ""),
                w: Math.round(r.width||0), h: Math.round(r.height||0)} : null});
  }
  return JSON.stringify({舞台: [Math.round(SW), Math.round(SH)], 层: out});
})
"""


def 看(g, sx=None, sy=None):
    if sx is None:
        sx, sy = 320, 540
    raw = g.eval("(%s)(%d,%d)" % (JS.strip(), int(sx), int(sy)))
    if not raw:
        return {"err": "eval 空"}
    return json.loads(raw)


def 打印(g, sx=None, sy=None):
    d = 看(g, sx, sy)
    print("舞台 %s  采样点 (%s,%s)" % (d.get("舞台"), sx, sy))
    for x in d.get("层", []):
        if x.get("cls") == "(隐藏)":
            print("  layer%-2d 隐藏" % x["i"])
            continue
        h = x.get("hit")
        hs = "%s t=%s lb=%s %dx%d" % (h["cls"], h["t"], h["lb"], h["w"], h["h"]) if h else "无命中"
        print("  layer%-2d %-12s %4dx%-4d 节点%-5d 可点%-4d 零尺寸%-4d  命中→ %s"
              % (x["i"], x["cls"][:12], x["w"], x["h"], x["n"], x["clk"], x["零尺寸"], hs))


if __name__ == "__main__":
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        a = sys.argv[1:]
        打印(g, int(a[0]) if len(a) > 0 else None, int(a[1]) if len(a) > 1 else None)
    finally:
        g.close()
