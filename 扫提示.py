# -*- coding: utf-8 -*-
"""
扫提示.py —— 机械循环：找提示 → 点 → 再找（不思考，只执行）

规则：
- 优先级 可领取 > 红点 > 大按钮
- 同一坐标最多点 2 次（防绕圈）
- 点完出现弹窗时，用安全位置(192,300)关掉再继续
- 全程过禁区护栏；不点充值区

用法: python 扫提示.py [轮数]
"""
import io
import sys
import time

import numpy as np
from PIL import Image

from 连接 import Game
import 提示
import 极速

参数 = 极速.载参数()


def 取彩(g):
    raw = g.截图(fmt="jpeg", quality=45, scale=0.5)
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    return np.asarray(im), im.size


def 主(轮数=8):
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    点过 = {}
    日志 = []
    t0 = time.time()
    for i in range(轮数):
        # 用小图检测（scale .5 → 便宜一半）；坐标按 2 倍换算回 CSS
        a, sz = 取彩(g)
        候选 = 提示.找提示(a, 含禁区=False)
        # 小图坐标 -> CSS
        for d in 候选:
            d["x"] = d["x"]
            d["y"] = d["y"]
        选中 = None
        for d in 候选:
            key = (d["x"], d["y"])
            if 点过.get(key, 0) >= 2:
                continue
            选中 = d
            break
        if 选中 is None:
            日志.append("第%d轮：没有新提示，拖地图" % i)
            g.tap(200, 250, hold_ms=40, 后等=0.1)
            continue
        x, y = 选中["x"], 选中["y"]
        if 极速.在禁区(x, y):
            日志.append("第%d轮：%s(%.0f,%.0f) 落在禁区，跳过" % (i, 选中["类型"], x, y))
            continue
        点过[(x, y)] = 点过.get((x, y), 0) + 1
        g.tap(x, y, hold_ms=40, 后等=0.15)
        日志.append("第%d轮：点 %s (%d,%d)" % (i, 选中["类型"], x, y))
        # 若出现弹窗，用安全位置关掉
        a2, _ = 取彩(g)
        if a2.shape == a.shape and float((np.abs(a2 - a) > 14).mean()) > 0.25:
            g.tap(192, 300, hold_ms=40, 后等=0.12)
            日志.append("           关掉弹窗")
    总 = time.time() - t0
    open("截图/扫提示_结果.jpg", "wb").write(g.截图(fmt="jpeg", quality=85))
    g.close()
    for l in 日志:
        print(l)
    print("共 %d 轮，总 %.2f 秒，平均 %.0f ms/轮" % (轮数, 总, 总 / 轮数 * 1000))


if __name__ == "__main__":
    主(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
