# -*- coding: utf-8 -*-
"""
找按钮.py —— 通用金色按钮/图标检测，输出 CSS 坐标
原理：金色像素掩码 + 降采样连通域，输出每个块的中心/尺寸。

用法:
    python 找按钮.py [截图文件] [最小宽] [最小高]
默认读 截图/最新.jpg（不存在就现截一张）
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
    raw = g.截图(fmt="jpeg", quality=92)
    g.close()
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    im.save("截图/最新.jpg", quality=92)
    return im


def 金色掩码(a):
    R, G, B = a[:, :, 0].astype(np.int16), a[:, :, 1].astype(np.int16), a[:, :, 2].astype(np.int16)
    return (R > 145) & (G > 105) & (B < 150) & ((R - B) > 45) & ((G - B) > 25)


def 连通块(mask, 缩=4, 最小点=30):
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
            if len(pts) >= 最小点:
                ys = [p[0] for p in pts]
                xs = [p[1] for p in pts]
                块.append((min(xs) * 缩, min(ys) * 缩, (max(xs) + 1) * 缩, (max(ys) + 1) * 缩, len(pts)))
    块.sort(key=lambda b: -b[4])
    return 块


def 主(path=None, 最小宽=60, 最小高=24):
    im = 取图(path)
    a = np.asarray(im)
    h, w, _ = a.shape
    print("图像 %dx%d  CSS=图像/2" % (w, h))
    块 = 连通块(金色掩码(a))
    print("检出金色块 %d 个（按面积降序，显示宽高≥阈值的）:" % len(块))
    for x0, y0, x1, y1, n in 块:
        bw, bh = x1 - x0, y1 - y0
        if bw < 最小宽 * 2 or bh < 最小高 * 2:
            continue
        print("  图(%3d,%3d)-(%3d,%3d) %3dx%-3d → CSS中心(%3d,%3d) 像素%d"
              % (x0, y0, x1, y1, bw, bh, (x0 + x1) // 4, (y0 + y1) // 4, n))


if __name__ == "__main__":
    p = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].isdigit() else None
    主(p)


def 引导框掩码(a):
    """引导框的角括号是"接近白的高亮金"，用它能把金色屋顶/金币区分开。
    2026-10-27 实测：官邸4.png 里只命中 4 个 36x36 的角括号，坐标 (179,265)/(229,265)/(179,302)/(229,302)。"""
    R, G, B = a[:, :, 0].astype(np.int16), a[:, :, 1].astype(np.int16), a[:, :, 2].astype(np.int16)
    return (R > 240) & (G > 215) & (B > 110) & (B < 180)


def 找引导框(a):
    """找游戏的"引导金框"（四角括号），返回中心 CSS (x, y) 或 None。

    为什么以它为准：这是**游戏自己**标出来的"该点这里"，比我按坐标猜准得多。
    已验证位置：官邸建筑本体、任务面板的「前往」、地图目标。
    """
    块 = []
    for x0, y0, x1, y1, n in 连通块(引导框掩码(a), 缩=2, 最小点=8):
        bw, bh = x1 - x0, y1 - y0
        if not (14 <= bw <= 80 and 14 <= bh <= 80):
            continue
        if n / float(bw * bh) > 0.25:      # 角括号是细线，填充率低
            continue
        块.append((x0, y0, x1, y1, n))
    if len(块) < 3:                        # 至少 3 个角才算框（有时一个角被遮）
        return None
    块.sort(key=lambda b: -b[4])
    块 = 块[:4]
    xs0 = min(b[0] for b in 块); ys0 = min(b[1] for b in 块)
    xs1 = max(b[2] for b in 块); ys1 = max(b[3] for b in 块)
    bw, bh = xs1 - xs0, ys1 - ys0
    if not (80 <= bw <= 320 and 55 <= bh <= 220):
        return None
    return ((xs0 + xs1) // 4, (ys0 + ys1) // 4)
