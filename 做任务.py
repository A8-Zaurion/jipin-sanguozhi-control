# -*- coding: utf-8 -*-
"""
做任务.py —— 民情任务标准流程（固定坐标 + 最短等待 + 全程计时）

流程：任务条 → 章节任务「前往」→ 濮阳城池 → 操作条「前往」→ 出征「出发」
每步只等实测首响+少量余量，不再等"画面稳定"。

用法: python 做任务.py
"""
import io
import time

import numpy as np
from PIL import Image

from 连接 import Game
import 找按钮

# 固定坐标（CSS，基于 402×732 视口；换窗口尺寸时按比例缩放）
# (名称, x, y, 等待秒, 按住毫秒)  —— 按住 40ms：Laya 只要求跨一帧
流程 = [
    ("任务条",   223, 623, 0.25, 40),
    ("前往",     354, 450, 0.45, 40),
    ("濮阳城池", 201, 349, 0.20, 40),
    ("前往条",   202, 442, 0.20, 40),
]


def 取彩(g):
    raw = g.截图(fmt="jpeg", quality=60)
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    return np.asarray(im), im.size


def 找最大金按钮(a, 下半=True):
    h = a.shape[0]
    块 = 找按钮.连通块(找按钮.金色掩码(a))
    最好 = None
    for x0, y0, x1, y1, n in 块:
        bw, bh = x1 - x0, y1 - y0
        if bw < 200 or bh < 60:
            continue
        if 下半 and (y0 + y1) // 2 < h * 0.5:
            continue
        if 最好 is None or n > 最好[2]:
            最好 = ((x0 + x1) // 4, (y0 + y1) // 4, n)
    return 最好


def 主():
    t0 = time.time()
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    日志 = []

    for 名, x, y, 等, 按 in 流程:
        t = time.time()
        g.tap(x, y, hold_ms=按, 后等=等)
        日志.append((名, (time.time() - t) * 1000))

    # 出征面板：找金色「出发」
    a, _ = 取彩(g)
    金 = 找最大金按钮(a)
    if 金:
        t = time.time()
        g.tap(金[0], 金[1], 后等=1.2)
        日志.append(("出发(%d,%d)" % (金[0], 金[1]), (time.time() - t) * 1000))
    else:
        日志.append(("出发 未找到金色按钮", 0))

    open("截图/做任务_结果.jpg", "wb").write(g.截图(fmt="jpeg", quality=85))
    总 = (time.time() - t0) * 1000
    print("步骤耗时：")
    for 名, ms in 日志:
        print("  %-16s %5.0f ms" % (名, ms))
    print("总计 %.0f ms（连接+5步+截图）" % 总)
    g.close()
    return 日志


if __name__ == "__main__":
    主()
