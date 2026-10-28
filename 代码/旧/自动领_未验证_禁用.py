# -*- coding: utf-8 -*-
"""
自动领.py —— 一条命令把「所有能领的奖励」全部领完（2026-10-27 21:05）

左总的话：「你现在做的绝对还不行，离我理想中差得很远」。差距就在这：
以前一条命令只做 1~3 个动作，然后我又想半天。现在把整个"找→点→清弹窗→再找"
塞进一个 while 循环，一条命令几十个动作，我只在最后看结果。

覆盖：章节任务面板 + 政务页 6 个标签页（政务/日常任务/英雄培养/封地建设/沙场点兵/加官进爵）

用法
  python 自动领.py          # 全部领一遍，输出耗时和每个动作
"""
import io
import sys
import time

import numpy as np
from PIL import Image

import 连接
import 一键

# 政务页 6 个标签的坐标（实测）
标签 = [("政务", 34, 142), ("日常任务", 103, 142), ("英雄培养", 172, 142),
        ("封地建设", 241, 142), ("沙场点兵", 310, 142), ("加官进爵", 379, 142)]

清弹窗点 = [(212, 300), (212, 250), (212, 700)]


def 清弹窗(g):
    """奖励弹窗会盖住整屏（这是"点了没反应"的头号原因）"""
    for pt in 清弹窗点:
        g.tap(pt[0], pt[1], hold_ms=70, 后等=0)
        time.sleep(0.35)


def 领光(g, 名, 上限=8, 计=None):
    """在当前页面把所有「领取」点到没有为止。返回点了几下"""
    次 = 0
    for _ in range(上限):
        页 = [x for x in 一键.页(g) if x[0] == "领取" and x[2] > 150 and x[4]]
        if not 页:
            break
        页.sort(key=lambda x: x[2])
        l, x, y, c, ok = 页[0]
        g.tap(x, y, hold_ms=110, 后等=0)
        time.sleep(1.1)
        清弹窗(g)
        次 += 1
        if 计 is not None:
            计.append("%s@(%d,%d)" % (名, x, y))
    return 次


def 主():
    g = 连接.Game(verbose=False)
    g.port = 62000
    g.connect()
    计 = []
    try:
        一键.装(g)
        t0 = time.time()

        # 1) 章节任务面板：点底部任务条打开
        g.tap(239, 651, hold_ms=110, 后等=0)
        time.sleep(1.5)
        n1 = 领光(g, "章节", 计=计)
        print("[1] 章节任务面板  领 %d 个  (%.1fs)" % (n1, time.time() - t0), flush=True)

        # 2) 政务页 6 个标签逐个进去领（只在已经处于政务页时才点标签）
        for 名, tx, ty in 标签:
            t1 = time.time()
            g.tap(tx, ty, hold_ms=110, 后等=0)
            time.sleep(1.3)
            n = 领光(g, 名, 上限=5, 计=计)
            print("[2] %-5s 领 %d 个  (%.1fs)" % (名, n, time.time() - t1), flush=True)

        总 = time.time() - t0
        print("\n合计：%d 个动作，%.1f 秒，平均 %.2f 秒/动作"
              % (len(计), 总, 总 / max(1, len(计))))
        if 计:
            print("明细：" + "  ".join(计[:30]))
        im = Image.open(io.BytesIO(g.截图(fmt="png"))).convert("RGB")
        im.save("截图/_自动领结果.png")
    finally:
        g.close()


if __name__ == "__main__":
    主()
