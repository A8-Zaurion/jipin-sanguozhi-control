# -*- coding: utf-8 -*-
"""
刷怪.py —— 挂机刷民情/野怪（左总 2026-10-27 15:20）

规则（写死）
  ✔ 只打「金色感叹号标记」（民情/野怪），标记在 y 125~575 范围内才算
  ✘ 地图底部那条「国家 xxx：…」聊天滚动条（y≈600~640）**永不点**
  ✘ 战斗界面只点「下一战」(372,673)，绝不碰右下聊天图标
  ✘ 点完盯一眼是否弹出面板，没弹就算空点，跳过，不反复戳

循环：每 4 秒扫一次标记 → 有就打 → 没有等 → 到时间自动收工

用法
  python 刷怪.py 600        # 刷 10 分钟
  python 刷怪.py 600 2      # 每场只打 2 波（试跑）
"""
import io
import sys
import time

import numpy as np
from PIL import Image

from 连接 import Game
import 找标记 as 标记模块

下一战 = (372, 673)
加速 = (321, 673)
标记y范围 = (125, 575)      # 聊天条在 600~640，排除
标准 = (804, 1464)


def 取图(g, q=72):
    raw = g.截图(fmt="jpeg", quality=q)
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.size != 标准:
        im = im.resize(标准)
    return np.asarray(im)


def 找标记(a):
    标, _ = 标记模块.find_gold_badges(Image.fromarray(a))
    出 = []
    for d in 标:
        cy = d["py"] // 2
        if not (标记y范围[0] <= cy <= 标记y范围[1]):
            continue
        出.append((d["px"] // 2, cy, d["n"]))
    出.sort(key=lambda c: -c[2])
    return 出


def 点金按钮(g, 最小y=100):
    import 找按钮
    a = 取图(g, 70)
    块 = 找按钮.连通块(找按钮.金色掩码(a))
    候选 = []
    for x0, y0, x1, y1, n in 块:
        if (x1 - x0) < 110 or (y1 - y0) < 40:
            continue
        cy = (y0 + y1) // 2
        if cy < 最小y * 2:
            continue
        候选.append((int((x0 + x1) // 4), int(cy // 2), int(n)))
    候选.sort(key=lambda c: -c[2])
    if not 候选:
        return None
    x, y, _ = 候选[0]
    g.连点([(x, y, 2200)], hold_ms=26, 间隔_ms=45)
    return (x, y)


def 打一场(g, 波数=16):
    a = 取图(g)
    标 = 找标记(a)
    if not 标:
        return "无标记"
    x, y, _ = 标[0]
    g.连点([(x, y, 1700)], hold_ms=26, 间隔_ms=45)
    # 面板出现才继续
    a2 = 取图(g)
    if 亮度差(a, a2) < 8:
        return "点了没弹面板（空点）"
    if not 点金按钮(g, 最小y=120):
        return "面板里没有金按钮"
    if not 点金按钮(g, 最小y=200):
        # 兜底：出征确认面板的「出发」实测在 (201,621)
        g.连点([(201, 621, 2600)], hold_ms=26, 间隔_ms=45)
    # 战斗：只点下一战
    g.连点([(加速[0], 加速[1], 550)], hold_ms=26, 间隔_ms=45)
    for _ in range(波数):
        g.连点([(下一战[0], 下一战[1], 4500)], hold_ms=26, 间隔_ms=45)
    # 关结算弹窗
    for _ in range(3):
        a3 = 取图(g)
        度 = 弹窗度(a3)
        if 度 < 1.6:
            break
        g.连点([(200, 300, 900)], hold_ms=26, 间隔_ms=45)
    return "打完（标记 %d,%d）" % (x, y)


def 亮度差(a, b):
    return abs(float(a.mean()) - float(b.mean()))


def 弹窗度(a):
    g = np.asarray(Image.fromarray(a).convert("L").resize((100, 182)),
                   dtype=np.float32)
    块 = [g[:14, :20], g[:14, -20:], g[-14:, :20], g[-14:, -20:]]
    四 = float(np.mean([b.mean() for b in 块]))
    全 = float(g.mean())
    return 四 / 全 if 全 > 1e-6 else 0.0


def 主(时长=600, 波数=16):
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    t0 = time.time()
    场 = 0
    try:
        while time.time() - t0 < 时长:
            r = 打一场(g, 波数)
            if r.startswith("打完"):
                场 += 1
                print("[%s] 第%d场 %s" % (time.strftime("%H:%M:%S"), 场, r), flush=True)
            elif r == "无标记":
                time.sleep(4)
            else:
                print("[%s] %s" % (time.strftime("%H:%M:%S"), r), flush=True)
                time.sleep(3)
    finally:
        g.close()
        print("刷怪结束：%d 场，%.1f 分钟" % (场, (time.time() - t0) / 60))


if __name__ == "__main__":
    主(int(sys.argv[1]) if len(sys.argv) > 1 else 600,
       int(sys.argv[2]) if len(sys.argv) > 2 else 16)
