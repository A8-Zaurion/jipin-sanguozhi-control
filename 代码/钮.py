# -*- coding: utf-8 -*-
"""
钮.py —— 直接列出"当前所有可见按钮"（含标签与真实位置）

2026-10-27 20:40 的关键发现：
  之前只读 node.text，所以**看不见按钮**——Laya 的 Button 把文字放在 `label` 里，
  不是 `text`。于是画面上的「领取」「前往」「挑战」在我这里全是隐形，
  只好拿截图量坐标，量完又点不中，反复折腾。

本模块直接把所有 Button（以及任何带 label 的节点）连位置一起列出来，
这样"看见按钮 → 点它的中心"一步到位，不再需要截图估计。

用法
  python 钮.py            # 列出当前可见按钮
  python 钮.py 领取        # 只列标签含"领取"的
"""
import json
import sys

JS = r"""
(function(kw){
  var L = window.frames[1].Laya, P = L.Point;
  var out = [], seen = 0;
  function walk(node, depth, parentId){
    if (!node || depth > 40 || seen > 20000) return;
    if (node.visible === false || node.alpha === 0) return;
    seen++;
    var lb = null;
    try { lb = node.label; } catch(e){}
    var cls = (node.constructor && node.constructor.name) || "?";
    var isBtn = /button|btn|tab/i.test(cls) || (typeof lb === "string" && lb);
    if (isBtn && typeof lb === "string" && lb && (kw === "" || lb.indexOf(kw) >= 0)){
      try {
        var w = node.width || 0, h = node.height || 0;
        var a = node.localToGlobal(new P(0,0));
        var b = node.localToGlobal(new P(w,h));
        out.push({label: lb.slice(0,16), cls: cls.slice(0,12),
                  x0: Math.round(Math.min(a.x,b.x)), y0: Math.round(Math.min(a.y,b.y)),
                  x1: Math.round(Math.max(a.x,b.x)), y1: Math.round(Math.max(a.y,b.y)),
                  w: Math.round(w), h: Math.round(h), d: depth});
      } catch(e){}
    }
    var ch = node._childs || node.children;
    if (ch) for (var i = 0; i < ch.length; i++) walk(ch[i], depth+1, 0);
  }
  walk(L.stage, 0, 0);
  return JSON.stringify({n: seen, hits: out.slice(0, 60)});
})
"""


def 列(g, kw=""):
    """返回 [{"label","x0","y0","x1","y1","w","h","cx","cy"}]，全部是**舞台坐标**"""
    d = json.loads(g.eval("(%s)(%s)" % (JS.strip(), json.dumps(kw, ensure_ascii=False))))
    if d.get("err"):
        return []
    for h in d["hits"]:
        h["cx"] = round((h["x0"] + h["x1"]) / 2.0, 1)
        h["cy"] = round((h["y0"] + h["y1"]) / 2.0, 1)
    return d["hits"]


def 点(g, kw, 序=0):
    """点标签匹配的按钮（用按钮自身的中心，不猜）"""
    hs = 列(g, kw)
    if 序 >= len(hs):
        return False
    h = hs[序]
    g.tap(h["cx"], h["cy"], hold_ms=110, 后等=0)
    return (h["cx"], h["cy"], h["label"])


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
        kw = sys.argv[1] if len(sys.argv) > 1 else ""
        hs = 列(g, kw)
        print("可见按钮 %d 个（坐标=舞台，tap 时自动换算）" % len(hs))
        for h in hs:
            print("  %-12s %-8s 舞台(%4d,%4d)-(%4d,%4d) → 点(%4d,%4d)"
                  % (h["label"], h["cls"], h["x0"], h["y0"], h["x1"], h["y1"], h["cx"], h["cy"]))
    finally:
        g.close()


if __name__ == "__main__":
    主()
