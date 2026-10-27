# -*- coding: utf-8 -*-
"""
提示.py —— 统一"该点提示"检测器（红点 / 金框标注 / 可领取气泡）
不做语义理解：只认颜色 + 几何，输出 CSS 坐标，带禁区过滤。

用法: python 提示.py [截图文件]
"""
import io
import os
import sys

import numpy as np
from PIL import Image

from 极速 import 在禁区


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


def 掩码(a):
    红 = 判红(a)
    金 = 判金(a)
    return 红, 金


def 判红(a):
    R, G, B = a[:, :, 0].astype(np.int16), a[:, :, 1].astype(np.int16), a[:, :, 2].astype(np.int16)
    return (R > 185) & (G < 95) & (B < 80) & ((R - G) > 110)


def 判金(a):
    R, G, B = a[:, :, 0].astype(np.int16), a[:, :, 1].astype(np.int16), a[:, :, 2].astype(np.int16)
    return (R > 150) & (G > 110) & (B < 150) & ((R - B) > 45) & ((G - B) > 25)


def 连通块(mask, 缩=2, 最小点=8):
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
            st = [(y, x)]
            seen[y, x] = True
            pts = []
            while st:
                cy, cx = st.pop()
                pts.append((cy, cx))
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < H and 0 <= nx < W and m[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        st.append((ny, nx))
            if len(pts) < 最小点:
                continue
            ys = [p[0] for p in pts]
            xs = [p[1] for p in pts]
            块.append((min(xs) * 缩, min(ys) * 缩, (max(xs) + 1) * 缩, (max(ys) + 1) * 缩, len(pts)))
    return 块


def 找提示(a, 含禁区=False):
    """返回 [{'x','y','类型','面积'}]，按优先级排序：可领取(金框) > 红点 > 大按钮"""
    h, w, _ = a.shape
    结果 = []
    红块 = 连通块(判红(a), 缩=2, 最小点=8)
    for x0, y0, x1, y1, n in 红块:
        bw, bh = x1 - x0, y1 - y0
        if not (12 <= bw <= 44 and 12 <= bh <= 44):
            continue
        x, y = (x0 + x1) // 4, (y0 + y1) // 4
        if not 含禁区 and 在禁区(x, y):
            continue
        结果.append({"x": x, "y": y, "类型": "红点", "面积": n, "优先": 2})

    金块 = 连通块(判金(a), 缩=2, 最小点=20)
    for x0, y0, x1, y1, n in 金块:
        bw, bh = x1 - x0, y1 - y0
        x, y = (x0 + x1) // 4, (y0 + y1) // 4
        if not 含禁区 and 在禁区(x, y):
            continue
        比例 = bw / max(bh, 1)
        if 50 <= bw <= 110 and 50 <= bh <= 110 and 0.75 <= 比例 <= 1.35:   # 可领取气泡：近似正方形
            结果.append({"x": x, "y": y, "类型": "可领取", "面积": n, "优先": 1})
        elif bw >= 240 and bh >= 60:                 # 大按钮
            结果.append({"x": x, "y": y, "类型": "大按钮", "面积": n, "优先": 3})
    结果.sort(key=lambda d: (d["优先"], -d["面积"]))
    return 结果


def 主(path=None):
    im = 取图(path)
    a = np.asarray(im)
    print("图像 %dx%d" % (im.size[0], im.size[1]))
    for d in 找提示(a):
        print("  %-4s CSS(%3d,%3d) 面积%d" % (d["类型"], d["x"], d["y"], d["面积"]))


if __name__ == "__main__":
    主(sys.argv[1] if len(sys.argv) > 1 else None)
