# -*- coding: utf-8 -*-
"""
找栏.py —— 从当前截图里用像素统计定位 UI 元素，给出精确 CSS 坐标
不依赖任何"看图估计"，每次都能自适应窗口/标题栏变化。

用法: python 找栏.py [截图文件]
输出: 底栏六按钮中心 CSS 坐标、任务条中心、左侧竖排图标位置
"""
import io
import sys

import numpy as np
from PIL import Image

from 连接 import Game


def 取图(path=None):
    if path:
        return Image.open(path).convert("RGB")
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    raw = g.截图(fmt="jpeg", quality=90)
    g.close()
    return Image.open(io.BytesIO(raw)).convert("RGB")


def 找底栏(a):
    """底栏：图像最下方 ~70px 带，按列亮度找 6 个按钮簇"""
    h, w, _ = a.shape
    band = a[h - 66:h, :, :].astype(np.int16)
    亮 = band.max(axis=2)                      # 每个像素最大通道
    列能量 = (亮 > 90).sum(axis=0)             # 每列有多少亮像素
    # 平滑
    k = np.ones(9) / 9
    sm = np.convolve(列能量, k, mode="same")
    阈 = sm.mean() * 0.75
    命中 = sm > 阈
    段 = []
    i = 0
    while i < w:
        if 命中[i]:
            j = i
            while j < w and 命中[j]:
                j += 1
            if j - i >= 25:                    # 太窄的不算
                段.append((i, j))
            i = j
        else:
            i += 1
    中心 = [((x0 + x1) // 2, h - 40) for x0, x1 in 段]
    return 中心


def 找任务条(a):
    """任务条：底栏上方那根深色圆角长条，找最宽的一段暗色块"""
    h, w, _ = a.shape
    # 任务条在底栏上方、国家播报条上方：固定取 1168~1258 这条带
    带 = a[h - 260:h - 170, :, :].astype(np.int16)
    暗 = (带.max(axis=2) < 110).sum(axis=0)
    k = np.ones(15) / 15
    sm = np.convolve(暗, k, mode="same")
    阈 = sm.max() * 0.6
    命中 = sm > 阈
    最好 = (0, 0)
    i = 0
    while i < w:
        if 命中[i]:
            j = i
            while j < w and 命中[j]:
                j += 1
            if j - i > 最好[1] - 最好[0]:
                最好 = (i, j)
            i = j
        else:
            i += 1
    if 最好[1] - 最好[0] < 100:
        return None
    # 在命中的 x 区间里按行找"最暗最宽"的那一行 = 条带中心
    子 = 带[:, 最好[0]:最好[1], :]
    行暗 = (子.max(axis=2) < 110).sum(axis=1)
    行 = int(np.argmax(行暗))
    return ((最好[0] + 最好[1]) // 2, h - 260 + 行)


def 主(path=None):
    im = 取图(path)
    a = np.asarray(im)
    h, w, _ = a.shape
    print("截图尺寸: %dx%d   CSS = 图像/2" % (w, h))
    底 = 找底栏(a)
    名 = ["封地", "英雄", "征战", "仓库", "商店", "国家"]
    print("\n底栏按钮（图像坐标 → CSS）:")
    for i, (x, y) in enumerate(底):
        n = 名[i] if i < len(名) else "?"
        print("  %-4s 图(%3d,%4d) → CSS(%3d,%3d)" % (n, x, y, x // 2, y // 2))
    条 = 找任务条(a)
    if 条:
        print("\n任务条 图(%d,%d) → CSS(%d,%d)" % (条[0], 条[1], 条[0] // 2, 条[1] // 2))
    return 底, 条


if __name__ == "__main__":
    主(sys.argv[1] if len(sys.argv) > 1 else None)
