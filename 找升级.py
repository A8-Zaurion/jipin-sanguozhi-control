# -*- coding: utf-8 -*-
"""
找升级.py —— 用亮绿色 ↑ 箭头定位可升级建筑（左总 2026-10-27 13:45）

为什么这么做：
  封地是**可拖动的地图**，建筑位置随视角变，硬编码坐标必然点不中。
  但每个可升级建筑右侧都有一个**亮绿色 ↑ 箭头**，颜色非常纯净（G 远大于 R/B）。
  找到箭头 → 箭头左下方就是建筑 → 点建筑。

用法
  python 找升级.py            # 只报告找到几个
  python 找升级.py 点          # 找到就双击建筑去升级
"""
import io
import sys
import time

import numpy as np
from PIL import Image

标准 = (804, 1464)


def 取图(g=None, q=70):
    自己连 = g is None
    if 自己连:
        from 连接 import Game
        g = Game(verbose=False)
        g.port = 62000
        g.connect()
    raw = g.截图(fmt="jpeg", quality=q)
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.size != 标准:
        im = im.resize(标准)
    if 自己连:
        g.close()
    return np.asarray(im)


def 连通块(mask, 最小点=60):
    h, w = mask.shape
    已 = np.zeros((h, w), bool)
    块 = []
    ys, xs = np.nonzero(mask)
    for sy, sx in zip(ys, xs):
        if 已[sy, sx]:
            continue
        栈 = [(sy, sx)]
        已[sy, sx] = True
        x0 = x1 = sx
        y0 = y1 = sy
        n = 0
        while 栈:
            cy, cx = 栈.pop()
            n += 1
            x0 = min(x0, cx); x1 = max(x1, cx)
            y0 = min(y0, cy); y1 = max(y1, cy)
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not 已[ny, nx]:
                    已[ny, nx] = True
                    栈.append((ny, nx))
        if n >= 最小点:
            块.append((x0, y0, x1, y1, n))
    return 块


def 找箭头(a):
    """亮绿 ↑ 箭头：G 很高且远大于 R、B"""
    R = a[:, :, 0].astype(np.int16)
    G = a[:, :, 1].astype(np.int16)
    B = a[:, :, 2].astype(np.int16)
    绿 = (G > 135) & ((G - R) > 55) & ((G - B) > 55)
    出 = []
    for x0, y0, x1, y1, n in 连通块(绿, 最小点=50):
        bw, bh = x1 - x0 + 1, y1 - y0 + 1
        # 箭头形状：竖直的、窄高，或小三角
        if not (8 <= bw <= 60 and 12 <= bh <= 80):
            continue
        if bh < bw * 0.7:
            continue
        出.append({
            "x": (x0 + x1) // 2,
            "y": (y0 + y1) // 2,
            "css": (int((x0 + x1) // 4), int((y0 + y1) // 4)),
            "w": bw, "h": bh, "n": int(n),
        })
    出.sort(key=lambda d: -d["n"])
    return 出


def 主(动作="报"):
    from 连接 import Game
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    try:
        a = 取图(g)
        箭 = 找箭头(a)
        print("找到 %d 个绿箭头" % len(箭))
        for d in 箭[:6]:
            print("  图(%d,%d) → CSS(%d,%d) %dx%d"
                  % (d["x"], d["y"], d["css"][0], d["css"][1], d["w"], d["h"]))
        if 动作 == "点" and 箭:
            # 点箭头本身（多数游戏箭头就是按钮）
            x, y = 箭[0]["css"]
            g.连点([(x, y, 1500)], hold_ms=26, 间隔_ms=45)
            print("已点 CSS(%d,%d)" % (x, y))
            a2 = 取图(g)
            d = np.abs(a.astype(np.int16) - a2.astype(np.int16)).max(axis=2)
            print("变化 %.1f%%" % ((d > 14).mean() * 100))
    finally:
        g.close()


if __name__ == "__main__":
    主(sys.argv[1] if len(sys.argv) > 1 else "报")
