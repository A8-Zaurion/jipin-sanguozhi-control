# -*- coding: utf-8 -*-
"""
建筑扫描.py —— 按绿色↑标记找可升级建筑（左总 2026-10-27 16:58 口径）

左总原话：
  「只要有这种标志（建筑铭牌上的绿色↑）就都可以升级」
  「正在升级 XX」那种显示倒计时，不要去点
  「XX 未处于空闲状态」→ 直接跳过
  「40分 / 5秒」这种金色时间按钮直接点，不花元宝（蓝色元宝按钮永不点）

用法
  python 建筑扫描.py            # 只报有哪些建筑可升（不点）
  python 建筑扫描.py 点         # 逐个点进去升级
"""
import io
import sys
import time

import numpy as np
from PIL import Image

from 连接 import Game
import 刷怪
import 升级建筑


def 找绿箭头(a, 少=1):
    """建筑铭牌右侧的绿色↑。返回 [(css_x, css_y, w, h)]，按面积降序。"""
    R = a[:, :, 0].astype(np.int16)
    G = a[:, :, 1].astype(np.int16)
    B = a[:, :, 2].astype(np.int16)
    绿 = (G > 135) & ((G - R) > 55) & ((G - B) > 55)
    出 = []
    for x0, y0, x1, y1, n in 升级建筑.领奖.连通块(绿, 最小点=120):
        bw, bh = x1 - x0, y1 - y0
        if not (22 <= bw <= 90 and 26 <= bh <= 110):
            continue
        if bh / float(bw) < 0.9:          # 箭头是竖长的
            continue
        出.append(((x0 + x1) // 4, (y0 + y1) // 4, bw, bh, int(n)))
    出.sort(key=lambda c: -c[4])
    return 出


def 到封地(g):
    return 升级建筑.到封地(g)


def 扫(g, 点=False, 最多=6):
    if not 到封地(g):
        return ["到不了封地"]
    记录 = []
    for i in range(最多):
        a = 刷怪.取图(g)
        箭 = 找绿箭头(a)
        if not 箭:
            记录.append("没有绿↑了")
            break
        x, y, bw, bh, n = 箭[0]
        记录.append("绿↑ at CSS(%d,%d) %dx%d" % (x, y, bw, bh))
        if not 点:
            break
        # 箭头在铭牌右端；铭牌本体在它左边，点铭牌中心进面板
        g.tap(max(20, x - 60), y, hold_ms=160, 后等=2.2)
        b = 刷怪.取图(g)
        if 刷怪.弹窗度(b) < 1.6:
            记录.append("  没进面板，跳过")
            g.tap(31, 131, hold_ms=100, 后等=1.2)
            continue
        次 = 升级建筑.升到(g, 5)
        if 次 < 0:
            记录.append("  未空闲，跳过")
        else:
            记录.append("  处理 %d 次" % 次)
        # 退出来
        g.tap(31, 131, hold_ms=100, 后等=1.5)
        if 刷怪.弹窗度(刷怪.取图(g)) > 1.6:
            g.tap(24, 170, hold_ms=100, 后等=1.0)
    return 记录


def 主(点=False):
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    t0 = time.time()
    try:
        for r in 扫(g, 点):
            print(r, flush=True)
    finally:
        g.close()
        print("用时 %.1fs" % (time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(主(len(sys.argv) > 1 and sys.argv[1] == "点"))
