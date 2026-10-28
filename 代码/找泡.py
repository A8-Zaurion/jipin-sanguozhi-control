# -*- coding: utf-8 -*-
"""
找泡.py —— 找"没有宽高、但确实存在"的节点（比如「免费」加速气泡）。

为什么需要它（2026-10-27 23:30）：
  「免费」气泡是纯 graphics 绘制：没有 text、没有 skin、节点 width/height 都是 0。
  所以我以前的 hitTest（依赖宽高判断"包不包含这个点"）永远找不到它。
  但它一定是个节点，节点一定有 x/y —— 只要按"位置"去筛，就能把它揪出来，
  再按"它是谁的儿子"判断它属于哪个建筑。
"""
import json

JS = r"""
(function(x0, y0, x1, y1){
  var L = window.frames[1].Laya, P = L.Point;
  var out = [], n = 0;
  function walk(node, d){
    if (!node || d > 40 || n > 30000) return;
    if (node.visible === false || node.alpha === 0) return;
    n++;
    try {
      var a = node.localToGlobal(new P(0,0));
      var w = node.width || 0, h = node.height || 0;
      // 只要"位置"落在这个框里就算命中 —— 不看宽高！
      if (a.x >= x0 && a.x <= x1 && a.y >= y0 && a.y <= y1){
        var ch = node._childs || node.children || [];
        var sk = ""; try { sk = node.skin || ""; } catch(e){}
        if (sk) sk = sk.slice(-28);
        out.push({cls: ((node.constructor && node.constructor.name) || "?").slice(0,10),
                  t: (typeof node.text === "string" ? node.text.slice(0,10) : ""),
                  lb: (typeof node.label === "string" ? node.label.slice(0,10) : ""),
                  sk: sk, x: Math.round(a.x), y: Math.round(a.y),
                  w: Math.round(w), h: Math.round(h), kids: ch.length,
                  ev: !!((node._events && Object.keys(node._events).length) || node.clickHandler),
                  d: d});
      }
    } catch(e){}
    var ch2 = node._childs || node.children;
    if (ch2) for (var i = 0; i < ch2.length; i++) walk(ch2[i], d+1);
  }
  walk(L.stage, 0);
  // 只保留"可疑目标"：宽高为 0、或有事件、或有名字
  var 关 = out.filter(function(o){ return (o.w === 0 && o.h === 0 && o.kids === 0) || o.ev || o.t || o.lb || o.sk; });
  return JSON.stringify({扫过: n, 命中: out.length, 候选: 关.slice(0, 40)});
})
"""


def 扫(g, 舞台框):
    x0, y0, x1, y1 = 舞台框
    raw = g.eval("(%s)(%d,%d,%d,%d)" % (JS.strip(), int(x0), int(y0), int(x1), int(y1)))
    if not raw:
        return {"err": "eval 空"}
    return json.loads(raw)


def 扫页面(g, cssx0, cssy0, cssx1, cssy1):
    import 找字
    def 反(c):
        return (c - 0) / 找字.缩放
    return 扫(g, (反(cssx0), (cssy0 - 找字.偏y) / 找字.缩放y,
                 反(cssx1), (cssy1 - 找字.偏y) / 找字.缩放y))


if __name__ == "__main__":
    import sys
    import 连接
    import 找字
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        找字.自标定(g)
        a = [int(v) for v in sys.argv[1:5]] if len(sys.argv) > 4 else [100, 230, 220, 330]
        d = 扫页面(g, *a)
        print("扫过 %s 节点，落在框内 %s 个，候选 %d 个" % (d.get("扫过"), d.get("命中"), len(d.get("候选", []))))
        for o in d.get("候选", []):
            print("  深%-2d %-8s t=%-8s sk=%-20s %dx%-4d kids%-2d ev%-5s 舞台(%4d,%4d)"
                  % (o["d"], o["cls"], (o["t"] or "-")[:8], (o["sk"] or "-")[-20:],
                     o["w"], o["h"], o["kids"], o["ev"], o["x"], o["y"]))
    finally:
        g.close()


def 绿泡(g):
    """找绿色「免费」加速气泡 —— 2026-10-27 23:35 实测有效。

    为什么单独写：这个气泡既没有 text、没有 skin，节点宽高也常为 0，
        纯数据接口一律读不到。但它的颜色极其固定（亮绿），
        所以用"颜色连通块 + 尺寸筛选"就能稳定拿到中心点。
    实测：CSS(207,375) 84x92 → 点下去 0.6 秒内「正在升级农庄」消失，农庄 5→6 秒完成。

    返回 [(舞台x, 舞台y, w, h)]（已从截图像素换回舞台坐标，可直接 tap）；
    x>70 用来避开左侧那排绿色活动图标。
    """
    import io
    import numpy as np
    from PIL import Image
    import 坐标
    import 找按钮
    a = np.asarray(Image.open(io.BytesIO(g.截图(fmt="png"))).convert("RGB")).astype(np.int16)
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    m = (G > 120) & ((G - R) > 55) & ((G - B) > 45)
    出 = []
    for x0, y0, x1, y1, n in 找按钮.连通块(m, 缩=2, 最小点=80):
        w, h = (x1 - x0), (y1 - y0)
        cx, cy = (x0 + x1) // 4, (y0 + y1) // 4
        if 55 < w < 130 and 55 < h < 160 and cx > 70:
            sx, sy = 坐标.图转舞台((x0 + x1) / 2.0, (y0 + y1) / 2.0)
            出.append((round(sx, 1), round(sy, 1), w, h))
    return 出


def 点绿泡(g, 校验词="正在升级"):
    """点一个绿色气泡，并用文字消失来确认生效。返回 (点到的舞台坐标, 是否生效)"""
    import 找字
    import time
    for cx, cy, w, h in 绿泡(g):
        前 = bool(找字.找(g, 校验词, 上限=1))
        g.tap(cx, cy, hold_ms=140, 后等=0)
        for _ in range(8):
            time.sleep(0.5)
            if 前 and not 找字.找(g, 校验词, 上限=1):
                return ((cx, cy), True)
        return ((cx, cy), False)
    return (None, False)
