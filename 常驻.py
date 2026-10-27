# -*- coding: utf-8 -*-
"""
常驻.py —— AI 不在环的自动清扫（左总 2026-10-27 12:46）

为什么：我（模型）每看一张图 8~15 秒、每写一句话几秒，而点击只要 100ms。
        所以最快的方案不是"让我看得更快"，而是**让我根本不参与**。

它自己循环：
  截图 → 找绿「领取」/ 红点 / 金按钮 → 连点 → 关弹窗 → 再扫
  同一坐标 60 秒内不重复点（防绕圈）
  跑满指定时长或连续 N 轮无事可做就退出
最后只打一行汇总（0 token）

用法
  python 常驻.py 300            # 跑 5 分钟
  python 常驻.py 600 标签        # 跑 10 分钟，并轮换 5 个任务标签
"""
import io
import sys
import time

import numpy as np
from PIL import Image

from 连接 import Game
import 红点 as 红点模块
import 领奖 as 领奖模块

标准 = (804, 1464)
空白 = (200, 280)
标签列 = [(33, 161), (97, 161), (161, 161), (224, 161), (291, 161)]
去重秒 = 60.0


def 取图(g, q=45):
    raw = g.截图(fmt="jpeg", quality=q)
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if im.size != 标准:
        im = im.resize(标准)
    return np.asarray(im)


def 金按钮(a):
    import 找按钮
    块 = 找按钮.连通块(找按钮.金色掩码(a))
    出 = []
    h = a.shape[0]
    for x0, y0, x1, y1, n in 块:
        bw, bh = x1 - x0, y1 - y0
        if bw < 90 or bh < 34:
            continue
        cy = (y0 + y1) // 2
        if cy < h * 0.4:
            continue
        出.append((int((x0 + x1) // 4), int(cy // 2), int(n)))
    出.sort(key=lambda c: -c[2])
    return 出


def 主(时长=300, 轮标签=False):
    g = Game(verbose=False)
    g.port = 62000
    g.connect()
    已点 = {}
    点总数 = 0
    轮数 = 0
    标签序号 = 0
    t开始 = time.time()
    t最后动作 = time.time()
    try:
        while time.time() - t开始 < 时长:
            轮数 += 1
            a = 取图(g)
            候选 = []
            # 1) 绿色「领取」最优先
            for x, y, _ in 领奖模块.绿按钮(a):
                候选.append((x, y, "绿领"))
            # 2) 红点
            try:
                for d in 红点模块.找(a):
                    yy = d["y"] // 2
                    if yy < 60:      # 顶栏资源条不点
                        continue
                    候选.append((d["x"] // 2, yy, "红点"))
            except Exception:
                pass
            # 3) 金色大按钮
            for x, y, _ in 金按钮(a)[:1]:
                候选.append((x, y, "金钮"))

            # 去重：同一坐标 60 秒内不重复点
            现 = time.time()
            新 = [c for c in 候选 if 现 - 已点.get((c[0], c[1]), 0) > 去重秒]

            if 新:
                # 一次连点最多 3 个 + 每点后关弹窗
                点列 = []
                for x, y, _ in 新[:3]:
                    点列.append((x, y, 620))
                    点列.append((空白[0], 空白[1], 300))
                    已点[(x, y)] = 现
                g.连点(点列, hold_ms=26, 间隔_ms=45)
                点总数 += len(新[:3])
                t最后动作 = time.time()
                continue

            # 无事可做：轮换任务标签
            if 轮标签:
                标签序号 = (标签序号 + 1) % len(标签列)
                tx, ty = 标签列[标签序号]
                g.连点([(tx, ty, 900)], hold_ms=26, 间隔_ms=45)
                t最后动作 = time.time()
                continue

            # 真的没东西：连续 20 秒无事则退出
            if time.time() - t最后动作 > 20:
                break
            time.sleep(0.4)
    finally:
        g.close()
        总 = time.time() - t开始
        print("常驻结束：%d 轮，点了 %d 次，%.1fs，%.2f 次/秒"
              % (轮数, 点总数, 总, 点总数 / max(总, 0.01)))


if __name__ == "__main__":
    时长 = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    轮标签 = len(sys.argv) > 2 and sys.argv[2] == "标签"
    主(时长, 轮标签)
