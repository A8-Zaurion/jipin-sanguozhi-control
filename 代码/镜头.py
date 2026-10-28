# -*- coding: utf-8 -*-
"""
镜头.py —— 不拖拽，直接改场景容器的偏移，把目标建筑移到屏幕内。

背景（2026-10-27 23:20）：
  封地主城场景比屏幕大，铸币厂/农庄的舞台坐标是 (-752,800)、(-429,979) 这种屏幕外的值。
  手动拖拽试过多次无效（单指、快甩、带 id 的触摸序列、CDP 滚动手势都不动）。
  所以换思路：**找到装着这些建筑的父容器，直接改它的 x/y**，等于"设置相机位置"。
  这是纯数据操作，不依赖手势识别，也不会误触。
"""
import json

JS = r"""
(function(kw){
  var L = window.frames[1].Laya, P = L.Point;
  var SW = L.stage.width, SH = L.stage.height;
  var 目标 = null, 深度 = -1;
  function walk(n, d){
    if (!n || d > 40) return;
    if (n.visible === false || n.alpha === 0) return;
    var t = n.text;
    if (typeof t === "string" && t.indexOf(kw) >= 0 && d > 深度){ 目标 = n; 深度 = d; }
    var ch = n._childs || n.children;
    if (ch) for (var i = 0; i < ch.length; i++) walk(ch[i], d+1);
  }
  walk(L.stage, 0);
  if (!目标) return JSON.stringify({err: "没找到 " + kw});
  var a = 目标.localToGlobal(new P(0,0));
  // 往上爬，找"能让这个点位移"的祖先：改它的 x/y，目标的 global 坐标就跟着变
  var 链 = [], p = 目标.parent;
  for (var k = 0; k < 8 && p; k++){
    var pa = p.localToGlobal(new P(0,0));
    链.push({k: k, cls: ((p.constructor && p.constructor.name) || "?").slice(0,12),
             x: Math.round(p.x), y: Math.round(p.y),
             gx: Math.round(pa.x), gy: Math.round(pa.y),
             w: Math.round(p.width||0), h: Math.round(p.height||0),
             n: (p._childs || p.children || []).length});
    p = p.parent;
  }
  return JSON.stringify({目标: {t: kw, gx: Math.round(a.x), gy: Math.round(a.y),
                               w: Math.round(目标.width||0), h: Math.round(目标.height||0)},
                         链: 链});
})
"""

JS_MOVE = r"""
(function(kw, dx, dy){
  var L = window.frames[1].Laya, P = L.Point;
  var 目标 = null, 深度 = -1;
  function walk(n, d){
    if (!n || d > 40) return;
    if (n.visible === false || n.alpha === 0) return;
    var t = n.text;
    if (typeof t === "string" && t.indexOf(kw) >= 0 && d > 深度){ 目标 = n; 深度 = d; }
    var ch = n._childs || n.children;
    if (ch) for (var i = 0; i < ch.length; i++) walk(ch[i], d+1);
  }
  walk(L.stage, 0);
  if (!目标) return JSON.stringify({err: "没找到 " + kw});
  // 取"目标往上第一个子节点数 > 10 的祖先"当场景容器
  // （实测：农庄链上 k3 有 69 个子节点、x=-1568，就是装着所有建筑的场景根；
  //   它的 width/height 是 0，所以不能用尺寸判断）
  var 容器 = null, p = 目标.parent;
  for (var k = 0; k < 8 && p; k++){
    if ((p._childs || p.children || []).length > 10){ 容器 = p; break; }
    p = p.parent;
  }
  if (!容器) return JSON.stringify({err: "没找到容器"});
  var b0 = 目标.localToGlobal(new P(0,0));
  容器.x += dx; 容器.y += dy;
  var b1 = 目标.localToGlobal(new P(0,0));
  return JSON.stringify({cls: ((容器.constructor && 容器.constructor.name) || "?"),
                         before: [Math.round(b0.x), Math.round(b0.y)],
                         after: [Math.round(b1.x), Math.round(b1.y)],
                         cx: Math.round(容器.x), cy: Math.round(容器.y)});
})
"""


JS_ZERO = r"""
(function(kw){
  var L = window.frames[1].Laya, P = L.Point;
  var 目 = null, 深 = -1;
  function w(n, d){
    if (!n || d > 40) return;
    if (n.visible === false || n.alpha === 0) return;
    if (typeof n.text === "string" && n.text.indexOf(kw) >= 0 && d > 深){ 目 = n; 深 = d; }
    var ch = n._childs || n.children;
    if (ch) for (var i = 0; i < ch.length; i++) w(ch[i], d+1);
  }
  w(L.stage, 0);
  if (!目) return JSON.stringify({err: "没找到 " + kw});
  var p = 目.parent, 容 = null;
  for (var k = 0; k < 8 && p; k++){
    if (((p._childs || p.children || []).length) > 10){ 容 = p; break; }
    p = p.parent;
  }
  if (!容) return JSON.stringify({err: "没找到场景容器"});
  var 旧 = [Math.round(容.x), Math.round(容.y)];
  容.x = 0; 容.y = 0;
  var a = 目.localToGlobal(new P(0,0));
  return JSON.stringify({old: 旧, now: [Math.round(a.x), Math.round(a.y)]});
})
"""


def 归零(g, 关键字):
    """把场景容器坐标归零 —— 用于把我手动移歪的镜头复位，不动游戏数据之外的东西。"""
    raw = g.eval("(%s)(%s)" % (JS_ZERO.strip(), json.dumps(关键字, ensure_ascii=False)))
    return json.loads(raw) if raw else {"err": "eval 空"}


def 链(g, 关键字):
    raw = g.eval("(%s)(%s)" % (JS.strip(), json.dumps(关键字, ensure_ascii=False)))
    return json.loads(raw) if raw else {"err": "eval 空"}


def 移(g, 关键字, dx, dy):
    raw = g.eval("(%s)(%s,%d,%d)" % (JS_MOVE.strip(), json.dumps(关键字, ensure_ascii=False), int(dx), int(dy)))
    return json.loads(raw) if raw else {"err": "eval 空"}


def 拉到(g, 关键字, 目标点=(320, 540), 最多=3):
    """把关键字的建筑拉到指定舞台点，逐次逼近。返回最终 global 坐标"""
    import 找字
    终 = None
    for i in range(最多):
        d = 链(g, 关键字)
        if d.get("err"):
            return d
        t = d["目标"]
        dx, dy = int(目标点[0] - t["gx"]), int(目标点[1] - t["gy"])
        if abs(dx) < 20 and abs(dy) < 20:
            终 = t
            break
        移(g, 关键字, dx, dy)
        终 = 链(g, 关键字).get("目标")
    return 终


if __name__ == "__main__":
    import sys
    import 连接
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        if len(sys.argv) > 1 and sys.argv[1] == "拉":
            print(拉到(g, sys.argv[2]))
        elif len(sys.argv) > 1:
            d = 链(g, sys.argv[1])
            print("目标", d.get("目标"))
            for x in d.get("链", []):
                print("  k%d %-12s pos(%5d,%5d) global(%5d,%5d) %dx%d 子%d"
                      % (x["k"], x["cls"], x["x"], x["y"], x["gx"], x["gy"], x["w"], x["h"], x["n"]))
        else:
            print("用法: python 镜头.py 农庄   或   python 镜头.py 拉 农庄")
    finally:
        g.close()
