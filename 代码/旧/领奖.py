# -*- coding: utf-8 -*-
"""
领奖.py —— 自动扫绿按钮（领取）并连点，全程零看图

思路：游戏里能领的都是**绿色「领取」按钮**，蓝色是「详情」不用点。
      用颜色+连通域找出所有绿按钮 → 从上到下连点 → 关弹窗 → 再扫一遍。

用法
  python 领奖.py            # 当前页扫 3 轮
  python 领奖.py 5          # 扫 5 轮
  python 领奖.py 标签       # 顺带把顶部标签逐个点一遍再扫
"""
import io
import sys
import time

import numpy as np
from PIL import Image

from 连接 import Game

标准 = (804, 1464)
空白 = (200, 280)


def 取图(g, q=45):
    raw = g.截图(fmt="jpeg", quality=q)
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.size != 标准:
        im = im.resize(标准)
    return np.asarray(im)


def 连通块(mask, 最小点=200):
    """简单两遍连通域（4邻域），返回 [(x0,y0,x1,y1,n)]"""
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
            if cx < x0: x0 = cx
            if cx > x1: x1 = cx
            if cy < y0: y0 = cy
            if cy > y1: y1 = cy
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not 已[ny, nx]:
                    已[ny, nx] = True
                    栈.append((ny, nx))
        if n >= 最小点:
            块.append((x0, y0, x1, y1, n))
    return 块


def 绿按钮(a, 最小宽=110, 最小高=30):
    """绿色「领取」按钮：亮绿渐变，蓝色「详情」不算"""
    R = a[:, :, 0].astype(np.int16)
    G = a[:, :, 1].astype(np.int16)
    B = a[:, :, 2].astype(np.int16)
    绿 = (G > 110) & ((G - R) > 30) & ((G - B) > 35)
    出 = []
    for x0, y0, x1, y1, n in 连通块(绿, 最小点=250):
        bw, bh = x1 - x0, y1 - y0
        if bw < 最小宽 or bh < 最小高 or bw > 300:
            continue
        出.append((int((x0 + x1) // 4), int((y0 + y1) // 4), int(n)))
    出.sort(key=lambda c: c[1])
    return 出


def 扫一轮(g):
    a = 取图(g)
    钮 = 绿按钮(a)
    if not 钮:
        return 0
    # 一次最多点 3 个（点完画面会变，位置会移）
    点列 = []
    for x, y, _ in 钮[:3]:
        点列.append((x, y, 620))
        点列.append((空白[0], 空白[1], 300))   # 关奖励弹窗
    g.连点(点列, hold_ms=26, 间隔_ms=45)
    return len(钮[:3])


def 主(轮数=3, 也点标签=False):
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    总 = 0
    t0 = time.time()
    try:
        if 也点标签:
            标签 = [(33, 161), (97, 161), (161, 161), (224, 161), (291, 161)]
            for tx, ty in 标签:
                g.连点([(tx, ty, 1000)], hold_ms=26, 间隔_ms=45)
                for _ in range(2):
                    总 += 扫一轮(g)
        else:
            for _ in range(轮数):
                n = 扫一轮(g)
                总 += n
                if n == 0:
                    break
        print("领到 %d 个绿按钮  用时 %.2fs" % (总, time.time() - t0))
    finally:
        g.close()


if __name__ == "__main__":
    参 = sys.argv[1] if len(sys.argv) > 1 else "3"
    if 参 == "标签":
        主(也点标签=True)
    else:
        主(轮数=int(参))
