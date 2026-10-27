# -*- coding: utf-8 -*-
"""
层.py —— 只读"当前真正显示的那一层"

问题（2026-10-27 20:10 确认）：游戏把开过的页面都留在场景里（visible=true 但被别的页面盖住），
我读整棵 UI 树时会把后台页面的按钮也读出来 → 于是"点了看得见的东西却没反应"，
更糟的是会在看不见的地方点错（今天点开过充值页，左总当场批评）。

解法：只看 Laya.stage 的**顶层子节点**，从最后一个可见的、面积最大的那层往下读。
游戏的前台页面一定是最后添加、铺满屏幕的那个容器。

用法
    import 层
    根 = 层.取(g)                  # 返回 {"i":顶层序号,"w":宽,"h":高,"n":子节点数}
    hits = 层.找(g, "前往")        # 只在这一层里找文字，返回 [(text,x,y)]
"""
import json

JS_TOP = r"""
(function(){
  var L = window.frames[1].Laya;
  if (!L || !L.stage) return JSON.stringify({err: "no laya"});
  var ch = L.stage._childs || L.stage.children || [];
  var out = [];
  for (var i = 0; i < ch.length; i++){
    var c = ch[i];
    if (!c) continue;
    var vis = (c.visible !== false) && (c.alpha !== 0);
    var cnt = 0;
    try {
      (function w(x, d){
        if (!x || d > 8) return; cnt++;
        var g = x._childs || x.children;
        if (g) for (var k = 0; k < g.length; k++) w(g[k], d+1);
      })(c, 0);
    } catch(e){}
    out.push({i: i, vis: vis, w: Math.round(c.width || 0), h: Math.round(c.height || 0),
              n: cnt, type: (c.constructor && c.constructor.name) || "?"});
  }
  return JSON.stringify({stage: [L.stage.width, L.stage.height], tops: out});
})()
"""


def 取顶层(g):
    d = json.loads(g.eval(JS_TOP))
    if d.get("err"):
        raise RuntimeError(d["err"])
    return d


def 取(g):
    """当前前台层：最后一个可见且面积够大的顶层节点"""
    d = 取顶层(g)
    sw, sh = d["stage"]
    好 = [t for t in d["tops"]
          if t["vis"] and t["n"] > 3 and t["w"] * t["h"] > sw * sh * 0.15]
    if not 好:
        return None
    return 好[-1]


def 报表(g):
    线 = []
    for t in 取顶层(g)["tops"]:
        线.append("  i=%-2d %-8s vis=%-5s %4dx%-4d 节点%-5d"
                  % (t["i"], t.get("type", "?")[:8], t["vis"], t["w"], t["h"], t["n"]))
    return "\n".join(线)


if __name__ == "__main__":
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        print("顶层节点：")
        print(报表(g))
        print("前台层 =", 取(g))
    finally:
        g.close()


JS_找 = r"""
(function(topIdx, kw){
  var L = window.frames[1].Laya, P = L.Point;
  var ch = L.stage._childs || L.stage.children || [];
  var root = ch[topIdx];
  if (!root) return JSON.stringify({err: "no top " + topIdx});
  var out = [], n = 0;
  function pos(node){
    try {
      var w = node.width || 0, h = node.height || 0;
      var a = node.localToGlobal(new P(0,0));
      if (!w && !h) return [a.x, a.y, a.x, a.y];
      var b = node.localToGlobal(new P(w,h));
      return [Math.min(a.x,b.x), Math.min(a.y,b.y), Math.max(a.x,b.x), Math.max(a.y,b.y)];
    } catch(e){ return null; }
  }
  function walk(node, depth){
    if (!node || depth > 40 || n > 8000) return;
    if (node.visible === false || node.alpha === 0) return;
    n++;
    var t = node.text;
    if (typeof t === "string" && t && (kw === "" || t.indexOf(kw) >= 0)){
      var p = pos(node);
      if (p) out.push({text: t.slice(0,24), x: p[0], y: p[1], x2: p[2], y2: p[3]});
    }
    var g2 = node._childs || node.children;
    if (g2) for (var k = 0; k < g2.length; k++) walk(g2[k], depth+1);
  }
  walk(root, 0);
  return JSON.stringify({n: n, hits: out.slice(0, 400)});
})
"""


def 找(g, kw="", 顶层号=None):
    """只在前台层里找文字。返回 [(text, viewport_x, viewport_y)]"""
    import 找字
    if 顶层号 is None:
        t = 取(g)
        if not t:
            return []
        顶层号 = t["i"]
    d = json.loads(g.eval("(%s)(%d, %s)" % (JS_找.strip(), 顶层号, json.dumps(kw, ensure_ascii=False))))
    if d.get("err"):
        return []
    出 = []
    for h in d["hits"]:
        x = (h["x"] + h["x2"]) / 2.0
        y = (h["y"] + h["y2"]) / 2.0
        出.append((h["text"], 找字.转(x, y)[0], 找字.转(x, y)[1]))
    return 出


def 快照(g):
    """{文字: (x,y)} 只含前台层"""
    d = {}
    for t, x, y in 找(g, ""):
        d.setdefault(t, (x, y))
    return d


JS_前台 = r"""
(function(kw){
  var L = window.frames[1].Laya, P = L.Point;
  var SW = L.stage.width, SH = L.stage.height;
  var out = [], n = 0;
  function vis(x){ return x && x.visible !== false && x.alpha !== 0; }
  function full(x){
    var w = x.width || 0, h = x.height || 0;
    return w >= SW * 0.55 && h >= SH * 0.55;
  }
  function pos(node){
    try {
      var w = node.width || 0, h = node.height || 0;
      var a = node.localToGlobal(new P(0,0));
      if (!w && !h) return [a.x, a.y, a.x, a.y];
      var b = node.localToGlobal(new P(w,h));
      return [Math.min(a.x,b.x), Math.min(a.y,b.y), Math.max(a.x,b.x), Math.max(a.y,b.y)];
    } catch(e){ return null; }
  }
  function walk(node, depth){
    if (!node || depth > 40 || n > 12000 || !vis(node)) return;
    n++;
    var t = node.text;
    if (typeof t === "string" && t && (kw === "" || t.indexOf(kw) >= 0)){
      var p = pos(node);
      if (p) out.push({text: t.slice(0,24), x: p[0], y: p[1], x2: p[2], y2: p[3]});
    }
    var ch = node._childs || node.children;
    if (!ch || !ch.length) return;
    // 关键：同层里最后添加的全屏可见容器会盖住它前面的兄弟 → 只进那一棵
    var last = -1;
    for (var i = 0; i < ch.length; i++) if (vis(ch[i]) && full(ch[i])) last = i;
    if (last >= 0){ walk(ch[last], depth+1); return; }
    for (var j = 0; j < ch.length; j++) walk(ch[j], depth+1);
  }
  walk(L.stage, 0);
  return JSON.stringify({n: n, hits: out.slice(0, 400)});
})
"""


def 前台(g, kw=""):
    """整个场景里"真正看得见"的文字（自动跳过被全屏页面盖住的层）"""
    import 找字
    d = json.loads(g.eval("(%s)(%s)" % (JS_前台.strip(), json.dumps(kw, ensure_ascii=False))))
    if d.get("err"):
        return []
    出 = []
    for h in d["hits"]:
        x = 找字.转((h["x"] + h["x2"]) / 2.0, 0)[0]
        y = 找字.转(0, (h["y"] + h["y2"]) / 2.0)[1]
        出.append((h["text"], x, y))
    return 出


def 前台快照(g):
    d = {}
    for t, x, y in 前台(g, ""):
        d.setdefault(t, (x, y))
    return d
