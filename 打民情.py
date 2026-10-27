# -*- coding: utf-8 -*-
"""
打民情.py —— 打怪死流程（左总 2026-10-27 14:50：战斗不要点进去看，只把任务做了）

流程（全程不截图、不看画面）
  1. 用「找标记」定位地图上的金色感叹号（民情/野怪）
  2. 点它 → 民情面板 → 点最大金按钮（进攻/前往）
  3. → 出征确认 → 点金按钮（出发）
  4. 进入战斗 → 连点右下「下一战」(372,673) 打完剩余波次
  5. 结束后回地图

⚠️ 战斗界面右下角有个「聊天」图标，位置和「下一战」很近，只准点 (372,673)。
"""
import sys
import time

import numpy as np

from 连接 import Game
import 找标记 as 标记模块

下一战 = (372, 673)
加速 = (321, 673)


def 找并点民情(g, q=75):
    """返回是否点到了标记（用 找标记.find_gold_badges，与视角无关）"""
    import io
    from PIL import Image
    import 找标记
    raw = g.截图(fmt="jpeg", quality=q)
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.size != (804, 1464):
        im = im.resize((804, 1464))
    标, _ = 找标记.find_gold_badges(im)
    if not 标:
        return None
    d = 标[0]
    x, y = d["px"] // 2, d["py"] // 2
    g.连点([(x, y, 1800)], hold_ms=26, 间隔_ms=45)
    return (x, y)


def 点金(g, 等=2200, 最小y=200):
    """点画面里最大的金按钮（跳过顶栏），返回坐标"""
    import io
    from PIL import Image
    import 找按钮
    raw = g.截图(fmt="jpeg", quality=70)
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.size != (804, 1464):
        im = im.resize((804, 1464))
    a = np.asarray(im)
    块 = 找按钮.连通块(找按钮.金色掩码(a))
    候选 = []
    for x0, y0, x1, y1, n in 块:
        bw, bh = x1 - x0, y1 - y0
        if bw < 110 or bh < 40:
            continue
        cy = (y0 + y1) // 2
        if cy < 最小y * 2:
            continue
        候选.append((int((x0 + x1) // 4), int(cy // 2), int(n)))
    候选.sort(key=lambda c: -c[2])
    if not 候选:
        return None
    x, y, _ = 候选[0]
    g.连点([(x, y, 等)], hold_ms=26, 间隔_ms=45)
    return (x, y)


def 打一场(g, 波数=16):
    标记 = 找并点民情(g)
    if not 标记:
        return "没找到民情标记"
    点金(g, 等=2300)          # 民情面板 → 进攻
    点金(g, 等=2600)          # 出征确认 → 出发
    # 战斗：连点下一战（不截图、不看画面）
    g.连点([(加速[0], 加速[1], 600)], hold_ms=26, 间隔_ms=45)
    for i in range(波数):
        g.连点([(下一战[0], 下一战[1], 4600)], hold_ms=26, 间隔_ms=45)
    return "打了 %d 波（标记在 %s）" % (波数, 标记)


def 主(场数=1, 波数=16):
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    t0 = time.time()
    try:
        for i in range(场数):
            r = 打一场(g, 波数)
            print("第%d场：%s" % (i + 1, r), flush=True)
            time.sleep(2)
    finally:
        g.close()
        print("总计 %.1fs" % (time.time() - t0))


if __name__ == "__main__":
    场 = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    波 = int(sys.argv[2]) if len(sys.argv) > 2 else 16
    主(场, 波)
