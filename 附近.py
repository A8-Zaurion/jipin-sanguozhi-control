# -*- coding: utf-8 -*-
"""
附近.py —— 在某个坐标周围的网格上做 hitTest，列出"这一片到底有哪些可点节点"。

为什么需要它（2026-10-27 23:35）：
  建筑操作条是纯 graphics 绘制的，没有 text、没有 skin、扫屏也扫不到。
  但它既然是按钮，就一定挂了点击事件。所以对建筑周围做网格 hitTest，
  按节点去重，就能把这片区域里所有可点节点（含无名按钮）连坐标一起列出来。
"""
import json


def 扫(g, cx, cy, 半径=110, 步=14):
    """以页面 CSS (cx,cy) 为中心做网格 hitTest，返回去重后的可点节点"""
    import 找字
    import 命中
    出 = []
    见 = set()
    y = cy - 半径
    while y <= cy + 半径:
        x = cx - 半径
        while x <= cx + 半径:
            if 0 < x < (g.视口[0] if g.视口 else 424) and 0 < y < (g.视口[1] if g.视口 else 754):
                r = 命中.查页面(g, x, y)
                if r.get("hit"):
                    键 = (r.get("cls"), r.get("t"), r.get("sk"), r.get("w"), r.get("h"),
                          round(r.get("x0", 0)), round(r.get("y0", 0)))
                    if 键 not in 见:
                        见.add(键)
                        mx = (r.get("x0", 0) + r.get("x1", 0)) / 2.0
                        my = (r.get("y0", 0) + r.get("y1", 0)) / 2.0
                        出.append({"类": r.get("cls"), "文字": r.get("t"), "皮肤": r.get("sk"),
                                   "尺寸": (r.get("w"), r.get("h")), "可点": r.get("ev"),
                                   "点": 找字.转(mx, my), "层": r.get("layer")})
            x += 步
        y += 步
    出.sort(key=lambda a: a["点"][1])
    return 出


if __name__ == "__main__":
    import sys
    import 连接
    import 找字
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        找字.自标定(g)
        a = [int(v) for v in sys.argv[1:3]] if len(sys.argv) > 2 else [216, 415]
        for h in 扫(g, a[0], a[1]):
            print("%-10s t=%-10s sk=%-24s %sx%s 可点=%s 点=%s"
                  % (h["类"], (h["文字"] or "-")[:10], (h["皮肤"] or "-")[-24:],
                     h["尺寸"][0], h["尺寸"][1], h["可点"], h["点"]))
    finally:
        g.close()
