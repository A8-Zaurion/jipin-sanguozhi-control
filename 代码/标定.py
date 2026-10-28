# -*- coding: utf-8 -*-
"""
标定.py —— 一次算准 Laya 舞台坐标 → 可点击页面坐标 的换算（左总 17:47 要求）

以前靠两个已知点反推，结果两组数据打架（偏移 93 vs 26）。
现在不反推，直接问浏览器几何：
    点击x = iframe页面偏移x + 画布在iframe里的偏移x + Laya_x × (画布CSS宽 / 舞台宽)
    点击y = iframe页面偏移y + 画布在iframe里的偏移y + Laya_y × (画布CSS高 / 舞台高)
Laya 是等比缩放，两轴系数应当相等（不等就说明用了 exactfit，按实际算）。

用法
  python 标定.py            # 算换算 + 用"前往""征战""领取"自检
"""
import json

import 连接

JS = r"""
(function(){
  var top = document;
  var ifs = top.querySelectorAll("iframe");
  var out = {iframes: ifs.length, list: []};
  for (var i = 0; i < ifs.length; i++){
    var r = ifs[i].getBoundingClientRect();
    out.list.push({i: i, x: (r.left||r.x||0), y: (r.top||r.y||0), w: r.width, h: r.height,
                   src: (ifs[i].src || "").slice(-40)});
  }
  try {
    var w = window.frames[1];
    var L = w.Laya;
    var c = w.document.getElementById("layaCanvas") || w.document.querySelector("canvas");
    var cr = c.getBoundingClientRect();
    out.stage = [L.stage.width, L.stage.height];
    out.canvasRect = {x: (cr.left||cr.x||0), y: (cr.top||cr.y||0), w: cr.width, h: cr.height};
    out.canvasPx = [c.width, c.height];
    out.scaleMode = L.stage.scaleMode;
  } catch(e){ out.err = String(e); }
  return JSON.stringify(out);
})()
"""


def 取几何(g):
    d = json.loads(g.eval(JS))
    if d.get("err"):
        raise RuntimeError(d["err"])
    return d


def 算(d):
    """返回 (sx, sy, ox, oy)：CSS = o + Laya × s"""
    fr = d["list"][1] if len(d["list"]) > 1 else d["list"][0]
    cr = d["canvasRect"]
    sw, sh = d["stage"]
    sx = cr["w"] / sw
    sy = cr["h"] / sh
    ox = fr["x"] + cr["x"]
    oy = fr["y"] + cr["y"]
    return sx, sy, ox, oy


def 主():
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        d = 取几何(g)
        print("iframe:", json.dumps(d["list"], ensure_ascii=False))
        print("舞台:", d["stage"], " 画布CSS:", d["canvasRect"], " 画布px:", d["canvasPx"])
        print("scaleMode:", d.get("scaleMode"))
        sx, sy, ox, oy = 算(d)
        print("\n换算： CSS_x = %.4f + %.4f × Laya_x" % (ox, sx))
        print("       CSS_y = %.4f + %.4f × Laya_y" % (oy, sy))
        print("      两轴系数一致? %s（差 %.4f）" % (abs(sx - sy) < 0.01, abs(sx - sy)))
        # 自检：读几个已知控件，看换算结果是否落在我们实测过的位置
        import 找字
        找字.缩放, 找字.顶偏 = sx, oy
        找字.缩放y = sy
        for kw in ["前往", "征战", "领取"]:
            h = 找字.找(g, kw)
            if h:
                x, y = 找字.转(h[0]["x"] + h[0]["w"] // 2, h[0]["y"] + h[0]["h"] // 2)
                print("  自检 %-4s → CSS(%d,%d)" % (kw, x, y))
    finally:
        g.close()


if __name__ == "__main__":
    主()
