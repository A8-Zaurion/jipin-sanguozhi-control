# -*- coding: utf-8 -*-
"""
红点.py —— 检测画面上的红点（引导/可领取标记），输出 CSS 坐标

红点特征：橙红实心圆 + 黄色外圈。用颜色阈值 + 连通域，不依赖模板。
用法:
    python 红点.py [截图文件]      # 只检测
"""
import io
import os
import sys

import numpy as np
from PIL import Image


def 取图(path=None):
    if path and os.path.exists(path):
        return Image.open(path).convert("RGB")
    from 连接 import Game
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    raw = g.截图(fmt="jpeg", quality=90)
    g.close()
    return Image.open(io.BytesIO(raw)).convert("RGB")


def 红掩码(a):
    R, G, B = a[:, :, 0].astype(np.int16), a[:, :, 1].astype(np.int16), a[:, :, 2].astype(np.int16)
    return (R > 185) & (G < 95) & (B < 80) & ((R - G) > 110)


def 连通块(mask, 缩=2, 最小点=6, 最大边=40):
    h, w = mask.shape
    m = mask[: h // 缩 * 缩, : w // 缩 * 缩]
    m = m.reshape(h // 缩, 缩, w // 缩, 缩).any(axis=(1, 3))
    H, W = m.shape
    seen = np.zeros_like(m, dtype=bool)
    块 = []
    for y in range(H):
        for x in range(W):
            if not m[y, x] or seen[y, x]:
                continue
            stack = [(y, x)]
            seen[y, x] = True
            pts = []
            while stack:
                cy, cx = stack.pop()
                pts.append((cy, cx))
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < H and 0 <= nx < W and m[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
            if len(pts) < 最小点:
                continue
            ys = [p[0] for p in pts]
            xs = [p[1] for p in pts]
            bw = (max(xs) - min(xs) + 1) * 缩
            bh = (max(ys) - min(ys) + 1) * 缩
            if bw > 最大边 or bh > 最大边 or bw < 13 or bh < 13:
                continue
            if abs(bw - bh) > max(bw, bh) * 0.7:      # 近似圆形才要
                continue
            块.append({"x": (min(xs) + max(xs)) // 2 * 缩,
                       "y": (min(ys) + max(ys)) // 2 * 缩,
                       "w": bw, "h": bh, "n": len(pts)})
    return 块


def 找(a):
    return 连通块(红掩码(a))


def 主(path=None):
    im = 取图(path)
    a = np.asarray(im)
    h, w, _ = a.shape
    块 = 找(a)
    块.sort(key=lambda d: (d["y"], d["x"]))
    print("图像 %dx%d  检出红点 %d 个（CSS = 图像/2）" % (w, h, len(块)))
    for d in 块:
        print("  图(%3d,%3d) %2dx%-2d → CSS(%3d,%3d)"
              % (d["x"], d["y"], d["w"], d["h"], d["x"] // 2, d["y"] // 2))
    return 块


if __name__ == "__main__":
    主(sys.argv[1] if len(sys.argv) > 1 else None)
