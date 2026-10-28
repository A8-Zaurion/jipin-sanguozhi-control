# -*- coding: utf-8 -*-
"""
命中.py —— 给一个坐标，问游戏"这里真正响应点击的是谁"

解决的问题（2026-10-27 22:30 遇到的）：
  一键.可点() 拿到的 40 个/5 个/6 个都可疑，因为 stage 上同时挂着主界面、商店、爵位、
  顶栏好几层，光看节点属性判断不出"谁是当前显示的页面"。
  hitTest 不需要猜层：从最上层往下、每层从后往前，第一个含这个点的子树就是真正响应的，
  层遮挡天生处理掉了。

用法
  python 命中.py 316 331        # 舞台坐标
  python 命中.py 点 200 400     # 页面 CSS 坐标（内部换算成舞台坐标）
"""
import json
import sys

JS = r"""
(function(sx, sy){
  var L = window.frames[1].Laya, P = L.Point;
  function vis(n){ return n && n.visible !== false && n.alpha !== 0; }
  function 含(n, x, y){
    try {
      var w = n.width || 0, h = n.height || 0;
      if (w <= 0 || h <= 0) return false;
      var a = n.localToGlobal(new P(0, 0));
      var b = n.localToGlobal(new P(w, h));
      var x0 = Math.min(a.x, b.x), y0 = Math.min(a.y, b.y);
      var x1 = Math.max(a.x, b.x), y1 = Math.max(a.y, b.y);
      return x >= x0 && x <= x1 && y >= y0 && y <= y1;
    } catch (e) { return false; }
  }
  function pick(n, x, y, d){
    if (!n || d > 40 || !vis(n)) return null;
    if (!含(n, x, y)) return null;
    var ch = n._childs || n.children || [];
    for (var i = ch.length - 1; i >= 0; i--){
      var r = pick(ch[i], x, y, d + 1);
      if (r) return r;
    }
    return n;
  }
  var SW = L.stage.width, SH = L.stage.height;
  function 是遮罩(n){
    var w = n.width || 0, h = n.height || 0;
    return w >= SW * 0.9 && h >= SH * 0.9;     // 全屏容器 = 遮罩/页面底板，不是控件
  }
  var tops = L.stage._childs || L.stage.children || [];
  var hit = null, layer = -1;
  for (var i = tops.length - 1; i >= 0; i--){
    var r = pick(tops[i], sx, sy, 0);
    // 2026-10-28 08:50：mouseEnabled === false 的节点不接收点击（登录页那两个 640x1136 全屏层就是），
    // 必须当成"透明"继续往下找，否则会把登录页按钮判成"被遮挡"而永远点不动。
    if (r && !是遮罩(r) && r.mouseEnabled !== false) { hit = r; layer = i; break; }
  }
  if (!hit) return JSON.stringify({hit: false});
  var info = {hit: true, layer: layer,
              cls: ((hit.constructor && hit.constructor.name) || "?"),
              t: (typeof hit.text === "string" ? hit.text : ""),
              lb: (typeof hit.label === "string" ? hit.label : ""),
              sk: "", w: Math.round(hit.width || 0), h: Math.round(hit.height || 0), ev: false};
  try { info.sk = hit.skin || ""; } catch(e){}
  try { info.ev = !!((hit._events && Object.keys(hit._events).length) || hit.clickHandler); } catch(e){}
  try {
    var a2 = hit.localToGlobal(new P(0,0));
    info.x0 = a2.x; info.y0 = a2.y;
    info.x1 = a2.x + (hit.width||0); info.y1 = a2.y + (hit.height||0);
  } catch(e){}
  return JSON.stringify(info);
})
"""


JS_严 = r"""
(function(sx, sy){
  // 严格版：不跳过任何层，直接回答"这个点最上层是谁"。
  // 2026-10-27 23:12 起因：普通版会跳过全屏遮罩继续往下钻，
  // 于是"验证通过"的按钮其实被盖住了，点了没反应 —— 无效点击的根因。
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
  var tops = L.stage._childs || L.stage.children || [];
  var top = null, layer = -1;
  for (var i = tops.length - 1; i >= 0; i--){
    var r = pick(tops[i], sx, sy, 0);
    // 只在"会拦截点击的节点"上停下：mouseEnabled === false 等于透明，继续往下
    if (r && r.mouseEnabled !== false) { top = r; layer = i; break; }
  }
  if (!top) return JSON.stringify({hit: false});
  var w = top.width || 0, h = top.height || 0;
  // 真正的"遮挡"= 最上层是会接收点击的全屏容器
  var 遮挡 = (w >= SW * 0.9 && h >= SH * 0.9);
  var info = {hit: true, layer: layer, 遮挡: 遮挡,
              cls: ((top.constructor && top.constructor.name) || "?"),
              t: (typeof top.text === "string" ? top.text : ""),
              sk: "", w: Math.round(w), h: Math.round(h), ev: false};
  try { info.sk = top.skin || ""; } catch(e){}
  try { info.ev = !!((top._events && Object.keys(top._events).length) || top.clickHandler); } catch(e){}
  return JSON.stringify(info);
})
"""


def 查(g, sx, sy):
    raw = g.eval("(%s)(%d,%d)" % (JS.strip(), int(sx), int(sy)))
    if not raw:
        return {"hit": False, "err": "eval 返回空"}
    return json.loads(raw)


def 严查页面(g, cx, cy):
    """严格查询：这个页面坐标上最上层是谁。遮挡=True 表示被盖住、点了不会有反应。"""
    import 找字
    sx = (cx - 找字.偏x) / 找字.缩放
    sy = (cy - 找字.偏y) / 找字.缩放y
    raw = g.eval("(%s)(%d,%d)" % (JS_严.strip(), int(sx), int(sy)))
    if not raw:
        return {"hit": False, "err": "eval 返回空"}
    return json.loads(raw)


def 查页面(g, cx, cy):
    """页面 CSS 坐标 → 舞台坐标 → 查"""
    import 找字
    sx = (cx - 找字.偏x) / 找字.缩放
    sy = (cy - 找字.偏y) / 找字.缩放y
    return 查(g, sx, sy)


def 主():
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        args = sys.argv[1:]
        if len(args) >= 3 and args[0] == "点":
            print(查页面(g, int(args[1]), int(args[2])))
        elif len(args) >= 2:
            print(查(g, int(args[0]), int(args[1])))
        else:
            print("用法: python 命中.py <舞台x> <舞台y>  或  python 命中.py 点 <cssx> <cssy>")
    finally:
        g.close()


if __name__ == "__main__":
    主()
